"""Fit and motion checks for the load-end purchased equipment and elbows."""
from loadkit import *
from appliance import oem,OEMBASE,OEMTOP,ACX,DCX,OEMY,VENT_X
from cord import (stowed,deployed,service_end,OEM_MOVE,BRANCH_MOVE,JACKET,
                  BEND,PARK_FRAME,SOCKET_FRAME)
from dock import populated,STOP,FEC
from hashlib import sha256

def swept_control(m):
    # Check a conservative translated Ø40 crown, from released to 8 mm
    # below that state. The actual actuator stroke still needs inspection.
    cap=cyl(40,STOP-39.5*Y,14.5*Y)
    for name,p in m.items.items():
        if name in ('S9150_Barrel','S9150_Red'):
            continue
        if positive_overlap(bounds(cap),bounds(p.shape)):
            assert not intersection(cap,p.shape)>1.e-5,(name,)
    gap=min(m.items[k+'_Head'].shape.distToShape(cap)[0] for k in ('S90007','S90008'))
    print('Stop swept crown to heads',mm(gap))
    assert gap>1.

def apparatus():
    body=oem()
    packed=stowed()
    open_cord=deployed()
    cold=Model('Parked equipment').merge(body).merge(packed)
    operating=Model('Open equipment').merge(body,v=OEM_MOVE).merge(open_cord)
    for part in (body,packed,open_cord):
        count,problems=deep(part)
        assert not problems,problems
        print(part.name,count,'deep checked')
    assert cold.check()==([],[])
    assert operating.check()==([],[])
    dock=populated()
    for g in (cold,operating):
        bad=list(g.collisions(dock))
        assert not bad,bad
    swept_control(Model('Check').merge(cold).merge(dock))
    for cable in ('Inlet','Outlet'):
        parked=packed.items[cable].native
        open_run=open_cord.items[cable].native
        assert min(parked.minimum,open_run.minimum)>=BEND-1.e-5
        assert abs(parked.length-open_run.length)<1.e-4
        assert (parked.pos+BRANCH_MOVE-open_run.pos).Length<1.e-4
        assert (open_run.tangent+X).Length<1.e-5
        print(cable,'mm',mm(parked.length),'R',mm(parked.minimum),
              'packed grip',pstr(parked.pos),'open grip',pstr(open_run.pos))
    for p,q,min_d in [('Inlet','Outlet',.85),('NTS_AC','Outlet',.98),
                      ('J9302','NTS_GFCI',1.),('NTS_HandleEnds','Outlet',2.70)]:
        gap=cold.items[p].shape.distToShape(cold.items[q].shape)[0]
        assert gap>min_d
        print('Gap',p,q,mm(gap))
    print('Positions',pstr(OEM_MOVE),pstr(BRANCH_MOVE),'outlet shell rear',pstr(service_end()[0]))
    assert JACKET>=11.07 and JACKET<11.43
    return cold,operating

def supplied(folder):
    """Optional independent supplier STEP overlay. The US head is NOT a GFCI."""
    expect={'NTS-450US.stp':'546d0f04c02fc63a5e88f025c410d3c2f263139dc0852a22cdc55e41760f8fd6',
            'ORC8216-M01.STEP':'35bbaa71956c1e32acbcfcae63b65c0e69697c818af4fc070b6e99e847e85d5f',
            'CATSTD-05269-0CA-M01.STEP':'2e87e4599fe8b51cd9cc836c50eae19ba3b8e3b590248a29c2f0fab22ecc5584'}
    def read_vendor(name):
        file=folder/name
        assert sha256(file.read_bytes()).hexdigest()==expect[name]
        return Part.read(str(file))
    transform=V(DCX+150.9,OEMY+1909.809,OEMBASE-26.103766)
    vendor=orient(read_vendor('NTS-450US.stp'),transform,-Y,Z,-X)
    solids=vendor.Solids
    assert len(solids)==122
    # Only the common mechanical parts. Reject the US variant as a substitute.
    checks=[(26,(-288.75,122.75,61.7,-114.75,142.25,66.2)),
            (30,(-111.55,86.6,32.1,-94.55,101.7,53.2)),
            (31,(-116.45,86.556,6.3,-85.45,99.556,20.3)),
            (32,(-121.04,146.4,8.2957,-81.84,182.4,31.1)),
            (70,(-302.85,176.3799,11.8091,-295.85,182.2299,19.3756)),
            (113,(-267.75,81.5,3.8,-255.75,93.5,4.8)),
            (121,(-300.35,67.5,4.3,-103.15,197.5,48.5453))]
    for k,limits in checks:
        limits=tuple(v+(OEMY-132.5 if i%3==1 else 0.) for i,v in enumerate(limits))
        assert max(abs(a-b) for a,b in zip(bounds(solids[k]),limits))<.001,k
        print('NTS solid',k,pstr(bounds(solids[k])))
    actual=Model('Supplier checks')
    for k in [20,21,26,27,28,29,30,31,32,70,74,96,97,112,113,114,115,116,121]:
        actual.add('NTS'+str(k),'US body gauge',solids[k])
    inlet=read_vendor('ORC8216-M01.STEP')
    inlet=bore(inlet,block(-50,-50,32.9184,50,50,70))
    outlet=read_vendor('CATSTD-05269-0CA-M01.STEP')
    actual.add('J9301','Leviton clamp section',orient(inlet,*PARK_FRAME))
    actual.add('J9302','Leviton socket section',orient(outlet,*SOCKET_FRAME))
    test=Model('Cabin').merge(populated())
    cords=stowed()
    for k in ('Inlet','Outlet'):
        test.items[k]=cords.items[k]
    bad=list(actual.collisions(test))
    # The purchased parts are a source of external envelopes only. No
    # assertion on self-interference of the vendor's internal assembly.
    assert not bad,bad
    for p,q in [('J9301','J9302'),('J9302','NTS20'),('J9301','NTS20')]:
        assert intersection(actual.items[p].shape,actual.items[q].shape)<.001,(p,q)
    print('Supplier body overlay passes. Actual GFCI face, PE and all terminations still on HOLD.')

if __name__=='__main__':
    apparatus()
    if len(sys.argv)==2:
        supplied(Path(sys.argv[1]))
