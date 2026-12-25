"""L3.2 head. The two opposite docks do not share a connector or function."""
from base import *
import bank

def rounded(x,y,z,w,d,h,r):
    s=Part.makeBox(w,d,h,V(x,y,z))
    return s.makeFillet(r,[e for e in s.Edges if e.BoundBox.ZLength>h-.01])

def head(a):
    g='Head'
    import syncfit
    syncfit.head(a)
    def box(*q):return a.box(g,*q)
    def cyl(*q):return a.cyl(g,*q)
    def top(n,col,*q):a.add(g,n,col,rounded(*q))
    # X=-80 is the separate AC-module coupling plane. X=0 is J106.
    for x in (-72,-24):
        for y in (18,232):
            top('Individual isolation foot','ink',x,y,0,14,32,5,3)
    top('Thermal floor / head only','trim',-76,9,5,72,258,4,4)
    top('Chassis roof','case',-76,9,99,72,258,5,4)
    wall=Part.makeBox(3,249,90,V(-76,15,9))
    for z in (27,59):
        for y in (178,210,242):
            wall=wall.cut(Part.makeCylinder(11,5,V(-77,y,z),V(1,0,0)))
    a.add(g,'AC wall with six recesses for vent headroom','case',wall)
    box('Vent recess enclosure','case',-77,162,10,1,96,65,.3)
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
        ('J405 monitor supply','blue',-73,46,10,17,65,9),
        ('AC feed switch and inlet relief','orange',-73,50,20,18,60,56),
        ('Metering and isolated grant','pcb',-54,45,66,25,90,30),
        ('S05 | isolated 75 W AUX brick and mounting','pcb',-71,16,43,61,24,44),
        ('Service readback and independent stop relay pair','dark',-71,16,11,61,24,30),
        ('S06 redundant stop channels','blue',-72,136,12,51,23,75),
        ('Fuse, limiter, distribution','case',-54,45,14,25,90,51),
        ('Control wiring and supervised terminations','ink',-20,136,16,12,23,70)]:
        box(n+' / reserved',c,x,y,z,w,d,h,.6)
    bank.local(a,g)
    relief=Part.makeBox(21,90,64,V(-28,42,22))
    for y,t in [(56,'RT1201'),(71,'RT1202')]:
        for h in (Part.makeCylinder(5,21,V(-28,y,54),V(1,0,0)),Part.makeBox(4,4,2,V(-12,y-2,59))):
            relief=relief.cut(h)
        cyl('J106 | Crimp sleeve reserve','red' if y==56 else 'ink',-28,y,54,5,21,'x')
        box(t+' | Pole temperature sensor','seal',-12,y-2,59,4,4,2)
    a.add(g,'J106 wiring relief','dark',relief)
    box('J405 | Isolated startup monitor','blue',-80,74,13,4,12,7,.6)
    # Inverter interface. The two sockets are 48 V DC and isolated controls only.
    box('Keyed 48 V port / surround','orange',-79,53,21,3,54,54,1.4)
    box('Flush DC shutter / hold','dark',-80,56,24,1,48,48,.45)
    for y in (42,118):
        box('Inverter draw lock reserve','trim',-79,y-7,31,3,14,34,1)
        box('Monitored seat','metal',-80,y-6,34,1,12,28,.4)
        top('Top actuator','dark',-76,y-8,104,12,16,4,2)
        top('Isolation key witness','orange',-74,y-4,108,8,8,1,1)
    # Independent stop and service ports replace both accessory locations.
    box('Front fascia','case',-76,7,9,72,8,90,2)
    box('Stop field','ink',-67,6,47,47,1,46,.4)
    cyl('Stop backing plate','gold',-40,4,70,21,2,'y')
    cyl('Stop mushroom','red',-40,0,70,16,4,'y')
    for x,segment in [(-56,'Head'),(-24,'J406')]:
        cyl(segment+' | Dead check test shroud','metal',x,5,28,14,2,'y')
        cyl(segment+' | Captive service cover','ink',x,1,28,12.5,4,'y')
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
