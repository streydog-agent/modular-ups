"""Split bank. Nichicon LLS maximum body and lead dimensions. Reservations only."""
from base import *
def array(a,g,xs,ys,ref):
    positions=[(x,y) for y in ys for x in xs]
    pcb=Part.makeBox(max(xs)-min(xs)+32,max(ys)-min(ys)+32,1.6,V(min(xs)-16,min(ys)-16,15.4))
    for j,(x,y) in enumerate(positions,1):
        a.cyl(g,f'{ref}.{j:02d} | 80 V LLS1K682MELB max sleeve','dark',x,y,17,15.75,52)
        for d in (-5,5):
            pcb=pcb.cut(Part.makeCylinder(1.2,4,V(x+d,y,14.5)))
            a.cyl(g,f'{ref}.{j:02d} | Snap pin reserve','gold',x+d,y,12.5,.95,4.5)
    a.add(g,ref+' | Segmented carrier, termination layout open','pcb',pcb)
def local(a,g):
    # Horizontal 3x2 rack. Local step clears the J106 drawbar base, preserving all terminals.
    board=Part.makeBox(1.6,97,64,V(-19.95,161.5,10.8)).cut(Part.makeBox(4,15,17,V(-21,158,51.5)))
    i=0
    for z in (27,59):
        for y in (178,210,242):
            i+=1
            cyl=f'C2101.{i:02d}'
            a.cyl(g,cyl+' | 80 V LLS1K682MELB max sleeve','dark',-71.95,y,z,15.75,52,'x')
            for dz in (-5,5):
                board=board.cut(Part.makeCylinder(1.2,4,V(-21,y,z+dz),V(1,0,0)))
                a.cyl(g,cyl+' | Snap pin reserve','gold',-19.95,y,z+dz,.95,4.5,'x')
    a.add(g,'C2101 | Notched vertical carrier / hold','pcb',board)
    a.box(g,'S01 | Head bank fusible grouping / reserve','orange',-72,163,76,63,23,20,1)
    a.box(g,'S01 | Brake and independent cutoff / reserve','case',-72,188,76,63,38,20,1)
    a.box(g,'S01 | Cold discharge and readback / reserve','blue',-72,229,76,63,28,20,1)
    a.box(g,'J406 | Shrouded auxiliary bank interface','orange',-79,217,33,2,46,30,.8)
    a.box(g,'J406 | Cold bank shutter','ink',-80,220,36,1,40,24,.4)
def pod(a):
    # Added only to the high power inverter carrier. Dedicated upstream bank, no AC.
    g='Upgrade'
    def box(*p):return a.box(g,*p)
    for x in (-275,-34):
        for y in (218,264):a.cyl(g,'Bank outrigger foot','dark',x,y,0,9,5)
    box('Bank outrigger base','trim',-299,205,5,296,77,4,1.2)
    for x in (-273,-86):box('Carrier bridge','trim',x,200,5,24,5,3,.5)
    for y in (205,279):box('Bank shield','case',-299,y,9,296,3,84,.8)
    for x in (-299,-6):box('Bank end panel','case',x,208,9,3,71,84,.7)
    array(a,g,[-278+33*i for i in range(7)],[227,260],'Upgrade bank')
    box('Protected sections and split sensing / reserve','orange',-295,212,78,232,63,11,1)
    box('J406 | Independent disconnect and dump / reserve','dark',-59,211,11,49,65,78,2)
    box('J406 | Cold auxiliary bank coupler','orange',-3,220,36,3,40,24,.7)
    box('Protected bank lid','blue',-299,205,93,296,77,3,1)
    for x in (-291,-13):
        for y in (213,274):a.cyl(g,'Bank cover fastener','metal',x,y,96,2.8,.8)
    for x in range(-256,-94,23):box('Bank lid rib','trim',x,213,96,5,60,4,1)
    box('Stored charge witness / reserve','orange',-71,220,96,37,38,2,.8)
