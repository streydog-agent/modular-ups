"""L3.2 / 450 W compact case, all units mm. Holds isolated kit only."""
from base import *

def rounded(x,y,z,w,d,h,r):
    s=Part.makeBox(w,d,h,V(x,y,z))
    return s.makeFillet(r,[e for e in s.Edges if e.BoundBox.ZLength>h-.01])


def frame(x,y,z,w,d,h,r,t):
    return rounded(x,y,z,w,d,h,r).cut(rounded(x+t,y+t,z-1,w-2*t,d-2*t,h+2,max(.5,r-t)))

def storage(a):
    b=a.box
    def xy(g,n,c,*q):a.add(g,n,c,rounded(*q))
    g='Chest'
    xy(g,'Impact floor','dark',0,1,0,314,280,4,11)
    outer=rounded(0,1,4,314,280,204,11)
    inner=rounded(3,3,3,308,276,207,8)
    a.add(g,'Transport tub','case',outer.cut(inner))
    xy(g,'Support liner','seal',5,5,4,304,272,2,8)
    # Each source and the head have their own shock sockets. Force goes
    # into the lower chassis, never an end cap, a port or a heat-sink fin.
    for x in (21,107,193):
        for dx in (10,58):
            for y in (24,138):
                a.add(g,'Source foot pocket','trim',frame(x+dx-3,y-3,6,24,30,4.5,6,2.7))
        b(g,'Front sill buffer','seal',x+14,3,11.25,58,9.6,3.5,.5)
        b(g,'Rear sill buffer','seal',x+14,173.4,11.25,58,5.6,3.5,.5)
        for xp in (x+4.4,x+79.2):
            for yp in (23,101):b('Tray','Source roof edge snubber','seal',xp,yp,108,2.4,60,12,.4)
    for x in (35,249):
        for y in (190,238):
            a.add(g,'Head foot pocket','trim',frame(x-3,y-3,6,38,20,4.5,6,2.7))
    for x in (33,283):
        b('Tray','Head roof edge snubber','seal',x,199,110,5,42,10,.5)
    for x in (16,78,234,296):b(g,'Front stiffener','trim',x,0,14,2,1,174,.4)
    for x in (39,253):
        b(g,'Recessed latch','metal',x,0,178,22,1,39,.4)
        b(g,'Rear lift-off latch','trim',x,281,193,22,1,24,.4)
    b(g,'Case label','dark',99,0,80,116,1,38,.4)
    # Guide the tray down vertically. Capture its stiff rim beneath the lid.
    for x in (37,234):
        for y in (3,277.25):
            b(g,'Tray lateral register','trim',x,y,124,40,1.75,60,.25)
        for y in (5,275):
            b('Lid','Tray rim snubber','seal',x,y,211,40,2,8,.25)
    for x in (3,310.25):
        for y in (26,213):
            b(g,'Tray axial register','trim',x,y,124,.75,36,60,.2)
    g='Tray'
    xy(g,'Lift out tray','trim',4,5,120,306,272,3,7)
    a.add(g,'Impact rim','dark',frame(4,5,123,306,272,88,7,2))
    b(g,'Interbay wall','case',6,123,123,302,2,87,.45)
    for y,d in ((7,115),(126,148)):b(g,'Tray liner','seal',8,y+2,123,298,d-4,1,.35)
    # AC carrier restraint is indexed to its feet and outer flanges.
    for x in (24,266):
        for y in (149.5,250.5):
            axis=V(x,y,124)
            ring=Part.makeCylinder(12,4.5,axis).cut(Part.makeCylinder(9.25,4.5,axis))
            a.add(g,'AC foot register','trim',ring)
    for x in (56,289):
        for back in (False,True):
            y=266.9 if back else 129.1
            b(g,'Release before lifting AC','blue',x,y,124,8,4,11,.5)
            b(g,'AC carrier keeper','trim',x,y-5 if back else y+4,132.4,8,5,2.6,.35)
    # Both separators drop straight in. Posts land on the full sheet or
    # the tray floor instead of relying on a narrow edge ledge. The lid
    # carries the last spacers, constraining lift in the closed case.
    for j,(lo,hi) in enumerate(((124,153.95),(154.75,184.45),(185.25,218.65))):
        g='Lid' if j==2 else 'Leaf'+str(j+1)
        if j<2:
            xy(g,'Drop-in harness shelf','trim',6.5,7.5,hi,301,115,.8,5)
        for x in (18,294):
            for y in (18,64.5,111):
                if x==294 and y==64.5:continue
                z=lo if j<2 else lo+.35
                a.cyl(g,'Self-stacking spacer','trim',x,y,z,4,hi-lo)
        for dx,dy in ((-42,0),(42,0),(0,-42),(0,42),(-58,0),(58,0)):
            z=lo if j<2 else lo+.35
            a.cyl(g,'Coil guide','blue',175+dx,64.5+dy,z,2.6,hi-lo)
    g='Lid'
    for n,c,z,h in [('Gasket witness','orange',208,2),('Lid rim','case',210,9)]:
        a.add(g,n,c,rounded(0,1,z,314,280,h,11).cut(rounded(3,3,z-1,308,276,h+2,8)))
    xy(g,'Transport lid','case',0,1,219,314,280,3,11)
    for x in (15,27,39,51,258,270,282,294):xy(g,'Protective ridge','trim',x,18,222,5,246,2,2)
    xy(g,'Equipment label','dark',69,84,222,176,114,1,9)
    xy(g,'Index stripe','orange',76,94,223,6,94,1,2)
    for x in (79,213):xy(g,'Flat strap anchor','metal',x,34,222,22,24,2,3)
    xy(g,'Webbing','ink',101,36,222,112,20,1.8,2)
