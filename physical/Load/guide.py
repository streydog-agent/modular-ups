"""A3 shop and handling reference. Vector dimensions, illustrations from CAD."""
from drawing import *
from reportlab.lib.utils import ImageReader

TONE='#176F7A'
PALE='#EFF4F7'
FILL='#C5DFDF'
VIOLET='#705096'
AUB='#8C4920'
LINE2='#8CABC0'
ABOUT='mm   /   S01 axes   /   Dimension values govern   /   Views are CAD illustrations   /   See Manufacture.md and Hardware.md'
STOCK=rows('ControlStock.csv')
PE=rows('Bond.csv')[0]
RUN=rows('ControlRuns.csv')
LANDS=rows('../Case/Lands.csv')


def fig(b,key,x,y,w,marks=()):
    source=ImageReader(str(HERE/'Views'/(key+'.jpg')))
    width,height=source.getSize()
    he=w*height/width
    b.doc.drawImage(source,x,y,w,he)
    b.box(x,y,w,he,None,LINE,.2)
    def pos(u,v):
        return x+u*w/800.,y+he-v*w/800.
    for n,u,v,a,c in marks:
        p,q=pos(u,v),pos(a,c)
        b.line(*p,*q,WHITE,1.1)
        b.line(*p,*q,DEEP,.42)
        b.circle(*p,.72,DEEP,WHITE,.4)
        b.circle(*q,4.45,WHITE)
        b.tag(*q,n,TONE,4.,10)
    return he


def item(b,x,y,w,i,title,copy,h=22):
    if i:
        b.tag(x+4,y+1,i,TONE,4.,10)
        x+=11
        w-=11
    b.text(x,y,title,11.5,'Bold',DEEP,limit=w)
    v=b.paragraph(x,y-6.,w,copy,10.5,5.,'Plain',INK)
    assert v>=y-h-.05,(title,v,y-h)
    return v


def bar(b,x,y,w,t):
    b.box(x,y-2.4,w,8.5,DEEP)
    b.text(x+3,y,t,9.4,'Bold',WHITE,limit=w-6)


def cover(b):
    b.heading('Travel and bench positions',
       'NTS-450-148GFCI   /   Exact suffix receiving inspection required   /   Isolated and discharged assemblies only   /   No setup with batteries or loads connected.',
       'A3   /   ORIENTATION')
    bar(b,14,251.,188,'A     PACKED     /     INV GUARD FITTED')
    bar(b,212,251.,194,'B     EXTENDED     /     S01 OMITTED FOR CLARITY')
    fig(b,'Packed',14,121.,188,[(1,414,115,335,92),(2,145,373,40,263),(3,598,280,685,356)])
    fig(b,'Extended',212,131.,194,[(4,300,344,370,381),(5,320,177,242,165),(6,444,120,425,56)])
    for j,(t,c) in enumerate([
        ('Support both frames','Four arms capture the appliance by its existing feet. The dock rests separately. Use the case webs to support both frames. Keep load off the roof, switches and leads.'),
        ('Leave factory outputs clear','The two outlets, TEST and RESET stay on the appliance. The header leads curl behind the backstop. Keep the remote pair in its narrow rear guide.'),
        ('Protect the front controls','The red stop stays accessible beside the green cover over F2101. Neither stop nor fuse isolates every source. Do not release the stop or remove the panel in the field.')]):
        item(b,14,111.-25*j,188,j+1,t,c)
    for j,(t,c) in enumerate([
        ('Set down before moving the bed','Support the dock and slide the bed left by 196, parallel to X. The short protective jumper stays on the bed. Never pull by a wire or lift the assembly by the OEM strap.'),
        ('Pay out the two power bends','The nested 10 AWG bends move 98 to the left. Keep the jacket lanes above the appliance. Stop at any snag or rotation of a terminal.'),
        ('Protect the two remote conductors','The violet and white runs have their own reversals. Confirm free travel in both directions. Refit the guards before bringing the bed back into its packed position.')]):
        item(b,212,111.-25*j,194,j+4,t,c)
    b.line(14,40,406,40,LINE)
    b.text(14,31.,'BED MOTION',9.2,'Bold',PETROL)
    b.text(14,23.,'Local origin at S01',9.5,'Plain',GREY)
    def xx(v):return 383.+.58*v
    for p,q,y,col,t in [(-502.75,-292.75,20,DEEP,'Extended case  210'),
                        (-306.75,-96.75,30,BLUE,'Parked case  210'),(-93.3,0.,25,PETROL,'Dock datum')]:
        b.box(xx(p),y,xx(q)-xx(p),6,col)
        b.text((xx(q)+xx(p))/2,y+1.75,t,8.5,'Bold',WHITE,'center')
    b.dim(xx(-502.75),26,xx(-306.75),26,'196',32)
    b.line(xx(0.),16,xx(0.),37,RUST,.35)
    b.text(xx(0)+2,26,'X0',9,'Mono',RUST)
    b.end(ABOUT)


def registration(b):
    b.heading('Case registration and bearing planes',
      'Plan   /   +Y up this sheet   /   Appliance and dock land independently   /   Dimensions include finish and fitted skids.',
      'A3   /   PACKED')
    s=.91
    def u(v):return 28+(v+332.)*s
    def v(q):return 118+(q-59.)*s
    def rect(a,c,w,d,bg,line=DEEP,r=0):
        b.box(u(a),v(c),w*s,d*s,bg,line,.24,r*s)
    rect(-332,59,343.70,141.50,None,GREY)
    rect(-312,67,217.8,133,PALE,LINE2,2.4)
    rect(-92.5,61,78.50,124,PALE,LINE2)
    rect(-306.75,78.50,210,110,WHITE,BLUE)
    rect(-92.50,61,31.,124,WHITE,BLUE)
    b.line(u(-61.5),v(61.),u(-61.5),v(185.),BLUE,.6)
    b.line(u(0.),v(59.),u(0.),v(200.50),RED,.36)
    b.text(u(0)+3.4,v(92.),'X0   /   S01',9,'Bold',RED,'left',90)
    active=[p for p in LANDS if p['Owner'] in ('LoadOEM','LoadAdapter')]
    for p in active:
        if p['Contact']=='Upper':continue
        a,c,w,h=[float(p[k]) for k in ('LocalX','LocalY','SizeX','SizeY')]
        rect(a-w/2,c-h/2,w,h,FILL,TONE)
    for i in range(1,5):
        a=-261.75 if i<=2 else -141.75
        c=73.30 if i%2 else 193.70
        part=next(p for p in active if p['Ref']=='OEM'+str(i))
        b.line(u(a),v(c),u(float(part['LocalX'])),v(float(part['LocalY'])),LINE2,1.5)
        b.circle(u(a),v(c),2.5,WHITE,BLUE,.32)
        b.cross(u(a),v(c),3.5,BLUE)
    for p in active:
        if p['Contact']!='Upper':continue
        a,c,w,h=[float(p[k]) for k in ('LocalX','LocalY','SizeX','SizeY')]
        rect(a-w/2,c-h/2,w,h,None,DEEP)
        if p['PinSeat']=='Round':b.circle(u(a),v(c),s*2.10,WHITE,DEEP,.30)
        if p['PinSeat']=='Slot':
            ang=radians(float(p['SlotAngle_deg']))
            for pen,col in [(4.2,DEEP),(3.6,WHITE)]:
                da,dc=.7*cos(ang),.7*sin(ang)
                b.line(u(a-da),v(c-dc),u(a+da),v(c+dc),col,pen*s)
        b.cross(u(a),v(c),2.3,RED)
        txt=p['Ref'][0]+p['Ref'][-1]
        b.tag(u(a)+(11. if a<-100. else -15.),v(c),txt,DEEP,4,8.5)
    b.text(u(-200),v(132.),'Unmodified appliance',12,'Bold',BLUE,'center')
    b.text(u(-200),v(125.),'LD-60   /   217.80 × 133.00',10,'Mono',GREY,'center')
    for cy,key in ((105.5,'1'),(163.5,'2')):
        b.text(u(-197),v(cy)-1,'Skid '+key+'    /    157 × 9.5    /    X-202  Y'+val(cy),9,'Bold',PETROL,'center')
    b.dim(u(-332.),v(200.50),u(11.70),v(200.50),'343.70   /   reserved',256.)
    b.dim(u(-332.),v(59.),u(-332),v(200.50),'141.50',18.5,True)
    b.dim(u(-261.75),v(73.30),u(-141.75),v(73.30),'120.00',110.)
    b.dim(u(-141.75),v(73.30),u(-141.75),v(193.70),'120.40',u(-130),True)
    b.text(355.,243.,'CONTACTS',9.2,'Bold',PETROL)
    b.box(355.,229.,10.,6.,None,DEEP,.32)
    b.text(369.,230.,'Upper',10,'Plain')
    b.box(355.,217.,10.,6.,FILL,TONE,.32)
    b.text(369.,218.,'Floor',10,'Plain')
    b.paragraph(355.,205.,50.,'Upper Z86.50. Floor Z0.50. Aim 86.00 ±0.10 after normal preload.',10.1,5.)
    b.paragraph(355.,171.,50.,'Blind seat Ø4.20 × 3.50 deep. Slot 4.20 × 5.60 with R2.10 ends. Read angle from +X toward +Y.',10.1,5.)
    b.paragraph(355.,141.,50.,'M5 axes offset 0.70 outward from the nominal 119 slot pitch.',10.1,5.)
    b.paragraph(355.,115.,50.,'Clear all pin tips.',10.1,5.,'Bold',RED)
    bar(b,14,96,190,'OEM     /     SHOE CENTRES AND UPPER LAND SIZE')
    bar(b,212,96,194,'DOCK     /     UPPER CENTRES ALSO REGISTER THE SOLES')
    for x,key in ((14,'OEM'),(212,'Dock')):
        for dx,t in ((2,'ID'),(21,'X'),(49,'Y'),(77,'UPPER'),(109,'SEAT'),(148,'SOLE')):
            b.text(x+dx,86,t,8.8,'Bold',GREY)
        for j in range(4):
            p=next(q for q in active if q['Ref']==key+str(j+1))
            short=p['Ref'][0]+str(j+1)
            seat=p['PinSeat']
            if seat=='Slot':seat+=' '+val(p['SlotAngle_deg'])+'°'
            floor=['19 × 19','19 × 19','5.5 × 7','8 × 8'][j] if x>20 else 'See skids'
            for dx,t in zip((2,21,49,77,109,148),(short,p['LocalX'],p['LocalY'],val(p['SizeX'])+' × '+val(p['SizeY']),seat,floor)):
                b.text(x+dx,78-8.2*j,t,9.8,'Mono')
            b.line(x,75-8.2*j,x+190,75-8.2*j,LINE,.13)
    def target(ref):
        p=next(q for q in active if q['Ref']==ref)
        return val(p['Preload_N'])+' N ('+val(p['Min_N'])+'–'+val(p['Max_N'])+')'
    b.paragraph(14,40.,188,'Upper force '+target('OEM1')+' per shoe. Two skids at '+target('Skid1')+' each. Verify slot, clamp and shear. Keep the handle and wires clear of loads.',10.5,5.2)
    b.paragraph(212,40.,194,'Dock target '+target('Dock1')+' each. Confirm measured stiffness and trim on the completed housing. The optional 100 N sensitivity on Base2 exceeds the elastic screen.',10.5,5.2)
    b.end('mm   /   Pressure footprints in Case/Lands.csv   /   Case transform in Pack.md   /   Local pressure review in Sole.csv')


def latch(b):
    b.heading('Transfer the keyed guard',
       'Cold position, before transfer   /   Keep the bracket hardware captive   /   Eye protection and verified isolation required for any future bench trial.',
       'A3   /   JOINT')
    fig(b,'Latch',14.,78.,218.,[(1,270,170,154,71),(2,557,140,674,80),(3,452,432,382,363),
          (4,471,546,531,615),(5,537,301,464,222),(6,627,271,726,232)])
    for j,(t,c) in enumerate([
        ('Lift INVlock intact','Release both captive M3 screws with the 2 AF short leg. Lift the plate and downward key straight up by 37. Leave the two permanent M4 screws untouched.'),
        ('Identify the rear bridges','Lift the other bridges. Set aside the long Aguardrear from S01 for the back of the dock joint. Reserve the short INVrear and Aguardlock for the detached guards.'),
        ('Withdraw the guard','Use the release where fitted. Draw INVguard with its arm and 28 mm blade straight along +X at least 35 before tilting. Leave LD-03 in place. Draw Aguard from S01 along -X.'),
        ('Move the complete seat arm','On the detached pair, use the long 2 AF leg from -X. Back off both captive screws in LD-02. Move the arm to S01 and seat it at Y145, Z11 and 27. Check alignment.'),
        ('Mate by the guides','Set both frames down. Present S01 straight to the dock. Check equal gaps, shutters and latch. Never use a bridge screw to pull the rails together. Stop if resistance rises.'),
        ('Protect the target face','Keep J9191 and J9192 isolated. Refit INVlock with its vertical key, then Aguardrear. Join and stow the guards. Verify complete retention. Reverse to pack.')]):
        item(b,244,252.-38.8*j,162,j+1,t,c,35)
    bar(b,14,67,218,'SECTION THROUGH LD-02     /     Z11 AND Z27     /     Y145')
    x=lambda u:112.+6.36*u
    y=lambda v:40.+6.36*v
    for a in (-1,1):
        def half(points,col=FILL):
            polygon(b,[(x(u),y(a*v)) for u,v in points],col)
        half([(-12.75,1.90),(-5.60,1.90),(-5.60,3.25),(-12.75,3.25)])
        half([(-2.5,3.325),(-.825,1.65),(1.,1.65),(1.,3.5),(-2.50,3.5)],PALE)
        half([(1.,1.50),(5.,1.50),(5.,3.50),(1.,3.50)],LINE2)
    polygon(b,[(x(u),y(v)) for u,v in [(-2.375,3),(-2.175,3),(-.675,1.5),
             (3.625,1.5),(3.625,-1.5),(-.675,-1.5),(-2.175,-3),(-2.375,-3),
             (-2.375,-1),(-1.185,-1),(-1.185,1),(-2.375,1)]],WHITE)
    b.line(x(-13.4),40,x(5.5),40,GREY,.16,[3,1])
    b.box(x(-9.4)-5.,38.1,10.,3.8,WHITE)
    b.text(x(-9.4),38.8,'2 AF',9.5,'Mono',PETROL,'center')
    b.dim(x(-12.75),y(1.90),x(-5.60),y(1.90),'7.15',y(.8))
    b.text(x(-9.15),y(-1.2),'Bore Ø3.80',8.8,'Mono',PETROL,'center')
    b.text(158,56,'Captive M3 × 6',10.8,'Bold',DEEP)
    b.paragraph(158,49.7,73.,'The keeper stops retraction at X-5.60. Tip X0.40 clears X1 by 0.60. Check both releases. The parked carrier is shown in blue.',9.6,4.8)
    b.end(ABOUT)


def bench(b):
    b.heading('Wire and install the dock',
       'Sectioned assembly on the left   /   Carrier exploded on the right   /   Complete all hot work on the bare steel first.',
       'A3   /   SHOP')
    fig(b,'Wiring',14,101,200,[(1,364,422,480,477),(2,209,402,105,349),(3,443,322,433,218),(4,586,218,535,116)])
    fig(b,'Board',223,97,175,[(5,235,320,106,243),(6,475,481,552,405),(7,696,110,743,183)])
    for x,w,data in [(14,200,[
        (1,'Switch cassette','Prewire both Omron bodies. Lower S90007 at +4.40 X, +3.50 Y. Undo Y offset first and seat the pilots. Fit S90008 and LD-05 on top.'),
        (2,'Operator and fuse','Fit the collar and switch separately. Lower the NC contact 22 behind its final position before clipping forward. Bring the cured FEC cassette from the front, 2.50 high.'),
        (3,'Main current','Keep the positive wire on the two F2101 tags. Encapsulate the sense window on the continuous return. Verify both grips and the two abrasion sleeves.'),
        (4,'Interconnection','J9106 carries power and signals. JINV1 has separate clock cups. Confirm no strain, swapped returns or heat damage before fitting the steel roof.')]),
        (224,182,[(5,'Tray and comb','Use the larger passage for W8. Keep W12 and W13 in the separate RC exit. Prethread and form tails off the board. Check plating, tool access, strain bypass and copper separation.'),
                  (6,'Actual 73 × 28 PCB','Retain all five populated parts and the four asymmetric holes. The mounting shoulders are Ø4.40. A trial Ø6 support cuts the clock trace at H1. Reject oversize posts.'),
                  (7,'Dielectric front','Preserve only the two Ø3.80 target openings at Y172, Z66 and 78. Keep the four 0.14 film rings centred. Fit the assembled tray at Dock4 from +Y.')])]:
        for j,(i,t,c) in enumerate(data):
            item(b,x,88.-j*(18.7 if x<20 else 24.5),w,i,t,c,22 if x<20 else 25.)
    b.end('mm   /   Omitted covers, features and wiring are for visibility only   /   Pin and cut authority in ControlStock.csv, ControlRuns.csv and Bond.csv')


def polygon(b,points,fill,stroke=DEEP):
    c=b.doc
    path=c.beginPath()
    path.moveTo(*points[0])
    for p in points[1:]:path.lineTo(*p)
    path.close()
    c.drawPath(path,**b.paint(fill,stroke,.28))


def sections(b):
    b.heading('Joints that need a second operation',
        'Weld fill and entry cuts are local finishing operations. Apply before fitting the hardware. Pressure faces must stay within the stated profiles.',
        'A3   /   SECTIONS')
    bar(b,14.,252,189.,'A     SOLE ROOT     /     XZ     /     Y61 TO 185')
    bar(b,214.,252,192.,'B     INSIDE CORNER     /     XZ     /     Y107.20 TO 144')
    def local(x0,y0,s):return lambda u,v:(x0+s*u,y0+s*v)
    g=local(81.,176.,13.)
    def arc(r,angles):
        return [g(r*cos(radians(i)),2.4+r*sin(radians(i))) for i in angles]
    tongue=arc(2.4,range(-90,1,2))
    corner=[g(-3.9,0),*tongue,g(2.4,4.65),g(1.6,4.65),
            *arc(1.6,range(0,-91,-2)),g(-3.9,.80)]
    polygon(b,corner,FILL)
    polygon(b,[g(2.4,0.),g(2.4,2.40),*reversed(tongue)],'#F4B884')
    polygon(b,[g(2.4,0.),g(6.1,0.),g(6.1,.80),g(2.4,.80)],PALE)
    b.text(55.,179.,'LD-70',10,'Bold',DEEP,'center')
    b.text(138.,179.,'LD-71',10,'Bold',DEEP,'center')
    b.cross(*g(0.,2.4),2.,RED)
    b.line(*g(0,2.4),*g(1.1314,1.2686),RUST,.2)
    b.text(46.,213.,'Ri 1.60',10,'Mono',RUST)
    b.line(65.,212.,*g(0,2.4),RUST)
    b.dim(*g(-3.9,0),*g(-3.9,.8),'.80',23.0,True)
    b.dim(*g(2.4,4.65),*g(1.6,4.65),'.80',243.0)
    b.line(*g(2.21,.63),137.,210.,RUST)
    b.text(139.,209.,'0.484 root',9.5,'Mono',RUST)
    b.text(139.,202.,'ER308L fill',9.5,'Bold',RUST)
    b.line(28.,172.,163.,172.,GREY,.2,[2,1])
    b.text(28.,167.,'Fixture underside Z0.50 flush   /   X-61.50 at right wall',9.,'Mono',GREY)
    b.paragraph(14.,157.,189.,'Outside R2.40 leaves a gap to the neighbouring straight plate. Use a chilled backing fixture. Preserve full section, dress flush and verify penetration in a companion macrosection.',10.,5.)
    g=local(264.,191.,12.)
    for x,y,w,h,co in [(-.8,0,.8,3.80,FILL),(0,-.8,6.3,.80,PALE),(2.7,0,1.,3.8,FILL)]:
        b.box(*g(x,y),w*12.,h*12.,co,DEEP,.28)
    polygon(b,[g(0,0),g(0,.75),g(.75,0)],'#F4B884')
    b.text(*g(-.31,1.75),'LD-85',9,'Bold',DEEP,'center',90)
    b.text(*g(3.28,1.75),'LD-73',9,'Bold',DEEP,'center',90)
    b.text(*g(5.,-.52),'LD-70',9,'Bold',DEEP,'center')
    b.dim(*g(0,3.80),*g(2.70,3.80),'2.70',243.)
    b.dim(*g(0,-.8),*g(0,0),'.80',242.,True)
    b.line(*g(.29,.29),283.,208.,RUST,.3)
    b.text(279.,214.,'0.75',9,'Mono',RUST)
    b.line(244.,178.,348.,178.,GREY,.2,[2,1])
    b.text(249.,172.,'X-92.50',9.,'Mono',GREY)
    b.text(293.,172.,'X-89.80',9.,'Mono',GREY)
    b.paragraph(354.,226.,49.,'View at Y132. The full edge seam passes the forward web. No bead below the lower datum.',10.,5.)
    b.paragraph(214.,157.,192.,'LD-85 and LD-70 meet at a single edge. Fuse the full available corner. Trial fillet leg 0.75. Require effective throat at least 0.50 or equivalent full penetration. Check weld access before closing.',10.,5.)
    bar(b,14.,127.,189.,'C     WING SCREW     /     THROUGH LD-01 VERTICAL TAPS')
    bar(b,214.,127.,192.,'D     FUSE COVER     /     THROUGH LD-87 SHOULDERS')
    def cone(x0,y0,s,rd,clear,t,entry,d,head,advance,limit):
        g=local(x0,y0,s)
        for i in (-1.,1.):
            a=rd-clear
            polygon(b,[g(i*rd,0),g(i*limit,0),g(i*limit,-t),g(i*clear,-t),g(i*clear,-a)],PALE)
            side=5.5 if d==2. else 2.
            polygon(b,[g(i*entry,-t),g(i*side,-t),g(i*side,-4.*t),
                       g(i*d,-4.*t),g(i*d,-t-entry+d)],FILL)
        q=advance+.2
        taper=head-d
        polygon(b,[g(-head,-advance),g(head,-advance),g(head,-q),g(d,-q-taper),
                   g(d,-3.70*t),g(-d,-3.70*t),g(-d,-q-taper),g(-head,-q)],WHITE)
        b.line(*g(0,.4),*g(0,-4.2*t),GREY,.18,[2,.8])
        b.dim(*g(-rd,0),*g(rd,0),'Ø'+val(rd*2.),y0+7.)
        b.dim(*g(limit,0),*g(limit,-t),val(t),x0+s*limit+5.,True)
        b.line(*g(entry,-t),x0+s*limit+8.,y0-1.9*s*t,RUST,.25)
    cone(67,109,7.,4.60,2.25,2.50,2.30,2.,4.,.40,6.)
    cone(263.,109.,21.,2.148,1.20,.80,1.35,1.,1.80,.148,2.27)
    b.text(120,80,'Ø4.60 × 90°',10,'Bold',RUST)
    b.text(319,79,'Ø2.70 × 90°',10,'Bold',RUST)
    b.paragraph(120,69.,79.,'M4 × 8. A sharp top tap fouls the wing screw by 0.0639 mm³. Dress both entries. Keep the front key taps separate.',10.3,5.1)
    b.paragraph(319,68.,83.,'LD-88S M2 × 4. Match the shoulder to the 0.80 lid in one fixture. An undersize mouth holds the cover off its seat.',10.3,5.1)
    b.text(14,25.,'Head envelopes at theoretical contact. Threads and sockets omitted.',9.5,'Plain',GREY)
    b.text(214,25.,'Ø4.30 nominal mouth. Raw Ø4.296 in CAD from tool lead.',9.5,'Plain',GREY)
    b.end('mm   /   Local sections   /   Verify on actual components   /   See Heads.csv for individual seat advances and refusal checks')


def factory(b):
    b.heading('Appliance boundary and service access',
       'GFCI position and guard fit are provisional. The manufacturer STEP covers the US option. Validate controls, clamping hardware, outlet engagement and ventilation on the received article.',
       'A3   /   INSPECTION')
    fig(b,'Factory',14,128,194,[(1,528,319,603,367),(2,403,201,457,139),(3,134,364,56,287)])
    fig(b,'Rear',214,128,192,[(4,281,286,154,221),(5,86,304,58,411),(6,570,309,712,371)])
    for x,a in [(14,[
        ('Unmodified factory AC face','Two outlets, no kit AC cable. Compare the actual face against Intake.pdf at 100%. Test both approach spaces and real plug handling independently. Check the actual TEST and RESET controls.'),
        ('Keep the air paths clear','The two Ø38 access cylinders pass the straight vent projection by only 0.50 and 0.5265 in the fixture. Verify the exact locations. A literal radial 150 exclusion fails. Manufacturer acceptance and airflow tests remain open.'),
        ('Protect J402','Insert the cheek from 14 outside the AC face with the M2 screws retracted 3.30. A 1.50 AF driver below reaches both at X-313.50. An open remote circuit may permit AC. Do not rely on the chain as isolation.')]),
        (214,[
        ('Start with the rocker verified OFF','Lower the shield with a +2.70 X offset. Slide into place and secure from below. Fit the slit FG grip last. Confirm the door opens 108° for deliberate access and cannot seat on ON.'),
        ('Keep the frame bond with the bed','Single 6718 green/yellow from factory FG to the dedicated M5 bed lug. Verify both PE paths. Site grounding and installed branch protection remain open. Never add a neutral, P2 or clock-return link.'),
        ('Seat the split terminal cover','Slide the surround toward -X before landing the rings. Use +7° and -4° wire exits. For isolated bench service, remove all three face screws before withdrawing the panel 28 toward +X.')])]:
        for j,(title,t) in enumerate(a):
            item(b,x,117.-29*j,192,j+1+(3 if x>20 else 0),title,t,27.)
    b.box(14.,18.,392.,13.,NOTE)
    b.text(18,23.,'An oblique view can place a wire in front of a vent on this page. Verify 3D clearance, the 151 mm axial projections and actual free air as separate checks.',10.9,'Bold',RED,limit=382)
    b.end('mm   /   Illustration only   /   Read the installation warning in docs/User-Manual.md and the MEAN WELL manual before any work')


def stock(b):
    b.heading('Twenty individual conductors',
        'Blank includes 6 at each end plus rounding. Trim to the qualified contact stops before crimping. Length includes both bare ends. Strip dimensions are provisional.',
        'A3   /   CUT LIST')
    fg=min(float(r['R_mm']) for r in rows('BondPath.csv') if float(r['R_mm'])>0)
    assert abs(fg-float(PE['InsideR_mm'])-.5*float(PE['ODmax_mm']))<.00011
    pieces=STOCK+[dict(PE,RminJacket_mm=str(fg),Series=PE['Series'].split()[-1])]
    assert len(pieces)==len({r['Piece'] for r in pieces})==20
    cols=[('Piece','PIECE',16),('Net','NET',51),('From','START',86),
          ('To','FINISH',122),('Colour','COLOUR',158),('Series','ALPHA',193),
          ('AWG','AWG',214),('ODmax_mm','OD MAX',231),('StartStrip_mm','STRIP 1',253),
          ('EndStrip_mm','STRIP 2',277),('RminJacket_mm','MIN R',301),
          ('Centreline_mm','LENGTH',325),('TrialBlank_mm','BLANK',353),('Nominal_mohm','mOhm',377)]
    b.box(14,245.,392,11,DEEP)
    for key,title,x in cols:b.text(x,249,title,9.4,'Bold',WHITE)
    for i,r in enumerate(pieces):
        y=239.-i*8.6
        b.box(14,y-2.6,392,8.6,PALE if i%2==0 else WHITE)
        if i in (0,1,5,15,17,19):b.line(14,y+6.,406,y+6.,LINE,.21)
        for j,(key,title,x) in enumerate(cols):
            color=TONE if key=='Piece' else BLUE if key=='Centreline_mm' else RUST if key=='TrialBlank_mm' else INK
            w=(cols[j+1][2] if j+1<len(cols) else 406)-x-2
            b.text(x,y,r[key],10.4,'Mono',color,limit=w)
    b.line(14,73.,406,73.,DEEP,.24)
    for x,label,s in [
        (14,'Continuous P2 trunk','Run DCN intact. Strip a window 17.60 from its J9106 copper end for 11.50. Land the P2 spur there. Insulate and strain relieve independently. No second wire in the power barrel.'),
        (148,'Contact compatibility','Use 20 AWG for S7 through the stop. Sort the 24 AWG signal crimp jackets to OD 1.10–1.143. Verify terminal, die, strip and pull on actual wire. Use the separate 12 AWG FG bond only on the bed.'),
        (282,'Jacket and copper','MIN R is centreline radius along insulated sections. The shortest FG inside radius is 15.3311. Form bare board ends separately. Check strain, sliding wear and copper fatigue through full travel.')]:
        bar(b,x,60.,124.,label)
        b.paragraph(x,50.,123.,s,10.2,5.3)
    b.end('mm   /   Nominal copper resistance excludes contacts   /   ControlStock.csv + Bond.csv   /   See Wiring.md before selecting or terminating wire')


def from_text(value):
    return tuple(float(q) for q in value.split())


def curve(segments):
    last=None
    for r in segments:
        p,q=from_text(r['StartXYZ']),from_text(r['EndXYZ'])
        if last is not None:assert p==last
        last=q
        yield p
        if r['CentreXYZ']:
            c=from_text(r['CentreXYZ'])
            tangent=from_text(r['UnitTangent'])
            radius=float(r['R_mm'])
            for k in range(1,57):
                a=radians(float(r['Arc_deg']))*k/56.
                pos=tuple(ci+(pi-ci)*cos(a)+ti*radius*sin(a) for ci,pi,ti in zip(c,p,tangent))
                if k<56:yield pos
                else:assert max(abs(pi-qi) for pi,qi in zip(pos,q))<.004,(r,pos)
    yield last


def runs(b):
    b.heading('Rolling loops at both ends of travel',
        'Power in plan    /    Remote pair in side elevation    /    Common X datum and half scale at A3    /    Crosses locate the rolling turns in projection.',
        'A3   /   ROUTING')
    def x(v):return 294.+.50*v
    for j,(axis,pose,title,comment) in enumerate([
        (1,'Packed','DC   /   PARKED','Moving bends share X-221.50. Red R27.4484 and black R34.0716 lie in slightly tilted planes. Keep P1 entirely on the dock.'),
        (1,'Deployed','DC   /   EXTENDED','Moving centres reach X-319.50. Keep the tips at +7° and -4°. The two bare-end lengths and the grip locations stay fixed.'),
        (2,'Packed','RC   /   PARKED','J402 turn R9.3075 in plan at X-321.55. Inner and outer returns at X-104 and -228 use nested radii 9 and 11.50.'),
        (2,'Deployed','RC   /   EXTENDED','J402 turn at X-517.55. The Z turns finish at X-300 and -326. W12 stays on RC1. W13 stays on RC2. Keep FG on the moving bed.')]):
        y0=210.-56.*j
        def y(v):return y0+.50*(v-(102.5 if axis==1 else -4.))
        b.box(14,y0-5.,287,43.,PALE)
        for v in range(-500,1,100):
            b.line(x(v),y0-5.,x(v),y0+38.,LINE,.15)
            b.text(x(v),y0-9.,str(v),8.6,'Mono',GREY,'center')
        for v in ([110,135,160] if axis==1 else [0,30,60]):
            b.text(16.,y(v)-.9,('Y' if axis==1 else 'Z')+str(v),8.1,'Mono',GREY)
            b.line(27.,y(v),296.,y(v),LINE,.13,[.9,.6])
        wires=[('INV48_P',RED),('DCN',BLACK)] if axis==1 else [('RC1',VIOLET),('RC2',WHITE)]
        for i,(name,color) in enumerate(wires):
            subset=[p for p in RUN if p['Piece']==name and p['Group']==pose]
            pts=list(curve(subset))
            w=.50*float(next(p['ODmax_mm'] for p in STOCK if p['Piece']==name))
            path=b.doc.beginPath()
            path.moveTo(x(pts[0][0]),y(pts[0][axis]))
            for p in pts[1:]:path.lineTo(x(p[0]),y(p[axis]))
            if color==WHITE:b.doc.drawPath(path,**b.paint(None,DEEP,w+.28))
            b.doc.drawPath(path,**b.paint(None,color,w))
            for p in (pts[0],pts[-1]):b.circle(x(p[0]),y(p[axis]),1.06,color,DEEP,.23)
            for p in subset:
                if float(p['Arc_deg'])==180:
                    c=from_text(p['CentreXYZ'])
                    if axis==1 and i:continue
                    if axis==2 and int(p['Reach'])==2:continue
                    b.cross(x(c[0]),y(c[axis]),1.95,TONE)
            q=307.+i*46.
            b.line(q,y0+25.8,q+7.,y0+25.8,DEEP,1.75)
            b.line(q,y0+25.8,q+7.,y0+25.8,color,1.25)
            b.text(q+10.,y0+24.9,name,9.5,'Mono',DEEP)
        bar(b,305.,y0+34.,101.,title)
        assert b.paragraph(305.,y0+17.5,101.,comment,10.2,4.8)>y0-9.
    b.box(14.,17.5,392.,11.,NOTE)
    b.text(18.,21.,'Crossings in projection do not prove contact. Check the complete 3D tangencies, free travel, polarity and support at both ends. Stop on any abrasion or pull.',10.5,'Bold',RED,limit=382)
    b.end('mm   /   ControlRuns.csv contains exact setup order and rounded coordinates   /   Motion.csv records sampled checks at nominal dimensions')


if __name__=='__main__':
    b=Book('Assembly.pdf','Load assembly and handling',code='LA',series='Assembly engineering')
    for page in (cover,registration,latch,bench,sections,factory,stock,runs):page(b)
    b.close()
