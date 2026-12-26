"""Re-read fitted assemblies from KiCad's native exporter and compare station-space solids."""
from models import S,D,H,rows,save,Part,App
from collections import defaultdict
import tempfile,subprocess,math,shutil
from pathlib import Path
a=App.openDocument(str(H/'Assembly.FCStd'))
b=App.openDocument(str(D/'Additions.FCStd'))
old=rows(H/'Inventory.csv')
parts=defaultdict(list)
for r in old:
    if r['group'] in ('Control','Power'):
        ref=r['label'].split()[0].split('.')[0]
        parts[ref].extend(a.getObject(r['object']).Shape.Solids)
for r in rows(D/'Added.csv'):
    ref=r['ref']
    assert not parts[ref]
    parts[ref].extend(b.getObject('R1_'+ref).Shape.Solids)
def signature(s):return (*s.CenterOfMass,s.Volume,s.Area)
records=[]
for name,width in [('Power',68),('Control',70)]:
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)/name;shutil.copytree(S/name,root)
        cmd=['kicad-cli','pcb','export','step','--no-dnp','-o',root/'fitted.step']
        if name=='Control':cmd+=['--user-origin','100x50mm']
        subprocess.run([*cmd,root/(name+'.kicad_pcb')],check=True,stdout=subprocess.PIPE,cwd=root)
        step=Part.read(str(root/'fitted.step'))
    assert step.isValid()
    solids=[signature(s) for s in step.Solids if s.BoundBox.XLength<width-1]
    assert len(solids)+1==len(step.Solids)
    for r in rows(S/'Index.csv'):
        ref=r['reference']
        if name!=r['board'] or ref.startswith(('H','TP','J')) or int(r['dnp']):continue
        rear=r['side']=='B.Cu'
        errors=[]
        # KiCad 9.0.2 stacks subtract both 0.07 outer copper layers, then add 0.12 per face.
        offset=-.12 if rear else 1.56
        for body in parts[ref]:
            x,y,z,vol,area=signature(body)
            if name=='Control':target=x-8,25-y,(15.6 if rear else 14)-z+offset,vol,area
            else:target=77-x,107-y,z-(88.9 if rear else 90.5)+offset,vol,area
            j=min(range(len(solids)),key=lambda i:math.dist(target,solids[i]))
            seen=solids.pop(j)
            error=[abs(v-w) for v,w in zip(target,seen)]
            assert max(error)<.0001,(ref,target,seen,error)
            errors.append(error)
        assert errors,ref
        records.append((name,ref,r['side'],len(errors),*[round(max(e),8) for e in zip(*errors)],'PASS','HOLD'))
    assert len(solids)==0,(name,len(solids),solids[:3])
    print(name,len(step.Solids)-1,'verified component solids',flush=True)
assert len(records)==347
save('KiCad3D','board ref side solids dx_mm dy_mm dz_mm dV_mm3 dA_mm2 result release',records)
