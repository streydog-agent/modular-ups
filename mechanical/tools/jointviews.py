"""Dimensioned sections directly from the same FreeCAD solids as Master.step."""
from assemble import D, bounds
from sections import Sheet, INK, BLUE, AMBER, TEXT, RULE
from jointparts import POWER
import inlet

ROOT=D.parent/'parts'/'dock'
SHADE='#f1f6f7'
DIM='#707f8a'


def section(sheet,items,axis,offset,x,y,width,height,u,v,scale,muted=()):
    """Viewport centred on model (u,v). All coordinates nominal millimetres."""
    i='XYZ'.index(axis)
    a,b=((1,2),(0,2),(0,1))[i]
    h=lambda r:x+width/2+(r-u)*scale
    z=lambda r:y+height/2-(r-v)*scale
    label='slot'+str(len(sheet.data))
    sheet.data += [f'<clipPath id="{label}"><rect x="{x}" y="{y}" width="{width}" '
                   f'height="{height}"/></clipPath>',f'<g clip-path="url(#{label})">']
    for p in items:
        bb=bounds(p.shape)
        if not bb[i]<offset<bb[i+3]:
            continue
        if h(bb[a])>x+width or h(bb[a+3])<x or z(bb[b+3])>y+height or z(bb[b])<y:
            continue
        color='#'+p.color
        if p.key.endswith(('Insert','Carrier','Land','Block')) or p.key in muted:
            color='#cadfe3'
        sheet.section(p.shape,axis,offset,h,z,color,.85)
    sheet.data.append('</g>')
    return h,z


def cross(s,x,y,size=8):
    s.line(x-size,y,x+size,y,INK,1)
    s.line(x,y-size,x,y+size,INK,1)


def list_block(s,x,y,w,name,data):
    s.box(x,y,w,32,BLUE)
    s.text(x+10,y+22,name,16,'#ffffff',bold=True)
    for i,(key,value) in enumerate(data):
        h=y+32+i*30
        if i%2==0:
            s.box(x,h,w,30,SHADE)
        s.text(x+10,h+21,key,15,TEXT)
        s.text(x+w-10,h+21,value,15,INK,'end',True)


def title(s,x,y,text):
    s.text(x,y,text,19,BLUE,bold=True)


def main(items,record):
    s=Sheet('J01    /    01     •     REFERENCE PLANES',
            'One pitch, two keyed faces',
            'Stop plane X = 0 at the head. The right station face repeats at X = 86. '
            'The drawing reads +Y right and +Z up.',1660,1240)
    title(s,38,182,'01     Coupled cassette • cut X = +1.60')
    h,z=section(s,items,'X',1.6,60,223,987,524,87,54,5.45)
    s.hdim(h(23),h(151),213,z(76)-35,'128 pilot spacing')
    s.vdim(z(76),z(28),64,h(23)-36,'48')
    s.line(h(23),z(76),h(151),z(28),DIM,1.1,'8 7')
    for y,k in ((23,76),(151,28)):
        cross(s,h(y),z(k),15)
    s.text(h(23),z(76)-44,'Round',15,INK,'middle',True)
    s.text(h(151),z(28)+51,'Relieved',15,INK,'middle',True)
    for k,y,b,_,_ in POWER:
        s.text(h(y),z(b)+5,k,15,'#ffffff' if k!='P3' else INK,'middle',True)
    s.hdim(h(35),h(139),742,z(15),'104 land')
    s.vdim(z(93),z(15),1034,h(139),'78')
    list_block(s,1080,166,535,'DATUM SCHEDULE     /     Y, Z or bounds',[
        ('Round pilot • Ø7.00','23, 76'),
        ('Relieved pilot • Ø5.80','151, 28'),
        ('Stop pads • 7 × 7','11…18 / 156…163'),
        ('Stop heights','16…23 / 85…92'),
        ('D17 land • 3 deep','35…139 / 15…93'),
        ('Independent clock • pitch 4','24.5 / 34.5…46.5'),
        ('P1, P2','56, 71 / 54'),
        ('P3, P4','89, 101 / 45.5'),
        ('P5, P6','89, 101 / 56.5'),
        ('S grid • 2 × 6','115.5, 118.5 / 46.5…61.5'),
        ('J9671 and J91005','49.8, 57.7 / 69'),
        ('Seat targets','46, 30  •  128, 78.8'),
        ('Latch axes • Z direction','3.65, 170.35 / 60'),
        ('A excludes legacy','87, 68 / X −7.30'),
        ('B excludes legacy','96, 67 / X +9.45'),
        ('Controller excludes tail','83, 32 / X +10.55'),
        ('Lock and seal fit','DockStack.csv')])
    s.line(38,775,1620,775,RULE,1.4)
    title(s,38,812,'02     Pilot • Y = 23')
    h,z=section(s,items,'Y',23,38,855,347,206,2.75,76,16.35)
    s.line(h(0),833,h(0),1075,BLUE,1.3,'6 5')
    s.hdim(h(0),h(10.35),849,z(76),'10.35')
    s.hdim(h(-1.8),h(10.95),1083,z(72),'12.75 sleeve')
    s.text(38,1122,'Ø7.20 bore   /   Ø7.00 pilot',16,INK,bold=True)
    s.text(38,1150,'1.95 taper  •  tail sleeve ends at 7.70',15,TEXT)
    title(s,419,812,'03     P1 • Y = 56')
    h,z=section(s,items,'Y',56,423,869,495,152,0,54,8.45)
    s.hdim(h(-20.6),h(20.6),863,z(58.2),'41.20 mated')
    s.hdim(h(-4),h(4),1036,z(49.8),'8.00')
    s.text(425,1090,'24.60 × 7.90 × 8.40 each half',16,INK,bold=True)
    s.text(425,1122,'Shown as a split fit gauge. Use the supplier drawing',15,TEXT)
    s.text(425,1150,'for final wipe, terminal depth and retention.',15,TEXT)
    title(s,943,812,'04     Seal • Z = 54')
    h,z=section(s,items,'Z',54,941,864,248,184,0,38,25.5)
    s.hdim(h(-1.4),h(1),856,z(38),'2.40')
    s.vdim(z(38),z(36),1188,h(1),'2')
    s.text(947,1090,'3.02 free',16,INK,bold=True)
    s.text(947,1122,'0.40 capture groove',15,TEXT)
    s.text(947,1150,'20.5% nominal squeeze',15,TEXT)
    title(s,1220,812,'05     Draw • Y = 3.65')
    h,z=section(s,items,'Y',3.65,1219,867,401,198,-3.5,61,11.7)
    s.hdim(h(-13.3),h(7.3),856,z(65),'20.60')
    s.text(1221,1090,'Ø3.30 retained pin • M3 × 0.5',16,INK,bold=True)
    s.text(1221,1122,'6.8 thread + 1.25 eccentric radius',15,TEXT)
    s.text(1221,1150,'8° past centre • lift pin 10 to clear',15,TEXT)
    s.finish(ROOT/'Master.svg',record)


def starter(items,record):
    s=Sheet('J02    /    02     •     K9671 AND J9671',
            'Press, prove and return',
            'K9671 denotes the moving J91005 pair mated to J9671. '
            'The stationary sides never carry a second pair of contacts.',1660,1180)
    title(s,38,180,'01     Released • plan Z = 68.70 with nose limits')
    h,z=section(s,items,'Z',68.70,42,240,1004,398,-7.5,64.4,9.75)
    s.line(h(.5),z(45.6),h(.5),z(61.9),AMBER,1.4,'5 4')
    s.line(h(.5),z(45.6),h(8.5),z(45.6),AMBER,1.4,'5 4')
    s.line(h(.5),z(61.9),h(8.5),z(61.9),AMBER,1.4,'5 4')
    s.hdim(h(-27.50),h(-2.90),227,z(49.8),'24.60 moving')
    s.hdim(h(.50),h(25.10),227,z(49.8),'24.60 fixed')
    s.line(h(0),204,h(0),675,BLUE,1.2,'8 6')
    s.vdim(z(57.7),z(49.8),1018,h(36.5),'7.90')
    s.hdim(h(-2.9),h(.5),665,z(45.85),'3.40')
    s.text(40,696,'Two rolling 12 AWG links enter from the left. The shaft, dwell abutment and spring volumes are design gauges.',
           16,TEXT)
    s.text(40,721,'The upper rack senses the terminal shoulder. A broken link, welded terminal or inconsistent witness blocks release.',
           16,TEXT)
    list_block(s,1080,168,535,'TRAVEL     /     nominal mm',[
        ('Moving tip • released','−2.90'),
        ('Fixed tip','+0.50'),
        ('Rack forward limit','11.40'),
        ('Moving tip • fully engaged','+8.50'),
        ('Further press before hard limit','1.70'),
        ('Free nose / shimmed operate','8.05 / 8.55'),
        ('Final actuator reach','8.68'),
        ('S9674, S9675 centres Y','49.3 / 60.8'),
        ('Both home axes Z','79.95'),
        ('S9673, S9671 centres Y','68.6 / 76.4'),
        ('Both interlock axes Z','67.40'),
        ('PX row • pitch 5','69.5…84.5 / Z 80.2'),
        ('Two insulated rolling strips','1.70 × 7.20'),
        ('Neutral bend radii','15.90 / 8.00'),
        ('Spring OD × released length','8.50 × 53.80'),
        ('Each spring extends','11.40'),
        ('Independent home force • target','≥28 N after loss')])
    s.line(38,751,1620,751,RULE,1.35)
    title(s,38,793,'02     Positive terminal and return follower • Y = 49.80')
    h,z=section(s,items,'Y',49.8,42,842,922,200,-2.8,74,11.65)
    s.line(h(0),808,h(0),1070,BLUE,1.3,'8 6')
    s.hdim(h(-18.85),h(0),831,z(76.95),'18.85 to idler')
    s.vdim(z(79.95),z(69),954,h(22.45),'10.95')
    s.text(40,1090,'Fitted return eyes load the metal shoulders. Terminal isolation still needs an independent electrical check.',
           16,TEXT)
    title(s,1008,793,'03     S9671 • Y = 76.40')
    h,z=section(s,items,'Y',76.4,1005,847,590,197,6.85,69,13.50)
    s.hdim(h(8.05),h(14.05),829,z(67.4),'6.00')
    s.text(1009,1071,'Pin switches require individual shims. Reset the press',16,TEXT)
    s.text(1009,1095,'contact before the moving carriage begins withdrawal.',16,TEXT)
    s.finish(ROOT/'Starter.svg',record)


def inverter(items,record):
    s=Sheet('J03    /    03     •     CRADLE',
            'Removable inverter • cold interface',
            'Stop plane X = −80. Retract the guide pair and latch arms for transport. '
            'The inverter stays on its own supports.',1660,1140)
    title(s,38,178,'01     Captured, both shutters closed • X = −80.45')
    a,b=section(s,items,'X',-80.45,63,221,800,572,80,48,7.40)
    s.hdim(a(42),a(118),209,b(70),'76 lock axes')
    s.vdim(b(77),b(18.5),80,a(42),'58.5')
    for y,z in ((42,18.5),(111.5,77),(42,48),(118,48)):
        cross(s,a(y),b(z),16)
    s.hdim(a(53),a(107),786,b(21),'54 shroud')
    list_block(s,914,172,698,'FACE STATIONS      /      Y, Z on controller frame',[
        ('Retracting pilot • Ø5.0','42, 18.5'),
        ('Retracting pilot • Ø4.0','111.5, 77'),
        ('Keyed spindle axes • X −78','42 and 118'),
        ('Lock motion','90° • rear pin captures'),
        ('Pressure contacts • Ø8.0','68, 92 / 48'),
        ('J404 • 2 rows by 12','61.85…98.15 / 29.7, 33.0'),
        ('J405 • monitor supply only','78, 82 / 16.5'),
        ('Shutter opening','6.15 each way'),
        ('DC compression stroke after shutters','3.50'),
        ('Seal and separate monitor land','2.00 seated'),
        ('Each terminal allowance','0.8 × 4.5 within 1.45 × 5.5'),
        ('J401 to existing termination chases','Y 96.5 / 110.5  •  Z 69 / 62')])
    s.box(914,599,698,154,SHADE)
    s.text(930,629,'INDEPENDENT CHECKS',16,BLUE,bold=True)
    for i,line in enumerate(('Keep the cradle, pressure studs, two lock paths and protective earth distinct.',
                             'Prove covers, seat, latch travel, isolated feedback and residual voltage.',
                             'J404 and J405 carry no mains. Preserve the vendor cooling and terminal access.',
                             'DC interrupt duty, compliance and the AC safety assembly remain open.')):
        s.text(930,658+i*24,line,15,TEXT)
    s.line(38,820,1620,820,RULE,1.4)
    title(s,38,855,'02     Stowed • plan Z = 48')
    parked=list(inlet.faces(0)[0].values())
    h,z=section(s,parked,'Z',48,44,882,459,141,-81.5,42,17.25)
    s.text(40,1057,'Bolt parallel to wall • keeper lifted 6.35',16,TEXT)
    title(s,558,855,'03     Locked • plan Z = 48')
    h,z=section(s,items,'Z',48,561,882,459,141,-81.5,42,17.25)
    s.hdim(h(-84.65),h(-78),1025,z(40.5),'6.65')
    s.text(560,1057,'Independent spindle on each side',16,TEXT)
    title(s,1087,855,'04     DC full travel • Y = 68')
    full=list(inlet.faces(3)[0].values())
    h,z=section(s,full,'Y',68,1087,874,524,160,-80,48,13.8)
    s.vdim(z(52),z(44),1539,h(-74),'Ø8')
    s.text(1088,1057,'Shutters fully clear before either stud moves',16,TEXT)
    s.finish(ROOT/'Inlet.svg',record)


def drawings(items,record):
    main(items,record)
    starter(items,record)
    inverter(items,record)
