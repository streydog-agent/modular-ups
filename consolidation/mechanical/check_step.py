"""Check KiCad's fitted STEP export against the two active FreeCAD detail files."""
import json,math,sys,subprocess,tempfile
from collections import defaultdict
from pathlib import Path
from step_models import board,solids,model_name,root
from kit_audit import Part,read_models
from screen import rows

def compare(layout, features, path, model, expected, destination):
    control=layout['id']=='Control'
    with tempfile.TemporaryDirectory() as tmp:
        f=Path(tmp)/'populated.step'
        args=['kicad-cli','pcb','export','step','--no-dnp','-o',f]
        if control:args+=['--user-origin','100x50mm']
        subprocess.run([*args,path],stdout=subprocess.PIPE,check=True)
        assembly=Part.read(str(f))
    def signature(s):
        return (*s.CenterOfMass,s.Volume,s.Area)
    remaining=[signature(p) for p in assembly.Solids if p.BoundBox.XLength<layout['w']-1]
    assert len(assembly.Solids)==len(remaining)+1
    results=[]
    for p in layout['parts']:
        ref=p['ref']
        name=model(ref,p['package'])
        if not name or p['dnp']:continue
        # KiCad 9.0.2 places the faces 0.12 mm outside the 1.44 mm inner stack.
        back=p['face']=='B.Cu'
        z0=-.12 if back else 1.56
        errors=[]
        for label,body in features[ref]:
            for sub in body.Solids:
                x,y,z,vol,area=signature(sub)
                if control:target=(x-8,25-y,(15.6 if back else 14)-z+z0,vol,area)
                else:target=(77-x,107-y,z-(88.9 if back else 90.5)+z0,vol,area)
                i=min(range(len(remaining)),key=lambda i:math.dist(remaining[i],target))
                observed=remaining.pop(i)
                err=[abs(v-w) for v,w in zip(observed,target)]
                assert max(err)<.0001,(ref,label,target,observed,err)
                errors.append(err)
        assert errors,ref
        results.append([ref,p['face'],name,len(errors),*[round(max(e),9) for e in zip(*errors)],'PASS','HOLD'])
    assert len(results)==expected and not remaining,(len(results),len(remaining))
    rows(destination,'reference,side,model,solids,max_dx_mm,max_dy_mm,max_dz_mm,max_dV_mm3,max_dA_mm2,comparison,release',results)
    print(layout['id'],'KiCad to FreeCAD',len(results),'packages',sum(x[3] for x in results),'component solids',flush=True)

def audit():
    compare(board,solids,root/'power/Power.kicad_pcb',model_name,63,'KiCad3D.csv')
    control=next(b for b in json.loads((root/'review/geometry.json').read_text()) if b['id']=='Control')
    sys.path.insert(0,str(root/'control'))
    import components3d
    components3d.HERE=root/'limits/Control'
    packages=components3d.models()
    placed=defaultdict(list)
    for label,body in read_models('Control'):
        placed[label.split()[0]].append((label,body))
    compare(control,placed,components3d.HERE/'Control.kicad_pcb',lambda r,p:packages.get(r),164,'../limits/fit/KiCad3D.csv')

if __name__=='__main__':audit()
