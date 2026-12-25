"""Combine clock, CAN and both coded safety loops on one unpowered end cap."""
import sys,os
from dataclasses import replace
from pathlib import Path
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parents[1]/'boards/clock'))
os.chdir(D)
import capture,board,design

# Front plane x=10, local coordinates u=y-18 and v=72-z.
# The clock leads align with J1803.2/.3. Keep CAN on the opposite edge.
def cx(x):return x+3.3
def cy(y):return y+22
def sx(x):return 62.5-x
def sy(y):return y+1.5
def put(p,tx,ty,sch):
    x,y,r,a,c=p.mm
    if p.ref.startswith('J13'):a,c=x+4.6,y-4
    return replace(p,mm=(tx(x),ty(y),r,tx(a),ty(c)),sch=sch)

terms=[put(p,cx,cy,(192,84+19*i)) for i,p in enumerate(design.tail.parts)]
codes=[put(p,sx,sy,p.sch) for p in design.service.parts]
a=design.Article('Tail',(56,40),'H04    /    Operating cap with isolated clock termination',
    ('01    CAN termination','02    HEALTH code','03    DOCK and phase end'),
    ('J1806 pads 1 and 2 connect to J1803 cavities 2 and 3. Both clock supply contacts stay vacant.',
     'Only J107 S1, S2, S7, S8, S9 and S10 terminate here. No RUN bridge, power takeoff, earth or shared returns.',
     'Last cap only. Remove from shipping blanks. Use the unpowered CAN test point only with isolated instrumentation.'),
    codes+terms)
capture.articles=[a]
capture.capture()
# Use the existing two-layer board defaults and physical library bindings.
board.service=a
b=board.Board(a)
b.wire('CLK_A','J1806.1',(cx(6),cy(11.5)),(cx(6.3125),cy(11.8125)),'R1803.1',width=.4)
b.wire('CLK_B','J1806.2',(cx(6),cy(7.5)),(cx(6.3125),cy(7.1875)),'R1803.2',width=.4)
for i,(sig,y) in enumerate([('CANH',1),('CANL',-1)],1):
    b.wire(sig,f'J1301.{i}',(sx(13),sy(28+2*y)),(sx(13.73),sy(28+1.27*y)),f'TP1301.{i}',
           (sx(22),sy(28+1.27*y)),(sx(23.0425),sy(28+2.3125*y)),f'R1301.{i}',width=.45)
for code,yc,names in [(2,17,('HEALTH_F_B','HEALTH_R')),(3,6,('DOCK_F_B','DOCK_R'))]:
    for i,n in enumerate(names,1):
        y=1 if i==1 else -1
        b.wire(n,f'J130{code}.{i}',(sx(17),sy(yc+2*y)),(sx(18.0875),sy(yc+.9125*y)),
               f'R130{code}.{i}',width=.4)
for y,label,val,i in ((7.5,'DOCK','3k32',9),(18.5,'HEALTH','2k20',7),(29.5,'CAN','120R',1)):
    b.silk(24,y-1,label,1.1,.17)
    b.silk(24,y+1.4,val)
    b.silk(54.2,y+2,'S'+str(i))
    b.silk(54.2,y-2,'S'+str(i+1))
for y in (13,24):
    b.line((18,y),(54,y),width=.16)
b.line((17.5,3),(17.5,37),width=.2)
for t,x,y in [('TAIL',9,5),('H04',9,8),('CLOCK',9,18),('120R',9,21),('A2',3.5,33.5),('B3',3.5,29.5),('NO POWER    /    LAST ONLY',36,37)]:
    b.silk(x,y,t,1.0,.17)
b.save()
