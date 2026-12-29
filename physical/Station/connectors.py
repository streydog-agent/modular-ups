"""Power, signal, clock and switch interfaces. Contacts are sectional fit models.

The public drawings define outer dimensions, pitch, latch, panel and rear exit.
Internal blade, hook, barrel and spring detail is a proposed contact/clearance
model only. External insert restraint is independent of internal contact force.
"""
from functools import lru_cache
from datums import unit, cross, MF_PLUG, MF_SOCKET, CUP_DEPTH, PP_DEPTH, SWITCHES
from solid import *


def power(model,ref,p,side,hot):
    """Identical PP mating halves with a half turn about Y on the left."""
    prefix=ref.replace('.','_')+'_'
    basis=(V(p),X*side,Y,Z*side)
    shell,terminal=pp()
    code='1327FP' if hot else '1327G6FP'
    model.add(prefix+'shell',ref+' • finger-proof shell',orient(shell,*basis),
              RED if hot else BLACK,'Anderson resin',PURCHASE,code,origin='DS-PP1545 p30')
    model.add(prefix+'contact',ref+' • low-force 10 AWG',orient(terminal,*basis),
              TIN,'silver plated Cu',PURCHASE,'261G3-LPBK',origin='DS-PP1545 p31')


@lru_cache(None)
def pp():
    # d = 0 at mated centre, +20.6 at crimp. Nose is asymmetric, 8 overlap.
    outer=union(block(4.07,-3.95,-3.95,PP_DEPTH,3.95,3.95),
                block(-4.,-3.95,.1,4.12,3.95,3.95),
                block(5.4,-1.65,3.91,19.9,1.65,4.2),
                block(5.4,-1.65,-4.2,19.9,1.65,-3.91))
    shell=bore(outer,block(-4.2,-3.1,-.05,7.,3.1,3.12),
               block(3.93,-3.15,-2.8,8.,3.15,2.82),
               cyl(5.45,(7.95,0,0),13*X),
               block(4.,-4.2,-1.3,18.75,-3.55,1.3),
               block(4.,3.55,-1.3,18.75,4.2,1.3))
    # Nested finger rib and full width cover.
    shell=union(shell,block(-4.,-.42,1.55,-2.7,.42,3.15))
    tongue=[(-2.2,.7),(-.8,0),(.8,0),(3.8,.75),(8.4,.75),(10.5,0),
            (10.5,.64),(8.4,1.35),(3.8,1.35),(.8,.6),(-.8,.6),(-2.2,1.3)]
    leaf=prism([(x,-2.1,z) for x,z in tongue],4.2*Y)
    ferrule=union(cyl(5.08,(10.,0,0),8.8*X),leaf)
    terminal=bore(ferrule,cyl(3.15,(10.9,0,0),6*X),cyl(4.46,(16.75,0,0),2.2*X),
                  block(11.5,-.09,1.2,18.9,.09,2.7))
    return shell,terminal


def cell(x,x1,y,z,r,bevel):
    """One keyed cavity with two polarizing flats on the latch-opposed wall."""
    b=bevel
    corners=[(-r,-r+b),(-r+b,-r),(r,-r),(r,r),(-r+b,r),(-r,r-b)]
    return prism([(x,y+a,z+c) for a,c in corners],X*(x1-x))


@lru_cache(None)
def microfit(n,plug,release=0.):
    """X+ view with latch at +Y, 43025 circuit 1 at low Y and Z."""
    w=1.925+1.5*(n-1)
    pitch=[(1.5*(2*j-1),3*i-1.5*(n-1)) for j in (0,1) for i in range(n)]
    if plug:
        # Shoulders at -5.42, snap lugs outside the panel. 22.89 x 4.06 throat.
        half=block(-MF_PLUG,-3.425,-w,3.09,3.425,w)
        ledges=[block(-MF_PLUG,-4.14,s*(w-1),-5.42,4.14,s*(w+.64))
                for s in (-1,1)]
        clips=[]
        for s in (-1,1):
            # Slender resilient panel catch, cantilevered from the plug back.
            shape=[(-11.35,w-.05),(-11.35,w+1.36),(-3.02,w+1.96),(-3.28,w+3.05),
                   (-2.75,w+3.05),(.72,w+1.78),(.73,w+1.52),
                   (-10.38,w+.57),(-10.38,w-.05)]
            clips.append(prism([(x,-1.78,s*z) for x,z in shape],3.56*Y))
        detent=prism([(.14,3.4,-.7),(.14,4.81,-.7),(.83,4.81,-.7),
                      (3.09,3.425,-.7),(3.09,3.4,-.7)],1.4*Z)
        body=union(half,*ledges,*clips,detent)
        cuts=[]
        for y,z in pitch:
            cuts.extend((cell(-3.14,3.2,y,z,1.36,.54),
                         block(-13.95,y-1.03,z-1.03,-3.12,y+1.03,z+1.03)))
    else:
        half=block(3.17,-3.425,-w,MF_SOCKET,3.425,w)
        rib=block(3.25,-3.86,-w+.65,9.72,-3.35,-w+1.95)
        rear=block(10.3,-4.14,-w,MF_SOCKET,4.14,w)
        pins=[cell(MF_SOCKET-14.,3.27,y,z,1.215,.50) for y,z in pitch]
        # Free tab bent back from its fulcrum, release ramps against its rear.
        hook=prism([(-.33,4.20,-1.7),(-.33,5.00,-1.7),(10.26,5.0,-1.7),
                    (10.96,5.78,-1.7),(10.96,6.42,-1.7),(9.74,6.42,-1.7),
                    (9.,5.68,-1.7),(-1.22,5.68,-1.7),(-1.22,4.20,-1.7)],3.4*Z)
        if release:
            hook.rotate(V(4.20,5.,0.),Z,-release)
        post=block(3.9,3.3,-1.7,4.53,5.09,1.7)
        body=union(half,rib,rear,hook,post,*pins)
        cuts=[block(-3.35,y-.92,z-.92,11.2,y+.92,z+.92) for y,z in pitch]
    return bore(body,*cuts)


@lru_cache(None)
def microcontact(plug):
    # Actual pin/receptacle occupies the cavity. The nominal insertion depths
    # leave the pin end 2 mm and socket end 0.76 mm behind their moulded faces.
    if plug:
        blade=block(-5.1,-.345,-.345,1.09,.345,.345)
        crimp=block(-11.31,-.99,-.99,-5.,.99,.99)
        return bore(union(crimp,blade),cyl(1.86,(-11.4,0,0),1.58*X),
                    cyl(1.03,(-10.,0,0),4.5*X))
    tube=block(-2.27,-.56,-.675,4.55,.56,.675)
    rear=block(4.45,-.91,-.91,8.73,.91,.91)
    return bore(union(tube,rear),block(-2.35,-.345,-.375,2.35,.345,.375),
                cyl(1.65,(7.25,0,0),1.6*X),cyl(.84,(3.5,0,0),4.3*X),
                block(-2.35,-.12,.30,1.6,.12,.9))


def micro(model,ref,p,plug,n,used,rotation=None,release=0.):
    basis=(V(p),*(rotation or (X,Y,Z)))
    housing=microfit(n,plug,release)
    mpn=('43020' if plug else '43025')+'-'+str(n*2)+'00'
    model.add(ref+'_body',ref+' • '+str(n*2)+' way',
              orient(housing,*basis),BLACK,'Molex moulding',PURCHASE,mpn,
              origin=mpn[:5]+' family drawing')
    for index in used:
        row,col=divmod(index-1,n)
        pos=V(0,3*row-1.5,3*col-1.5*(n-1))
        t=orient(shift(microcontact(plug),pos),*basis)
        model.add(ref+'_C'+str(index),ref+' • cavity '+str(index),t,
                  GOLD,'plated copper',PURCHASE,
                  '43031-0002' if plug else '43030-0002',origin='Molex 43020/25')


def clock(model,k,face,p,*,gap=0):
    x,y,z=p
    spring=face in ('INV','B')
    side=-1 if spring else 1
    pos=V(x,y,z)
    base=2.90 if spring else 0.
    # Discrete solder cups in an insulating insert. No PCB at station seams.
    cup=union(cyl(2.3,pos+side*base*X,side*.6*X),
              cyl(1.9,pos+side*(base+.55)*X,side*(CUP_DEPTH-base-.55)*X))
    cup=bore(cup,cyl(1.35,pos+side*(CUP_DEPTH-2.5)*X,side*2.6*X))
    model.add(k+'_cup',k+' • '+('gold target' if not spring else 'spring seat'),
              cup,GOLD,'Au/Ni brass',TURN,'C3-CUP-'+('B' if spring else 'A'),
              origin='proposed solder adapter')
    if spring:
        # Nominal 2.9 seating. Plunger face described by a hemisphere.
        foot=pos-2.9*X
        barrel=union(cyl(2.,foot,.4*X),cyl(1.6,foot+.36*X,1.1*X),
                     cyl(1.5,foot+1.41*X,1.09*X))
        barrel=bore(barrel,cyl(.94,foot+.76*X,2.*X))
        model.add(k+'_sleeve',k+' • barrel',barrel,GOLD,'Au/Ni brass',PURCHASE,
                  'P70-1000045R',origin='Harwin DRG-02618')
        tip=pos+X*(min(.6,gap)-.45)
        plunger=union(cyl(.9,tip-1.45*X,1.45*X),Part.makeSphere(.45,tip))
        model.add(k+'_tip',k+' • sprung plunger',plunger,GOLD,'Au/Ni brass',PURCHASE,
                  'Included with barrel',role='plunger')


def d2f(model,ref,*,base=None,operator=None,travel=None,headroom=0):
    """All D2F mountings. Local mounting holes along Y. Z is switch normal."""
    origin,u,w=base or SWITCHES[ref]
    basis=(V(*origin),V(unit(u)),V(unit(cross(w,u))),V(unit(w)))
    lever=operator or ('L' if ref not in ('S9672','S9671','S9673') else 'P')
    dia=2.10
    b=block(-6.4,-2.9,-1.5,6.4,2.9,5.)
    holes=[cyl(dia,(a,-3.1,0),6.2*Y) for a in (-3.25,3.25)]
    b=bore(b,*holes)
    legs=[]
    for c in (-5.08,0.,5.08):
        if ref=='S9672':
            legs.append(block(c-.45,-.2,-5.,c+.45,.2,-1.5))
        else:
            lug=block(c-1.10,-.2,-5.,c+1.10,.2,-1.5)
            legs.append(bore(lug,cyl(1.2,(c,-.3,-3.9),.6*Y)))
    if lever=='L':
        op=6.55 if travel is None else travel
        rocker=prism([(-5.95,-1.5,5.),(-5.95,-1.5,5.3),
                      (6.85,-1.5,op),(6.85,-1.5,op-.30)],3.*Y)
        op0=5+(op-5.30)*(5.95-1.95)/12.8
        rock=union(rocker,block(-2.57,-1.12,5.,-1.30,1.12,op0))
        mpn='D2F-01L-D3'
    else:
        op=5.37 if travel is None else travel
        rock=block(-2.57,-1.12,5.,-1.30,1.12,op)
        mpn='D2F-01' if ref=='S9672' else 'D2F-01F-D3'
    model.add(ref,ref+' • '+('hinge' if lever=='L' else 'plunger'),orient(b,*basis),
              BLACK,'Omron resin',PURCHASE,mpn,origin='Omron D2F p3–4')
    model.add(ref+'_act',ref+' • moving contact',orient(rock,*basis),
              STEEL,'stainless' if lever=='L' else 'PBT',PURCHASE,'Included with '+ref)
    model.add(ref+'_tail',ref+' • 1 COM / 3 NO / 2 NC',
              orient(combine(*legs),*basis),TIN,'plated alloy',PURCHASE,'Included with '+ref)
    return basis
