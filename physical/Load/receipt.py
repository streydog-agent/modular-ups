"""Inspector's 148GFCI intake overlay. Slot coordinates remain US gauges."""
from clocking import *
from hashlib import sha256

# Values reproduced by the optional supplier-file test below. The actual
# branch model keeps the larger smooth silhouette. Neither is a tolerance.
BARREL=19.4691
INDICATOR='ORC8216-M01'
REACH=151.
# Proposed inspection stack, not an OEM accuracy claim. Resolve the real
# profile by measuring the mated pair, slot silhouettes, wear and float.
ERROR={'Overlay registration':.10,'Gauge uncertainty':.05,
       'Seated wander':.25,'Conditioning':.10}
BLOCK=sum(ERROR.values())

def intake():
    for n,(y,z) in enumerate(VENTS,1):
        for name,s in [('Transfer',FACE_Y),('Spare',SPARE)]:
            dy=max(y-s,0.,s-y-8.)
            limit=hypot(z-GFCIZ,dy)-1.25
            yield ['A'+str(n),name,s,GFCIZ,y,y+8,z,2.5,
                   mm(limit),mm(limit-19.48),mm(limit-BARREL),mm(limit-19.48-BLOCK),HOLD]

def measurement(write):
    data=list(intake())
    schedule(HERE/'Intake.csv',
       'Slit Port CenterY CenterZ CapY1 CapY2 CapZ CutD TangentR SmoothGap SupplierGap Residual State',
       data,write)
    for name in ('Transfer','Spare'):
        target=[r for r in data if r[1]==name]
        least=min(target,key=lambda t:float(t[8]))
        print('Projected',name,least[8:])
        assert float(least[11])<0.
    poses=read(HERE/'Clocking.csv')
    assert len(poses)==16
    options=[r for r in poses if all(float(r[k])<=.00001 for k in
             ('Vent_mm3','Buttons6_mm3','Lamps_mm3','RC_mm3'))]
    assert len(options)==1 and options[0]['Figure']=='5'
    assert float(options[0]['GaugeY_mm'])==FACE_Y
    # A front-of-panel surface and an extended extrusion answer different
    # questions. The occupied plate projects from the original NTS skin.
    q=orient(plug_profile(),*PLUG_FRAME)
    gap=q.distToShape(slots())[0]
    front=q.distToShape(slots(.001))[0]
    assert abs(gap-.020)<1.e-5 and front>2.9
    print('Gauge spatial and projected',mm(front),mm(gap))
    # 0.03 vertical offset closes the index margin without intersecting
    # the physical intake mouth. A similar change in OD must be caught.
    drift=shift(q,.03*Z)
    assert intersection(drift,slots())>.00001
    assert drift.distToShape(slots(.001))[0]>2.9

def vendor(source):
    # Consume the exact published file locally, without redistributing
    # supplier geometry or substituting the STEP clock for Fig 5 wiring.
    data=[r for r in read(HERE/'Sources.csv') if r['Drawing']=='Leviton '+INDICATOR]
    assert len(data)==1 and sha256(source.read_bytes()).hexdigest()==data[0]['SHA256']
    raw=Part.read(str(source))
    assert raw.isValid()
    g=orient(raw,*PLUG_FRAME)
    a,closest,_=g.distToShape(slots())
    b,pairs,_=g.distToShape(slots(.001))
    print('Supplier projection',mm(a),'face separation',mm(b))
    assert .03089<a<.03091 and 3.233<b<3.234
    assert all(abs(u.y-FACE_Y)<.001 and 27.79<ACX-u.x<31.77 for u,v in closest)
    assert intersection(g,slots())<.00001
    print('Critical pairs',[(vec(u),vec(v)) for u,v in closest])

if __name__=='__main__':
    measurement('--write' in sys.argv)
    if '--vendor' in sys.argv:vendor(Path(sys.argv[sys.argv.index('--vendor')+1]))
