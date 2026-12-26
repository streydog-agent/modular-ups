"""Audit the saved assembly shapes directly, independently of the layout builder."""
from pathlib import Path
from zipfile import ZipFile
import xml.etree.ElementTree as ET
import FreeCAD as App
import Part
from screen import rows

D=Path(__file__).resolve().parent
def read_models(name,section='Power'):
    with ZipFile(D/(name+'.FCStd')) as archive:
        assert archive.testzip() is None
        root=ET.fromstring(archive.read('Document.xml'))
        if name=='Source':
            links=root.find(f'./ObjectData/Object[@name="{section}"]/Properties/Property[@name="Group"]/LinkList')
            members={o.get('value') for o in links}
            assert members
        for obj in root.find('ObjectData'):
            if name=='Source' and obj.get('name') not in members:continue
            pr=obj.find('Properties')
            record=pr.find('Property[@name="Shape"]/Part')
            if record is None:continue
            label=pr.find('Property[@name="Label"]/String').get('value')
            if name in ('Packed','Deployed') and not (label.startswith('Source') and label.endswith('   /   '+section)):continue
            # These exported Part compounds carry absolute positions in their
            # shape records. Verify the feature transform has not changed.
            pl=pr.find('Property[@name="Placement"]/PropertyPlacement')
            assert all(abs(float(pl.get(k)))<1e-6 for k in ('Px','Py','Pz'))
            body=Part.Shape()
            body.importBrepFromString(archive.read(record.get('file')).decode())
            yield label,body

def signature(solid,shift):
    center=solid.CenterOfMass-shift
    return (solid.Volume,solid.Area,*center)

def audit(section):
    detail='Source' if section in ('Supports','Reserved') else section
    reference=[signature(s,App.Vector()) for _,shape in read_models(detail,section) for s in shape.Solids]
    assert reference
    table=[]
    for model in ('Packed','Deployed'):
        positions=dict(read_models(model,section))
        assert len(positions)==3
        for i in range(3):
            key='Source'+str(i+1)+'   /   '+section
            shift=App.Vector(86*i,0,0)
            if model=='Packed':shift+=App.Vector(21,6,6)
            test=[signature(s,shift) for s in positions[key].Solids]
            assert len(test)==len(reference)
            # Match without assuming OCC preserved solid order during save.
            remaining=list(test)
            err=[0.]*5
            for r in reference:
                k=next((j for j,t in enumerate(remaining) if abs(t[0]-r[0])<1e-5
                        and max(abs(a-b) for a,b in zip(r,t))<1e-5),None)
                assert k is not None,(model,key,r)
                item=remaining.pop(k)
                err=[max(old,abs(a-b)) for old,a,b in zip(err,r,item)]
            assert not remaining
            table.append([model,key.strip(),*shift,len(test),*[round(x,9) for x in err],'PASS','HOLD'])
    rows('Installed'+section+'.csv','configuration,board,dx,dy,dz,solids,max_dV_mm3,max_dA_mm2,max_dx_mm,max_dy_mm,max_dz_mm,comparison,release',table)
    print('Verified',len(table),'installed',section,'copies against',len(reference),'individual solids per board')

if __name__=='__main__':
    for section in ('Power','Control','Harness','Supports','Reserved'):audit(section)
