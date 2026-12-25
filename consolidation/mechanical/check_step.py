"""Validate all 64 mounted KiCad component models against the FreeCAD assembly."""
import math,subprocess,tempfile
from pathlib import Path
from step_models import board,solids,model_name,root
from kit_audit import Part
from screen import rows

def audit():
    with tempfile.TemporaryDirectory() as tmp:
        f=Path(tmp)/'power.step'
        subprocess.run(['kicad-cli','pcb','export','step','-o',f,root/'power/Power.kicad_pcb'],
            stdout=subprocess.PIPE,check=True)
        assembly=Part.read(str(f))
    def signature(s):
        return (*s.CenterOfMass,s.Volume,s.Area)
    remaining=[signature(p) for p in assembly.Solids if p.BoundBox.XLength<67]
    assert len(assembly.Solids)==len(remaining)+1
    results=[]
    for p in board['parts']:
        ref=p['ref']
        model=model_name(ref,p['package'])
        if not model: continue
        # KiCad 9.0.2 native export places component origins 0.12 mm
        # outside the 1.44 mm dielectric + inner stack on this board.
        back=p['face']=='B.Cu'
        zbase=88.9 if back else 90.5
        z0=-.12 if back else 1.56
        errors=[]
        for label,body in solids[ref]:
            for sub in body.Solids:
                x,y,z,vol,area=signature(sub)
                target=(77-x,107-y,z-zbase+z0,vol,area)
                i=min(range(len(remaining)),key=lambda i:math.dist(remaining[i],target))
                observed=remaining.pop(i)
                err=[abs(v-w) for v,w in zip(observed,target)]
                assert max(err)<.0001,(ref,label,target,observed,err)
                errors.append(err)
        assert errors
        results.append([ref,p['face'],model,len(errors),*[round(max(e),9) for e in zip(*errors)],'PASS','HOLD'])
    assert len(results)==64 and not remaining
    rows('KiCad3D.csv','reference,side,model,solids,max_dx_mm,max_dy_mm,max_dz_mm,max_dV_mm3,max_dA_mm2,comparison,release',results)
    print('KiCad STEP to FreeCAD match',len(results),'packages',sum(x[3] for x in results),'component solids')

if __name__=='__main__': audit()
