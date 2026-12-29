"""Front-side assembly and contact maps. Draw the actual KiCad pad positions."""
from __future__ import annotations

from argparse import ArgumentParser
from collections import Counter
from html import escape
from pathlib import Path
import re
import xml.etree.ElementTree as ET

from substrate import (k,F,HERE,WIDTH,HEIGHT,CIRCUIT,DNP,MOUNTS,PAIRS,
                       rows,point,as_mm,bbox_overlap,box)
from assembly import extract


NAVY='#112a3c'
FIELD='#f5f8f8'
TEAL='#00665e'
DEEP='#00504b'
MINT='#88cdc0'
NOTE='#526878'
PAD='#abc1c8'
VIOLET='#4d3f85'
PLUM='#393365'
AMBER='#f5bb47'
BROWN='#844408'
ROSE='#a4234c'
WHITE='#ffffff'
REF_MONO='DejaVu Sans Mono'
SANS='DejaVu Sans'
VIEWS=HERE/'Views'


def n(value):
    return f'{value:.5f}'.rstrip('0').rstrip('.') or '0'


class Sheet:
    """Unit dimensions are board millimetres. Scale is a print magnification."""
    def __init__(self,title,height=104,scale=4):
        self.s=[]
        self.draw(f'<svg xmlns="http://www.w3.org/2000/svg" width="{n(178*scale)}mm" '
                  f'height="{n(height*scale)}mm" viewBox="-9 -15 178 {height}">')
        self.draw(f'<title>{escape(title)}</title>')
        self.draw('<desc>F.Cu side. Positive u right. Positive v down. '
                  'Dimensions in millimetres. Review only. No build or power.</desc>')
        self.rect(-9,-15,178,height,WHITE)
        self.rect(-6.5,-12.6,1.1,5.25,TEAL)
        self.text('MODULAR UPS    /    DISTRIBUTED 450    /    C2    /    REV 1',-4,-11.95,
                  1.1,TEAL,'start',mono=True)
        self.text(title,-4,-8.55,3.35,NAVY,'start')
        self.text('FRONT    /    160 × 70 mm',103.5,-11.8,1.29,NAVY,'start',mono=True)
        self.text('Power row along the upper edge',103.5,-8.8,1.12,NOTE,'start',bold=False)
        self.rect(138.6,-12.6,27.8,5.25,ROSE,.55)
        self.text('HOLD    /    NO POWER',152.5,-9.99,1.67,WHITE,mono=True)
        self.line(-6.5,-5.25,166.4,-5.25,PAD,.14)
        self.rect(0,0,WIDTH,HEIGHT,FIELD,1.5,NAVY,.20)
        self.draw('<g fill="none" stroke="#93a7ab" stroke-width=".045" stroke-dasharray=".25 .5">')
        for x in range(10,160,10):
            self.draw(f'<path d="M{x} 0V70"/>')
        for y in range(10,70,10):
            self.draw(f'<path d="M0 {y}H160"/>')
        self.draw('</g>')
        for t in range(0,161):
            d=1.0 if t%10==0 else .68 if t%5==0 else .3
            bold=.11 if t%10==0 else .075
            for v,sign in [(0,-1),(70,1)]:
                self.line(t,v+.28*sign,t,v+d*sign,NOTE,bold)
                if t%10==0:self.text(str(t),t,v+2.4*sign,1.22,NAVY,mono=True)
            if t<=70:
                for u,sign in [(0,-1),(160,1)]:
                    self.line(u+.28*sign,t,u+d*sign,t,NOTE,bold)
                    if t%10==0:self.text(str(t),u+2.68*sign,t,1.22,NAVY,mono=True)
        self.text('u →',164.75,-2.6,1.32,TEAL,mono=True)
        self.text('v ↓',-3.95,73.1,1.32,TEAL,mono=True)

    def draw(self,xml):
        self.s.append(xml)

    def rect(self,x,y,w,h,fill='none',r=0,border='none',pen=0):
        self.draw(f'<rect x="{n(x)}" y="{n(y)}" width="{n(w)}" height="{n(h)}" '
                  f'rx="{n(r)}" fill="{fill}" stroke="{border}" stroke-width="{n(pen)}"/>')

    def line(self,x,y,x2,y2,stroke=NAVY,pen=.12):
        self.draw(f'<path d="M{n(x)} {n(y)}L{n(x2)} {n(y2)}" stroke="{stroke}" stroke-width="{n(pen)}"/>')

    def disk(self,x,y,r,color='none',edge='none',pen=0):
        self.draw(f'<circle cx="{n(x)}" cy="{n(y)}" r="{n(r)}" '
                  f'fill="{color}" stroke="{edge}" stroke-width="{n(pen)}"/>')

    def text(self,label,x,y,size,color=NAVY,align='middle',bold=True,mono=False,v=False):
        rotate=f' transform="rotate(-90 {n(x)} {n(y)})"' if v else ''
        self.draw(f'<text x="{n(x)}" y="{n(y+.35*size)}" text-anchor="{align}" '
                  f'fill="{color}" font-size="{n(size)}" font-family="{REF_MONO if mono else SANS}" '
                  f'font-weight="{700 if bold else 400}"{rotate}>{escape(label)}</text>')

    def begin(self,ref,detail):
        self.draw(f'<g id="{ref}"><title>{escape(detail)}</title>')

    def end(self):
        self.draw('</g>')

    def render(self):
        result='\n'.join([*self.s,'</svg>',''])
        ET.fromstring(result)
        return result.encode()


def geometry(p):
    u,v=point(p.GetPosition())
    a,b=as_mm(p.GetSize())
    if round(p.GetOrientationDegrees()/90)%2:
        a,b=b,a
    r=0.
    if p.GetShape()==k.PAD_SHAPE_ROUNDRECT:
        r=p.GetRoundRectCornerRadius()/1e6
    elif p.GetShape() in (k.PAD_SHAPE_CIRCLE,k.PAD_SHAPE_OVAL):
        r=min(a,b)/2
    else:
        assert p.GetShape()==k.PAD_SHAPE_RECT,p.GetNumber()
    return u,v,a,b,r


def fab(fp):
    shapes=[box(g.GetBoundingBox()) for g in fp.GraphicalItems()
            if g.GetLayer()==k.F_Fab and isinstance(g,k.PCB_SHAPE)]
    x1,y1=min(a for a,b,c,d in shapes),min(b for a,b,c,d in shapes)
    x2,y2=max(c for a,b,c,d in shapes),max(d for a,b,c,d in shapes)
    return x1+.05,y1+.05,x2-x1-.1,y2-y1-.1


def key(r):
    return re.match('[A-Z]+',r)[0],int(re.search(r'\d+',r)[0])


def body_sheet(board):
    s=Sheet('Control   /   Assembly map')
    data={r['Ref']:r for r in rows(HERE/'Assembly.csv')}
    order=Counter()
    sizes=[]
    boxes={}
    marks=[]
    fp={f.GetReference():f for f in board.GetFootprints()}
    for ref in sorted(data,key=key):
        q=data[ref]
        f=fp[ref]
        x,y=point(f.GetPosition())
        l,t,r,b=(float(q[v+'_mm']) for v in ('Left','Top','Right','Bottom'))
        w,h=r-l,b-t
        typ=q['Population']
        if typ=='LAND':
            typ='PROBE' if q['Footprint'].startswith('TestPoint:') else 'WIRE'
        order[typ]+=1
        s.begin(ref,f'{ref}   {q["Value"]}   {typ}   u {x:.3f}   v {y:.3f}')
        stroke=TEAL
        text=WHITE
        major=ref[0] in 'UKQX'
        up=h>w+.15 and not major
        limit=max(w,h) if up else w
        size=min(.83,(limit-.26)/(.61*len(ref)+.13))
        width=height=None
        px,py=x,y
        pads=[p for p in f.Pads() if p.IsOnLayer(F) and p.GetNumber()]
        if typ=='HOLE':
            assert ref in MOUNTS
            s.disk(x,y,3.5,'#e0e8ea',NOTE,.065)
            s.disk(x,y,1.35,WHITE,NAVY,.14)
            size=1.06
            text=NAVY
        elif typ=='PROBE':
            assert len(pads)==1
            s.disk(x,y,.98,WHITE,VIOLET,.12)
            size=min(.67,2.42/(.615*len(ref)+.14))
            s.rect(x-1.19,y-.36,2.38,.72,WHITE,.15)
            text=PLUM
        elif typ=='WIRE':
            s.rect(l+.04,t+.04,w-.08,h-.08,'#fff4cf',.21,BROWN,.065)
            multi=len(pads)>1
            for pad in pads:
                u,v,a,d,rad=geometry(pad)
                s.rect(u-a/2,v-d/2,a,d,AMBER,rad)
                if multi:
                    assert len(pads)==4
                    s.text(pad.GetNumber(),u,v,.9,NAVY,mono=True)
            if multi:
                size=.74
                py=y+1.47
            else:
                size=min(size,.75)
            text=NAVY
        else:
            assert typ in {'DNP','FIT'}
            leaving=typ=='DNP'
            stroke=ROSE if leaving else TEAL
            s.rect(l+.04,t+.04,w-.08,h-.08,'#ffdee6' if leaving else '#dcf0ec',
                   .17,stroke,.085 if leaving else .055)
            for pad in pads:
                u,v,a,d,rad=geometry(pad)
                col=PAD
                if pad.GetNumber()=='1' and major:
                    col='#ef8853'
                    # Pin 1 on RGX is a bar. Its lower end is visible
                    # beside the oriented package dot on this front view.
                    if ref in {'U740','U750'}:
                        assert abs(a-.35)<1e-6 and d==2.5
                    marks.append((ref,u,v+.84 if ref in {'U740','U750'} else v,min(a,d)))
                s.rect(u-a/2,v-d/2,a,d,col,rad)
            if major:
                u,v,a,d=fab(f)
                s.rect(u,v,a,d,DEEP,min(.30,a*.09),TEAL,.05)
                size=min(.95,(w-.24)/(.61*len(ref)+.2))
                if ref in {'U701','U1802'}:
                    size=1.72 if ref=='U701' else 2.06
                    py=y-.87
                    s.text('STM32G474' if ref=='U701' else 'MachXO2',x,y+1.18,1.03,MINT,mono=True)
                elif ref.startswith('K'):
                    size=1.28
                    py=y-.59
                    s.text('VO14642A',x,y+1.03,.83,MINT,mono=True)
                elif ref=='U1801':
                    size=1.4
                    py=y-.56
                    s.text('THVD1452',x,y+.92,.78,MINT,mono=True)
                elif ref in ('U740','U750','U8401','U505'):
                    size=.78
            elif ref in ('L740','L750'):
                size=1.2
                s.rect(l+.45,t+.45,w-.90,h-.90,DEEP,.55)
            else:
                size=min(size,.86)
            width=.61*len(ref)*size+.16
            height=size*1.12
            if up:
                width,height=height,width
            s.rect(px-width/2,py-height/2,width,height,stroke if not major else DEEP,.12)
        sizes.append(size)
        a,d=len(ref)*.61*size,.88*size
        if up:a,d=d,a
        boxes[ref]=(px-a/2,py-d/2,px+a/2,py+d/2)
        s.text(ref,px,py,size,text,mono=True,v=up)
        s.end()
    assert order=={'FIT':267,'DNP':7,'WIRE':65,'PROBE':116,'HOLE':4}
    assert len(marks)==33 and min(sizes)>.50
    for ref,b in boxes.items():
        for name,bb in boxes.items():
            assert ref==name or not bbox_overlap(b,bb,.10),(ref,name)
    for ref,u,v,d in marks:
        r=min(.20,d*.38)
        box1=(u-r,v-r,u+r,v+r)
        assert not bbox_overlap(box1,boxes[ref],.025),ref
        s.disk(u,v,r,'#ff9414',NAVY,.05)
    for i,ref in enumerate(PAIRS,1):
        x,y=point(fp[ref].GetPosition())
        assert x==round(35+2.8*(i-1),6)
        s.rect(x-.68,-1.60,1.36,.91,WHITE)
        s.text(f'{i:02}',x,-1.18,.82,BROWN,mono=True)
    s.line(-6.5,75,166.4,75,PAD,.13)
    items=[(0,TEAL,'267 fitted'),(23,VIOLET,'116 cold probes'),(51,AMBER,'71 joints on 65 sites'),
           (87,ROSE,'7 empty'),(109,NOTE,'4 × M2.5'),(132,'#ff9414','Pin 1 on K, Q, U, X')]
    for x,color,word in items:
        s.rect(x,77,1.7,1.7,color,.27)
        s.text(word,x+2.65,77.84,1.37,NAVY,'start')
    s.text('LEAVE OPEN',0,82.15,1.4,ROSE,'start',mono=True)
    s.text('    '.join(sorted(DNP,key=key)),13,82.15,1.41,NAVY,'start',mono=True)
    s.text('Front only. Hand joints and probe contacts use no paste. Check the assembly schedule for values and orientation.',
           0,86.16,1.27,NOTE,'start',bold=False)
    s.text('4×    /    10 mm',140,82.15,1.23,NOTE,mono=True)
    s.line(135,85.8,145,85.8,NAVY,.35)
    for x in (135,140,145):
        s.line(x,85.22,x,86.38,NAVY,.2)
    print('Assembly labels',len(boxes),'minimum type in board mm',round(min(sizes),3))
    return s.render()


def contact_sheet(board):
    """Physical contacts, with pin names and centres read back from native pads."""
    s=Sheet('Control   /   Wiring and test access',height=189,scale=3)
    joints,probes=[],[]
    program={'TP'+str(k) for k in [*range(7301,7306),*range(8310,8314),*range(8317,8320)]}
    for f in sorted(board.GetFootprints(),key=lambda f:key(f.GetReference())):
        ref=f.GetReference()
        x,y=point(f.GetPosition())
        if ref in MOUNTS:
            s.disk(x,y,3.5,'#e0e8ea',NOTE,.065)
            s.disk(x,y,1.35,WHITE,NAVY,.14)
            s.text(ref,x,y,1,NAVY,mono=True)
        elif CIRCUIT[ref]['Population']!='LAND':
            l,t,r,b=box(f.GetCourtyard(F).BBox())
            s.rect(l+.1,t+.1,r-l-.2,b-t-.2,'#e4eaea',.15,'#cdd9dd',.075)
            if ref[0] in 'UKX':
                s.text(ref,x,y,min(.84,(r-l-.3)/(.63*len(ref))),NOTE,mono=True)
        elif f.GetFPIDAsString().startswith('TestPoint:'):
            pad,=f.Pads()
            u,v,a,b,r=geometry(pad)
            assert a==b==1.5 and (u,v)==(x,y)
            net=pad.GetNetname().rsplit('/',1)[-1]
            probes.append((ref,net,x,y))
            color=TEAL if ref in program else VIOLET
            s.begin(ref,f'{ref} on {net}    u {x:.3f}    v {y:.3f}')
            s.disk(x,y,1.1,color)
            s.rect(x-1.21,y-.47,2.42,.94,color,.20)
            s.text(ref,x,y,2.27/(.613*len(ref)),WHITE,mono=True)
            s.end()
        else:
            pads=sorted(f.Pads(),key=lambda p:p.GetNumber())
            s.begin(ref,f'{ref}    Hand joint')
            for p in pads:
                u,v,a,b,r=geometry(p)
                net=p.GetNetname().rsplit('/',1)[-1]
                pin=ref+'.'+p.GetNumber()
                joints.append((pin,net,u,v))
                lab=p.GetNumber() if len(pads)>1 else ref
                s.rect(u-a/2,v-b/2,a,b,AMBER,r,BROWN,.09)
                if len(pads)==1:
                    size=min(.78,max(a,b)*1.12/(len(lab)*.61))
                    w,h=size*.61*len(lab)+.1,.9
                    if b>a:w,h=h,w
                    s.rect(u-w/2,v-h/2,w,h,AMBER,.12)
                    s.text(lab,u,v,size,NAVY,mono=True,v=b>a)
                else:
                    s.text(lab,u,v,.97,NAVY,mono=True)
            if len(pads)>1:
                s.text(ref,x,y+1.76,.88,BROWN,mono=True)
            s.end()
    assert len(joints)==71 and len(probes)==116
    assert program<={r for r,n,x,y in probes}
    for i,ref in enumerate(PAIRS,1):
        j=next(row for row in joints if row[0]==ref+'.1')
        s.rect(j[2]-.75,-1.6,1.5,.91,WHITE)
        s.text(f'{i:02}',j[2],-1.18,.89,BROWN,mono=True)
    s.line(-6.5,75,166.4,75,PAD,.13)
    for x,w,c in [(-5,'71 hand joints',AMBER),(22,'116 probe pads',VIOLET),(51,'Programming subset',TEAL)]:
        s.rect(x,77,1.7,1.7,c,.27)
        s.text(w,x+2.65,77.85,1.37,NAVY,'start')
    s.text('01–31 match Power. TP1202, TP1203, TP8401 and TP8402 are wire joints.',
           165,77.85,1.30,BROWN,'end')
    row=sorted([q for q in joints if q[0].split('.')[0] in PAIRS],key=lambda q:q[2])
    assert [q[0].split('.')[0] for q in row]==PAIRS
    rest=[q for q in joints if q not in row]
    columns=[('POWER',row),('OTHER JOINTS',rest),('PROBES',probes[:39]),
             ('PROBES',probes[39:78]),('PROBES',probes[78:])]
    for ncol,(name,chunk) in enumerate(columns):
        u=-6.6+ncol*34.72
        v=81.5
        c=BROWN if ncol<2 else VIOLET
        s.rect(u,v,33.7,3,c,.24)
        s.text(name,u+.68,v+1.5,1.18,WHITE,'start')
        s.text(str(len(chunk)),u+32.94,v+1.5,1.28,WHITE,'end',mono=True)
        def record(site,net,x,y,yy,header=False):
            code=TEAL if site in program else c
            size=1.10 if header else 1.04
            s.text(site,u+.38,yy,size,code,'start',mono=True)
            s.text(net,u+6.55,yy,size,NAVY,'start',mono=True)
            s.text(x,u+27.57,yy,size,NOTE,'end',False,True)
            s.text(y,u+33.28,yy,size,NOTE,'end',False,True)
        record('PIN' if ncol<2 else 'REF','NET','u mm','v mm',86,True)
        for i,(site,net,x,y) in enumerate(chunk):
            assert len(net)<=17 and len(site)<=9
            yy=88.2+i*1.96
            if i%2==0:s.rect(u,yy-.98,33.7,1.96,'#edf3f5')
            record(site,net,f'{x:.3f}',f'{y:.3f}',yy)
        if ncol==0:
            s.rect(u,149.9,33.7,15,'#ecf3f4',.55)
            for m,line in enumerate(['CLOCK CUPS    /    J1801, J1802','1   REF_TEST     ·     2   CLK_A',
                                     '3   CLK_B     ·     4   CLK_R_ISO',
                                     'Contacts 1 and 4 float here.',
                                     'Keep both separate from PGND.']):
                s.text(line,u+.85,151.72+m*2.76,1.32,TEAL if m==0 else NAVY,'start',mono=True)
    s.line(-6.5,166,166.4,166,PAD,.12)
    s.text('Read from the component side before stacking. Use a cold fixture. No programming, energization or calibration is authorized.',
           -6.5,169.75,1.48,NAVY,'start',bold=False)
    s.text('3×    /    PAD CENTRES IN mm',166,169.75,1.29,NOTE,'end',mono=True)
    print('Hand joints',len(joints),'probes',len(probes))
    return s.render()


def main():
    ap=ArgumentParser(description=__doc__)
    ap.add_argument('--write',action='store_true')
    ap.add_argument('--folder',type=Path,default=VIEWS)
    args=ap.parse_args()
    pcb=k.LoadBoard(str(HERE/'Control.kicad_pcb'))
    extract(pcb,False)
    for name,art in [('Assembly',body_sheet),('Contacts',contact_sheet)]:
        path=args.folder/(name+'.svg')
        drawing=art(pcb)
        if args.write:
            args.folder.mkdir(parents=True,exist_ok=True)
            path.write_bytes(drawing)
        assert drawing==path.read_bytes(),name


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Python assertions required')
    main()
