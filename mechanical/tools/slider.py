"""The head alone carries J91005. Partial travel never authorises power.

Rack and spring volumes are procurement gauges, not machined profiles. Keep
independent barrel retentors and home followers on opposite sides of the
carrier. Full travel is followed by a distinct spring-loaded pilot stroke.
"""
from dataclasses import dataclass
import math

from jointparts import (INDEX,COLD,block,box,yzrect,join,pp,
                        pinx,Part,V,X,Y,Z,RED,STEEL,TEAL,GRAPHITE,GOLD,
                        BRASS,ARCTIC,NAVY,LIME,BLUE,ROSE)
from fusebay import pin

AXIS=(-8.4,66.25)
PX=((69.5,80.2),(74.5,80.2),(79.5,80.2),(84.5,80.2))
PX_NAMES=('POST_OK','COLD_CLEAR','LIVE_OK','QUIET_OK')
BORE=14.05
STOP=8.68
BUTTON=8.05
GEAR=-18.85
RACK_Z=79.95


def d2f(j,num,y,z,held=BUTTON):
    """Omron pin plunger and insulated solder tails COM,NO,NC in drawing order."""
    d='S96'+str(num)
    def add(k,t,s,c):
        if num in (74,75):
            s.rotate(V(0,y,z),X,90 if num==74 else -90)
        j.add(d+k,d+'  /  '+t,s,c,'Station switches','D2F-01F-D3')
    base=z-5.2
    s=yzrect(BORE-5,BORE+1.5,y,base+6.4,5.8,12.8)
    for i in (0,1):
        a=base+3.15+6.5*i
        hole=pin(BORE,y-3.1,a,1,6.2)
        s=s.cut(hole)
        add('Post'+str(i),'locating peg',pin(BORE,y-3.25,a,.94,6.5),TEAL)
    add('Body','body',s,GRAPHITE)
    add('Nose','calibrated free and pressed limits',
        yzrect(held,BORE-5,y,z,2.4,1.2),RED)
    for i,name in enumerate(('COM','NO','NC')):
        a=base+1.32+5.08*i
        # Use oversized insulated terminations, even on unconnected NC.
        add('Tail'+str(i),name+' • solder tag and jacket',
            join(yzrect(15.55,19.05,y,a,.4,2.2),
                 yzrect(19.05,22.45,y,a,2.35,2.7)),GOLD if name!='NC' else STEEL)


def follower(num,t,g=INDEX):
    if t is None:
        return BUTTON
    d={71:g.overrun-max(t-g.stroke,0),73:0,74:t,75:t}[num]
    return max(BUTTON,STOP-d)


def fixed(j,paired,s):
    g=j.g
    # A projection enters the larger non-actuating recess at every B.
    rim=block(-4.4,43.7,63.27,1,64.1,74.75)
    hole=block(-5,45.05,63.93,6.1,62.5,74.07)
    lane=block(-8,61.70,65.6,5,64.46,71.25)
    j.aperture(hole)
    j.aperture(lane)
    j.add('TapGuard','Stationary • J9671 dead-front guide',
          rim.cut(hole).cut(lane),NAVY,'Station starter')
    block_a=block(6,44.45,63.8,20.25,63.15,74.4)
    clamp=block(25.5,44.75,64.65,30.5,62.75,73.35)
    for i,(y,net,c) in enumerate(COLD,1):
        b=yzrect(5.9,21,y,69,8.35,8.85)
        block_a=block_a.cut(b)
        j.add('Start'+str(i),'J9671.'+str(i)+'  /  '+net,pp(g.settle+g.lap/2,y,69,False,g),
              c,'Station starter','Fixed 1331 in 1327 FP')
        p=pinx(g.settle+g.length,(y,69),2,36.5-(g.settle+g.length))
        j.add('Lead'+str(i),net+'  /  protected exit',p,c,'Station starter','12 AWG')
        clamp=clamp.cut(p)
    j.add('TapSeat','J9671 insulated seat',block_a,ARCTIC,'Station starter')
    j.add('TapGrip','J9671 cable restraint',clamp,TEAL,'Station starter')
    for num,y,z in ((74,49.3,RACK_Z),(75,60.8,RACK_Z),
                    (73,68.6,g.pilot_z),(71,76.4,g.pilot_z)):
        j.aperture(yzrect(-2,8,y,z,4.3,3.2))
        d2f(j,num,y,z,follower(num,s if paired else None,g))
        if num in (74,75):
            # A wide switch is turned to clear the roof above the narrow bay.
            y0,y1=(41.7,54.5) if num==74 else (55.6,68.4)
            z0,z1=z-2.9,z+2.9
        else:
            y0,y1=y-2.9,y+2.9
            z0,z1=z-5.2,z+7.6
        # Potted pocket assembled on a removable two-pin saddle. The bosses
        # press into the rear of the web outside the free plunger window.
        seat=block(6,y0,z0,9.05,y1,z1).cut(yzrect(5.5,10,y,z,4.3,3.2))
        j.add('Seat'+str(num),'S96'+str(num)+' • calibrated saddle',seat,TEAL,
              'Station switches','Match-shim before potting')


def flex(j,i,y,c,t):
    """Constant length rolling braid with two straight legs and a 180° bight."""
    R=65.7-y
    x=-34.9+t/2
    tail=-30.6+t
    tip=-28.5
    edge=131.4-y
    sleeve=Part.makeCylinder(R+.85,7.2,V(x,65.7,65.4)).cut(
        Part.makeCylinder(R-.85,8,V(x,65.7,65.1)))
    sleeve=sleeve.cut(block(x,40,64,x+18,90,74))
    def add(k,title,s):
        j.add('Braid'+str(i)+k,title,s,c,'Rolling leads','12 AWG flexible link • dynamic RFQ')
    add('Fold','R'+str(round(R,2))+' return bight',sleeve)
    add('Mobile','Barrel side',yzrect(x,tail,y,69,1.7,7.2))
    add('Fixed','Control side',yzrect(x,tip,edge,69,1.7,7.2))
    add('Pad','Clamped transition to controller',yzrect(tip,-28,edge,69,3.2,8))
    # The crimp adapter is part of the terminal. A positive shoulder on each
    # metal part drives its own return rack. Never proof housing travel alone.
    j.add('Barrel'+str(i),'Independent insulated crimp shoulder',
          yzrect(tail,tail+3.1,y,69,3.95,7.3),BRASS,'Metal followers',
          'Qualified crimp or welded adapter required')


def spur(j,i,y,t):
    direction=1 if i==2 else -1
    tail=-30.6+t
    sy=y+direction*3.78
    def add(k,title,s,c=STEEL,f='Metal followers'):
        j.add(k+str(i),title,s,c,f,'Barrel follower gauge')
    # Captured between metal-adapter shoulder and housing. Its own return
    # spring remains attached if the common operating link fractures.
    top=block(tail,y-1.95,72.65,tail+3.0,y+1.95,73.4)
    rr=block(tail-1.1,y-1.55,73.4,-16.75+t,y+1.55,74.65)
    a,b=sorted((sy,y))
    tab=block(tail,a-.55,72.65,tail+2.45,b+.55,74.65)
    post=yzrect(tail,tail+2.45,sy,79,1.48,9.6)
    add('Pull','Terminal return rack and spring ear',join(top,rr,tab,post),TEAL)
    add('Idler','Reversing pinion pitch envelope',
        pin(GEAR,y-1.7,76.95,2.3,3.4),GOLD,'Witness drive')
    ty=60.8 if i==2 else 49.3
    rack=join(yzrect(-21.0-t,-.85-t,y,RACK_Z,2.55,1.4),
              yzrect(-1.65-t,-.85-t,(y+ty)/2,RACK_Z,abs(y-ty)+2.55,1.4),
              yzrect(-1.65-t,STOP-t,ty,RACK_Z,2.55,1.4))
    add('Home','S967'+str(i+3)+'  /  home witness rack',
        rack,STEEL,'Witness drive')
    # Long extension springs along +Y. Each wire rope bends over its own
    # 8 mm pitch wheel. The contact tails and the drive remain independent.
    px=-44.5 if i==1 else -34.7
    py,cz=sy+4,81.95
    R=4
    disk=Part.makeCylinder(3.65,2.2,V(px,py,cz-1.1))
    add('Pulley','Return pulley',disk,GOLD,'Witness drive')
    loop=Part.makeTorus(R,.32,V(px,py,cz),Z)
    quarter=loop.common(block(px-5,py-5,cz-1,px,py,cz+1))
    add('Line','Return cord • horizontal',pinx(px,(sy,cz),.32,tail-px),BRASS,'Witness drive')
    add('Turn','Return cord • 90°',quarter,BRASS,'Witness drive')
    add('Rope','Return cord • longitudinal',
        pin(px-4,py,cz,.32,79.2-t-py),BRASS,'Witness drive')
    add('Eye','Return spring eye',pin(px-4,79.2-t,cz,.95,3.6),STEEL,'Witness drive')
    add('Coil','Extension spring',
        pin(px-4,82.8-t,cz,4.25,50.2+t),STEEL,'Witness drive')
    add('Anchor','Spring backing',block(px-8.5,133,77.45,px+.5,134.6,86.45),
        NAVY,'Witness drive')


def press(j,s):
    g=j.g
    t=min(s,g.stroke)
    e=max(s-g.stroke,0)
    home=g.settle+g.lap/2-g.stroke
    for i,(y,name,c) in enumerate(COLD,1):
        j.add('Movable'+str(i),'J91005.'+str(i)+'  /  '+name,
              pp(home+t,y,69,True,g),c,'Moving poles','Silver 1331 in 1327 FP')
        flex(j,i,y,c,t)
        spur(j,i,y,t)
    # A common push yoke seats both carriers. Two independent pull shoulders
    # and metal witnesses travel with the terminal barrels.
    push=block(-30.35+t,44.85,64.15,-27.6+t,63.65,72.45)
    for y,_,_ in COLD:
        push=push.cut(yzrect(-32,0,y,69,4.45,7.9))
    rack=block(-27.6+t,61.85,66.3,-7.55+t,63.65,70.7)
    j.add('Yoke','Operating rack and lost motion coupling',join(push,rack),TEAL,
          'Moving poles','Terminal shoulders retained independently')
    x,y=AXIS
    z=g.pilot_z
    j.add('Shaft','START • keyed spindle',
          join(Part.makeCylinder(1.30,37.7,V(x,y,66.3)),
               Part.makeCylinder(2.60,4.4,V(x,y,66.3))),STEEL,'Operating key')
    j.add('Handle','Fold-up grip • stowed',
          block(x-2.8,y-2.8,104,x+2.8,y+39,109.3),GOLD,'Operating key',
          'Lift to use • cold inspection only')
    j.wall(Part.makeCylinder(1.58,6,V(x,y,98.5)))
    j.add('Seat','S9673 • head-only seat key',
          yzrect(-5.4,STOP,68.6,z,2.6,1.8),GOLD,'Operating key')
    # The carrier is seated against a stop before overrun begins. The pilot
    # abutment has 1.7 mm independent motion after the pressure dwell starts.
    p=e-g.overrun
    bar=join(yzrect(-4.7+p,STOP+p,76.4,z,2.6,1.8),
             block(-5.9+p,75.22,66.5,-4.5+p,77.58,74.1),
             block(-5.9+p,68.6,72.3,-4.5+p,76.4,74.1))
    j.add('Trip','S9671 • pilot lost motion',bar,ROSE,'Operating key',
          'Cam and compliance to qualify')
    j.aperture(block(-8,61.60,65.65,0,64.25,71.35))
    j.aperture(block(-8,67.3,66.5,0,69.9,68.3))
    j.aperture(block(-8,68.1,65.95,-3.95,78.18,74.6))
    j.aperture(block(-8,74.6,66.1,0,78.2,68.7))
    j.aperture(Part.makeCylinder(1.61,23,V(x,y,65)))
    j.aperture(Part.makeCylinder(2.92,5.2,V(x,y,66)))
    for i,(y,_,_) in enumerate(COLD):
        j.aperture(yzrect(-8,0,y+(1.55 if i else -.25),RACK_Z,6.35,2.2))
        j.aperture(yzrect(-8,-4.7,y,74.15,3.65,1.6))


def commutation(j,s=0,paired=False):
    assert 0<=s<=j.g.stroke+j.g.overrun
    if j.A and not j.blank and not j.tail:
        fixed(j,paired,s)
    elif not j.A:
        # B faces on every station receive a shroud but have no movable
        # contacts, seat dog, acceptance pads, dwell pin or witness rods.
        slot=block(-5.1,42.95,62.7,-.5,64.9,75.45)
        j.aperture(slot)
        if j.blank:
            j.wall(slot)
        elif j.head:
            j.aperture(block(-8,45.05,64.05,-.5,62.45,73.95))
            press(j,s)
    elif j.blank:
        for y,z in ((68.6,j.g.pilot_z),(76.4,j.g.pilot_z),
                    (49.3,RACK_Z),(60.8,RACK_Z)):
            hole=yzrect(-1,9.75,y,z,4.4,3.6)
            j.aperture(hole)
            j.wall(hole)
    for i,(yz,net) in enumerate(zip(PX,PX_NAMES),1):
        if j.head:
            j.aperture(pinx(-5.1,yz,1.18,5.2))
            p=join(pinx(-4.5,yz,1,.5),pinx(-4.,yz,.77,3.5),pinx(-.5,yz,.45,.5))
            j.add('PX'+str(i),'PX'+str(i)+' • '+net,p,GOLD,'Press proof',
                  'Harwin P70-1020045R on potted leadframe')
        elif j.A and not j.tail:
            p=pinx(0,yz,1.6,1.2)
            if not j.blank:
                p=join(p,pinx(1.2,yz,.75,4.8))
                j.aperture(p)
                j.add('PX'+str(i),'PX'+str(i)+' • '+net,p,GOLD,
                      'Press proof','Gold over nickel insert')
            else:
                j.aperture(p)
