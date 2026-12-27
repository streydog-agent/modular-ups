"""Displaced Loops trial on a thin control strip in Reserved006.

Alternative components and positive telemetry only, no cut or seat credit.
"""
from itertools import combinations, product
from capture import read
from fit import HERE,REPORTS,coordinates,packed,intersects

HOST='MECH_Reserved006'
BOX=(-53.60,84.35,60.35,-29.60,133.95,64.75)
TEST='AQY212GS'


def sites():
    src=HERE.parent
    pop={r['Ref']:int(r['Compact_new']) for r in read(src/'distribution/Assembly/Population.csv')
         if r['Project']=='Loops'}
    parts={r['Ref']:r['MPN'] for r in read(src/'interfaces/Envelopes.csv')
           if r['Assembly']=='Loops' and pop.get(r['Ref'],int(r['Compact_qty']))
           and float(r['Unit_box_cm3']) and not r['Ref'].startswith('S')}
    assert len(parts)==57
    x0,y0,z0,x1,y1,z1=BOX
    d={'LOOPS':('core','RFQ','0.8 mm laminate',(x0,y0,61.45,x1,y1,62.25))}
    for i in range(2):
        yb=y0+24.8*i
        def site(k,x,y,w,h,t,role='retain',back=False,sku=None):
            assert k not in d
            z=61.45-t if back else 62.25
            d[k]=('back' if back else 'front',sku or parts[k],role,
                  coordinates((x+x0,y+yb,z,x+x0+w,y+yb+h,z+t)))
        a,b=5100+20*i,90017+6*i
        site('U'+str(a),.6,.6,11.,10.1,2.1,'LT3092 current and live copper')
        site('U'+str(a+1),12.1,.6,6.35,5.1,1.75)
        site('U'+str(b),18.9,.6,4.5,4.6,1.75)
        site('U'+str(b+1),12.1,6.1,5.2,4.6,1.75)
        site('U'+str(b+2),17.8,6.1,5.2,4.6,1.75)
        site('U'+str(b+3),.6,11.35,10.6,6.6,2.45,'PhotoMOS from positive output',sku=TEST)
        site('K'+str(a),12.75,11.35,10.6,6.6,2.45,'PhotoMOS challenge only',sku=TEST)
        site('J-L'+str(i),.6,18.45,22.8,5.7,1.20,'two separate local pads per supply and return, dry tests',sku='RFQ')
        labels=['R'+str(j) for j in (range(90063,90081) if i else range(90041,90060))]
        labels+=['C'+str(j+9*i) for j in range(90044,90047)]
        for m,k in enumerate(labels):
            sku='RC0603FR-07442RL' if k in ('R90058','R90079') else parts[k]
            site(k,.6+m%6*3.8,.65+m//6*2.65,3.2,2,1.05,'750 to 442' if sku!=parts[k] else 'retain',True,sku)
        site('TEST-R'+str(i),15.8,8.6,3.2,2,1.05,'challenge ballast from CTRL_3V3',True,'RC0603FR-07200RL')
    assert set(parts)<=set(d)
    assert len(d)==62
    for (k,(*_,b)),(j,(*_,a)) in combinations(d.items(),2):
        assert not intersects(a,b),(k,j)
    # Independent of Selection's retained no-drill seats, beams and feed paths.
    for r in read(REPORTS/'SelectionFit.csv'):
        b=tuple(float(r[c]) for c in 'X0 Y0 Z0 X1 Y1 Z1'.split())
        assert not intersects(BOX,b),r['member']
    for k,(face,part,role,b) in sorted(d.items()):
        assert all(BOX[i]<=b[i] and BOX[i+3]>=b[i+3] for i in range(3)),(k,b)
        yield k,face,part,role,*b,*packed(b)


def timing():
    # Panel U90028 has only 3.3 V after H1. Test each LED path against
    # its own minimum VOH at the stated load, never assume a hidden 5 V.
    for rail,levels,r in [('CTRL_3V3',(2.45,2.55,3.43),200),('LOOP_5V',(3.7,4.,5.14),442)]:
        for vo,vf,ratio in product(levels,(0.,1.5),(.99,1.01)):
            i=(vo-vf)/(r*ratio)*1000
            # Zero LED drop is a separate current and rail loss bound.
            yield (rail,vo,vf,r,ratio,i,levels[-1]*2*i,5.,.5,
                   'current_only' if 5.<=i<=30. else 'refuse')


def tables():
    yield 'LoopTrial','ID Side Part Note X0 Y0 Z0 X1 Y1 Z1 PackX0 PackY0 PackZ0 PackX1 PackY1 PackZ1',sites()
    yield 'LoopCurrent','Rail VOH_V VF_V R_ohm R_ratio Per_mA Pair_mW Pickup_ms Release_ms Screen',timing()
