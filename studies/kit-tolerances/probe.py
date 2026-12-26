"""Exact OCC validation of the storage prisms against positioned K01."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'compact-kit'))
from model import *
def test():
    k=core();items=assemble(k,hardware(k),True)
    data={p.uid:p.shape for p in items};boxes={p.uid:bounds(p.shape) for p in items}
    print(len(items),flush=True)
    hits=[];out=[]
    for p in rows(T/'Pockets.csv'):
        name=p['label'];x,y,z,w,d,h=[float(p[k]) for k in 'x y z width depth height'.split()]
        shape=Part.makeBox(w,d,h,V(x,y,z))
        if name in data:
            v=shape.cut(data[name]).Volume
            if v>1e-5:hits.append([name,name,'overhang',round(v,6)])
        b=bounds(shape);n=0
        for uid,s in data.items():
            if name==uid or not positive(boxes[uid],b):continue
            n+=1;v=shape.common(s).Volume
            if v>1e-5:
                hits.append([name,uid,'overlap',round(v,6)])
                print(hits[-1],flush=True)
        out.append([name,n,round(w*d*h/1000,5),int(name in data),'HOLD'])
    write(T/'PocketOCC.csv','pocket candidates cm3 replaces_one_reserve status',out)
    write(T/'PocketClashes.csv','pocket part reason mm3',hits)
    print('Clashes',hits,flush=True)
    assert not hits
if __name__=='__main__':test()
