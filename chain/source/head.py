"""L3 head. The two opposite docks do not share a connector or function."""
from base import *

def rounded(x,y,z,w,d,h,r):
    s=Part.makeBox(w,d,h,V(x,y,z))
    return s.makeFillet(r,[e for e in s.Edges if e.BoundBox.ZLength>h-.01])

def head(a):
    g='Head'
    def box(*q):return a.box(g,*q)
    def cyl(*q):return a.cyl(g,*q)
    def top(n,col,*q):a.add(g,n,col,rounded(*q))
    # X=-80 is the separate AC-module coupling plane. X=0 is J106.
    for x in (-72,-24):
        for y in (18,232):
            top('Individual isolation foot','ink',x,y,0,14,32,5,3)
    top('Thermal floor / head only','trim',-76,9,5,72,258,4,4)
    top('Chassis roof','case',-76,9,99,72,258,5,4)
    box('Independent inverter wall','case',-76,15,9,3,249,90,.75)
    wall=Part.makeBox(3,249,90,V(-7,15,9))
    wall=wall.cut(Part.makeBox(5,7,18,V(-8,166,52)))
    a.add(g,'Head downstream wall with latch clearance','trim',wall)
    box('S01 rear heat spreader','trim',-73,260,9,66,4,90,1)
    for j in range(10):
        box('Exposed rear fin','case',-72+6.8*j,264,11,2.4,20,86,1)
        box('Longitudinal cooler','trim',-72+6.8*j,159,104,2.4,101,8,1)
    for x in (-69,-11):
        for y in (19,151):
            cyl('Retained cover screw','metal',x,y,104,2.2,.75)
    # Air, copper, mounting fasteners and interfaces still require design.
    for n,c,x,y,z,w,d,h in [
        ('J106 termination and trunk relief','dark',-28,42,22,21,90,64),
        ('AC feed switch and inlet relief','orange',-73,50,20,18,60,56),
        ('Metering and isolated grant','pcb',-54,45,66,25,90,30),
        ('12 V sockets / front panel clearance','dark',-71,15,12,61,26,80),
        ('S06 control and stop','blue',-72,136,12,50,37,75),
        ('Bank and measurement','trim',-72,175,11,64,83,55),
        ('Fuse, limiter, distribution','case',-54,45,14,25,90,51),
        ('Accessory converter space','blue',-72,175,67,64,83,31)]:
        box(n+' / reserved',c,x,y,z,w,d,h,.6)
    # Inverter interface. The two sockets are 48 V DC and isolated controls only.
    box('Keyed 48 V port / surround','orange',-79,53,21,3,54,54,1.4)
    box('Flush DC shutter / hold','dark',-80,56,24,1,48,48,.45)
    for y in (42,118):
        box('Inverter draw lock reserve','trim',-79,y-7,31,3,14,34,1)
        box('Monitored seat','metal',-80,y-6,34,1,12,28,.4)
        top('Top actuator','dark',-76,y-8,104,12,16,4,2)
        top('Isolation key witness','orange',-74,y-4,108,8,8,1,1)
    # Local stop panel and paired independent auxiliary outlets.
    box('Front fascia','case',-76,7,9,72,8,90,2)
    box('Stop field','ink',-67,6,47,47,1,46,.4)
    cyl('Stop backing plate','gold',-40,4,70,21,2,'y')
    cyl('Stop mushroom','red',-40,0,70,16,4,'y')
    for x in (-56,-24):
        cyl('S03 outlet collar','metal',x,5,28,14,2,'y')
        cyl('S03 cap','ink',x,1,28,12.5,4,'y')
    top('Supervisor label','blue',-64,22,104,48,28,1,2)
    top('Display boot','trim',-66,59,104,54,52,2,4)
    top('Unpowered display','glass',-64,61,106,50,48,1,3)
    top('Window divider','blue',-60,71,107,42,1,.25,.38)
    for j in range(3):
        cyl('Status lens / no power','trim',-55+j*15,66,107,1.5,.5)
    for j in range(3):
        cyl('Recessed function key','dark',-55+j*15,125,104,6.3,2)
        cyl('Reset' if j==2 else 'Selector','orange' if j==2 else 'metal',-55+j*15,125,106,4.9,1)
    top('Identification band','dark',-65,138,104,50,13,1,2)
