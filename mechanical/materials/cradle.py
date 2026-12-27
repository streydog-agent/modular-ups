"""Removable bottom pallets. Each enclosure rests on its own seats."""
from functools import lru_cache
from math import radians,sin,cos
from assemble import V,Part,App,apply,Piece
from jointparts import (block,join,STEEL,TEAL,ARCTIC,NAVY,GOLD,GRAPHITE,ROSE,BLUE)
from loom import X,Y,Z
import carrier as ca

TILES=((6.35,107.90),(108.50,193.90),(194.50,279.90),(280.50,307.75))
WRAPS=((42.,77.,14.),(128.,163.,14.),(214.,249.,14.),(293.55,293.55,10.10))
DROP=1.50
SHIFT=4.60


def stud(x):
    axis=V(x,4.95,111.45)
    return join(Part.makeCylinder(.90,2.78,axis,Y),
                Part.makeCylinder(2.65,.45,axis,Y),
                Part.makeCylinder(1.60,.55,V(x,7.20,111.45),Y))


@lru_cache(None)
def keyway(x):
    # Captive dog-leg slot. Lower on the bench, translate toward -X,
    # then clear the heads transversely. No detached screws.
    def route(y,h,r):
        return join(Part.makeCylinder(r,h,V(x,y,111.45),Y),
                    block(x-r,y,111.45,x+r,y+h,111.45+DROP),
                    Part.makeCylinder(r,h,V(x,y,111.45+DROP),Y),
                    block(x,y,111.45+DROP-r,x+SHIFT,y+h,111.45+DROP+r),
                    Part.makeCylinder(r,h,V(x+SHIFT,y,111.45+DROP),Y))
    return join(route(5.9,3,1.02),route(7.11,1.2,1.69),
                Part.makeCylinder(1.78,3,V(x+SHIFT,5.9,111.45+DROP),Y)).removeSplitter()


def web(x,r,d,y0,y1,z,t,clearance):
    # Centre the support under the feet. Start and finish on a straight
    # lead to the two curved toes. Keep the forward end off the jaw blank.
    pts=[V(x-clearance,y0,z),V(x-clearance,y0+5,z),V(r-clearance,y1-5,z),
         V(r-clearance,y1,z),V(r+d+clearance,y1,z),V(r+d+clearance,y1-5,z),
         V(x+d+clearance,y0+5,z),V(x+d+clearance,y0,z)]
    return Part.Face(Part.makePolygon(pts+pts[:1])).extrude(Z*t).removeSplitter()


def pair(a,sense=False,angle=0.0):
    """Mirror a folding pull at the two sides, strap beneath the pallet.

    Local axes run along and across each bank. The head slides out first.
    No joined contacts need to transmit the bending load of a neighbor.
    """
    group='HeadShelf' if sense else 'SourceShelf'
    if sense:
        span=314.
        left=7.80
        strips=((30.,30.,14.),(76.,76.,14.))
        start,end=9.,95.
        pivot=(16.,60.)
        lever=29.
        world=App.Placement(V(0,282,0),App.Rotation(Z,-90))
        floor=(7.,100.)
    else:
        span=184.80
        left=5.40
        strips=WRAPS
        start,end=39.,306.
        pivot=(98.,216.)
        lever=47.
        world=App.Placement()
        floor=(6.35,307.75)
    def put(k,f,label,s,c,stock):
        q=apply(s,world)
        a.add(group,k,f,label,q,c,stock)
    def mirror(q):
        return Part.makeCompound([q]).mirror(V(0,span/2,0),Y).childShapes()[0]
    def tile(k,label,q,c,material):
        if sense:
            put(k,'Pallet',label,q,c,material)
        else:
            for j,(x,u) in enumerate(TILES,1):
                p=q.common(block(x,0,0,u,span,12))
                assert p.Solids,k
                put(k+'_'+str(j),'Pallet',label,p,c,material)
    base=left+3.60
    if not angle:
        # The floor makes the outer banks independently removable. Keep
        # the existing individual sockets. Carry only through these seats.
        x0,x1=floor
        w=span-2*base
        for k,material,c,z,h,title in (
                ('Bed','VMQ',TEAL,4.,.65,'End pads below pallet'),
                ('Deck','FR4',ARCTIC,4.65,1.1,'Stiff insulated tray'),
                ('Liner','VMQ',GRAPHITE,5.75,.25,'Thin anti-slip skin')):
            q=ca.rounded(x0,base,z,x1-x0,w,h,1.3)
            if k=='Bed':
                for x,r,d in strips:
                    q=q.cut(web(x,r,d,base,span-base,3.5,1.60,.5))
            tile(k,title,q,c,material)
        for j,(x,r,d) in enumerate(strips,1):
            q=ca.band(x,base,7.65,d,3.,.60,90,True)
            limb=block(x,left,7.65,x+d,left+.60,115.4)
            bottom=web(x,r,d,base,span-base,4.05,.60,0.)
            q=join(limb,q,bottom,mirror(q).translated(X*(r-x)),
                   mirror(limb).translated(X*(r-x))).removeSplitter()
            if not sense:
                for side in range(2):
                    x1=(x if not side else r)+d/2
                    head=stud(x1)
                    hole=Part.makeCylinder(.93,1,V(x1,5.1,111.45),Y)
                    if side:
                        head=mirror(head)
                        hole=mirror(hole)
                    q=q.cut(hole)
                    put('Stud'+str(j)+str(side+1),'Pallet','Swaged head through web',
                        head,GOLD,'17-7')
            put('Tape'+str(j),'Pallet','Full wrap • each base supported',q,TEAL,'Web')
    if sense and not angle:
        for j,y in enumerate((211,225),1):
            a.add(group,'Rib'+str(j),'Pallet','Underbody stiffener',
                  block(14.,y,6,299.,y+7,10.25),ARCTIC,'FR4')
    elif not angle:
        for j,y in enumerate((55,122),1):
            tile('Rib'+str(j),'Underbody stiffener',
                 block(8.,y,6,306.5,y+8,10.25),ARCTIC,'FR4')
    # Rigid four-bar pull. Both arms rotate by the same angle. Keep pin
    # heads within the thin channel between the equipment and wall.
    rad=radians(angle)
    px,py=lever*cos(rad),lever*sin(rad)
    low=left+.60
    z0=112.2
    for side in range(2):
        def support(k,s,title,col=STEEL,stock='6061'):
            if side:s=mirror(s)
            put(k+str(side+1),'Pull',title,s,col,stock)
        basebar=block(start,low,109,end,low+2.10,115.40)
        x0=pivot[0]+px-3
        x1=pivot[1]+px+3
        grip=join(block(x0,low+.10,z0+3.55+py,x1,low+5.45,z0+5.65+py),
                  block(x0,low+3.50,z0-2.55+py,x1,low+4.95,z0+4.25+py))
        for j,x in enumerate(pivot,1):
            def pin(xx,offset,zz,r,h):
                return Part.makeCylinder(r,h,V(xx,low+offset,zz),Y)
            link=ca.soften(block(x-2.50,low+2.20,z0-2.50,
                                 x+lever+2.50,low+3.40,z0+2.50),Y,2.4)
            link=ca.turn(link,V(x,low,z0),Y,-angle)
            link=link.cut(pin(x,2,z0,1.08,2)).cut(pin(x+px,2,z0+py,1.08,2))
            basebar=basebar.cut(pin(x,-.1,z0,1.0,2.40))
            grip=grip.cut(pin(x+px,3.40,z0+py,1.,2))
            support('Arm'+str(j),link,'Parallel link',TEAL,'17-7')
            support('Low'+str(j),pin(x,0,z0,1.,3.48),'Captured blind axle',GOLD,'A4')
            support('High'+str(j),pin(x+px,2.12,z0+py,1.,2.83),'Captured blind axle',GOLD,'A4')
        if sense:
            support('Base',basebar,'Fixed cross beam',NAVY)
        else:
            for x,r,d in strips:
                basebar=basebar.cut(keyway((r if side else x)+d/2))
            support('Base',basebar,'Lifting rail • releases on bench only',NAVY,'17-7')
        support('Grip',grip,'Rising grip • service only',STEEL,'6061' if sense else '17-7')
        top=(x0+x1)/2
        support('Tab',block(top-9,low+.35,z0+5.65+py,top+9,low+5.25,z0+6.6+py),
                'Pull loop stowed flat',ROSE,'Web')


def apply_to(a):
    a.drop('Chest','K029','Two removable lower trays')
    for n,(x,y) in enumerate(((3.,42.),(3.,195.),(308.4,42.),(308.4,229.))):
        key='Chest/Ledge'+str(n)
        a.fit(key,'Tray support outside vertical withdrawal channel',
              block(x,y,114,x+2.60,y+40,120),'6061')
    for j,x in enumerate((38.,124.,210.)):
        for n,front in enumerate((True,False)):
            k=34+10*j+n
            a.drop('Chest',f'K{k:03}','Bumper on the moving cradle')
            start=9.35 if front else 173.40
            a.add('SourceShelf','Pad'+str(k),'Pallet','Floating sill support',
                  block(x,start,11.25,x+58,start+(3.25 if front else 3.85),14.75),
                  TEAL,'VMQ')
            end=9.35 if front else 173.85
            a.add('SourceShelf','Foot'+str(k),'Pallet','Base of sill',
                  block(x,end,6,x+58,end+1.75,11.25),STEEL,'FR4')
    # Reassign the reference sockets to the moving trays. Keep every
    # mounting position exact. A row is a supported carrier during service.
    for x in [30,31,32,33,40,41,42,43,50,51,52,53,60,61,62,63]:
        key=f'Chest/K{x:03}'
        part=a.parts[key]
        a.drop('Chest',part.key,'Transfer unchanged pocket to pallet')
        unit='HeadShelf' if x>=60 else 'SourceShelf'
        a.add(unit,part.key,'Pallet',part.title,part.shape,part.color,'FR4')
    pair(a,False)
    pair(a,True)
