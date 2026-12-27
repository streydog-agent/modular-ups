"""Offline section sheets and identified transport sheet blanks."""
from pathlib import Path
from dataclasses import replace
from math import hypot
from assemble import V,Part,apply,pose,bounds
from sections import Sheet,INK,TEXT,RULE,BLUE,AMBER,RED
from jointviews import section,cross,title,list_block
import budget
import fixtures
import carrier as ca

OUT=Path(__file__).resolve().parent
SHADE='#edf4f5'
WARM='#f7e6cc'


def frame(s,x,y,w,h):
    s.box(x,y,w,h,'#f9fbfc','#dce8eb',1.1)


def members(stock,units):
    return [p for k,p in sorted(stock.items()) if p.unit.startswith(units)]


def closure(stock,record):
    s=Sheet('M65     /     01     •     COLD TRANSPORT',
            'A shallow lid and a continuous load frame',
            'Closed in the packed frame. The long section reads +Y right and +Z up. '
            'The independent pallets and carrier clear the upper opening in sequence.',1660,1250)
    title(s,38,183,'01     X = 94   /   occupied layers and structural seats')
    frame(s,100,229,874,706)
    gear=members(stock,('Chest','Lid','Inverter','HeadShelf','SourceShelf','Tray','Leaf','Harness'))
    gear+=[p for k,p in sorted(stock.items()) if p.unit in ('Head','Source1') and
           (p.family in ('Frame','Base','Panel') or p.key.startswith(('MECH_Lid','MECH_Cooler','MECH_Base')))]
    h,z=section(s,gear,'X',94,100,229,874,706,141.,110.5,2.95)
    s.hdim(h(.12),h(281.88),218,z(221.316),'281.760    /    two stored grips included')
    s.vdim(z(0),z(221.316),70,h(1),'221.316')
    s.hdim(h(4.65),h(277.35),952,z(0),'272.70    /    minimum throat')
    s.vdim(z(4),z(120),992,h(281),'116.00')
    for pos,value in [(207,'3'),(176.5,'2'),(146.,'1')]:
        s.box(108,z(pos)-12,24,24,BLUE)
        s.text(120,z(pos)+5,value,14,'white','middle',True)
    s.line(1031,163,1031,972,RULE,1.3)
    title(s,1063,183,'02     X = 27   /   captured closure')
    frame(s,1063,207,195,492)
    p,q=section(s,members(stock,('Chest','Lid')),'X',27.,1063,207,195,492,4.15,210.1,20.5)
    s.vdim(q(208),q(210),1275,p(4.63),'2')
    s.vdim(q(210),q(219),1275,p(4.65),'9')
    s.vdim(q(ca.ROOF),q(ca.ROOF-18),1611,p(7.9),'18 grip length')
    for y,label,desc in ((292,'M2 reduced shank','Ø3.30 × 0.98 head'),
                         (357,'Split retainer','Ø2.90 × 0.45'),
                         (425,'Lip and seats','6061 machined set'),
                         (533,'Collar engagement','5.984 nominal'),
                         (662,'Blind pocket','Base Z200.30')):
        s.text(1300,y,label,16,INK,bold=True)
        s.text(1300,y+23,desc,15,TEXT)
    list_block(s,1063,727,553,'CLOSED SPAN    /    independent simultaneous limits',[
        ('Nominal X × Y','314 × 281.760'),('Panel top / outer guard','220.016 / 221.316'),
        ('Stack at +70 °C','19.93308 L'),('60 K absolute excursion','19.94870 L'),
        ('Spare height, latter case','0.574'),('Extra 0.30 on each span','20.01569 L • reject')])
    s.line(38,984,1620,984,RULE,1.3)
    list_block(s,38,1004,513,'FASTENERS    /    14 identical screws',[
        ('X27, 113, 201, 287','Y2.85 and 279.15'),('X1.85 and 312.15','Y46, 141, 236'),
        ('Ring seat to Z219','0.50 deep'),('Travel before lid lift','8.35')])
    list_block(s,571,1004,508,'PERIMETER    /    seated at Z208',[
        ('Skin and top','1.016 • 5052-H32'),('Outside bend radius','11.00'),
        ('Throat width × depth','306.70 × 272.70'),('Gasket interruptions','14 hard seats')])
    list_block(s,1099,1004,521,'REMOVAL    /    isolate and verify first',[
        ('Three harnesses','3 first, then 2, then 1'),('Inverter','Turn 4 keepers before lift'),
        ('Two lower pallets','Controller comes out first'),('Only on a level bench','Release unloaded rails')])
    s.finish(OUT/'Closure.svg',record)


def handling(stock,record):
    s=Sheet('M65     /     02     •     GRIPS AND SUPPORT',
            'Two hands under the complete case',
            'One unbroken blank turns beneath the floor. The outer grips peel away on the bench. '
            'Rail and inverter handles are for cold removal only.',1660,1210)
    title(s,38,183,'01     End elevation   /   Y = 0.52')
    frame(s,68,244,617,433)
    ref=[stock['Chest/Sling']]
    h,z=section(s,ref,'Y',.52,68,244,617,433,157,54,3.92)
    s.hdim(h(82),h(232),225,z(103),'150 overall')
    s.hdim(h(102),h(212),z(40),z(58),'110 inside')
    s.vdim(z(5.10),z(105.10),52,h(82),'100 straight')
    s.line(714,170,714,700,RULE,1.3)
    title(s,745,183,'02     Grip rolled 45°   /   X = 92')
    frame(s,745,210,393,467)
    theta=45
    q,centre=ca.webbed(theta)
    active=[replace(ref[0],shape=q)]
    active.extend(p for p in members(stock,('Chest',)) if p.family in ('Wall','Floor','Liner'))
    # A separate middle slice intersects the actual finger gauge.
    hand=Part.makeCylinder(13,94,V(110,-44.23984,51.75694),V(1,0,0))
    u,v=section(s,active,'X',92,745,210,393,467,-29.,44.,4.32)
    s.section(hand,'X',157,u,v,'#fac980',1.2)
    s.text(u(-44.23984),v(51.75694)+5,'Ø26',15,INK,'middle',True)
    s.line(752,v(0),1128,v(0),INK,2)
    s.vdim(v(0),v(38.75694),784,u(-44.24),'38.76')
    s.text(751,238,'Finger gauge projected at X157',15,TEXT)
    s.text(816,665,'Bench datum',14,TEXT)
    list_block(s,1160,210,460,'WEB  /  die-cut and edge protected',[
        ('Two legs, each','20.0 × 0.80'),('Floor slots','21.10 × 1.10'),
        ('Inner bend','R4.18'),('Neutral axis','R4.58'),('Grip turn limit','60°'),
        ('Max. outer strain','8.73% trial')])
    list_block(s,1160,446,460,'Ø26 × 94 GAUGE    /    minimum gap',[
        ('15°','4.15'),('30°','19.39'),('45°','32.24'),('60°','26.17'),
        ('Transport','Fold both grips flat')])
    s.line(38,709,1620,709,RULE,1.3)
    title(s,38,750,'03     Source rail   /   Y = 6.45')
    frame(s,38,773,510,236)
    h,z=section(s,[stock['SourceShelf/Base1'],stock['SourceShelf/Stud11']],'Y',6.45,
                38,773,510,236,51.3,112.20,30.)
    s.hdim(h(49),h(53.6),993,z(112.95),'4.60')
    s.arrow(h(49),z(111.45),h(49),z(112.95),AMBER)
    s.arrow(h(49),z(112.95),h(53.6),z(112.95),AMBER)
    s.text(38,1044,'Place all four supports flat. Unload the grips.',16,INK,bold=True)
    s.text(38,1072,'Lower rail 1.50, shift −X 4.60, clear heads inward',15,TEXT)
    s.text(38,1097,'by 2.00. Lift clear, then open one cold joint.',15,TEXT)
    title(s,578,750,'04     Carrier grip   /   X = 94')
    frame(s,578,773,483,236)
    u,v=section(s,members(stock,('Inverter','Tray','Lid')),'X',94.,578,773,483,236,145,199.,5.14)
    s.section(Part.makeCylinder(9,72,V(108,135.75,197.25),V(1,0,0)),'X',140,u,v,'#fac980',1)
    s.text(u(135.75),v(197.25)+5,'Ø18',14,INK,'middle',True)
    s.text(578,1044,'Two 24 wide U supports under A04.',16,INK,bold=True)
    s.text(578,1072,'Ø18 × 72 gauge projected at X140. Cool first.',15,TEXT)
    s.text(578,1097,'Keep loads clear of the factory heat sink.',15,TEXT)
    title(s,1089,750,'05     Hold-down   /   X = 60')
    frame(s,1089,773,531,236)
    u,v=section(s,members(stock,('Inverter','Tray')),'X',60,1089,773,531,236,138.,128.,12.)
    s.vdim(v(123),v(132.4),1538,u(139),'9.40')
    s.text(1089,1044,'Four captive retainers above the carrier.',16,INK,bold=True)
    s.text(1089,1072,'X60 or 293, Y130.10 or 269.90. Release 90°.',15,TEXT)
    s.text(1089,1097,'Ø3 axle. 0.40 unloaded vertical clearance.',15,TEXT)
    s.finish(OUT/'Handling.svg',record)


def sheet(record):
    s=Sheet('M65     /     03     •     5052-H32  /  1.016',
            'Stock allowance for one 450 W kit',
            'An independent blank layout with trim and inter-part gaps. '
            'The pale frame blanks are conditional. Keep the machined rail and cooler gauges until qualified.',1660,1160)
    data={}
    budget.layout(lambda name,head,d:data.update({name:d}))
    x0,y0,scale=81.,222.,.88
    w,h=1219.2*scale,914.4*scale
    s.box(x0,y0,w,h,'#f0f5f7',INK,1.6)
    s.hdim(x0,x0+w,196,y0,'1,219.20     /     48 in')
    s.vdim(y0,y0+h,55,x0,'914.40     /     36 in')
    for name,n,x,y,u,v,area,condition in data['Blanks']:
        shade='#bcdadd' if condition!='Transport' else ('#17667d' if name in ('L03','C01') else '#288680')
        s.box(x0+x*scale,y0+y*scale,u*scale,v*scale,shade,INK,.65)
        center=x0+(x+u/2)*scale
        top=y0+(y+v/2)*scale
        label=name if name not in ('Carrier straps',) else 'Inverter U'
        color='#ffffff' if condition=='Transport' else INK
        if v>=70:
            s.text(center,top-4,label+' · '+str(n),15 if u<120 else 17,color,'middle',True)
            s.text(center,top+17,f'{u:g} × {v:g}',12 if u<120 else 14,color,'middle')
        else:
            s.text(center,top+5,f'{label} {n}    /    {u:g} × {v:g}',13,color,'middle',True)
    s.text(80,1060,'Origin at the upper-left of the sheet. X increases to the right. Y increases down.',16,TEXT)
    list_block(s,1184,190,437,'STOCK  /  single blank reserve',[
        ('Gross sheet mass','3.036 kg'),('Occupied','%.2f%%'%data['Stock'][0][6]),
        ('Gaps / border','2 / ≥8'),('Stock 7126','RFQ open'),('Machine grade','5052-H32')])
    list_block(s,1184,413,437,'DEVELOPMENT  /  k = 0.41',[
        ('C02 long','%.2f'%data['Bend'][1][6]),
        ('Carrier wrap','%.2f'%data['Bend'][4][6]),
        ('P04 rim • separate stock','%.2f'%data['Bend'][7][6])])
    s.text(1184,598,'Use the plate along both long walls.',17,INK,bold=True)
    s.text(1184,626,'Form through two 90° bends. Gauge',16,TEXT)
    s.text(1184,652,'R9.984 inside and the 0.40 butt gaps.',16,TEXT)
    s.text(1184,678,'Retain 12 wide internal seam laps.',16,TEXT)
    s.line(1184,707,1621,707,RULE)
    s.text(1184,745,'Additional stock',18,INK,bold=True)
    for j,label in enumerate(('One 1,160 × 94 × 2 rim strip.','Two 6061 rings and machined stops.',
                              'FR4 liners, webbing, feet, seals,','adhesive and fasteners priced separately.')):
        s.text(1184,780+26*j,label,16,TEXT)
    s.box(1184,908,438,119,'#fff1df')
    for j,label in enumerate(('No direct thin-wall substitution.', 'Prove die limits, seam strength,', 'insulation and local bearing first.')):
        s.text(1200,944+28*j,label,16,AMBER,bold=j==0)
    s.finish(OUT/'Sheet.svg',record)


def inserts(stock,record):
    s=Sheet('M65     /     04     •     OPTIONAL INSERTS',
            'Independent witnesses and local storage',
            'Controller frame in the upper views. Station 1 frame in the lower right. '
            'These are size and movement studies. Electrical release is outstanding.',1660,1250)
    pick=[]
    for k,p in sorted(stock.items()):
        if p.unit=='Head' and (p.key.startswith(('S98603','Consent_','DC_')) or
                               p.key in ('JB_Insert','MECH_Lid','MECH_Panel022')):
            pass
        elif p.unit=='Source1' and p.key.startswith(('LocalC','LocalPGND','LocalHV','LocalLiner','LocalBridge')):
            pass
        else:
            continue
        tr=pose(p.unit,False).multiply(pose(p.unit,True).inverse())
        pick.append(replace(p,shape=apply(p.shape,tr)))
    title(s,38,182,'01     AC1 sensor pair and hard guides   /   X = −79.60')
    frame(s,38,201,708,471)
    dc=[p for p in pick if p.key.startswith('DC_')]
    h,z=section(s,dc,'X',-79.60,38,201,708,471,80,47,6.25)
    for y,q,index in ((42.95,18.5,1),(110.55,77,2)):
        cross(s,h(y),z(q))
        s.text(h(y)+38,z(q)+5,'K'+str(index),14,BLUE,bold=True)
    for y,k in ((76.,1),(84.,2)):
        s.text(h(y),z(67.8)-18,str(k),15,INK,'middle',True)
    s.line(h(42.95),z(18.5),h(110.55),z(77.),'#7f949b',1,'5 6')
    s.text(46,705,'K1   Y42.95 Z18.50    •    K2   Y110.55 Z77.00    •    span 89.398',16,INK,bold=True)
    s.text(46,733,'J405   Y76 and 84 at Z67.80. Blank both old 12 V positions.',16,TEXT)
    title(s,772,182,'02     Station-one witness   /   Z = 32.00')
    frame(s,772,201,457,322)
    keys=[p for p in pick if p.key.startswith(('S98603','JB_Insert')) and
          not p.key.startswith('S98603Return')]
    h,z=section(s,keys,'Z',32.,772,201,457,322,-4.8,75.6,36.)
    s.line(h(0),210,h(0),513,BLUE,1,'5 5')
    s.hdim(h(-10),h(0),548,z(71.9),'10.00 to stop')
    s.text(772,589,'Extended 0.90 in its blind guard.',16,INK,bold=True)
    s.text(772,619,'Dry bridge reopens after 0.20 travel.',16,TEXT)
    s.text(772,649,'The strike at each station is insulating.',16,TEXT)
    list_block(s,1247,202,375,'S98603    /    local coordinates',[
        ('Centre','Y75.60 Z32.00'),('Exit 1','Y74.05'),('Exit 2','Y77.15'),
        ('Housing','6.00 × 7.00'),('Through bore','6.50 × 7.50'),
        ('Contact pitch','3.10'),('Open gap','0.70'),('Guard gap','0.95')])
    s.line(762,765,1621,765,RULE)
    title(s,38,792,'03     S90013   /   X = −55.00')
    frame(s,38,815,515,328)
    q=[p for p in pick if p.key.startswith('Consent_') or p.key=='MECH_Lid']
    h,z=section(s,q,'X',-55,38,815,515,328,149,94,10.25)
    s.line(h(140.05),z(78),h(140.05),z(110),BLUE,1,'5 5')
    s.text(579,850,'Separate dry keys',17,INK,bold=True)
    for i,line in enumerate(('X−55 and −25, Y144.5', '8 × 8 × 5 above the roof',
                             '0.83 full stroke','2.20 × 0.20 flat tail',
                             'Centre radius 2.10','Pass behind Supervisor,','then down to S06.')):
        s.text(579,883+27*i,line,15,TEXT)
    title(s,816,792,'04     GYC1K560MCW1GS   /   X = 62.00')
    frame(s,816,815,457,328)
    h,z=section(s,[p for p in pick if p.key.startswith('Local')],'X',62,816,815,457,328,
                117.7,78.,15.35)
    s.hdim(h(109.90),h(123.5),858,z(85.20),'13.60')
    for i,line in enumerate(('80 V option   /   56 µF',
                             'X62 and 73.5 at Z79.8',
                             'Y123.5 solder face','Vibration platform',
                             '3.80 valve passage','Reject any build with a',
                             'covered pressure vent.')):
        s.text(1292,850+34*i,line,16,INK if i==0 else TEXT,bold=i==0)
    s.finish(OUT/'Interfaces.svg',record)


def create(c,stock,scene,record):
    closure(stock,record)
    handling(stock,record)
    sheet(record)
    inserts(stock,record)
