"""Component-side functional legends, orientation marks and rear designators."""
from __future__ import annotations

from itertools import product
import math

from substrate import (k, point, box, pt, mm, as_mm, WIDTH, HEIGHT, CIRCUIT,
                       MOUNTS, PAIRS, DNP, bbox_overlap, HERE, rows)
import geometry

FRONT, BACK = k.F_SilkS, k.B_SilkS


def inset(bb,d):
    x,y,u,v=bb
    return (x+d,y+d,u-d,v-d)


def solid_dot(board,layer,x,y,r=.215):
    obj=k.PCB_SHAPE(board)
    obj.SetShape(k.SHAPE_T_CIRCLE)
    obj.SetLayer(layer)
    obj.SetCenter(pt(x,y))
    obj.SetEnd(pt(x+r-.075,y))
    obj.SetFilled(True)
    obj.SetWidth(mm(.15))
    board.Add(obj)


def text_object(board,layer,msg,x,y,w,h,s,angle=0):
    obj=k.PCB_TEXT(board)
    obj.SetLayer(layer)
    obj.SetText(msg)
    obj.SetTextSize(k.VECTOR2I_MM(w,h))
    obj.SetTextThickness(mm(s))
    obj.SetMirrored(layer==BACK)
    obj.SetTextAngleDegrees(angle)
    obj.SetPosition(pt(x,y))
    return obj


def text_box(obj):
    poly=k.SHAPE_POLY_SET()
    obj.TransformTextToPolySet(poly,0,1500,k.ERROR_OUTSIDE)
    return box(poly.BBox())


def centered(board,layer,msg,x,y,w=.82,h=1.,s=.15,angle=0):
    obj=text_object(board,layer,msg,x,y,w,h,s,angle)
    l,t,r,b=text_box(obj)
    obj.SetPosition(pt(2*x-(l+r)/2,2*y-(t+b)/2))
    return obj,(x-(r-l)/2,y-(b-t)/2,x+(r-l)/2,y+(b-t)/2)


class Ink:
    def __init__(self,b,layer):
        self.board=b
        self.layer=layer
        self.marks={}
        self.bad=[]
        self.lands={}
        self.bores=[(*point(v.GetPosition()),v.GetDrillValue()/2e6)
                    for v in b.pcb.GetTracks() if isinstance(v,k.PCB_VIA)]
        self.bodies={}
        for name,(x,y) in MOUNTS.items():
            self.lands[name]=(x-3.6,y-3.6,x+3.6,y+3.6)
        if layer==FRONT:
            for pin,x,y,a,d,r in geometry.shapes(b.pcb):
                self.lands[pin]=(x-a-r,y-d-r,x+a+r,y+d+r)
            for ref,row in CIRCUIT.items():
                if row['Population']=='FIT':
                    self.bodies[ref]=inset(b.courtyards[ref],.25)

    def collisions(self,bb,margin=.18):
        l,t,r,b=bb
        if min(l,t,WIDTH-r,HEIGHT-b)<.155:
            yield 'edge'
        for obstacles,d in ((self.lands,margin),(self.marks,margin),(self.bodies,.04)):
            for name,shape in obstacles.items():
                if bbox_overlap(bb,shape,d):
                    yield name

    def text(self,msg,x,y,w=.82,h=1.,s=.15,angle=0,optional=False,margin=.18):
        obj,bb=centered(self.board.pcb,self.layer,msg,x,y,w,h,s,angle)
        collisions=list(self.collisions(bb,margin=margin))
        if collisions:
            if optional:return False
            self.bad.append((msg,x,y,collisions))
        self.marks[msg,x,y]=bb
        self.board.pcb.Add(obj)
        return True

    def line(self,a,b,width=.16):
        self.board.line(a,b,self.layer,width)
        x,y=a
        u,v=b
        self.marks[a,b]=inset((min(x,u),min(y,v),max(x,u),max(y,v)),-width/2)

    def dot(self,name,x,y,r=.215,margin=.19):
        bb=(x-r,y-r,x+r,y+r)
        if next(self.collisions(bb,margin),None) is not None:
            return False
        if any(math.hypot(x-u,y-v)-rad-r<.11 for u,v,rad in self.bores):
            return False
        solid_dot(self.board.pcb,self.layer,x,y,r)
        self.marks[name,x,y]=bb
        return True


def terminals(ink):
    label=ink.text
    for i,ref in enumerate(PAIRS,1):
        x,y=ink.board.placed[ref]
        suffix={19:'+',20:'-',22:'+',23:'-',24:'+',25:'-'}.get(i,'')
        if i>=26:
            label(f'{i:02}',x+1.4,2.5,.82,angle=90)
            ink.line((x-.40,3.98),(x+1.90,3.98))
        else:
            label(f'{i:02}'+suffix,x+(.40 if i==5 else 0),6.15 if i in (19,20) else 4.34,.75 if suffix else .82)
    label('12',88.,9.32,.78)
    label('G',91.35,9.62,.80)
    for start,msgs in ((30,'PT PC NT NC'),(43,'WV FN LK EX IL BC G'),(65,'MO PO CS'),
                       (75,'TA G'),(110,'S3 S4 S8 S7'),(132,'1W 1NC 1NO 2W 2NC 2NO')):
        for i,msg in enumerate(msgs.split()):
            label(msg,start+3*i,63.98 if start==110 else 65.08,.77)
    label('L',124.6,65.08)
    label('H',127.4,65.08)
    for y,group in [(9.,'J1801'),(60.,'J1802')]:
        for j,msg in enumerate('TABR'):
            label(msg,141.19+j*2.54,56.90 if y==60 else 6.75)
        label(group,145,y+2.60)
    label('Z',151.5,53.)
    label('Y',154.3,53.)
    label('TX',152.9,57.9)
    label('+',159.0,44.)
    label('-',159.0,47.)
    label('FAN',153.7,45.5,angle=90)


def pin_one(ink):
    sites={}
    for ref in sorted(CIRCUIT):
        if ref[0] not in 'UXKQ':
            continue
        pad=ref+'.1'
        left,top,right,bot=ink.lands[pad]
        u,v=ink.board.placed[ref]
        x,y=(left+right)/2,(top+bot)/2
        dx,dy=(1 if x>=u else -1),(1 if y>=v else -1)
        ex,ey=(right if dx>0 else left),(bot if dy>0 else top)
        choices=[]
        if ref in {'U740','U750'}:
            choices.append((u-1.4,v+1.74))
        for distance in (.55,.46,.7,.9,1.1):
            wide=right-left>=bot-top
            a=(ex+dx*distance,y)
            b=(x,ey+dy*distance)
            choices.extend((a,b) if wide else (b,a))
            choices.extend([(ex+dx*distance,ey+dy*.18),
                            (ex+dx*.18,ey+dy*distance),(ex+dx*distance,ey+dy*distance)])
        for xx,yy in choices:
            if ink.dot(ref,xx,yy):
                sites[ref]=(round(xx,4),round(yy,4))
                break
        else:
            ink.bad.append((ref,round(x,4),round(y,4),'mark missing'))
    return sites


def face(ink):
    label=ink.text
    line=ink.line
    # Identify the local supply converters and the immutable Power order.
    label('POWER    01 - 31',20.5,2.55,.95,1.12,.18)
    line((8.7,4.20),(32.35,4.20),.18)
    line((32.35,4.20),(33.3,3.25),.18)
    label('U740   5V',12.,8.98,.95,1.10,.18)
    label('U750   3V3',30.65,8.98,.95,1.10,.18)
    # Reserve the open area near the lower left for identity and probe order.
    line((1.9,28.0),(18.2,28.0),.24)
    line((1.9,28.0),(1.9,40.5),.24)
    label('C2    CONTROL',10.1,30.7,1.22,1.67,.27)
    label('DISTRIBUTED   450',10.1,33.5,.94,1.08,.17)
    label('REV 1   /   HOLD',10.1,35.8,.94,1.08,.17)
    label('NO POWER',10.1,39.25,1.25,1.37,.23)
    line((4.25,40.5),(15.95,40.5),.20)
    label('SWD   /   TP7301 - 05',13.0,46.1,.91,1.10,.18)
    label('DIO   CLK   RST   3V3   G',13.0,48.5,.90,1.00,.16)
    line((2.8,50.1),(23.2,50.1),.16)
    label('JTAG   /   TP8310 - 13',13.,52.4,.91,1.10,.18)
    label('TMS   TCK   TDI   TDO',13.,54.8,.90,1.,.16)
    line((2.8,56.45),(23.2,56.45),.16)
    label('X   LEAVE OPEN',13.,59.,.94,1.,.16)
    label('REFS ON REAR',16.65,65.25,.96,1.07,.17)
    # Service and harness identifiers beside the accessible sites.
    for x,msg in zip((22.5,25.5,28.5),('3V3','G','5V')):
        label(msg,x,30.36,.78)
    label('U736   12V',24.,34.25,.82)
    label('U31003',24.7,48.2,.83,angle=90)
    label('U704   5V',46.,24.40,.84)
    label('U714   3V3',56.35,24.40,.84)
    label('U707',122.,57.,angle=90)
    label('CAN',126.,69.05)
    label('CLK',145.,3.3,1.,1.14,.18)
    label('U1801',145.,25.75)
    label('FLOAT T / R',145.,19.65)
    for y,msg in [(37.,'RX'),(39.75,'EN'),(43.4,'D')]:
        label(msg,139.45 if msg=='EN' else 139.25,y,.74)
    for x,y,msg in [(116.85,22.7,'K2601'),(126.6,22.7,'K2602'),
                    (116.85,45.05,'K90071'),(126.6,39.5,'K90070')]:
        label(msg,x,y,.83,angle=90)
    label('JTAG',92.4,67.,1.,1.10,.18)
    label('TP8310',86.475,60.595,.77)
    for i,name in enumerate(('MS','CK','DI','DO','G')):
        x,y=(98.925,56.625) if name=='G' else (86.6+3.05*i,57.)
        label(name,x,y,.74)
    for i,name in enumerate(('P','D','I','R')):
        label(name,86.6+3.05*i,64.12,.76)
    label('SWD',70.2,48.65,.8,angle=90,margin=.145)
    for x,text in ((30,'P'),(36,'N')):
        label(text,x+1.50,55.60,.90,1.1,.18)
    label('STOP',117.25,29.25,.72)


def identifiers(ink):
    """Local front labels for all active packages and service points."""
    horizontal=[
        ('Q2601',135.,8.2),('Q90059',138.2,26.),
        ('L740',13.65,26.4),('L750',36.15,26.4),('TP7301',72.55,45.575),
        ('U1802',101.8,32.375),
        ('U530',98.8,28.825),('U531',86.225,24.25),('U1855',112.2,19.05),
        ('U1856',112.2,22.60),('U1806',103.2,58.20),('U1807',44.6,10.25),
        ('U1857',57.2,21.80),('U1859',55.2,37.60),('U1880',80.4,59.40),
        ('U781',55.475,8.20),('U782',66.975,8.20),('F740',82.7,10.375),
        ('BR',105.2,19.),('SET',89.75,30.5),('FB',45.05,17.40),('BR',62.4,27.40),
        ('P',60.6,17.2),('SET',62.,22.),('END',131.8,48.60),('DIS',74.4,62.20),
        ('LIVE',77.6,62.20),('FAN',157.,38.40),('AUX',116.8,5.20),('PK',94.,30.20)]
    vertical=[
        ('U701',80.6,39.10),('X701',78.075,16.925),('X1801',100.35,57.55),
        ('U505',98.6,10.40),('U8401',91.8,12.175),
        ('U711',114.4,11.4),('U1850',47.,21.4),('F1401',90.4,12.625),
        ('POST',91.45,17.4),('PWM',113.,45.2)]
    for angle,sites in ((0,horizontal),(90,vertical)):
        for msg,x,y in sites:
            ink.text(msg,x,y,.70 if msg=='U1807' else .77,angle=angle)


def rear(ink):
    """A mirrored reference linked to each native footprint."""
    board=ink.board
    seen={}
    for row in rows(HERE/'References.csv'):
        ref=row.pop('Ref')
        x,y,angle,w,h,s=map(float,row.values())
        assert ref not in seen and angle in (0,-90)
        assert min(h/1.,s/.15,w/.7)>=1.
        field=board.fp[ref].Reference()
        field.SetLayer(BACK)
        field.SetVisible(True)
        field.SetTextSize(k.VECTOR2I_MM(w,h))
        field.SetTextThickness(mm(s))
        field.SetKeepUpright(False)
        field.SetMirrored(True)
        field.SetTextAngleDegrees(angle)
        field.SetPosition(pt(x,y))
        l,t,r,d=text_box(field)
        field.SetPosition(pt(2*x-(l+r)/2,2*y-(t+d)/2))
        bb=(x-(r-l)/2,y-(d-t)/2,x+(r-l)/2,y+(d-t)/2)
        assert not list(ink.collisions(bb,margin=.17)),(ref,bb,list(ink.collisions(bb,margin=.17)))
        ink.marks[ref]=bb
        seen[ref]=(x,y)
    assert seen.keys()==board.fp.keys()
    # Check for ambiguous transpositions in both directions of projection.
    for ref in sorted(CIRCUIT):
        xy=board.placed[ref]
        label=seen[ref]
        dist=math.dist(xy,label)
        assert dist<2.,(ref,dist)
        assert all(dist<math.dist(xy,seen[r]) and dist<math.dist(label,board.placed[r])
                   for r in CIRCUIT if r!=ref),ref
    write=ink.text
    write('C2   /   REAR',11.,29.6,1.16,1.4,.23)
    write('PROJECTED REFS',11.,32.4,.92,1.1,.18)
    write('FIT FRONT ONLY',11.,34.9,.92,1.1,.18)
    ink.line((2.6,37.),(19.4,37.),.2)
    write('LEAVE OPEN',11.,39.3,.96,1.12,.19)
    write('JP602    R8619',11.,41.9,.89)
    write('R535   R546   R31319',11.,44.4,.86)
    write('R91501    R91601',11.,46.9,.89)
    ink.line((2.6,49.1),(19.4,49.1),.2)
    write('POWER   31 - 01',11.,51.6,.96,1.12,.19)
    for y,msg in [(54.2,'19 +12     20 G'),(56.7,'22 P+      23 P-'),(59.2,'24 O+      25 O-')]:
        write(msg,11.,y,.89)


def apply(b):
    front=Ink(b,FRONT)
    terminals(front)
    sites=pin_one(front)
    face(front)
    identifiers(front)
    for ref in sorted(DNP):
        x,y=b.placed[ref]
        for t in (-1,1):
            front.line((x-.14,y-.38*t),(x+.14,y+.38*t),.15)
    back=Ink(b,BACK)
    rear(back)
    assert len(sites)==33
    assert not front.bad+back.bad,front.bad+back.bad
    return front
