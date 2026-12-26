"""Generate the K01 assembly book from exported views and checked data."""
from pathlib import Path
import csv,math
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.pagesizes import A3,landscape
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import simpleSplit,ImageReader
D=Path(__file__).resolve().parent;T=D.parent/'studies/kit-tolerances'
def rows(p):
    with open(p) as f:return list(csv.DictReader(f))
for alias,name in [('Normal','DejaVuSans'),('Bold','DejaVuSans-Bold'),('Mono','DejaVuSansMono')]:
    pdfmetrics.registerFont(TTFont(alias,'/usr/share/fonts/truetype/dejavu/'+name+'.ttf'))
W,H=landscape(A3)
ink='16344A';gray='476172';jade='00796F';alert='AC4816';fog='EDF3F4';pale='CBDDDD';white='FFFFFF'
c=Canvas(str(D/'Assembly.pdf'),pagesize=(W,H),pageCompression=1,invariant=1)
c.setTitle('K01   /   Mechanical integration and cold pack rehearsal')
c.setAuthor('Modular UPS')
def txt(x,y,s,size=12,col=ink,font='Normal',anchor='left'):
    c.setFillColor(HexColor('#'+col));c.setFont(font,size)
    {'left':c.drawString,'right':c.drawRightString,'center':c.drawCentredString}[anchor](x,y,s)
def area(x,y,w,h,col):
    c.setFillColor(HexColor('#'+col));c.rect(x,y,w,h,stroke=0,fill=1)
def text(x,y,s,w,size=13,col=gray,leading=19,font='Normal'):
    for t in simpleSplit(s,font,size,w):
        txt(x,y,t,size,col,font);y-=leading
    return y
def photo(v,x,y,w,h):
    p=D/'views'/(v+'.png');a,b=ImageReader(str(p)).getSize();r=min(w/a,h/b)
    c.drawImage(str(p),x+(w-a*r)/2,y+(h-b*r)/2,a*r,b*r)
def page(n,ch,t,sub):
    if n>1:c.showPage()
    k='folio%d'%n;c.bookmarkPage(k);c.addOutlineEntry('%02d   '%n+t,k)
    area(0,H-5,W,5,jade)
    txt(40,H-36,'K01    /    MODULAR UPS     •     '+ch.upper(),11,jade,'Bold')
    txt(W-40,H-36,'OFFLINE REVIEW     /     SHEET %02d'%n,11,gray,'Bold','right')
    txt(40,H-78,t,27,ink,'Bold');txt(40,H-103,sub,13,gray)
    area(40,52,W-80,1,pale)
    txt(40,28,'ENGINEERING HOLD     /     NO ORDER, FABRICATION, ASSEMBLY OR ENERGIZATION',10,alert,'Bold')
    txt(W-40,28,'DIMENSIONS IN mm     /     VIEWS NOT TO SCALE',10,gray,'Bold','right')
def call(x,y,title,content,w=416,hot=False):
    area(x,y-7,3,23,alert if hot else jade)
    txt(x+13,y,title,15,alert if hot else ink,'Bold')
    return text(x+13,y-25,content,w-17)
def rail(items,top=685,x=734,w=410):
    y=top
    for it in items:y=call(x,y,*it[:2],w,*it[2:])-25
    assert y>30,y
page(1,'Three sources and 450 W','Cold assembly review','The represented kit closes at 19.835 L. The complete electrical installation remains open.')
photo('Row',40,265,W-80,442)
for i,(heading,body) in enumerate([
 ('10 designed board copies','Three identical two-board stations, three controller boards and one coded tail. H23 is an unresolved support.'),
 ('3,459 occurrences per pose','92 FreeCAD decks and 9,801 solids. Both poses include the case, guards, three lead sets and all six clamps.'),
 ('35% allowance still fails','57 protective and control envelopes remain outside the tested pockets. The enlarged mixed layout occupies 22.048 L.')]):
    call(40+378*i,204,heading,body,346,i==2)
txt(40,79,'Read ECN.csv with the M01 drawings. Every step here is a computer rehearsal with absent energy and no batteries.',12,gray,'Bold')
page(2,'01   /   Segregation','From the outside in','The lid, latches and guards stay in the CAD count even when hidden to reveal the upper layer.')
for i,(im,title,s) in enumerate([
 ('Case','Closed envelope','314 × 282 × 224. The gauge includes strap, anchors, clips and legends. The two-sided lid clip mechanisms still need vendor geometry.'),
 ('Open','Upper tray','One cold inverter carrier on four feet. Three pairs of clamps occupy separate trays in front. Only the upper pair is exposed.')]):
    x=40+563*i;photo(im,x,236,545,475);call(x,192,title,s,530)
page(3,'02   /   Vertical extraction','Lift in the checked order','Cold rehearsal only. Nothing is connected to a battery or load. Each layer lifts with support at its edges.')
photo('Layers',40,75,572,640)
rail([('01    Remove the transport clips','Free C09 and C10 before raising the lid with its upper spacers. The clip release motion itself is unresolved.'),
      ('02    Lift three harnesses separately','Third pair first, then Leaf2, second pair, Leaf1 and first pair. Support both jaws and the connector. Do not pull on a cable.'),
      ('03    Release the carrier','Clear all four P09 and P10 keeper pairs. Lift the dry carrier with G08. Lift the empty tray by both long edges.'),
      ('04    Lift the lower modules','Lift the controller with CoverB and its port guard. Support the three-station row and tail as one piece. Keep CoverA and all three J101 guards in place.'),
      ('Stop on resistance','Quarantine a snag, damaged cover, loose foot or disturbed seal. Never use the strap, sockets, latches or fins to bear the load.',True)],x=635,w=515)
page(4,'03   /   Bottom tier','Seat the modules on independent supports','Coordinates are measured from the closed case minimum. Use the ECN in place of historical socket and end-cap locations.')
photo('Lower',39,127,656,580)
rail([('Three station origins','X = 24, 110, 196 at Y6 Z6. CoverA occupies the left end. The coded tail begins at X282. Keep the J101 guards toward the front wall.'),
      ('Controller behind the row','Rotate +90° about Z. Translate to (299, 262, 6). Fit dry CoverB. The two rear foot collars at the left start at X38, 6 mm beyond the L32 position.'),
      ('Tray supports at Z120','C14 minima at X3 with Y42 and 195, then X304 with Y176 and 229. The rejected forward right ledge trapped the tail on lift.'),
      ('Load proof is outstanding','Measure sag at the most heavily loaded corner. Verify no contact with fins, intake grille, shutter or vents under tilt and handling.',True)])
page(5,'04   /   Station','Exactly two board levels','The cutaway removes frame, ventilation and dock structures. The full installed model retains them.')
photo('Station',40,84,645,625)
rail([('Upper    /    Power R1','Front copper at Z90.50, working face up. The opposite face is Z88.90. Fit S22 beneath the board. Four S26 pads meet heat-producing tabs.'),
      ('Lower    /    Control R1','Front copper at Z14, face down. Reverse at Z15.60. Relocate only the rear left S21 to (6, 114.2, 9). Gauge J7401 through J7403 before covering.'),
      ('Hidden-inspection sequence','Gauge and attach J7403 and J7404 before W01 M06. Check TP8401 and TP8402 before W01 A01. Inspect pickup towers before fitting base and dock.'),
      ('Electrical space deficit','The station still lacks a supported implementation of several protection functions. Reserve solids and visible copper carry no current or insulation rating.',True)])
page(6,'05   /   Head and far end','One controller, one coded termination','The supervisor, front-entry clock and AUX carrier belong in the head. Only the tail carries the far-end codes.')
for i,(im,title,s) in enumerate([
    ('Control','Head    /    X −80 to 0 face datums','Keep the front ClockHead and Supervisor R0. Exchange only the 75 W reservation for the S05 carrier, bridge, film and four lead envelopes. H23 remains a notched bank support study.'),
    ('Tail','Tail    /    X258 datum','T01 opens toward +X. The view omits T02. Check J107 blind power wells, six signal positions, J1803 clock pair and the board on its four seats. Plain transit guards contain no board or termination.')]):
    x=40+563*i;photo(im,x,271,543,440);call(x,232,title,s,530)
page(7,'06   /   Deployed geometry','Lead reach in the isolated pose','The case is parked separately at X−740 in the native assembly. The image shows the bench subset.')
photo('Deployed',40,76,642,640)
rail([('Cold row','Keep all feet on a common plane. Seat the dry 450 W carrier at X−80. No weight goes through the interface. Slide the controller and first station into alignment before engaging the pilots.'),
      ('Jaw axis    /    nominal ends','P and N jacket targets are 470.643 and 487.564 mm. The six end locations are tabulated in Reach.csv at both cut limits and nominal length.'),
      ('Bend screen','Minimum sampled packed radius is 25.679 mm against a 25 mm trial limit. Deployed minimum is 84.529 mm at the tested extremes. Each exit needs real strain and pull checks.'),
      ('Jaw flex fails','At 19° per arm, the 25 mm post surrogate clears by 1.158 mm nominally. A 6.474 mm flex length change has no qualified take-up path. No battery fit claim.',True)])
page(8,'07   /   Separate calculations','What fits inside 20 litres','The cells below show loose, unconnected component studies. The added guard is a percentage of component volume.')
def packing_map(name,x,y,zoom,mode):
    # Project silhouettes by controlling cell origin. Uppermost shapes are drawn last.
    area(x,y,314*zoom,282*zoom,fog)
    boxes=rows(T/(name+'.csv'));zkey='z0' if name=='Shelf' else 'z'
    for p in sorted(boxes,key=lambda q:float(q[zkey])):
        if name=='Shelf':fields='x0 y0 dx dy';k=p['cell']
        else:fields='x y width depth';k=p['owner']
        xx,yy,w,h=[float(p[q]) for q in fields.split()]
        col=dict(Head='007B86',AC='E1823A',S1='274B64',S2='3473A6',S3='09AFA4')[k]
        area(x+xx*zoom,y+yy*zoom,max(.1,w*zoom-.25),max(.1,h*zoom-.25),col)
for i,(n,a,b) in enumerate([
 ('Best','5%    /    19.835 L','Largest successful tested guard. 1,964 bodies in 97 available spaces, including explicitly replaced reservations.'),
 ('Mixed','35%    /    22.048 L','A new tray adds 25 mm. Some components occupy space near the coiled leads or above the inverter.'),
 ('Shelf','35%    /    24.882 L','Five separate cells with a 50 mm clear height. This option adds 57 mm including shell and setbacks.')]):
    x=40+375*i;packing_map(n,x,374,1.075,0);call(x,334,a,b,342,i>0)
for i,(desc,col) in enumerate([('STATION 1','274B64'),('STATION 2','3473A6'),('STATION 3','09AFA4'),('HEAD','007B86'),('AC','E1823A')]):
    x=40+150*i;area(x,186,13,13,col);txt(x+21,187,desc,10,gray,'Bold')
text(40,145,'Plan views combine multiple elevations. A visible overlap in projection can represent two different heights. The CAD checks compare all expanded rectangles in three dimensions. None of these layouts defines a supported, wired or cooled installation.',1082,13,gray)
page(9,'08   /   Hold points','Positive nominal space does not release the kit','All margins use arithmetic corner cases. A new joint, body size, boot or support requires a fresh model, stack and path check.')
checks=rows(T/'Stacks.csv')
targets=['Source or head foot in pocket','Head sliding shutter to source projection','Inverter shield to rim','Case guide clearance','A02 engaged vs one diameter trial','Hinge flex take-up','D17 low squeeze','S26 upper squeeze']
for i,h in enumerate(['CHECK','AVAILABLE','DEMAND','MARGIN','UNITS']):
    txt([55,620,756,884,955][i],687,h,11,jade,'Bold','left' if i in (0,4) else 'right')
for j,name in enumerate(targets):
    q=next(t for t in checks if t['feature']==name);y=645-38*j
    if j%2==0:area(40,y-12,1110,37,fog)
    for i,h in enumerate([name,*['%.3f'%float(q[k]) for k in ('available','demand','margin')],q['unit']]):
        txt([55,620,756,884,955][i],y,h,13,alert if i==3 else ink,'Bold' if i==3 else 'Normal','left' if i in (0,4) else 'right')
call(40,300,'Outer stack rejects at 20.069 L','314.8 × 282.9 × 225.35 at the independent limits. An imposed 314.6 × 282.6 × 224.6 loaded gauge would leave only 31.7 mL of margin. No measured sample exists.',520,True)
call(620,300,'Quarantine the affected set','Record serials, pose, gauges, temperature and observed defects. Protect the isolated faces and segregate the full set. A damaged or jammed assembly needs independent review before further handling.',512,True)
text(40,127,'Trace the decisions in ECN.csv, studies/kit-tolerances/Stacks.csv, manufacturing/mechanical/Inspection.csv and manufacturing/kit-hardware/Drawings.pdf. The 1,500 W expansion has a separate envelope and is excluded from every compact count.',1080,13,gray)
c.save()
