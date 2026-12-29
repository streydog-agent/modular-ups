"""Inspection drawings for one Station and its three-place row.

Photo leaders point into orthographic renders from studio.py. The figures
beside them use the assembly and electrical datums, not the image pixels.
"""
from paper import *
from PIL import Image
from math import cos,sin,radians
from csv import DictReader


def external(f):
    with (HOME/f).open(newline='') as h:return list(DictReader(h))


def figure(b,name,x,y,w,h,marks=()):
    with Image.open(HOME/'Views'/(name+'.jpg')) as im:
        iw,ih=im.size
    g=min(w/iw,h/ih)
    w0,h0=iw*g,ih*g
    x0,y0=x+(w-w0)*.5,y+(h+h0)*.5
    b.photo(name,x,y,w,h)
    for n,u,v,a,c in marks:
        px,py=x0+u*w0*.01,y0-v*h0*.01
        nx,ny=x0+a*w0*.01,y0-c*h0*.01
        b.line(px,py,nx,ny,WHITE,1.10)
        b.line(px,py,nx,ny,DEEP,.38)
        b.circle(px,py,1.34,WHITE,DEEP,.35)
        b.circle(nx,ny,4.25,DEEP,WHITE,.40)
        b.text(nx,ny-1.20,n,10,'Bold',WHITE,'center')


def section(b,x,y,w,n,title,text,gap=5.6,size=11):
    b.box(x,y-3.25,9,8,DEEP)
    b.text(x+4.5,y-.45,n,9.75,'Bold',WHITE,'center')
    b.text(x+12.5,y-.65,title,13.25,'Bold',DEEP,limit=w-13.)
    return b.wrap(x+12.5,y-8.55,w-12.5,text,size,gap,INK)-6.30


def band(b,x,y,w,head,message,h=26):
    b.box(x,y,w,h,SOFT)
    b.box(x,y,1.2,h,PETROL)
    b.note(x+5.2,y+h-6.1,head)
    end=b.wrap(x+5.2,y+h-12.15,w-10,message,10.,4.95,DEEP)
    assert end>=y-3.,(b.num,end,y,message)


def table(b,x,y,spec,data,dy=6.4,pt=9.45):
    total=sum(width for label,width in spec)
    for index,rec in enumerate([[label for label,width in spec]]+data):
        b.box(x,y-dy,total,dy,DEEP if not index else (SOFT if index%2==0 else WHITE))
        px=x
        for j,((label,width),value) in enumerate(zip(spec,rec,strict=True)):
            font='Bold' if not index else 'Mono'
            ink=WHITE if not index else (PETROL if j==0 else INK)
            b.text(px+2.1,y-.5*dy-pt*.12,value,pt,font,ink,limit=width-3.2)
            px+=width
        y-=dy
    b.line(x,y,x+total,y,LINE,.18)
    return y


def row(b):
    b.heading('Station assembly and inspection',
              'One repeated module   /   Three numbered positions   /   Distributed field connections through 6cd9201',
              'ENGINEERING REVIEW     /     HOLD')
    figure(b,'Assembly',14,80,226,179,[
        ('1',28,26,14,20),('2',43,32,47,15),('3',42,45,56,49),
        ('4',44,66,31,75),('5',77,46,91,57)])
    x=249
    y=section(b,x,253,157,'1','A side faces the load',
        'Use the A travel closure on S01. Join S01 B to S02 A and S02 B to S03 A. Station X increases toward the passive cap. Y runs to the exhaust. Z is up.')
    y=section(b,x,y,157,'2','Battery inlet',
        'The green cover shields the unmated inlet. A second guard travels on the detached lead. Both have captive locks. See sheet 10 for the isolated release check.')
    y=section(b,x,y,157,'3','Pilot and momentary controls',
        'Along X74 the centres are START at Y24.55, RESET at Y48 and pilot or blank at Y63. The only pilot belongs on S02. Retain an unpinned blank on S01 and S03.')
    y=section(b,x,y,157,'4','STOP and fuse access',
        'Keep the red S9400 and the rectangular cartridge cover accessible from the front. Reserve the withdrawal space on sheet 11. The cover provides no electrical interlock.')
    y=section(b,x,y,157,'5','B end of the row',
        'Only S03 receives the cap, short end bridge and two adjusted role plungers. This single-module inspection view combines A and B closures to show both interfaces.')
    assert y>85.,y
    b.note(x,84.,'Drawing guide')
    for i,txt in enumerate(('02     Panels and air path','03–05     Board and loom','06–07     Supports and closure','08–09     Joints and cap','10–11     Battery and service','12     Roles and guard transfer')):
        b.text(x+1,77.5-i*6.1,txt,10.7,'Plain',GREY)
    band(b,x,17,157,'Scope of this set',
         'Offline review only. No build, electrical test or purchase is released. Read Manufacture.md and the project sign-off register.',27.)
    b.note(14,74.5,'Packed row   /   Front elevation of allocation   /   X right, Z up')
    x0,z,r=26,27.8,.49
    X=lambda a:x0+a*r
    b.box(X(-11.7),z+59.5*r,11.7*r,27*r,LINE)
    for i in range(3):
        cx=X(i*126.)
        b.box(cx,z,126*r,87*r,MIST if i!=1 else SOFT,DEEP,.28)
        b.box(cx,z,126*r,1.6,PETROL if i==1 else DEEP)
        b.text(cx+63*r,z+24.5,'S0'+str(i+1),15,'Bold',DEEP,'center')
        b.text(cx+63*r,z+17.,'PILOT' if i==1 else 'MEMBER',9,'Bold',PETROL,'center')
        b.dim(cx,z,cx+126*r,z,'126',z-7.3)
    b.box(X(378),z+59.5*r,25.1*r,27*r,LINE)
    b.dim(X(403.1),z,X(403.1),z+87*r,'87',X(403.1)+6.,True)
    b.end('Dimensions in mm   /   Pitch allocation 126 × 204 × 87   /   See Exchange/Poses.csv for actual parts and placements')


def faces(b,views):
    b.heading('Front intake and rear exhaust',
              'Both datum sketches use X right and Z up in the station frame. The rear model view faces the opposite way.',
              'PANELS     /     HOLD')
    for pos,(name,code,x) in enumerate([('Front','ST-03',14),('Rear','ST-04',214)]):
        b.note(x,256,name+'   /   '+code)
        figure(b,name,x,131,192,121)
        xx=x+10
        X=lambda a:xx+.925*a
        Z=lambda a:42+.925*a
        b.edge(views[code]['Front'],X(1),Z(.6),.925,thin=.92)
        b.dim(X(1),Z(.6),X(125),Z(.6),'124',34.)
        b.dim(X(1),Z(.6),X(1),Z(85.1 if pos else 56.8),
              '84.5' if pos else '56.2',x+4.,True)
        if not pos:
            b.edge(views['ST-07']['Front'],X(2.2),Z(57.2),.925,thin=.76)
            for q in (26.5,51.5):
                b.cross(X(q),Z(71.5),4.,RUST)
            b.circle(X(104.3),Z(59.8),20*.925,None,PETROL,.4)
            b.cross(X(104.3),Z(59.8),6.,PETROL)
            data=[('F501','26.5','71.5'),('F1101','51.5','71.5'),('STOP','104.3','59.8')]
            note='With ST-08 removed. Set the front plate between Y0.70 and 2.20. Retain all 16 intake slots and the temperature probe behind them. The Ø40 circle locates the STOP face.'
        else:
            b.box(X(44),Z(7),40*.925,40*.925,None,PETROL,.40)
            b.cross(X(64),Z(27),4.,RUST)
            data=[('Axis','64','27'),('Low','48 / 80','11'),('High','48 / 80','43')]
            note='Set ST-04 at Y201.80…203.30. Fan body 40 × 40 × 20, Y181.80…201.80. Check flow direction to +Y. Keep the fan clamp, four integral leads and all seven exhaust slots clear.'
        table(b,x+132,118,[('Centre',20),('X',21),('Z',17)],data,7.6,8.9)
        yy=b.wrap(x+132,81.,59.,note,10.,5.)
        assert yy>26.,yy
    b.line(210,30,210,255,LINE,.20)
    b.text(14,24,'Before closing, hold each M3 nut with a flat toward the fan axis and turn only MP-121. No socket. See Manufacture.md for the counterhold.',10.4,'Plain',DEEP)
    b.text(14,17.5,'Check the casing overhang, fastener projection, wire clearance and external recirculation. See Cooling.md for the installed apertures and test limits.',10.4,'Plain',DEEP)
    b.end('Datum views from the native panel solids   /   Check controlled ST-03, ST-04 and ST-07 stock drawings   /   Do not scale')



def carrier(b):
    b.heading('Power carrier and mounting datums',
              'Sectioned arrangement   /   Selected parts at installed coordinates   /   Front plate, upper card and loom omitted for clarity',
              'LOWER FIXTURE     /     HOLD')
    figure(b,'Carrier',14,86,225,173,[
        ('1',30,64,16,85),('2',36,34,18,17),('3',59,51,73,68),('4',62,19,82,9)])
    y=section(b,249,252,157,'1','Locate the lower carrier',
        'Reference X0 at A and Y0 at the front of the pitch. Support by the four Power holes, Ø2.70. Hold F.Cu at Z9.20. Keep the K501 underside exclusion clear. Treat laminate thickness and the native copper offset separately.')
    y=section(b,249,y-2.,157,'2','Prepare the split grip',
        'Sort the inserts against the actual jackets before pressing the comb together. The upright centres run at X4.30 from Y55 to 139 on 2.80 pitch. Leave Z26…38 available for grip. Provide separate parking for all unfinished tails.')
    y=section(b,249,y-2.,157,'3','Support the heavy components',
        'Fit the C502 restraint before finishing its terminations. After board solder and cleaning inspect the eight AGP2923 mechanical posts. Use PostAccess.csv for the insulating key trial. No solder or metal fittings on those posts. See sheet 06.')
    y=section(b,249,y-2.,157,'4','Fixture front and rear parts',
        'Set the four gold RH bodies on their final axes with independent support. Locate each thermal switch at its own bed. Keep B1401 clear of blades and trim. Restrain all four fan leads and separately sleeve the two unused ends.')
    assert y>52.,y
    band(b,249,17,157,'Read the board export once per station',
        'Drawing u follows +Y and v follows +X. Raw STEP instead uses X = 18 less STEP.Y and Y = 20 plus STEP.X. Both cards are 1.60 nominal. Use the land anchors.',31.)
    b.note(14,77,'Board plan   /   Front left, exhaust right   /   Y right and X down')
    x,z=.48,71
    for w,ink in ((100,DEEP),(70,PETROL)):
        b.box(22,z-w*x,160*x,w*x,None,ink,.43)
        for a in (4.,156.):
            for c in (4.,w-4.):
                b.circle(22+a*x,z-c*x,.648,WHITE,ink,.16)
    b.dim(22,z-100*x,22+160*x,z-100*x,'160',17.8)
    b.dim(22,z-100*x,22,z,'100',16.25,True)
    b.dim(22+160*x,z-70*x,22+160*x,z,'70',104.5,True)
    table(b,113,69,[('Card',25),('X centres',31),('Y centres',34),('F.Cu Z',23)],
          [('Power','22 / 114','24 / 176','9.20'),('Control','22 / 84','24 / 176','52.80')],8.3,9.6)
    b.wrap(113,37,114,'The four holes on each level use the same 152 pitch in Y. Keep 43.60 between top copper datums. Check the 2.50 total U9652 support stack under the laminate.',10.15,5.2)


    b.end("Coordinates at nominal registration   /   Check actual terminal and support heights before accepting assembly")


def inside(b):
    b.heading('Upper card and dressed harness',
              'Cutaway of the occupied cassette   /   Control and Power remain registered to the same X18 Y20 corner',
              'WIRING FIXTURE     /     HOLD')
    figure(b,'Inside',14,78,225,181,[
        ('1',38,62,19,82),('2',39,43,19,19),('3',47,27,68,12),('4',63,60,84,52)])
    y=section(b,249,252,157,'1','Park 39 lower-board tails',
        'Use the temporary upright shapes in Harness/Parking.csv. Include B01…B31 and eight other tails. Hold both RH banks on their final axes. Keep plugs and upper supports off this fixture until the card is clear.')
    y=section(b,249,y-2.,157,'2','Lower Control vertically',
        'Keep F.Cu at Z52.80 when seated. Observe both board faces and the registered parking envelopes. Route one numbered conductor per link, preserving the sequence on sheet 05. Check the split grip before the upper carrier closes.')
    y=section(b,249,y-2.,157,'3','Restrain joints and branches',
        'Carry P1, P2 and seam signals at TieBed. Capture the S7 and WET branches separately. Protect J7840 and fit the fan and probe supports. Confirm the two Ø0.82 RT1401 shoulders to Y11.00. Treat that dipped body as non-insulated. No potting.')
    y=section(b,249,y-2.,157,'4','Prepare the face assemblies',
        'Wire the two STOP blocks off the pan with all four terminals accessible. 22 AWG shop proposal against the 24 AWG C3 allowance, HOLD. Dress thermal and resistor leads before closing. Keep the four FEC glands and both service axes free.')
    assert y>49.,y
    band(b,249,17,157,'Installation boundary',
        'The final fit and a parked-tail insertion are distinct checks. Require a real sequence trial, gauge access, pull and strain evidence before accepting the dressed loom.',30.)
    b.note(14,70,'Installed wire supports   /   Projected attachment faces')
    seats=external('../Harness/Transfer.csv')
    data=[[q[k] for k in ('Anchor','X0','Y0','Z0','X1','Y1','Z1','Direction')] for q in seats]
    assert len(data)==6
    table(b,14,64,[('Anchor',43),('X min',26),('Y min',26),('Z min',26),('X max',26),('Y max',26),('Z max',26),('Normal',25)],data,6.6,9.6)
    b.end('Harness/Transfer.csv and Harness/Handoff.md   /   635 solids at each row offset   /   Include the separate cap wires once')


def pairs(b):
    b.heading('Comb positions and the 31 board links',
              'Match by both pad IDs and the numbered conductor. Power at Z9.20 and Control at Z52.80. All tab centres below are at X20.50.',
              'ONE SET PER STATION     /     HOLD')
    p=external('../Power/Pairs.csv')
    anchors={r['Terminal']:r for r in rows('Anchors')}
    stocks={r['Piece']:r for r in external('../Harness/Blanks.csv')}
    data=[]
    for r,g in zip(p,rows('Comb'),strict=True):
        idx=r['Index']
        a=stocks['B'+idx]
        assert a['A']=='Power.'+r['Power'] and a['B']=='Control.'+r['Control']
        assert g['Index']==idx and g['AWG']==a['AWG'] and int(a['Qty'])==3
        assert [g[k] for k in ('Power','Control')]==[r[k] for k in ('Power','Control')]
        for key in ('A','B'):
            assert float(anchors[a[key]]['X_mm'])==20.50
            assert float(anchors[a[key]]['Y_mm'])==float(g['Y'])
        data.append([a['Piece'],r['Front_mark'],g['Y'],r['Power'],r['Net_P'],r['Control'],r['Net_C'],
                     a['AWG'],a['Color'],a['Stock'],a['Installed_mm'],a['Rough_mm']])
    assert len(data)==31
    columns=[('Wire',17),('Mark',17),('Y',19),('Power',25),('Net',30),('Control',25),
             ('Net',30),('AWG',16),('Jacket',21),('Stock',16),('Fit mm',22),('Rough',20)]
    table(b,14,257,columns,data,7.39,10.)
    x,w=283,123
    b.note(x,254,'Plan   /   Junction end shown at Y55')
    X=lambda u:x+4+2.56*u
    Y=lambda v:204+(v-55)*2.56
    b.box(X(18),Y(52.5),34,37,MIST)
    for k in range(5):
        j=55+2.8*k
        b.box(X(19.5),Y(j-.5),2*2.56,2.56,WHITE,DEEP,.25)
        b.line(X(4.30),Y(j),X(20.50),Y(j),PETROL,.76)
        b.circle(X(4.30),Y(j),1.55,WHITE,PETROL,.33)
        b.text(X(25.0),Y(j)-1,'B0'+str(k+1),8.3,'Mono')
    b.dim(X(4.3),Y(55),X(20.5),Y(55),'16.20',196.7)
    b.text(x+88.,222.,'2.80',12.5,'Bold',DEEP)
    b.text(x+88.,215.,'pitch in Y',10.,'Plain',GREY)
    b.text(x+88.,203.,'X4.30',10.,'Mono',PETROL)
    b.text(x+88.,197.,'upright',9.5,'Plain',GREY)
    y=section(b,x,179,w,'A','Use the routed cut values',
        'Fit is the nominal installed cut, including its terminations. Rough includes process trim. Follow Harness/Blanks.csv for cut tolerance, strip, retained end and actual wire stock. Keep all link identities through both grips.')
    y=section(b,x,y-2.,w,'B','Check the bends',
        'B19 and B20 use 18 AWG. Preserve the R12.50 comb geometry and the specified jacket bend limits. Trial bore allowances and first-turn probes in Comb.csv do not replace the installed harness.')
    y=section(b,x,y-2.,w,'C','Inspect each landing',
        'Gauge the joint against the actual copper and mask. Inspect strain relief, edge clearance and wetting at both levels. Keep both circuits isolated for the proposed continuity checks.')
    assert y>11.,y
    b.end('Power, Control and front marks from Power/Pairs.csv   /   Alpha Wire series in Harness/Wire.csv   /   Dimensions in mm')



def pressure(b):
    b.heading('C502 restraint and thermal witnesses',
              'Local assembly in its installed pose   /   Board, outer structure and spreader removed to reveal clamp paths',
              'SEATING TRIAL     /     HOLD')
    figure(b,'Pressure',14,109,224,149,[
        ('1',60,63,83,76),('2',53,28,81,12),('3',34,54,10,39)])
    b.note(14,102,'Dielectric bed contact against the monitored part   /   Nominal areas in mm²')
    parts=['R414','R415','R503','R504','FH501','FH1101','Spreader','C502','A-side P2']
    fix=['SF-25','SF-26','SF-25','SF-25','SF-27','SF-27','M2 yoke','SF-28','SF-29']
    rows0=[]
    for k,part,band_no in zip('414 415 503 504 9410 9411 9413 9414 9415'.split(),parts,fix,strict=True):
        switch='TS'+k
        bed=switch+('Saddle' if part.startswith('FH') else 'Film')
        r,=[r for r in rows('ThermalContacts') if r['First']==bed]
        rows0.append([switch,part,band_no,r['Shared_mm2'],r['Minimum_mm2']])
    table(b,14,96,[('Switch',35),('Body',52),('Clamp',39),('CAD patch',48),('Replay min',48)],rows0,7.6,10.4)
    y=section(b,248,252,158,'1','Grade the lower ST-10 restraint',
        'Hold the case at X103.50 Y100, base Z13.20. The 11.50 wide band spans Z22.60…34.10. Guide it over the lined case on six graded cushions. Preserve the 0.10 liner projection and 0.3326 nominal separation from L502.')
    y=section(b,248,y-2.,158,'2','Seat the upper TS9414 loop',
        'Centre the film on the case. Use the split sleeve at Z52…58 and the formed loop at Z53.90…56.10. Keep the 25.35 × 9.35 pressure vent clear from Z70.60 to 80.60. Verify discharge direction and temperature limits with KEMET.')
    y=section(b,248,y-2.,158,'3','Measure TS9413 at the spreader',
        'Seat both ends of the yoke against the wall. Use Y110, Z31.80 and 47.20 for the two M2 axes. Grade the free 0.48…0.52 shim into a 0.35 gap. Target 1.50 N at the shoe as a trial. Confirm creep, isolation and actual switch limits.')
    y=section(b,248,y-2.,158,'4','Hold all nine switches independently',
        'Keep each shoe pilot 0.30 short of the bed. Check the FEC heel, P2 backing, band joins, cable relief and seal path before closing. The area thresholds detect model changes. Determine pressure, temperature response and lifetime on separate tests.')
    assert y>50.,y
    band(b,248,17,158,'Adverse case   /   support evidence still open',
        'The 20g C502 probe demands 3.14 N, exceeding the proposed 0.85 N aged axial proof. No impact rating follows from the 2g calculation.',30.)
    b.end('See Supports.md, ThermalContacts.csv and SupportLoads.csv   /   Barrier continuity and aged restraint require independent evidence')


def drop(b):
    b.heading('Cassette insertion and final closure',
              'Upright and square   /   Dressed cassette above its tray   /   76 separation in this illustration',
              'TOOL ACCESS     /     HOLD')
    figure(b,'Insertion',14,50,174,207)
    for x in (23,179):
        b.line(x,150,x,118,WHITE,1.9)
        b.line(x,150,x,118,PETROL,.86)
        b.arrow(x,117.,90,6.,PETROL)
    band(b,14,17,174,'Observe the actual stationary set',
        'Keep ST-01, ST-05, ST-11, their bonds, bearing pads and thermal films in place. Dress and fixture the whole upper assembly. Lower together vertically.',30.)
    data=[]
    groups=defaultdict(int)
    for q in rows('Approaches'):
        assert q['BladeAF_mm']=='1.3' and q['ApproachOD_mm']=='4' and q['Height_mm']=='18'
        data.append([q[k] for k in ('At','Axis','x','y','z','Long_mm')])
        groups[q['Axis']]+=1
    assert groups=={'-X':12,'+X':15,'-Z':4}
    b.note(200,254,'31 screw heads   /   Axis points outwards')
    table(b,200,248,[('Position',45),('Axis',17),('X',22),('Y',22),('Z',22),('L',17)],data,7.02,9.7)
    b.line(349,22,349,256,LINE,.2)
    x,w=354,52
    y=251
    for label,s in [
        ('01   /   Lower','Guide the cassette past both side walls. Keep the hands, pilot and service controls clear. Stop on wire movement, scrape or load on a component.'),
        ('02   /   Seat','Check 1.675 at the fixed B barrel and strap. The comb arm clears the doubler by 0.950. Verify all bearings and thermal beds under load.'),
        ('03   /   Close','The screw axis gives the outward approach at the head. Use 1.30 AF with Ø4 access for 18. L is installed length. Preserve access from both sides and below.'),
        ('04   /   Check','Locate all 31 before loading the joints. Check the four floor seats first. Apply the qualified sequence to the walls. Recheck clearance, M2 engagement, flushness and yoke load.')]:
        b.note(x,y,label)
        y=b.wrap(x,y-6.8,w,s,9.85,4.8)-7.6
    assert y>9.,y
    b.end('Coordinates in station frame   /   Approaches.csv and Insertion.csv   /   Both independent board models checked at nominal size')



def mates(b):
    b.heading('Seam alignment and cavity numbering',
              'Looking along the installed axis from +X   /   Y increases to the right, Z upwards   /   Common datum map through the joint',
              'J9106   /   JA9105   /   JB9105   /   J9107')
    b.note(14,257,'Selected centres   /   The numbered signal grid is schematic   /   Check both moulded first-cavity marks')
    s=4.38
    X=lambda y:24+(y-102)*s
    Z=lambda z:150+(z-60.5)*s
    b.box(X(102),Z(60.5),83*s,22*s,SOFT,LINE,.25)
    b.line(X(102),Z(71.5),X(185),Z(71.5),LINE,.23,[2,1])
    for y,d in ((108,5.5),(159.5,4.5)):
        b.circle(X(y),Z(71.5),d*s*.5,WHITE,PETROL,.52)
        b.cross(X(y),Z(71.5),5.,PETROL)
        b.text(X(y),Z(66.6),'Ø'+val(d),10,'Bold',PETROL,'center')
    for j,y in enumerate([119,134],1):
        b.box(X(y-4.5),Z(67),9*s,9*s,WHITE,DEEP,.46)
        b.circle(X(y),Z(71.5),13.,DEEP)
        b.text(X(y),Z(71.5)-2.25,'P'+str(j),17,'Bold',WHITE,'center')
    for n in range(1,13):
        y,z=(146 if n<7 else 149),64+3*((n-1)%6)
        ink=RUST if n in (11,12) else (PETROL if n in (1,2,3,4,7,8) else GREY)
        b.circle(X(y),Z(z),4.72,WHITE,ink,.37)
        b.text(X(y),Z(z)-1.36,'S'+str(n),8.9,'Bold',ink,'center')
    for n in range(1,5):
        z=62+4*n
        b.circle(X(165.5),Z(z),5.6,DEEP)
        b.text(X(165.5),Z(z)-1.23,'C'+str(n),10.,'Bold',WHITE,'center')
    for n,z in enumerate((66,78),1):
        b.circle(X(172.),Z(z),4.50*s*.5,WHITE,PETROL,.35)
        b.text(X(172.),Z(z)-1.24,'D'+str(n),10,'Bold',PETROL,'center')
        b.circle(X(179.05),Z(z),3.50*s*.5,WHITE,RUST,.46)
        b.cross(X(179.05),Z(z),3.,RUST)
        b.text(X(179.05),Z(z)-12.,('S9671' if n==1 else 'S9673'),9.,'Bold',RUST,'center')
    b.text(X(179.05),Z(71.5)-1.3,'B   /   END',9.25,'Bold',RUST,'center')
    for y in [108.,119.,134.,146.,149.,159.5,165.5,172.,179.05]:
        b.line(X(y),Z(60.5),X(y),146.,DEEP,.24)
        b.text(X(y),141.7,val(y,2),9.5,'Mono',DEEP,'center')
    b.text(394,141.7,'Y',9.5,'Bold',PETROL)
    b.text(14,251,'Z',9.5,'Bold',PETROL)
    for z in (64,67,70,73,76,79):
        b.text(21,Z(z)-1.1,str(z),8.8,'Mono',PETROL,'right')
        b.line(22,Z(z),24,Z(z),PETROL,.29)
    b.note(14,131,'Connections by actual face   /   Mates.csv')
    m=external('../../electronics/Interconnect/Mates.csv')
    seam=[r for r in m if r['Interface']=='seam' and r['Left']=='S01']
    inv=[r for r in m if r['Left']=='INV']
    cap=[r for r in m if r['Interface']=='cap']
    blind=[r for r in inv if r['Pin_R']=='dielectric']
    assert [(r['Pin_L'],r['Status']) for r in blind]==[('J9191.1','blind'),('J9192.1','blind')]
    inv=[r for r in inv if r not in blind]
    assert len(seam)==len(inv)==len(cap)==18
    data=[]
    for a,q,c in zip(inv,seam,cap,strict=True):
        tag=q['Pin_L'].split('.')[-1]
        assert {z[k].split('.')[-1] for z in [a,q,c] for k in ['Pin_L','Pin_R']}=={tag}
        assert a['Net_R']==q['Net_R'] and q['Net_L']==c['Net_L']
        data.append([tag,a['Net_L'],q['Net_R'],q['Net_L'],c['Net_R']])
    table(b,14,126,[('Pin',21),('INV',45),('A',44),('B',44),('End cap',42)],data,5.69,9.2)
    y=section(b,219,126,187,'A','Align before seating',
        'The round guide at Y108 and relieved one at Y159.50 share Z71.50 with P1 and P2. Keep signal pitch 3 and clock pitch 4. P1 and P2 represent centre positions only. Retract the two shutters on each occupied power face 5.30 before seating. Never draw faces together with the screws.',5.15,10.35)
    y=section(b,219,y,187,'B','Secure both bridges at each joint',
        'Bridge centres Y87.50 and 159.50. Both captive M3 screw axes lie 5.10 either side of the joint. Use 2 AF from above. Require full seating, free release and retention. The nominal check gives 2.88 engagement and 3.28 lift.',5.15,10.35)
    y=section(b,219,y,187,'C','Prove the assignments separately',
        'NC in this table means no contact. S11 and S12 are blind on A. B sends Y and Z only to the matching cap. Keep C1 and C4 blind there. Fit MP-064 at D1 and D2 on A. The blanks end at X0.80, Y172, Z66 and 78 facing J9191 and J9192. Confirm latch, contact wipe and switch timing.',5.15,10.35)
    assert y>10.,y
    b.end('Same coordinates on both sides of the interface   /   A technician facing the opposite side will see the order reversed')



def key(b):
    b.heading('Passive end cap on S03',
              'The cap and its two bridges are offset for clarity. Termination detail omits the housing. Render colours are for part identification.',
              'ONE END ASSEMBLY     /     HOLD')
    for x,label,name in ((14,'B rail and short bridges   /   End at X378 in the row','Cap'),
                         (214,'Four crimp tails   /   Two independent 120 ohm terminations','Key')):
        b.note(x,256,label)
        figure(b,name,x,132,192,119)
    b.note(14,124,'KeyHarness.csv   /   24 AWG   /   One 43030-0002 per occupied cavity')
    stocks={r['Piece']:r for r in external('../Harness/Blanks.csv')}
    data=[]
    for q in rows('KeyHarness'):
        a=stocks[q['Net']]
        assert q['NominalCut_mm']==a['Installed_mm'] and q['Crimp']==a['A']
        data.append([q['Net'],q['Crimp'],q['To'],q['Branch'] or '–',a['Color'],a['Installed_mm'],a['Rough_mm']])
    assert len(data)==4
    table(b,14,118,[('Net',21),('Crimp',32),('To',32),('Branch',30),('Jacket',26),('Fit',22),('Rough',23)],data,7.6,9.25)
    y=section(b,14,71,189,'1','Trap and protect the two resistors',
        'Use one wire per cup or crimp. Trial crimp strip is 2.70. Seal each 2.80 R1801 overlap individually. At each clock cup allow 6.40 exposed end for the separate R1802 branch and cup. Check strain, insulation, cure and keying. C1 and C4 stay dielectric.')
    assert y>24.,y
    b.note(14,22,'207 rough, 211 upper once   /   Orange and blue per Harness/Blanks.csv')
    y=section(b,214,120,192,'2','Set the master and grade each receiver',
        'Keep both M3 × 0.50 cams at 1.02 inward from the mating plane. Check S9671 at Y179.05 Z66 and S9673 at Y179.05 Z78. Fit a separate captive Ø2.92 grade disc per switch. Check the 0.58 stroke against 0.73 available. Preserve interchangeability.')
    y=section(b,214,y,192,'3','Close B and witness both roles',
        'Fit the insulating power blanks and the ST-09 spine, with all five flush screws. The assembled end extends 25.10 beyond pitch. Retain both bridges and both actuated role switches only at S03. Verify both roles release independently on separation.')
    assert y>40.,y
    band(b,214,17,192,'Interchange challenge',
         'Reject an off-centre cam, stacked disc, ineffective witness, lost clock seat or a cap that must be recalibrated for each station. See Controls.md.',24.)
    b.end('R1801 and R1802 are MRS25000C1200FCT00   /   120 ohm ±1%   /   Confirm isolation, terminations and keying at each joint')


def boot(b):
    b.heading('Battery plug and separate inlet guard',
              'Leads omitted   /   Offset for identification only   /   Engineering study on unpowered fixtures after approval',
              'RELEASE CHECK     /     HOLD')
    figure(b,'Boot',14,100,219,157,[('1',38,59,16,29),('2',71,39,82,22),('3',57,57,79,78)])
    y=section(b,242,252,164,'1','Support the leads and free both locks',
        'For an isolated handling trial, support both composite cables and grip the shell. Unseat the two captive screws fully with the fine blade. X40.50, Y73.40 and 104.80. Boot travel is 6.10. The separate inlet guard uses shorter 2.65 locks.')
    y=section(b,242,y,164,'2','Hold the pawl clear',
        'At the release aperture use the insulated tool nib, Ø2.50. Check the full 10° lever sweep and 0.516 nominal tip travel. A locked fixture must reject even a 1 mm pull. Do not lever on a contact, wall or cable.')
    y=section(b,242,y,164,'3','Lift when the guides release',
        'Draw gently up the 15° guides with a light upward bias. As soon as they release, lift straight up. Stop on binding. Avoid continued pull toward A. Never rock the plug, pull on its cables or use a screw head as a stop.')
    y=section(b,242,y,164,'4','Keep the two motions distinct',
        'Inspection only. The boot fixture uses 11.45 ±0.15 axial travel, then 25 lift. A continuous 13 pull would strike S90072 fasteners. The disconnected panel guard has its own separate 13 pull check. Validate the natural transition on conditioned parts.')
    assert y>65.,y
    band(b,242,17,164,'Loose lead   /   Case owns clips, protection and splice',
        'BU-111-2 red with the covered 01500603Z holder, F101 0314020.MXP and sealed 19164-0077 step-down on the fused side. The short positive stub remains unfused. BU-111-0 black. Keep all guards on until an approved procedure applies.',42.)
    b.note(14,94,'Boot path   /   X right, Z up')
    x,z=61,42
    a,c=x-2.35*10.85*cos(radians(15)),z+2.35*10.85*sin(radians(15))
    b.line(x,z,x-27.,z,LINE,.23,[1.5,.9])
    b.line(x,z,a,c,DEEP,.86)
    b.arrow(a,c,-15,4.,DEEP)
    b.line(a,c,a,c+32.,PETROL,.86)
    b.arrow(a,c+32.,-90,4.,PETROL)
    b.circle(x,z,1.65,DEEP)
    b.text(x,z-6.,'Seated',9.6,'Bold',INK,'center')
    b.text(x-17.,z-4.,'15°',10.2,'Bold',DEEP,'center')
    b.text(a+5,c+28.,'Lift',11,'Bold',PETROL)
    b.text(a+5,c+18.,'Guide exit',9.5,'Bold',DEEP)
    b.text(a+5,c+12.,'at release',9.5,'Plain',GREY)
    b.text(14,21,'Keep slack for the rise. R42 outside bend.',9.15,'Plain',GREY)
    b.note(91,94,'Occupied contacts   /   C3 boot numbering')
    m=external('../../electronics/Interconnect/Mates.csv')
    q=[r for r in m if r['Interface']=='boot' and r['Left']=='S01' and r['Status']=='contact']
    assert len(q)==6
    table(b,91,88,[('Plug',31),('Net',40),('Inlet',31),('Net',34)],
          [[r[k] for k in ('Pin_L','Net_L','Pin_R','Net_R')] for r in q],7.4,9.5)
    b.wrap(91,29,134,'J110 positions 1…3 and 6…8 are empty. The rows run from high Y to low Y. Check both first-cavity marks, power polarity and each thermal loop.',9.6,4.7)
    b.end('Plug steps shown for instrumented fit study only   /   No battery hookup, field disconnection or energized test is released')



def service(b):
    b.heading('STOP and cartridge clearance',
              'Front geometry in a cold fixture   /   Both independent holders remain behind the hinged cover',
              'NO FIELD SERVICE RELEASE     /     HOLD')
    figure(b,'Service',14,103,222,155,[
        ('1',80,44,88,18),('2',43,62,58,80),('3',22,39,12,22)])
    y=section(b,246,252,160,'1','Verify STOP access independently',
        'Use the XB5AS8442, the additional ZBE102 NC and ZB5AZ902 locating plate. Centre X104.30 Z59.80. Confirm both NC circuits. The 1.50 transfer and 4.30 operating travel are distinct from the 8.00 adverse clearance check.')
    y=section(b,246,y,160,'2','Gauge the captive cover',
        'Check the fine blade 2.75 × 0.43 at X39 Z80.25. Retract the captive M3 screw 3.85 on its axis in the fixture before the 162.50° swing about X at Y1.70 Z58.60. The retained screw must catch by 4.35 travel.')
    y=section(b,246,y,160,'3','Check one withdrawal envelope at a time',
        'F501 is shown 69 out for identification. F1101 remains seated. Check the wide blade 6.20 × 1.30 and full rotation envelope, with 102 forward clearance on each axis. Require cartridge retention throughout the actual release movement.')
    y=section(b,246,y,160,'4','Close and verify',
        'Gauge both returned carriers at their stops. Require the adjacent cap to remain seated, the keeper intact and the screw captive. Check correct duties, markings, clearances, terminal protection and cover retention after cycling.')
    assert y>61.,y
    band(b,246,17,160,'Qualified service only   /   No live access',
        'Isolation and discharge need verification by a qualified person under an approved procedure. STOP, an open loop, the cover and a fuse cannot prove isolation. Leave the assembly out of service.',39.)
    b.note(14,94,'Top view   /   X right and front down   /   Two Ø24 inspection paths')
    f=.535
    X=lambda a:21+f*a
    Y=lambda a:79+f*a
    b.box(X(3.4),Y(3.2),72.2*f,1.2*f,DEEP)
    for i,c in enumerate([26.5,51.5]):
        b.box(X(c-12),Y(-102),24*f,102*f,SOFT,PETROL,.28)
        b.line(X(c),Y(0),X(c),Y(-101),PETROL,.26,[2.,1.])
        b.arrow(X(c),Y(-102),90,3.,PETROL)
        b.text(X(c)-1.,Y(-49),'F501' if not i else 'F1101',9.4,'Bold',DEEP,'center',90)
    b.dim(X(14.5),Y(-102),X(14.5),Y(0),'102',22,True)
    b.dim(X(26.5),Y(0),X(51.5),Y(0),'25',86.)
    table(b,77,83,[('Axis',23),('X',21),('Z',21),('Holder',43),('Carrier',40)],
        [[tag,x,'71.50','0031.1631','0031.1613'] for tag,x in [('F501','26.50'),('F1101','51.50')]],8.2,9.7)
    b.wrap(77,50,149,'Both panel positions use 0314010.MXP as scheduled. Keep F101 0314020.MXP with its own covered positive battery lead. Check DC interrupt duty, heat, holder approvals and failure energy at each distinct location.',10.55,5.5)
    b.end('Service fixture geometry only   /   Door at full opening and carrier offset for viewing   /   Read servicecheck.py and Access.csv')


def roles(b):
    b.heading('Position, bridges and switch witnesses',
              'Control the roster by numbered position. The top map shows the deployed row without the inverter bed or battery leads.',
              'INTERLOCK REVIEW     /     HOLD')
    b.note(14,255,'Row plan   /   X right and front down')
    a=.498
    X=lambda k:33+a*k
    Y=lambda k:142+a*k
    b.box(X(-23),Y(80),23*a,88.5*a,LINE,DEEP,.26)
    b.box(X(378),Y(80),25.10*a,112.5*a,LINE,DEEP,.26)
    for i,role in enumerate(('MEMBER','PILOT','MEMBER')):
        u=126*i
        b.box(X(u),Y(0),126*a,204*a,SOFT if i==1 else MIST,DEEP,.37)
        b.text(X(u+63),Y(144.),'S0'+str(i+1),15,'Bold',DEEP,'center')
        b.text(X(u+63),Y(127.),role,9.4,'Bold',PETROL,'center')
        b.box(X(u+8.75),Y(75),53.75*a,28.2*a,WHITE,LINE,.26)
        for p in [24.55,48,63]:
            b.circle(X(u+74),Y(p),4.25*a,PETROL if p<63 else (RUST if i==1 else WHITE),DEEP,.16)
        b.circle(X(u+104.3),Y(21.2),8.7,None,RED,.53)
        b.text(X(u+104.3),Y(21.2)-1.,'STOP',8.25,'Bold',RED,'center')
        b.dim(X(u),Y(0),X(u+126),Y(0),'126',135.)
    for x in (0,126,252,378):
        for y in (87.50,159.50):
            b.box(X(x-9),Y(y-3.75),18*a,7.5*a,DEEP)
            for q in (-5.1,5.1):b.circle(X(x+q),Y(y),1.13,WHITE)
    b.dim(X(0),Y(0),X(0),Y(204),'204',18.,True)
    b.text(X(-12),Y(125)-1.05,'INV',8.7,'Bold',DEEP,'center',90)
    b.text(X(390),Y(130)-1.05,'CAP',8.7,'Bold',DEEP,'center',90)
    b.note(247,255,'Guard transfer   /   Use Load/Pack.md')
    table(b,247,248,[('Joint',54),('Front',50),('Rear',55)],
        [('INV travel','INVlock','INVrear'),('A travel','Aguardlock','Aguardrear'),
         ('INV to S01','INVlock','Aguardrear'),('Guards together','Aguardlock','INVrear')],8.45,9.8)
    b.wrap(247,197,158,'Support both cold assemblies. Use the shared 2 AF key on both captive screws of each bridge and lift vertically. The long rear piece must reach the A switch. Transfer LD-02 with its key from INVguard to S01 A. Keep LD-03 on INVguard. Secure the spare guard pair separately.',10.2,5.1)
    b.wrap(247,163,158,'Station bridges stay at X126 and X252. The end pair sits at X378 on S03. Gauge the closures, witness marks and contact barriers independently. A visible latch alone cannot confirm permission.',10.2,5.1)
    b.note(14,121,'D2F witnesses   /   Proposed operating positions and held stops in mm')
    data=[[r['Switch'],r['ChangedBy'].replace('Plug_',''),r['Seat'],r['TargetOP_mm'],r['Held_mm'],
           r['Tolerance_mm'],r['MinimumHeldOT_mm']] for r in rows('Witnesses')]
    assert len(data)==14
    table(b,14,115,[('Switch',28),('Actuator',55),('Type',29),('OP',24),('Held',24),('Error ±',28),('Min OT',31)],
          data,6.46,9.3)
    y=section(b,247,112,159,'1','Select the pilot',
        'One pinned token at S02 only. Require S9685 to indicate the correct state at each numbered location. Reject a missing, misplaced or second pilot. Verify both throws on the end switches.',5.05,10.15)
    y=section(b,247,y,159,'2','Observe the release sequence',
        'Check one bridge, lock, cover witness or key at a time. A removed actuator must release its switch. The service cover has no electrical interlock. S9400 uses separate contacts and is checked on sheet 11.',5.05,10.15)
    y=section(b,247,y,159,'3','Challenge the design',
        'These are graded targets. An unsorted lever at OP 5.30 may stay open at 6.55. Reject any uncertain transfer, excess overtravel or uncontrolled return. Include thermal drift, wear and measurement error.',5.05,10.15)
    assert y>8.,y
    b.end('Illustrative control map   /   Not to scale   /   OP is operating position, OT is overtravel   /   See Controls.md for qualification limits')


def draw(path):
    b=Sheets('Assembly','Station  /  Assembly and inspection','AS')
    row(b)
    faces(b,getviews(path))
    for function in (carrier,inside,pairs,pressure,drop,mates,key,boot,service,roles):
        function(b)
    assert b.num==12
    b.close()


if __name__=='__main__':
    draw(sys.argv[1])
