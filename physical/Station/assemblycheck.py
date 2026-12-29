"""Common solids, both population states and the complete installed board budgets."""
from station import *
from boards import installed
from joinery import clear
import sys


def station_check(parts,native=True):
    c=parts['Station']
    for name,m in parts.items():
        print('Geometry',name,len(m.items),'entries',len(m.shape.Solids),'solids',flush=True)
        bad=m.strict()
        assert not bad,bad
        assert m.check(verbose=True)==([],[]),name
    reserve=reserves()
    assert not reserve.strict()
    assert reserve.check()==([],[])
    clear(reserve,c)
    # Every interchangeable switch is checked both ways. Prove the lever or
    # plunger actually meets its own retained actuator in the engaged case.
    for name in ('Member','Pilot','VacantRole','EndRole','Engaged','Disengaged','InletGuard'):
        clear(c,parts[name])
        clear(reserve,parts[name])
    for ref in ('S9402','S9403'):
        clear(parts['Disengaged'],parts['InletGuard'])
    print('Plug, guards and key',flush=True)
    clear(parts['LeadGuard'],parts['Plug'])
    live=Model('Lead')
    boot.deploy(live,parts['Plug'])
    for m in (c,reserve,parts['Engaged']):
        clear(live,m)
    for ref,item in (('S9402','Plug_BootLock1Tip'),('S9403','Plug_BootLock2Tip')):
        tip=live.items[item].shape
        for pose,seated in (('Engaged',True),('Disengaged',False)):
            a=parts[pose].items[ref+'_act'].shape
            if seated:
                assert tip.distToShape(a)[0]<1.e-5
            else:
                assert tip.common(a).Volume>1.e-4
    for proof,tip in (('S9406','S9406Foot'),('S9407','ServiceKey'),('S9408','S9408Foot'),
                      ('S9672','StartStem'),('S9401','ResetStem')):
        a=c.items[proof+'_act'].shape
        assert a.distToShape(c.items[tip].shape)[0]<1.e-5,(proof,tip)
    for n,component,seat in (('Member','Blank',False),('Pilot','PilotToken',True)):
        p=parts[n]
        gap=p.items['S9685_act'].shape.distToShape(p.items[component].shape)[0]
        assert (gap<1.e-5 if seat else gap>1.),gap
    # Verify B to the entire opposite station core, including the cap pilots
    # against the role witnesses and all roof and hinge metalwork.
    print('Station-to-station',flush=True)
    s=assemble(parts,3,True)
    n=Model('Next')
    n.merge(s,v=126.*X)
    clear(assemble(parts,2,True),n)
    l=Model('Bridge')
    l.merge(parts['stationlock'],v=126.*X)
    clear(l,n)
    clear(l,assemble(parts,2,True))
    print('Cap',flush=True)
    cap=Model('Last')
    cap.merge(parts['Cap'],v=126.*X)
    cap.merge(parts['Keylock'],v=126.*X)
    clear(cap,s)
    clear(cap,reserve)
    print('Battery inlet and A transport closure',flush=True)
    a=rail.Rail('Aguard').build()
    a.merge(rail.locks('Aguard'),prefix='Bridge_')
    clear(a,s)
    clear(a,live)
    for name in ('Aguard','INV'):
        item=rail.Rail(name).build()
        clear(item,s)
    r=Model('Installed')
    r.merge(s).merge(live,prefix='Use_').merge(reserve)
    assert not installed(r,native_steps=native)
    return True


if __name__=='__main__':
    station_check(inventory(),'--quick' not in sys.argv)
