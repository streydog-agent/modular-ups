"""Generate and independently compare installed KiCad models with Control.FCStd."""
from pathlib import Path
from collections import defaultdict
import csv,sys,subprocess,tempfile,json,math
from components3d import HERE,models
sys.path.insert(0,str(HERE.parent/'mechanical'))
from kit_audit import read_models,App,Part
from step_models import export
V=App.Vector
board=next(b for b in json.loads((HERE.parent/'review/geometry.json').read_text()) if b['id']=='Control')
packages=models()
solids=defaultdict(list)
for label,body in read_models('Control'):
    ref=label.split()[0]
    if ref in packages:solids[ref].append((label,body))
assert solids.keys()==packages.keys(),solids.keys()^packages.keys()

def local(body,p):
    u,v=p['origin']
    rear=p['face']=='B.Cu'
    shape=body.copy()
    shape.translate(V(-8-u,-25-v,-15.6 if rear else -14))
    shape.rotate(V(),V(1,0,0),180)
    shape.rotate(V(),V(0,0,1),-p['angle'])
    if rear:shape.rotate(V(),V(1,0,0),180)
    return shape

def compare():
    with tempfile.TemporaryDirectory() as tmp:
        f=Path(tmp)/'control.step'
        subprocess.run(['kicad-cli','pcb','export','step','--no-dnp',
            '--user-origin','100x50mm','-o',f,HERE/'Control.kicad_pcb'],stdout=subprocess.PIPE,check=True)
        assembly=Part.read(str(f))
    def sig(s):return (*s.CenterOfMass,s.Volume,s.Area)
    remaining=[sig(p) for p in assembly.Solids if p.BoundBox.XLength<69]
    assert len(assembly.Solids)==len(remaining)+1
    results=[]
    for p in board['parts']:
        ref=p['ref']
        if ref not in packages:continue
        # Account for KiCad 9.0.2 component offsets outside the inner stack.
        rear=p['face']=='B.Cu'
        datum,z0=(15.6,-.12) if rear else (14,1.56)
        errors=[]
        for label,body in solids[ref]:
            for sub in body.Solids:
                x,y,z,vol,area=sig(sub)
                target=(x-8,25-y,datum-z+z0,vol,area)
                matched=min(range(len(remaining)),key=lambda i:math.dist(remaining[i],target))
                observed=remaining.pop(matched)
                err=[abs(v-w) for v,w in zip(observed,target)]
                assert max(err)<.0001,(ref,label,target,observed,err)
                errors.append(err)
        results.append([ref,p['face'],packages[ref],len(errors),*[round(max(e),9) for e in zip(*errors)],'PASS','HOLD'])
    assert len(results)==len(packages) and not remaining
    with (HERE/'KiCad3D.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow('reference,side,model,solids,max_dx_mm,max_dy_mm,max_dz_mm,max_dV_mm3,max_dA_mm2,comparison,release'.split(','))
        w.writerows(results)
    print(len(results),'Control components matched',sum(r[3] for r in results),'solids')

if __name__=='__main__':
    if '--export' in sys.argv:
        out=HERE/'Shapes'
        out.mkdir(exist_ok=True)
        export(board,solids,lambda r,_: packages.get(r),local,out)
    else:compare()
