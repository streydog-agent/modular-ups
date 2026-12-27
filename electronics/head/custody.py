"""#59 candidate HeadZero allocation in place of unloaded Control wiring.

The ribbon, retained proof, challenge source and guarded Kelvin positions
are separate obligations. No crossing on an installed board is demonstrated.
"""
from itertools import combinations
from capture import read
from fit import HERE,coordinates,packed,intersects
from over import P

HOST='MECH_Reserved007'
BOX=(-19.5,136.65,16.95,-8.65,158.35,80.55)
B_BACK=(-19.5,136.65,80.55,-16.05,158.35,85.05)


def sites():
    d={}
    parts={r['Ref']:r['MPN'] for r in read(HERE.parent/'interfaces/Envelopes.csv')
           if r['Assembly']=='HeadZero' and int(r['Compact_qty']) and float(r['Unit_box_cm3'])}
    def add(k,side,y,z,w,h,t):
        x=-16.05 if side=='front' else -17.2-t
        assert k not in d
        d[k]=(side,parts[k],coordinates((x,y,z,x+t,y+w,z+h)))
    for i in range(2):
        ui=90148+7*i
        add('U'+str(ui+5),'front',137.4,17.1+39.30*i,20,24,7)
        add('U'+str(ui+6),'front',137.25+10.5*i,41.25,10,15,5)
        z=17.55+i*34.
        add('U'+str(ui),'back',151.8,z,4.8,4.5,2.)
        for j in range(4):
            add('U'+str(ui+j+1),'back',137.25+(j%2)*6.95,z+7.1*(j//2),6.4,6.55,2.)
            add('C'+str(90198+4*i+j),'back',151.8,z+5.2+j*2.35,3.4,1.85,1.65)
        for j in range(35):
            add('R'+str(90205+35*i+j),'back',137.1+3.44*(j%6),z+15.5+2.72*(j//6),3.15,1.85,1.2)
    assert set(parts)==set(d)
    d['HZ']=('substrate','RFQ',(-17.2,136.65,17.,-16.05,158.35,85.))
    for (k,(_,_,b)),(j,(_,_,a)) in combinations(d.items(),2):
        assert not intersects(a,b),(k,j)
    for k,(side,v,b) in sorted(d.items()):
        assert all(BOX[i]<=b[i] and (BOX[i+3] if side=='front' else B_BACK[i+3])>=b[i+3] for i in range(3)),(k,b)
        if k in ('U90153','U90160'):
            v+=' shortened RFQ to 24 mm. Prior U90160 collides with loom'
        yield k,side,v,*b,*packed(b)


def tables():
    yield 'Custody','Ref Side MPN X0 Y0 Z0 X1 Y1 Z1 PackX0 PackY0 PackZ0 PackX1 PackY1 PackZ1',sites()
