"""Export unscaled OCC triangles from the collapsed and extended assemblies."""
from load_exchange import *
from assembly import colours
from release_fit import fixed
import json
import MeshPart
import numpy as np

def prepare(folder,items=None):
    folder.mkdir(parents=True,exist_ok=True)
    if items is None:items={k:fixed(k) for k in CORE_LIST}
    for name,unit in items.items():
        # Pick up product material, appearance and motion on a STEP-only run.
        for rec in read(FOLDER/'LoadParts.csv'):
            if rec['Assembly']!=name:continue
            p=unit.items[rec['Instance']]
            p.color,p.material,p.role,p.group=(rec[k] for k in ['RGB','Material','Motion','Group'])
    cold=scene(items,True)
    active=scene(items,False)
    sets={}
    book={}
    for pose,m in [('Packed',cold),('Deployed',active)]:
        placements=book[pose]=[]
        for n,p in m.items.items():
            movable=n in items['LoadOEM'].items
            swap=n in items['LoadStored'].items
            label=n+'Active' if swap and pose=='Deployed' else n
            if label not in sets:sets[label]=p
            offset=OEM_MOVE if movable and pose=='Deployed' else O
            group=next((k for k,z in items.items() if n in z.items),'PCB' if n=='Inverter' else 'Joint')
            placements.append([label,n,group,p.role,p.group,vec(offset)])
    with (folder/'Models.tri').open('wb') as fp:
        def mesh(key,shape,c,m):
            o=MeshPart.meshFromShape(Shape=shape,LinearDeflection=.025,AngularDeflection=.12,Relative=False)
            pts,tris=o.Topology
            fmt=[key,c,m,len(pts),len(tris)]
            fp.write((json.dumps(fmt)+'\n').encode('ascii'))
            fp.write(np.array([tuple(v) for v in pts],dtype='<f4').tobytes())
            fp.write(np.array(tris,dtype='<u4').tobytes())
        for key,p in sets.items():
            if key=='Inverter':
                for s,rgb in zip(p.shape.Solids,colours(),strict=True):
                    mesh(key,s,''.join('%02X'%round(c*255.) for c in rgb),'PCB')
            else:mesh(key,p.shape,p.color,p.material)
    (folder/'Views.json').write_text(json.dumps(book))
    print('Rendered input',len(sets),'references')

if __name__=='__main__':prepare(Path(sys.argv[1]))
