#!/usr/bin/python3
"""Measured vector assembly locator from the saved R0 PCB and review population."""
import pcbnew as k
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
for font in ('DejaVuSans','DejaVuSans-Bold'):
    pdfmetrics.registerFont(TTFont(font,'/usr/share/fonts/truetype/dejavu/'+font+'.ttf'))
from reportlab.lib.colors import HexColor
from reportlab.lib.units import mm
from reportlab.lib.pagesizes import A2
from pathlib import Path
import os,csv
D=Path(__file__).resolve().parent;os.chdir(D)
board=k.LoadBoard(str(D/'Supervisor.kicad_pcb'))
parts={r['Reference']:r for r in csv.DictReader(open('Parts.csv'))}
dims={r['model']:r for r in csv.DictReader(open('ModelIndex.csv'))}
c=Canvas('Locator.pdf',pagesize=A2,invariant=1)
c.setTitle('Supervisor R0    /    Offline review and assembly locator')
w,h=A2
ink='#123345';muted='#426379';teal='#027C78';amber='#B04416';gold='#F7C455';paper='#FFFFFF'
scale=4.5*mm
def rect(x,y,s,t,col):
    c.setFillColor(HexColor(col));c.rect(x,y,s,t,stroke=0,fill=1)
def text(x,y,st,size=11,col=ink,bold=False,mid=False):
    c.setFillColor(HexColor(col));c.setFont('DejaVuSans-Bold' if bold else 'DejaVuSans',size)
    (c.drawCentredString if mid else c.drawString)(x,y,st)
def point(x,y):return 16*mm+scale*x,h-54*mm-scale*y
def xy(v):return tuple(z-a for z,a in zip(k.ToMM(v),(100,50)))
def boardRect(x,y,s,t,col):rect(*point(x,y+t),s*scale,t*scale,col)
def circ(x,y,r,col):
    c.setFillColor(HexColor(col));c.circle(*point(x,y),r*scale,stroke=0,fill=1)
def banner(title,number):
    rect(16*mm,h-18*mm,w-32*mm,.7*mm,teal)
    text(16*mm,h-14*mm,'MODULAR UPS    /    CENTRAL CONTROLLER     •     R0',14,teal,True)
    text(323*mm,h-14*mm,'DESIGN HOLD     /    '+str(number)+' OF 2',13,amber,True)
    text(16*mm,h-33*mm,title,31,ink,True)
    text(16*mm,h-42*mm,'KiCad front view     /     Local millimetres     /     4.5:1 on A2     /     Cabinet X = -10 - u, Y = 45 + v     /     Pin 1 marked in amber',14,muted)
    text(16*mm,19*mm,'OFFLINE REVIEW ONLY     •     KEEP ALL TEN LINKS OPEN     •     NO ORDER, ASSEMBLY, PROGRAMMING OR ENERGIZATION',14,amber,True)
    text(16*mm,12*mm,'Positions from Supervisor.kicad_pcb. Envelope outlines and unqualified estimates only. Refer to Parts.csv and Pins.csv for exact identities.',11,muted)
def sidebar(y,title,lines,col=teal):
    x=305*mm
    text(x,h-y*mm,title,16,col,True)
    rect(x,h-(y+2.4)*mm,96*mm,.38*mm,col)
    for i,line in enumerate(lines):text(x,h-(y+9+6*i)*mm,line,10.6,ink)
def base():
    boardRect(0,0,60,112,'#E8EFF2')
    for x,y,s,t in [(0,11,60,5),(0,80.5,60,5),(20,0,2,11),(38,0,2,11)]:boardRect(x,y,s,t,'#C4DAD9')
    for u in range(0,61,10):text(*point(u,-.8),str(u),9,muted,mid=True)
    for v in range(0,111,10):text(*point(-1.5,v),str(v),9,muted,mid=True)
    for x in [3,57]:
        for y in [3,109]:circ(x,y,2.6,'#D1DFE3');circ(x,y,1.2,paper)
for page in [1,2]:
    banner('Assembly locator and open links' if page==1 else 'Wire ports and first-layer routing',page);base()
    if page==2:
        for t in board.GetTracks():
            if isinstance(t,k.PCB_VIA):continue
            if t.GetLayer()!=k.F_Cu:continue
            c.setLineWidth(k.ToMM(t.GetWidth())*scale)
            c.setStrokeColor(HexColor('#8EA8AB'));c.line(*point(*xy(t.GetStart())),*point(*xy(t.GetEnd())))
        for v in board.GetTracks():
            if isinstance(v,k.PCB_VIA):
                circ(*xy(v.GetPosition()),.225,muted);circ(*xy(v.GetPosition()),.1,paper)
    ports=[]
    for fp in board.GetFootprints():
        r=fp.GetReference();p=parts[r];slug=p['Footprint'].split(':')[1]
        if r[0]=='H':continue
        x,y=xy(fp.GetPosition())
        angle=fp.GetOrientationDegrees()
        for pad in fp.Pads():
            a,b=xy(pad.GetPosition());u,v=k.ToMM(pad.GetSize())
            if pad.GetOrientationDegrees()%180:u,v=v,u
            boardRect(a-u/2,b-v/2,u,v,gold if pad.GetNumber()=='1' else '#B3C6D1')
        if r[0]=='J':
            ports.append((x,y,r))
            c.saveState();c.translate(*point(x,y));c.rotate(angle)
            rect(-9,-3,18,6,teal);text(0,-1.9,r,5.4,paper,True,True);c.restoreState()
        elif page==1:
            a,b=float(dims[slug]['width']),float(dims[slug]['depth'])
            col=amber if p['Compact']=='DNP' else ink if r[0] in 'UX' else muted
            c.saveState();c.translate(*point(x,y));c.rotate(angle)
            rect(-a*scale/2,-b*scale/2,a*scale,b*scale,col)
            size=min(8,a*scale/3.5)
            text(0,-.32*size,r,size,paper,True,True)
            if p['Compact']=='DNP':
                c.setStrokeColor(HexColor(amber));c.setLineWidth(1.5);c.ellipse(-1.45*scale,-.75*scale,1.45*scale,.75*scale)
            c.restoreState()
    if page==1:
        sidebar(61,'01    Population',['191 fitted components, 23 integral PCB features,','10 omitted links. One common inhibited board.','The IC pin-1 feature must agree','with its datasheet. Verify against the pad map.'])
        sidebar(112,'02    Mechanical fit',['60 x 112 x 1.6 mm laminate. Front faces +Z.','Four 2.4 mm NPTH at (3,3), (57,3), (3,109),','(57,109). Keep 2.6 mm clear around each axis.','With lid removed, also remove the top actuator','and key witness before reaching the first M2.'])
        sidebar(171,'03    Open-link inspection',['Carrier A and B         R2627, R2628','DC release              R3120, R3220','AC permit               R3121, R3221','Dump and feed        R3122, R3123','Precharge and main R3222, R3223','In the separate Field study R5016 stays open.'],amber)
        sidebar(239,'04    Cold service',['J2201 is a six-position, 1.8 mm pogo row.','Use target-side voltage sense only. No sourced','power or return from an unisolated host.','Panel, service and SWD grounds are HEAD_RET.','J2101 and J2105 use BUS_RET.'])
        sidebar(301,'05    Boundaries',['Top islands in this view, left to right','RUN A, AUX_R CAN and RUN B.','The lower strip is the BUS_RET metering island.','Shaded bands show copper exclusions.','The high-current trunk remains off this board.'])
        sidebar(362,'06    Identity checks',['See Parts.csv for placements and exact MPNs.','Do not substitute package suffixes or populate','the amber links. Compare against the netlist,','the five return domains and the actual fixture.'])
    else:
        sidebar(61,'Copper stack',['L1    F.Cu     pads and signal escapes','L2    In1       five return islands','L3    In2       signal routing','L4    In3       signal routing','L5    In4       five supply islands','L6    B.Cu    signal routing','Only L1 routes and through-vias shown here.'])
        labels=dict(zip('J2607 J2209 J2608 J2204 J2205 J2201 J3101 J3102 J3111 J3112 J2208 J2601 J2401 J2101 J2105 J2120 J2121 J2122 J2104'.split(),
            ['RUN A','CAN FD','RUN B','Controller 5 V','ClockHead logic','SWD pogo','Stop chain A','Stop chain B','Actuation A','Actuation B','Display and keys','Manual and contact proofs','Limit codec','Meter bias','Trip repeater','Collector Kelvin','Load Kelvin','Run feed Kelvin','Two voltage taps']))
        sidebar(130,'Ports     /     KiCad u, v in mm',[f'{r:7}  {x:5.1f}, {y:5.1f}     '+labels[r] for x,y,r in sorted(ports,key=lambda t:(t[1],t[0]))])
        sidebar(274,'Contact orientation',['All positions use the front view. Count from the','rectangular pad, with 1.8 mm between centers.','Lead lands have no drill and no paste opening.','Retain the wire above the joint before bending.','No solder-only structural restraint is credited.'])
        sidebar(340,'Reference files',['Ports.csv gives every housing-relative terminal.','Access.csv records lid state and pilot checks.','Mating.csv gives the external contact roles.','Hold for manufacturing review.'])
    c.showPage()
c.save()
