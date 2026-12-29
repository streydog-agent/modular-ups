"""Positive mechanical retention at both edges of the assembled battery lead.

A pair of captive screws rides with the removable boot. Each descends through
a tapped seat and then closes its own independent switch. Part coordinates
are specified in station axes then expressed in the plug frame.
"""
from solid import *


AXIS=40.50
EDGE=(73.40,104.80)
CARRIAGE=(71.4,102.8)
SUPPORT=82.20
THROAT=(37.90,43.10)
LOW=76.55
RETRACTION=6.10
HEAD=88.90
BACK=87.55
CROWN=87.85
TIP=81.45


def installed_to_local(shape,base,u,v,w):
    a=shape.copy()
    location=App.Placement(base,App.Rotation(u,v,w,'ZXY'))
    a.Placement=location.inverse().multiply(a.Placement)
    return a


def captive(plug,basis,release=0.):
    """Release travel along installed Z, hand turn after full seating only."""
    assert 0.<=release<=RETRACTION
    body=plug.items['Shell']
    stock=[body.shape]
    for i,(y,side) in enumerate(zip(EDGE,CARRIAGE)):
        tag='BootLock'+str(i+1)
        p=V(AXIS,y,LOW)
        ear=block(THROAT[0],side,SUPPORT,THROAT[1],side+4.,CROWN)
        ear=bore(ear,cyl(2.18,p,12.*Z),cyl(3.36,(AXIS,y,BACK),.5*Z),
                 block(THROAT[0]-.1,y-1.12,BACK,AXIS,y+1.12,87.86))
        stock.append(installed_to_local(ear,*basis))
        # Thread axis and retainer. Neck rides in captive E-ring. Cold service
        # withdrawal is limited by the full shoulder at TIP meeting BACK.
        ring0=ring(3.25,1.46,V(AXIS,y,BACK),.26*Z)
        ring0=bore(ring0,block(AXIS-2.,y-.58,87.50,AXIS,y+.58,87.88))
        plug.add(tag+'Clip','Battery • captive ring',
                 installed_to_local(ring0,*basis),STEEL,'301 spring',LASER,'ST-Bootee-clip',
                 note='Install through side relief and stake. Verify captive travel.')
        stem=union(cyl(2.,(AXIS,y,79.70),(TIP-79.70)*Z),
                   cyl(1.30,(AXIS,y,TIP),(CROWN-TIP)*Z),
                   cyl(3.40,(AXIS,y,CROWN),(HEAD-CROWN)*Z))
        stem=bore(stem,block(AXIS-2.,y-.35,88.20,AXIS+2.,y+.35,89.15),
                  cyl(.91,(AXIS,y,79.65),1.20*Z))
        probe=union(cyl(1.50,p,(79.7-LOW)*Z),
                    cyl(.90,(AXIS,y,79.65),1.18*Z))
        for key,a,title,col,mat,code in (
                ('Screw',stem,'M2 captive lock',TIN,SS,'ST-Boot-lock'),
                ('Tip',probe,'adjustable insulating tip',WHITE,'unfilled PEEK','ST-Boot-pin')):
            plug.add(tag+key,title+' '+str(i+1),
                     installed_to_local(shift(a,Z*release),*basis),
                     col,mat,TURN,code,role='bootlock',
                     note='Calibrate after measuring the individual operating height.')
    body.shape=union(*stock)
    assert len(body.shape.Solids)==1


def pressure(m,case,basis,refs):
    """Two angular support collars on the fixed insulated side, outside blades."""
    shell=case.items['Receiver']
    for i,(side,ys) in enumerate(((1.,75.40),(-1.,102.80))):
        bracket=refs[i]
        p,u,v,w=basis
        for j,(a,z) in enumerate(((4.,-3.30),(17.25,.50))):
            center=p+u*a+w*z+ys*Y
            mouth=center-side*(7.1 if not i else 9.4)*Y
            # Countersunk through a 7.1 or 9.4 landing. The edge of the
            # receiver gives 5.12 or more of material outside each PP slot.
            reach=10. if not i else 13.
            screw0=screw(2.,mouth+.045*side*Y,reach*side*Y,flat=True,head=4.,hexsize=1.30)
            m.add('InletBolt'+str(i)+str(j),'Inlet carrier • M2 edge screw',
                  screw0,STEEL,SS,PURCHASE,'M2 x '+str(int(reach))+' d4.0')
            through=cs(2.20,4.51,mouth-.01*side*Y,10.*side*Y)
            bracket.shape=bore(bracket.shape,through)
            hole=cyl(2.,center-.05*side*Y,4.20*side*Y)
            shell.shape=bore(shell.shape,installed_to_local(hole,*basis))
