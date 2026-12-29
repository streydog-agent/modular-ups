"""Exact rolling pair clearance against both rigid assemblies, in S01 axes."""
from load_exchange import *
from control import variable
import carrier

def fixed(name):
    data=[q for q in read(FOLDER/'LoadParts.csv') if q['Assembly']==name]
    m=Model(name)
    with TemporaryDirectory() as folder:
        target=Path(folder)/'rig.step'
        stream(FOLDER/(name+'.step.gz'),target)
        for line,p in zip(data,Part.read(str(target)).childShapes(),strict=True):
            m.add(line['Instance'],line['Description'],p)
    return m

def guide():
    fixed_set=fixed('LoadAdapter').merge(station(True)).merge(fixed('LoadParking'))
    fixed_set.add('PCB','Carrier',carrier.board())
    moving=fixed('LoadOEM')
    from protect import door
    moving.merge(door())
    def lookup(m):
        return [(k,p.shape,bounds(p.shape)) for k,p in m.items.items()]
    a,b=lookup(fixed_set),lookup(moving)
    for stroke in range(9):
        t=196.*stroke/8.
        leads=variable(t)
        bad=list(leads.collisions())
        assert not bad,(t,bad)
        for k,f,box in lookup(leads):
            for frame,d in ((a,O),(b,t*X)):
                h=shift(f,d)
                bb=bounds(h)
                for name,s,v in frame:
                    if not positive_overlap(bb,v):continue
                    volume=h.common(s).Volume
                    assert volume<1.e-5,(t,k,name,volume)
        print('Rolling controls',mm(t),flush=True)

if __name__=='__main__':guide()
