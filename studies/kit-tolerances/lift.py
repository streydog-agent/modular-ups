"""Sample K01 reverse pack path. No implication of operating disconnection."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'compact-kit'))
from model import *
def main():
    k=core();parts=assemble(k,hardware(k),True)
    groups=[('Lid',),('Harness3',),('Leaf2',),('Harness2',),('Leaf1',),('Harness1',),
            ('Keepers',),('Inverter','BlankAC'),('Tray',),('Head','BlankHead','CoverB'),
            ('CoverA','Source1','Source2','Source3','Tail','Blank1','Blank2','Blank3')]
    order={g:i for i,units in enumerate(groups) for g in units}
    order.update(Clips=-1,Chest=len(groups))
    def rank(p):return order['Keepers' if p.part in ('P09','P10') else p.unit]
    bank={p.uid:p for p in parts}
    # Full assembly check validates the installed (zero travel) position.
    coords={r['unit']+'/'+r['key']:tuple(float(r[k]) for k in 'x0 y0 z0 x1 y1 z1'.split()) for r in rows(D/'Packed.csv')}
    assert set(coords)==set(bank)
    report=[];hits=[]
    for i,g in enumerate(groups):
        moving=[p for p in parts if rank(p)==i]
        fixed=[p for p in parts if rank(p)>i]
        pairs=[]
        for p in moving:
            a=coords[p.uid]
            for q in fixed:
                b=coords[q.uid]
                # Vertical prismatic walls cannot narrow along +Z. They are
                # checked installed, and extend down to or below the moving bodies.
                if q.key in ('K028','K088') and a[2]>=b[2]:continue
                if a[2]>=b[5]-1e-6:continue
                if min(min(a[k+3],b[k+3])-max(a[k],b[k]) for k in (0,1))<=1e-6:continue
                pairs.append((p,q,a,b))
        for dz in (.25,1,3,6,12,24,50,90,120,220):
            tests=0;clashes=0
            for p,q,a,b in pairs:
                if min(a[5]+dz,b[5])-max(a[2]+dz,b[2])<1e-6:continue
                tests+=1
                overlap=p.shape.translated(V(0,0,dz)).common(q.shape).Volume
                if overlap>1e-5:
                    clashes+=1;hits.append([i+1,p.uid,q.uid,dz,round(overlap,6),'HOLD'])
            report.append([i+1,' '.join(g),len(moving),len(fixed),dz,tests,clashes,'HOLD'])
        print(g,len(pairs),'candidates, cumulative hits',len(hits),flush=True)
    assert not hits
    # Negative control. Replay the discarded right forward ledge at Y42.
    rejected=[]
    oldseat=bank['Chest/Ledge2'].shape.translated(V(0,42-176,0))
    for key in ('Item015','Item016'):
        p=bank['Tail/'+key]
        for dz in (.25,1,3,6,12,24,50,90,120,220):
            v=p.shape.translated(V(0,0,dz)).common(oldseat).Volume
            if v>1e-5:rejected.append([11,p.uid,'Chest/Ledge2',dz,round(v,6),'HOLD'])
    assert len(rejected)==5
    write(T/'BlockedLift.csv','step moving fixed dz_mm overlap_mm3 status',rejected)
    write(T/'Lift.csv','step moving objects fixed dz_mm narrow clashes status',report)
    write(T/'LiftClashes.csv','step moving fixed dz_mm overlap_mm3 status',hits)
if __name__=='__main__':main()
