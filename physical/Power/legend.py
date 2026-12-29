"""White service legend over the fitted Power PCB and its solder openings."""
from board import *
import math

FRONT,REAR=pcb.F_SilkS,pcb.B_SilkS
SIGN={19:'+',20:'-',22:'+',23:'-',24:'+',25:'-'}
CANS=['C502','C552','C553','C554','C555','C9652','C9653','C9654']


def pair_text(i):
    return f'{i:02}'+SIGN.get(i,'')


def box_text(obj):
    poly=pcb.SHAPE_POLY_SET()
    obj.TransformTextToPolySet(poly,0,1500,pcb.ERROR_OUTSIDE)
    return bounds(poly.BBox())


def centered(d,layer,msg,x,y,w=.85,h=1.,stroke=.16,angle=0):
    t=pcb.PCB_TEXT(d.board)
    t.SetLayer(layer)
    t.SetText(msg)
    t.SetTextSize(pt(w,h))
    t.SetTextThickness(mm(stroke))
    t.SetMirrored(layer==REAR)
    t.SetTextAngleDegrees(angle)
    t.SetPosition(pt(x,y))
    l,u,r,v=box_text(t)
    t.SetPosition(pt(2*x-(l+r)/2,2*y-(u+v)/2))
    return t,(x-(r-l)/2,y-(v-u)/2,x+(r-l)/2,y+(v-u)/2)


def inset(box,g):
    a,b,c,e=box
    return (a+g,b+g,c-g,e-g)


def gap(a,b):
    l,u,r,v=a
    x,y,i,j=b
    return max(l-i,x-r,u-j,y-v)


def bores(d):
    return sorted((*xy(t.GetPosition()),t.GetDrillValue()/2.e6)
                  for t in d.board.GetTracks() if t.Type()==pcb.PCB_VIA_T)


class Ink:
    def __init__(self,d,layer,holes):
        self.holes=holes
        self.d=d
        self.layer=layer
        mask=pcb.F_Mask if layer==FRONT else pcb.B_Mask
        self.lands=[]
        self.bodies={}
        self.placed=[]
        self.notes=[]
        self.identifiers=set()
        self.polarity=[]
        for ref,f in sorted(d.f.items()):
            for p in f.Pads():
                if p.IsOnLayer(mask) or p.GetDrillSizeX()>0:
                    self.lands.append((ref+'.'+p.GetNumber(),bounds(p.GetBoundingBox())))
            if f.IsFlipped()==(layer==REAR) and POP.get(ref,{}).get('Population')=='FIT':
                self.bodies[ref]=inset(d.box(ref),.24)
        for ref,(x,y) in MOUNTS.items():
            self.bodies[ref]=(x-3.75,y-3.75,x+3.75,y+3.75)
        for x,y in [(102.9,14.4),(150.1,40.6)]:
            self.bodies[f'M3 {x}']=(x-3.85,y-3.85,x+3.85,y+3.85)
        if layer==REAR:
            self.bodies['K501 underside']=(122.5,63.,127.5,71.)

    def collisions(self,box,omit='',margin=.19):
        a,b,c,e=box
        if min(a,b,WIDTH-c,HEIGHT-e)<.25:
            yield 'edge'
        for name,bb in self.lands:
            if gap(box,bb)<margin:
                yield name
        for name,bb in self.bodies.items():
            if name!=omit and gap(box,bb)<.08:
                yield name
        for name,bb in self.placed:
            if gap(box,bb)<margin:
                yield 'ink '+name

    def clear(self,box,obj=None,dx=0.,dy=0.):
        a,b,c,e=box
        marks=None
        for x,y,r in self.holes:
            if min(x-a,c-x,y-b,e-y)<-r-.11:
                continue
            if obj is None:
                return False
            if marks is None:
                marks=pcb.SHAPE_POLY_SET()
                obj.TransformTextToPolySet(marks,0,1000,pcb.ERROR_OUTSIDE)
            if marks.Distance(pt(x-dx,y-dy))/1.e6<r+.105:
                return False
        return True

    def text(self,msg,x,y,w=.85,h=1.,stroke=.16,angle=0,optional=False,omit='',margin=.19):
        obj,box=centered(self.d,self.layer,msg,x,y,w,h,stroke,angle)
        bad=list(self.collisions(box,omit,margin))
        if not self.clear(box,obj):
            bad.append('via')
        if bad:
            if not optional:
                self.notes.append((msg,x,y,bad))
            return False
        self.placed.append((msg,box))
        self.d.board.Add(obj)
        return True

    def dot(self,x,y,r=.22):
        area=(x-r,y-r,x+r,y+r)
        if next(self.collisions(area),None) or not self.clear(area):
            return False
        t=pcb.PCB_SHAPE(self.d.board)
        t.SetLayer(self.layer)
        t.SetShape(pcb.SHAPE_T_CIRCLE)
        t.SetCenter(pt(x,y))
        t.SetEnd(pt(x+r-.08,y))
        t.SetWidth(mm(.16))
        t.SetFilled(True)
        self.d.board.Add(t)
        self.placed.append(('pin',area))
        return True

    def line(self,x,y,u,v,width=.18,optional=False,omit=''):
        bb=inset((min(x,u),min(y,v),max(x,u),max(y,v)),-width/2)
        bad=list(self.collisions(bb,omit))
        if not self.clear(bb):
            bad.append('via')
        if bad:
            if not optional:
                self.notes.append(('line',x,y,bad))
            return False
        self.d.line(self.layer,width,(x,y),(u,v))
        self.placed.append(('line',bb))
        return True


def pairs(ink):
    front=ink.layer==FRONT
    for i,row in enumerate(PAIRING,1):
        x,y=ink.d.point(row['Power'])
        assert abs(x-35.-(i-1)*2.8)<1e-6 and y==2.5
        assert ink.d.n(row['Power'])==row['Net_P']
        if front:
            row=7.25 if i in (19,20) else 5.30 if 22<=i<=25 else 4.85
            if i==3:
                x,row=41.30,5.15
            ink.text(pair_text(i),x,row,
                     w=.75 if i in SIGN else .82,stroke=.15)
        else:
            ink.text(row['Power'].split('.')[0],x,2.20,w=.82,stroke=.15,angle=90)


def front(ink):
    t=ink.text
    t('POWER  P01',130.,2.95,w=1.35,h=1.60,stroke=.23)
    t('HOLD',145.,2.95,w=1.35,h=1.60,stroke=.23)
    ink.line(138.8,1.65,138.8,4.25,.25)
    t('START',17.5,2.5)
    t('S',23.,4.65)
    t('G',25.8,4.65)
    ink.line(32.7,1.55,32.7,3.45,.3)
    ink.line(84.05,4.55,84.05,6.20,.17)
    ink.line(89.55,4.55,89.55,6.20,.17)
    ink.line(120.5,1.55,120.5,3.45,.3)
    t('BAT -',15.,99.)
    t('BAT +',23.,99.)
    for x,label in [(91.7,'FROM F'),(101.35,'TO F')]:
        t(label,x,94.,angle=90)
    t('P1 +',119.,87.65)
    t('P2 -',128.,87.65)
    for x,y,n in [(5.5,29.,'R414'),(5.5,54.,'R415'),
                  (154.5,57.,'R503'),(154.5,79.,'R504')]:
        t(n,x,y,w=1.0,h=1.15,stroke=.18)
        off=4.95 if x<80 else -4.95
        for i,dy in enumerate((-6.,6.),1):
            t(str(i),x+off,y+dy)
    t('JP401',41.,78.7,w=1.,h=1.15,stroke=.18)
    t('OPEN',41.,81.3,w=1.15,h=1.25,stroke=.20)
    ink.line(37.5,76.95,44.5,76.95,.25)
    ink.line(37.5,83.05,44.5,83.05,.25)
    t('1',35.6,88.)
    t('2',35.6,72.)
    for ref,x,y in [('C502',74.2,80.5),('C552',31.45,15.4),('C553',47.25,84.65),
                    ('C554',94.5,26.5),('C555',96.,62.5),('C9652',147.75,48.25),
                    ('C9653',147.75,60.25),('C9654',95.95,39.35)]:
        t('+',x,y,w=1.25,h=1.25,stroke=.22,omit=ref)
        ink.polarity.append((ref,1,x,y))
    t('-',74.2,90.5,w=1.25,h=1.25,stroke=.22)
    for ref,x,y,a in [
            ('C502',74.2,85.5,90),('C552',38.,18.5,0),('C553',53.5,87.25,0),
            ('C554',93.7,11.25,0),('C555',98.8,72.,90),
            ('C9654',91.,51.80,0),('C9652',136.7,53.,90),('C9653',136.7,65.,90),
            ('K402',17.25,81.,0),('K501',133.45,65.,90),('U9652',126.,7.,0),
            ('L501',60.5,14.85,0),('L502',60.5,73.85,0),
            ('Q502',75.4,36.5,90),('Q503',75.4,27.5,90),
            ('Q602',75.4,61.5,90),('Q603',75.4,52.5,90),
            ('D501',17.6,16.,90),('D506',23.75,43.7,0),
            ('R591',30.20,24.,90),('R592',38.5,57.7,0),
            ('R9670',19.7,84.6,90),('R502',112.,81.95,0),
            ('F9671',31.85,85.5,90),('F9673',111.75,98.,0)]:
        t(ref,x,y,angle=a)
        ink.identifiers.add(ref)
    for i,name in enumerate(('RAW','LV','HV','BUS','NC','G'),1):
        x,y=ink.d.pin('TP302',i)
        t(name,87.50 if i==6 else x,13.0 if i==6 else 13.35,w=.78,omit='C554' if i>=5 else '')
    t('TP302',72.,6.95,w=.82)
    t('K',24.46,30.,w=.82)
    t('K',33.60,36.5,w=.82)
    for ref in ('R591','R592','R9670','R502'):
        x,y=ink.d.point(ref+'.1')
        l,u,r,b=bounds(ink.d.pads[ref+'.1'][0].GetBoundingBox())
        if ref in ('R591','R592'):
            if not ink.dot(l-.85,u+.25): ink.notes.append((ref,'dot',l-.85,u+.25))
        elif ref=='R9670':
            if not ink.dot(l-1.45,b): ink.notes.append((ref,'dot',l-1.45,b))
        else:
            if not ink.dot(r+.85,u+.5): ink.notes.append((ref,'dot',r+.85,u+.5))
    for msg,x,y in [('L1',39.6,35.75),('L2',40.,54.5),('2V5',39.6,49.55),
                    ('IO1',48.1,37.5),('IO2',49.7,41.7),('D',51.,48.7),
                    ('A',53.5,48.7),('10V',82.75,42.5)]:
        t(msg,x,y,w=.82)


def rear(ink):
    t=ink.text
    t('POWER   P01    HOLD',135.,3.65,w=1.05,h=1.25,stroke=.2)
    t('X   OPEN',14.,3.65,w=1.,h=1.15,stroke=.18)
    for x,name in [(23.,'J7845'),(25.8,'J7846')]:
        t(name,x,2.20,w=.82,stroke=.15,angle=90)
    for x,name in [(15.,'J7841'),(23.,'J7840'),(96.,'J7843'),(105.,'J7842'),
                   (119.,'J7844'),(128.,'J554')]:
        t(name,x,97.75)
    t('JP401   OPEN',41.,80.)
    for ref,x,y in [('U310',25.55,93.8),('U311',24.5,54.5),
                    ('U312',86.,26.5),('U313',125.5,85.5)]:
        t(ref,x,y,w=.82,angle=90)
        ink.identifiers.add(ref)
    t('K501',115.,58.85,w=1.,h=1.15,stroke=.18)
    t('K402',20.,72.9,w=1.,h=1.15,stroke=.18)
    for x,y,msg in [(4.75,66.25,'8-'),(4.75,78.75,'1+'),(104.5,58.85,'3+'),
                    (104.5,75.15,'4-'),(131.25,56.75,'1'),(125.55,77.25,'2')]:
        t(msg,x,y)
    for ref in ('L501','L502'):
        for n in (1,2):
            x,y=ink.d.pin(ref,n)
            t(str(n),x,y+(2.6 if n==1 else -2.6))
    t('U9652',126.5,15.5,w=1.,h=1.15,stroke=.18)
    for n in range(1,9):
        x,y=ink.d.pin('U9652',n)
        t(str(n),x+(2.45 if x>120 else -2.45),y)

    t('R414',1.25,29.,angle=90)
    t('R415',4.,54.,angle=90)
    t('R503',156.,57.,angle=90)
    t('R504',156.,78.,angle=90)
    t('+',76.8,80.5,w=1.25,h=1.25,stroke=.22)
    t('-',76.8,90.5,w=1.25,h=1.25,stroke=.22)
    t('C502',80.,85.5)
    for ref in ['C9652','C9653','C9654']:
        p=ink.d.point(ref+'.1')
        n=ink.d.point(ref+'.2')
        for sign,(u,v) in [('+',p),('-',n)]:
            dx,dy=(u-v0 for u,v0 in zip((u,v),((p[0]+n[0])/2,(p[1]+n[1])/2)))
            t(sign,u+dx,v+dy,w=1.1,h=1.15,stroke=.20)


def open_sites(ink):
    if ink.layer==FRONT:
        ink.text('OPEN',36.5,48.7,w=.82)
    for ref,x,y in [('R91701',87.475,38.65),('R97700',148.,25.90),
                    ('R97701',21.25,66.25),('R97702',35.15,51.),
                    ('R90188',119.,72.60),('R90190',6.85,30.4),('R90198',152.1,75.6)]:
        if ink.d.f[ref].IsFlipped()==(ink.layer==REAR):
            ink.text('X',x,y,w=.96,h=1.05,stroke=.19)


def orientation(ink):
    d=ink.d
    for ref in sorted(ink.bodies):
        if ref[0] not in 'UQD':
            continue
        p=d.pads[ref+'.1'][0]
        l,t,r,b=bounds(p.GetBoundingBox())
        x,y=(l+r)/2,(t+b)/2
        if ref.startswith('D') and ref not in ('D501','D506'):
            # Cathode stripe outside pad 1.
            u,v=d.point(ref+'.2')
            dx,dy=(x-u)/max(abs(x-u),abs(y-v)),(y-v)/max(abs(x-u),abs(y-v))
            done=False
            for shift in (.42,.345,.62,.82):
                half=min(.88,max(.30,(b-t if dx else r-l)*.4))
                a=x+dx*((r-l)/2+shift)
                c=y+dy*((b-t)/2+shift)
                if ink.line(a-dy*half,c-dx*half,a+dy*half,c+dx*half,.23,True,ref):
                    ink.polarity.append((ref,1,a,c))
                    done=True
                    break
            if not done:
                ink.notes.append((ref,x,y,'no cathode stripe'))
            continue
        # Dot on the pin-one side. Keep the mark in the space between
        # mask openings, outside the populated component body.
        if ref=='U9652':
            ink.text('1',157.25,y)
            ink.polarity.append((ref,1,157.25,y))
            continue
        left,top,right,bottom=ink.bodies[ref]
        cx,cy=(left+right)/2,(top+bottom)/2
        sx=1 if x>cx else -1
        sy=1 if y>cy else -1
        found=False
        for shift in (.50,.70,.90,1.10):
            dx,dy=((r-l)/2+shift)*sx,((b-t)/2+shift)*sy
            for offx,offy in [(dx,0),(0,dy),(dx,dy),(dx,.45*sy),(.45*sx,dy),
                              (dx,-.45*sy),(-.45*sx,dy)]:
                if ink.dot(x+offx,y+offy):
                    ink.polarity.append((ref,1,x+offx,y+offy))
                    found=True
                    break
            if found:
                break
        if not found:
            ink.notes.append((ref,x,y,'no pin dot'))


def identifiers(ink):
    # Keep the controller, buck and small gate parts readable even where
    # the nominally centred legend would cross a tented via row.
    fixed=[('U501',60.615,40.9,90),('D602',79.65,72.335,0)] if ink.layer==FRONT else [
           ('U7803',58.,13.185,0),('U8201',84.2,48.685,0),('Q7804',64.,18.635,0),
           ('D512',64.,35.685,0),('D513',61.115,30.15,90)]
    for ref,x,y,angle in fixed:
        ink.text(ref,x,y,w=.76,stroke=.15,angle=angle)
        ink.identifiers.add(ref)
    # Omit a local name if no adjacent uncluttered line can carry it.
    # The two assembly drawings always carry every identifier.
    for ref in sorted(ink.bodies,key=lambda s:(s[0]!='U',s)):
        if ref in ink.identifiers or ref[0] not in 'UQDF':
            continue
        l,t,r,b=ink.bodies[ref]
        x,y=(l+r)/2,(t+b)/2
        found=False
        options=[(0.,g) for g in (1.10,1.45,1.80)]
        for delta in (.25,.50,.75,1.00,1.25):
            options.extend((i,g) for i in (delta,-delta) for g in (.95,1.20,1.50))
        for delta,gap in options:
            for u,v,a in [(x+delta,t-gap,0),(x+delta,b+gap,0),(l-gap,y+delta,90),(r+gap,y+delta,90)]:
                if ink.text(ref,u,v,w=.82,angle=a,optional=True):
                    ink.identifiers.add(ref)
                    found=True
                    break
            if found:
                break


def install(d,*,trial=False,holes=None):
    if holes is None:
        holes=bores(d)
    out=[]
    for layer,base in [(FRONT,front),(REAR,rear)]:
        ink=Ink(d,layer,holes)
        pairs(ink)
        base(ink)
        open_sites(ink)
        orientation(ink)
        identifiers(ink)
        if trial:
            print('Face',d.board.GetLayerName(layer),len(ink.placed),'marks')
            print('Omitted',[k for k in sorted(ink.bodies) if k[0] in 'UQDF' and k not in ink.identifiers])
            for report in ink.notes:
                print(*report)
        else:
            assert not ink.notes,ink.notes
        out.append(ink)
    return out


def signature(d):
    from collections import Counter
    items=Counter()
    for g in d.board.GetDrawings():
        face=g.GetLayer()
        if face not in (FRONT,REAR):
            continue
        if g.Type()==pcb.PCB_TEXT_T:
            item=('text',g.GetText(),g.GetTextAngleDegrees(),g.IsMirrored(),xy(g.GetPosition()),
                  g.GetTextWidth(),g.GetTextHeight(),g.GetTextThickness())
            assert g.IsMirrored()==(face==REAR)
            assert g.GetTextHeight()>=mm(1.) and g.GetTextThickness()>=mm(.15)
        elif g.GetShape()==pcb.SHAPE_T_SEGMENT:
            item=('stroke',*sorted([xy(g.GetStart()),xy(g.GetEnd())]),g.GetWidth())
        else:
            assert g.GetShape()==pcb.SHAPE_T_CIRCLE
            item=('dot',xy(g.GetCenter()),g.GetRadius(),g.GetWidth(),g.IsFilled())
        items[(face,*item)]+=1
    return items


def index(d,work):
    """Check the saved native ink, actual pin names and physical reversal."""
    import copy
    template=copy.copy(d)
    template.board=pcb.BOARD()
    inks=install(template,holes=bores(d))
    got,want=signature(d),signature(template)
    assert got==want,(list((want-got).items())[:3],list((got-want).items())[:3])
    assert set(CANS)=={k for k,f in d.f.items() if f.GetFPIDAsString().split(':')[-1].startswith('CP_')}
    positive={'C502':'CAP_P','C552':'L_IN','C553':'L_IN','C554':'HV_LOCAL','C555':'HV_LOCAL',
              'C9652':'BRICK_IN','C9653':'BRICK_IN','C9654':'V12_LOCAL'}
    marks={ref:(x,y) for ref,n,x,y in inks[0].polarity if ref in CANS}
    assert set(marks)==set(positive)
    with (work/'Polarity.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow('Ref Positive Pad1_X_mm Pad1_Y_mm Negative Pad2_X_mm Pad2_Y_mm '
                   'Mark_X_mm Mark_Y_mm Mark_to_plus_mm Mark_to_minus_mm Installed_180 State'.split())
        for ref in CANS:
            p,n=(d.pin(ref,i) for i in (1,2))
            assert d.n(ref+'.1')==positive[ref] and d.n(ref+'.2')=='PGND'
            mark=marks[ref]
            def accepted(physical_plus,physical_minus):
                return (math.dist(physical_plus,p)<.01 and math.dist(physical_minus,n)<.01 and
                        math.dist(mark,physical_plus)+.5<math.dist(mark,physical_minus))
            assert accepted(p,n) and not accepted(n,p),ref
            w.writerow([ref,positive[ref],*p,'PGND',*n,*mark,
                        round(math.dist(mark,p),4),round(math.dist(mark,n),4),
                        'REJECT','HOLD'])
    print(sum(got.values()),'service and orientation marks checked,',
          len(CANS),'inverted capacitor placements rejected.')


if __name__=='__main__':
    install(Layout(pcb.LoadBoard(str(HERE/'Power.kicad_pcb'))),trial=True)
