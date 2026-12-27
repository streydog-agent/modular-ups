"""Replay the #59 allocation, alternatives, electrical and price screens.

--write rebuilds *only* Cards.csv and results/*.csv. No native inputs change.
The optional --solid replay needs the FreeCAD environment in Allocation.md.
"""
import argparse
from collections import Counter
from decimal import Decimal
from capture import rows, sync
from fit import HERE
import allocation, budget, cards, compact, cost, custody, over, rails, reservoir, veto, loops

OUT=HERE/'results'


def tables():
    for module in (allocation,cost,budget,rails,compact,reservoir,custody,loops):
        yield from module.tables()
    yield 'Sequence','Stage Prerequisite Challenge Action',veto.staging()


def checks(t):
    assert Counter(r[-1] for r in t['Sequence'])=={'lockout':72,'model_only':9}
    staged={r[0]:r[2] for r in t['Order']}
    assert set(staged)==set(veto.STEPS)|{'all_pickup'}
    assert staged['all_pickup']>100 and all(staged[k]<77 for k in veto.STEPS)
    assert .23<sum(r[5] for r in t['SwitchCap'])/1000<.231
    assert abs(sum(r[5] for r in t['Rails'])-.025)<1.e-8
    assert sum(r[1] for r in t['Rails'])<.225
    assert 7201<min(r[-2] for r in t['Pickup'] if r[1]<=1.5)<7202
    assert all(r[-1]=='nonconvergent' for r in t['Pickup'] if r[1]==54)
    assert all(r[-1]=='refuse' for r in t['Recharge'] if r[0]==.4)
    assert all(r[-1]=='refuse' for r in t['DCPath'] if r[0]=='E4' and r[3]>=4)
    assert any(r[-1]=='refuse' for r in t['Blackout'] if r[0]=='Cincon' and r[3]==55)
    assert any(r[-1]=='refuse' for r in t['Delay'])
    assert any(r[-1]=='refuse' for r in t['Combined'])
    assert any(r[-1]=='capacity_only' for r in t['Combined'])
    assert all(r[-1]=='refuse' for r in t['StopHeat'] if r[1]==2)
    assert any(r[-1]=='adiabatic_only' for r in t['StopHeat'] if r[:3]==(.5,3,.9))
    assert all(r[-1]=='refuse' for r in t['Bays'] if r[0] in
               ('MECH_Bank020','MECH_Bank021','MECH_Distribution003','MECH_Reserved001'))
    assert any(r[-1]=='refuse' for r in t['LoopCurrent'])
    assert len(t['Retired'])==64
    assert t['HeadPlan'][-1]==t['HeadUses'][-1]
    count=Counter((r[1],k) for r in t['HeadLines'] for k in r[2].split())
    assert max(count.values())==1
    # Each physical T4 site, including the single converter, must be charged
    # exactly once. Exclude Collector F2101 and R2101 here.
    t4={r[1]:r[2] for r in t['Hosts'] if r[5]=='T4' and r[2]}
    assert {k.split('×')[0]:int(k.partition('×')[2] or 1) for g,k in count if g=='T4'}==t4
    assert len([r for r in t['HeadLines'] if r[4]=='CQB100W8-36S12N'])==1
    assert all(sum(r[i] for r in t['Variant'])!=Decimal(0) for i in (3,4,5))


def main():
    if not __debug__:raise SystemExit('Enable Python assertions')
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--write',action='store_true')
    p.add_argument('--solid',action='store_true')
    args=p.parse_args()
    over.update(False)
    n=cards.update(args.write)
    truth,edges=veto.test()
    mutations=veto.adversarial()
    assert (n,truth,edges,mutations)==(339,1048576,286,28),(n,truth,edges,mutations)
    data,header={},{}
    for name,cols,values in tables():
        assert name not in data
        header[name]=cols.split()
        data[name]=list(values)
        assert data[name] and all(len(r)==len(header[name]) for r in data[name]),name
    checks(data)
    if args.solid:
        import volumes
        volumes.check()
    if args.write:OUT.mkdir(exist_ok=True)
    for name,values in data.items():
        items=([round(x,8) if type(x) is float else x for x in r]+[0,'HOLD'] for r in values)
        sync(OUT/(name+'.csv'),rows(header[name]+['authorized_J','status'],items),args.write)
    assert {p.stem for p in OUT.glob('*.csv')}==set(data)
    print(f'{n} Guardian/OV1 assignments, {truth} Boolean vectors, {edges} sequences, '
          f'{mutations} pin mutations, {len(data)} tables, '
          f'{sum(map(len,data.values()))} records. HOLD, 0 J.')


if __name__=='__main__':main()
