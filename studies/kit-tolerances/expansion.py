"""Replace the entire compact AC carrier in head coordinates. Cold pose only."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'compact-kit'))
from model import *
import bank
def main():
    a=Assembly();inverter.build(a,True);bank.pod(a)
    add=[]
    for i,(g,n,c,s) in enumerate(a.items):
        assert g=='Upgrade'
        add.append(Piece(g,'Alternative','EX%03d'%i,n,palette[c],s.translated(V(-80,0,0))))
    coreparts=core()
    head=[p for p in coreparts if p.unit=='Head']
    b=Part.makeCompound([p.shape for p in add]);x,y,z,X,Y,Z=bounds(b)
    assert x==-600 and X==-80 and b.isValid()
    # All compact stations, tail and harnesses start right of the bay, even
    # in the nearest (three-station) deployed fixture.
    fixed=[r for r in rows(D/'Deployed.csv') if r['unit'].startswith(('Harness','Source','Tail'))]
    assert min(float(p['x0']) for p in fixed)>X
    items=head+add
    boxes=[bounds(p.shape) for p in items]
    checks=Counter();hits=[]
    for i in range(len(head),len(items)):
        for j in range(i):
            pair=items[j].unit
            checks[pair,'pairs']+=1
            if not positive(boxes[i],boxes[j]):continue
            checks[pair,'narrow']+=1
            delta=items[i].shape.common(items[j].shape).Volume
            if delta>1e-5:hits.append([items[i].uid,items[j].uid,delta,'HOLD'])
    write(T/'ExpansionClashes.csv','member other common_mm3 status',hits)
    write(T/'Expansion.csv','interface pairs narrow hits upgrade_w upgrade_d upgrade_h case_L stand_alone_L status',
        [[key,checks[key,'pairs'],checks[key,'narrow'],sum(row[1].startswith(key) for row in hits),
          X-x,Y-y,Z-z,'excluded',round((X-x)*(Y-y)*(Z-z)*1e-6,5),'HOLD'] for key in ('Head','Upgrade')])
    write(T/'ExpansionMembers.csv','uid title x0 y0 z0 x1 y1 z1 status',
        [[p.uid,p.title,*bounds(p.shape),'HOLD'] for p in add])
    print(len(add),checks,bounds(b),hits,flush=True)
    b.exportStep(str(T/'Expansion.step'))
    r=Part.read(str(T/'Expansion.step'))
    assert len(b.Solids)==len(r.Solids) and abs(b.Volume-r.Volume)<.01 and r.isValid()
    assert not hits
if __name__=='__main__':main()
