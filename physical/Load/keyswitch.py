"""D4NS-1BF sectional termination and wire entries. Never substitute the switch.

Internal v54.2 screw centres, recess and clamp travel are receiving gauges,
not dimensions certified by the manufacturer. All clearances in mm.
"""
from loadkit import *
from leads import *
from interlocks import FRAMES,SWITCH_SOURCE
from feed import NOMINAL

D20=NOMINAL[20][1]
M20=NOMINAL[20][2]
TERR=+14.2
EYE=54.2
EYE_U=8.90
TAB=12.75
SLEEVE=109.2
LAST=120.5
BARREL_END=15.70
STRIP=6.50
SLANT=radians(24.5)
RA=8.80

def pole(number):
    s=1 if number==11 else -1
    p=V(EYE_U*s,EYE,TAB)
    d=Y*cos(SLANT)-s*X*sin(SLANT)
    return p,d

def inside(number):
    p,d=pole(number)
    start=p+1.45*Z+(BARREL_END+.10-STRIP)*d
    a=Run(start,d).leg(STRIP+.8)
    a.turn(Y,RA)
    return a.leg(LAST-a.pos.y)

def exitwire(ref,number):
    src=inside(number)
    home,u,v,w=FRAMES[ref]
    def tx(n):
        return u*n.x+v*n.y+w*n.z
    a=Run(home+tx(src.start),tx(src.reaches[0].tangent))
    for n,q in enumerate(src.reaches):
        if q.rad:
            a.turn(tx(src.reaches[n+1].tangent),q.rad)
        else:
            a.leg(q.length)
    return a

def hatch(shell):
    cavity=block(-13.45,48.75,8.5,13.45,86.1,32.)
    lip=block(-14.,48.2,27.,14.,86.5,32.)
    piece=shell.common(lip)
    cover=bore(piece,block(-13.45,48.75,8.4,13.45,86.1,29.))
    tail=cyl(6.3,(0,82.,14.2),5.*Y)
    return bore(shell,cavity,lip,tail),cover

def lugs(m):
    # N0.5-3.7 straight Type. Insulation tubes remain wholly behind
    # the clamping washer. The 21/22 seats have no crimp or conductor.
    for n in (11,12,21,22):
        eye,t=pole(n%10+10)
        live=n<20
        foot=eye+(0. if live else 15.)*Y
        seat=block(foot.x-3.70,foot.y-3.65,8.5,foot.x+3.70,foot.y+3.65,TAB)
        seat=bore(seat,cyl(3.50,foot+.1*Z,-4.6*Z))
        m.add('Pad'+str(n),'Clamp seat '+str(n),seat,TIN,'alloy',PURCHASE,
              'Included with D4NS-1BF',origin=SWITCH_SOURCE)
        top=foot+(.50 if live else 0.)*Z
        m.add('Clamp'+str(n),'Screw M3.5 '+str(n),screw(3.5,top,-4.*Z,h=3.,head=6.4),
              STEEL,SS,PURCHASE,'Included with D4NS-1BF',origin=SWITCH_SOURCE)
        if not live:
            continue
        basis=(eye,t,t.cross(Z)*-1,Z)
        web=union(cyl(6.60,O,.50*Z),block(0,-1.45,0,7.8,1.45,.5),
                  cyl(2.90,(7.7,0,1.45),8.*X))
        web=bore(web,cyl(3.70,-.1*Z,.70*Z),cyl(1.5,(7.5,0,1.45),8.4*X))
        m.add('Lug'+str(n),'M3.5 ring · '+str(n),orient(web,*basis),TIN,'tin-plated Cu',
              PURCHASE,'N0.5-3.7',origin='Omron D4NS p13')
        sleeve=ring(3.70,2.90,(7.86,0,1.45),7.84*X)
        m.add('LugBoot'+str(n),'Insulated barrel',orient(sleeve,*basis),BLACK,
              'heat shrink 0.40',CUT,'LD-68')
    elast=cyl(6.30,(0,SLEEVE,14.2),(LAST-SLEEVE)*Y)
    for n in (11,12):
        a=inside(n)
        elast=bore(elast,cyl(D20,a.pos+.1*Y,-(LAST-SLEEVE+.2)*Y))
        # Check the proposed conductor preparation against Omron's
        # 42 +/-2 mm trial from the sheath to insulation stop on p13.
        exposed=a.length-STRIP-(LAST-SLEEVE)
        assert 40.<exposed<44.,exposed
    m.add('Reducer','Split gland insert · fitted OD6.30',elast,SKIRT,'VMQ 65A',
          CUT,'LD-69',note='Use only with approved gland insert, cable and pull proof.')

def equipment(ref):
    m=Model('Key terminals')
    lugs(m)
    return Model('Wired switch').merge(m,basis=FRAMES[ref],prefix=ref+'_')

if __name__=='__main__':
    from interlocks import body
    m=body()
    for n in (11,12):
        a=inside(n)
        print(n,vec(a.start),vec(a.pos),mm(a.length),mm(a.length-STRIP-(LAST-SLEEVE)))
        key='Tail'+str(n)
        wire(m,key,key,a,D20,'DDDDDD','MPPE','6714','Trial')
        bare(m,key,a.start,a.reaches[0].tangent,STRIP,M20,D20)
    print(m.check(),deep(m))
