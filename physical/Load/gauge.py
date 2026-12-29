"""A4 scale reference for an unpowered optical comparison only."""
from drawing import *

def sheet():
    b=Book('Intake.pdf','148GFCI receiving overlay',297.,210.,'LD-G','Receiving')
    b.heading('148GFCI   /   intake and plug seat',
              'Look into the AC end along +X. In this view +Y runs left and +Z runs up. Refer dimensions to the right flange edge B and lower flange face A.',
              '1 : 1   /   A4 LANDSCAPE')
    x0=26.
    y0=94.
    f=lambda y,z:(x0+198.50-y,y0+z-4.30)
    center=31.80
    b.box(x0,y0,130.,55.,None,GREY,.17)
    b.line(x0,y0,x0+130.,y0,INK,.3)
    b.line(x0+130.,y0,x0+130.,y0+55.,INK,.3)
    b.tag(x0+65.,y0-3.,'A',d=2.6)
    b.tag(x0+132.6,y0+44.,'B',d=2.6)
    for y in (83.70,183.30):
        for z in (8.10,52.80):
            cx,cy=f(y,z)
            b.circle(cx,cy,1.675,None,GREY,.14)
            b.cross(cx,cy,1.20,GREY)
    xg,yg=f(158.5,14.95)
    b.box(xg,yg,68.,33.70,None,LINE,.15,3.8)
    for y,name in ((103.5,'J9301'),(147.5,'SPARE')):
        x,z=f(y,center)
        if y==103.5:
            b.circle(x,z,19.48,None,PETROL,.20)
            b.circle(x,z,19.98,None,RED,.12,[.6,.55])
            b.line(x+13.,z,x+31.,z,PETROL,.34)
            b.arrow(x+31.,z,180.,2.6)
            b.text(x+25.,z+1.45,'EXIT',6.4,'Bold',PETROL,'center')
        else:b.circle(x,z,19.48,None,GREY,.15,[1.,1.4])
        b.text(x,z+11.,name,7.6,'Bold',INK,'center')
        for dz,w in [(-6.35,8.1),(6.35,6.6)]:
            b.box(x-3.175-w/2,z+dz-1.2,w,2.4,None,INK,.22)
        b.box(x-4.35,z-12.,2.35,4.45,None,INK,.18)
        b.circle(x+8.7122,z,2.9,None,INK,.20)
        b.cross(x,z,2.4,INK)
    for z,k in [(37.8,'T'),(25.8,'R')]:
        x,w=f(125.5,z)
        b.box(x-4.,w-4.5,8.,9.,None,BLUE,.16,.9)
        b.text(x,w-.95,k,7.2,'Bold',BLUE,'center')
    q,w=f(180.3049,15.6256)
    b.text(q-1.45,w+1.35,'RC',6.5,'Bold',GREY,'right')
    for dz in (-1.25,1.25):b.circle(q,w+dz,.73,None,GREY,.12)
    for z in (28.,35.,42.):
        x,w=f(180.3049,z)
        b.circle(x,w,2.25,None,GREY,.12)
    for s in rows('Intake.csv'):
        if s['Port']!='Transfer':continue
        x,z=f(float(s['CapY2']),float(s['CapZ']))
        focus=s['Slit'] in ('A2','A8')
        b.box(x-1.25,z-1.25,10.50,2.50,None,RED if focus else INK,.18,1.25)
        if focus:b.text(x+4.,z-.62,s['Slit'],5.,'Bold',RED,'center')
    b.dim(x0,y0,x0+130.,y0,'130.00',y0-10.)
    b.dim(x0,y0,x0,y0+55.,'55.00',x0-7.5,True)
    b.dim(f(103.5,center)[0],y0+55.,x0+130.,y0+55.,'35.00',y0+61.)
    b.dim(f(147.5,center)[0],y0+55.,f(103.5,center)[0],y0+55.,'44.00',y0+61.)
    b.dim(x0+130.,y0,x0+130.,y0+27.50,'27.50',x0+138.,True,7.8)
    b.text(x0,y0+66.,'CONDITIONAL   /   282A FRAME + US VENT PATTERN',7.5,'Bold',RUST)
    b.text(174.,164.,'Inspection datums',12.,'Bold',DEEP)
    b.text(174.,156.,'FEATURE',7.6,'Bold',GREY)
    for x,t in [(237.,'FROM B'),(263.,'ABOVE A'),(282.,'SIZE')]:
        b.text(x,156.,t,7.5,'Bold',GREY,'right')
    for i,(label,y,z,w) in enumerate([
        ('Duplex transfer centre',35.,27.5,'Ø38.96'),
        ('Spare centre',79.,27.5,'closed'),
        ('TEST / RESET axis',57.,'33.5 / 21.5','8 × 9'),
        ('A1   lower row first cap',21.95,6.75,'Ø2.50'),
        ('A7   upper row first cap',21.72,48.25,'Ø2.50'),
        ('End cover fasteners',15.2,'3.8 / 48.5','Ø3.35'),
        ('Far pair of fasteners',114.8,'3.8 / 48.5','Ø3.35'),
        ('J402 paired centre',111.805,11.326,'2.50')]):
        py=149.8-i*6.45
        b.line(174.,py-2.1,282.,py-2.1,LINE,.10)
        b.text(174.,py,label,8.5,'Plain',INK)
        for x,t in [(237.,y),(263.,z),(282.,w)]:b.text(x,py,t,7.8,'Mono',DEEP,'right')
    b.paragraph(174.,95.,108.,'Each row uses six slots at 12.00 pitch. Cap centres are 8.00 apart. The far row edge is not a tooling datum.',8.9,4.1,colour=GREY)
    b.box(14.,56.,269.,19.,NOTE)
    b.text(18.,68.3,'PROJECTED MARGIN     +0.020 nominal     /     0.480 shortfall after a 0.50 trial stack',11.,'Bold',RED)
    b.text(18.,61.,'Solid green shows the smooth barrel. Dashed red includes the trial stack. A2 and A8 control. The Leviton STEP clears the thin slot faces by 3.233 in 3D.',9.1,'Plain',INK,limit=259.)
    b.text(14.,48.,'Calibration at 100% actual size',10.4,'Bold',DEEP)
    b.line(17.,33.,117.,33.,INK,.25)
    for j in range(11):
        h=4. if j in (0,5,10) else 2.
        b.line(17.+10.*j,33.-h,17.+10.*j,33.+h,INK,.20)
    b.text(67.,25.,'100.00 mm',8.5,'Mono',INK,'center')
    b.text(14.,17.,'Check 130 horizontal and 55 vertical independently.',8.4,'Plain',GREY)
    b.text(137.,48.,'Unpowered optical comparison only',10.4,'Bold',DEEP)
    y=b.paragraph(137.,41.,146.,'Register A and B to a calibrated scan of the unmodified 148GFCI. Confirm slot count, face projection, earth side, buttons and clocking with the received plug. Never insert a template. Use measured data for acceptance.',9.1,4.0)
    b.paragraph(137.,y-1.,146.,'See Inspection.md and Intake.csv. Require actual mated geometry and manufacturer acceptance of both vent paths. Keep over 150 at each end.',9.1,4.,'Bold',PETROL)
    b.end('Dimensions in mm   /   Compare on screen or a verified 1 : 1 print   /   No build authority')
    b.close()

if __name__=='__main__':sheet()
