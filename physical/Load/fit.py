"""Stop and optional vendor overlay. Common US body datums only."""
from loadkit import *
from appliance import oem,OEMBASE,OEMTOP,ACX,DCX,OEMY,VENT_X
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

def supplied(folder):
    """Optional independent supplier STEP overlay. The US head is NOT a GFCI."""
    expect={'NTS-450US.stp':'546d0f04c02fc63a5e88f025c410d3c2f263139dc0852a22cdc55e41760f8fd6',
            }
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
    test=Model('Cabin').merge(populated())
    bad=list(actual.collisions(test))
    # The purchased parts are a source of external envelopes only. No
    # assertion on self-interference of the vendor's internal assembly.
    assert not bad,bad
    print('Supplier body overlay passes. Actual GFCI face, PE and all terminations still on HOLD.')

if __name__=='__main__':
    swept_control(populated())
    if len(sys.argv)==2:
        supplied(Path(sys.argv[1]))
