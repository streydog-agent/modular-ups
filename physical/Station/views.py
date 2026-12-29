"""Mesh the saved native solids for section checks and orthographic rendering.

Output is a temporary stream, grouped by assembly, instance and native
parent. Millimetres in each exchange component's original axes. Keep solids
separate so intersecting occupancy masks form a union, never an XOR.
"""
import gzip,hashlib,json,sys
from collections import Counter
from pathlib import Path
import numpy as np
from native import App,validate,TARGET,PHYSICAL,HERE,palette
from datums import read
from boards import board_budget
import MeshPart


def generate(out):
    doc=App.openDocument(str(TARGET))
    doc.recompute()
    validate(doc)
    labels={}
    for p in (HERE/'Exchange/Parts.csv',HERE/'Exchange/StationParts.csv',
              PHYSICAL/'Harness/Exchange/Parts.csv'):
        for r in read(p):
            labels[r['Assembly'],r['Instance']]=r
    summary=Counter()
    def add(unit,key,parent,role,rgb,material,solid):
        mesh=MeshPart.meshFromShape(Shape=solid,LinearDeflection=.025,
                                    AngularDeflection=.16,Relative=False)
        points,tris=mesh.Topology
        assert len(points)>=4 and len(tris)>=4,(unit,key)
        f.write((json.dumps([unit,key,parent,role,rgb,material,len(points),len(tris)])+'\n').encode())
        f.write(np.asarray([tuple(p) for p in points],dtype='<f4').tobytes())
        f.write(np.asarray(tris,dtype='<i4').tobytes())
        summary[unit]+=1
    with gzip.open(out,'wb',compresslevel=1) as f:
        f.write((hashlib.sha256(TARGET.read_bytes()).hexdigest()+'\n').encode())
        for o in doc.Objects:
            if 'ReleaseState' not in o.PropertiesList:continue
            if 'CardRef' in o.PropertiesList:
                name=o.CardRef
                print('Tessellating',name,flush=True)
                for n,(s,c) in enumerate(zip(o.Shape.Solids,palette(name),strict=True)):
                    add(name,str(n),name,'',c,'PCB',s)
                for obj in board_budget(name).items.values():
                    for s in obj.shape.Solids:
                        add('Budget',obj.ref,name,'','FFFFFF','Envelope',s)
                continue
            unit,key=o.AssemblyID,o.InstanceID
            row=labels.pop((unit,key))
            parent=o.getParentGeoFeatureGroup().Name
            for s in o.Shape.Solids:
                add(unit,key,parent,o.MotionRole,row['RGB'],o.MaterialCode,s)
    assert not labels
    assert [summary[n] for n in ('Power','Control','Harness','Station')]==[1866,2397,635,597]
    print(summary,flush=True)
    App.closeDocument(doc.Name)


if __name__=='__main__':
    generate(Path(sys.argv[1]))
