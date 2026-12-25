"""L3 / 450 W compact case, all units mm. Holds isolated kit only."""
from base import *
from head import rounded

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
    for x in (3,306):
        for y in (26,119):b(g,'Side rail','trim',x,y,6,5,41,111,.8)
    for x in (3,300):
        b(g,'Head cushion','trim',x,192,6,11,60,111,.7)
    for x in (28,122,222):
        b(g,'Front stop','trim',x,3,6,50,3,111,.8)
        b(g,'Rear stop','trim',x,275,6,50,4,111,.8)
        b(g,'Lower divider','trim',x,180.25,6,50,1.5,111,.6)
    for x in (42,128,214):
        for y in (82,141):b(g,'Presentation support pad','seal',x,y,118,40,22,2,.6)
    b(g,'Supervisor pad','seal',66,195,118,56,58,2,.8)
    for x in (16,78,234,296):b(g,'Front stiffener','trim',x,0,14,2,1,174,.4)
    for x in (39,253):
        b(g,'Recessed latch','metal',x,0,178,22,1,39,.4)
        b(g,'Back hinge','trim',x,281,193,22,1,24,.4)
    b(g,'Case label','dark',99,0,80,116,1,38,.4)
    g='Tray'
    xy(g,'Lift out tray','trim',4,5,120,306,272,3,7)
    a.add(g,'Impact rim','dark',frame(4,5,123,306,272,88,7,2))
    b(g,'Interbay wall','case',6,123,123,302,2,87,.45)
    for y,d in ((7,115),(126,148)):b(g,'Tray liner','seal',8,y+2,123,298,d-4,1,.35)
    for y in (125,268):
        for x in (24,243):b(g,'Module restraint','trim',x,y,124,46,7,58,1.2)
    for k,z in enumerate((153.95,184.45)):
        xy('Leaf'+str(k+1),'Harness separator','trim',8,8,z,298,113,.6,4)
        for x in (6,305.8):b(g,'Separator ledge','trim',x,12,z-.8,2.2,102,.8)
    g='Lid'
    for n,c,z,h in [('Gasket witness','orange',208,2),('Lid rim','case',210,9)]:
        a.add(g,n,c,rounded(0,1,z,314,280,h,11).cut(rounded(3,3,z-1,308,276,h+2,8)))
    xy(g,'Transport lid','case',0,1,219,314,280,3,11)
    for x in (15,27,39,51,258,270,282,294):xy(g,'Protective ridge','trim',x,18,222,5,246,2,2)
    xy(g,'Equipment label','dark',69,84,222,176,114,1,9)
    xy(g,'Index stripe','orange',76,94,223,6,94,1,2)
    for x in (79,213):xy(g,'Flat strap anchor','metal',x,34,222,22,24,2,3)
    xy(g,'Webbing','ink',101,36,222,112,20,1.8,2)
