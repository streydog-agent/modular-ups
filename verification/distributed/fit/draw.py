"""Dimensioned SVG projections from the same B7 gauge poses as Trial.FCStd."""
from html import escape
from math import prod
from model import X,Y,DEPTH,PITCH,FRONT,BLANK,DC,CAP

INK='#132c45'
MUTE='#50697f'
GRID='#c9d5db'
TEAL='#007568'
FAIL='#a0352b'
PAPER='#f7f9f8'
COLOR=dict(shell='#d5dee2',oem='#37739a',pcb='#298777',logic='#5ab5a7',wire='#b78478',
           mag='#98482f',force='#d97331',signal='#7865b5',fuse='#f1b735',sense='#2293a1',
           hot='#d15c40',relay='#796394',guard='#899cab',air='#aadaea',fan='#203850',
           bias='#3777a7',metal='#a7bac0',fins='#55a1c1',can='#3184b1',lock='#47586e',
           pos='#c04534',neg='#263949',switch='#275965')


class Page:
    def __init__(self,title,kicker,height=822):
        self.h=height
        self.buf=[f'<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="{height}" '
                  f'viewBox="0 0 1280 {height}" role="img"><title>{escape(title)}</title>',
                  '<g font-family="DejaVu Sans, sans-serif">']
        self.rect(0,0,1280,height,PAPER,'none')
        self.rect(0,0,1280,6,TEAL,'none')
        self.text(43,39,'DISTRIBUTED UPS   /   B7     •     '+kicker,13,TEAL,True)
        self.text(42,84,title,32,INK,True)
        self.text(1238,39,'ENGINEERING HOLD    /    mm',13,FAIL,True,'end')
        self.line(43,106,1237,106,GRID)
    def text(self,x,y,label,size=15,color=INK,bold=False,anchor='start'):
        self.buf.append(f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size}" fill="{color}" '
                        f'font-weight="{700 if bold else 400}" text-anchor="{anchor}">'
                        f'{escape(str(label))}</text>')
    def rect(self,x,y,w,h,fill,edge=GRID,width=1,r=0,opacity=1.):
        self.buf.append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" '
                        f'rx="{r}" fill="{fill}" stroke="{edge}" stroke-width="{width}" opacity="{opacity}"/>')
    def line(self,x,y,u,v,color=MUTE,width=1):
        self.buf.append(f'<path d="M{x:.2f} {y:.2f}L{u:.2f} {v:.2f}" stroke="{color}" stroke-width="{width}"/>')
    def dim(self,x1,x2,y,label):
        self.line(x1,y,x2,y)
        for x in (x1,x2):
            self.line(x,y-5,x,y+5)
        self.text((x1+x2)/2,y-6,label,13,MUTE,True,'middle')
    def mark(self,x,y,t):
        w=len(t)*8.3+16
        self.rect(x-w/2,y-12,w,22,'white','none',1,3,.95)
        self.text(x,y+4,t,13,INK,True,'middle')
    def box(self,b,ox,oy,s,fill=None):
        x,y,_=b.xyz
        w,h,_=b.size
        self.rect(ox+x*s,oy+y*s,w*s,h*s,fill or COLOR[b.kind],PAPER,.9)
    def cable(self,c,ox,oy,s):
        pairs=[(ox+s*x,oy+s*y) for x,y,z in c.path]
        p=' '.join(f'{x:.1f},{y:.1f}' for x,y in pairs)
        color=COLOR['pos' if c.lead.endswith('+') else 'neg' if c.lead.endswith('-') else
                    'signal' if 'logic' in c.lead or 'optical' in c.lead else 'force']
        if c.lead=='PE':
            color=TEAL
        self.buf.append(f'<polyline points="{p}" fill="none" stroke="{color}" '
                        f'stroke-width="{c.diameter*s:.2f}" stroke-linejoin="round"/>')
    def finish(self):
        return '\n'.join([*self.buf,'</g></svg>',''])


def packed(s,stacks):
    d=Page('The transport case exceeds 20 litres','01    /    COLD STORAGE')
    scale=1.365
    y=207
    for k,x in enumerate((68,683)):
        d.text(x-16,145,('01   Lower deck   /   130 high','02   Upper deck   /   102 high')[k],20,INK,True)
        d.dim(x-2*scale,x+(X+2)*scale,y-25,'394 across corner strips')
        d.rect(x,y,X*scale,Y*scale,'#dae4e8',INK,1.8)
        for b in s.items:
            if b.group=='Case' and b.name.startswith(('draw','hinge','lock','end protector')):
                d.box(b,x,y,scale)
        for b in s.zones:
            if (b.xyz[2]>100)!=bool(k) or b.group in ('T01','T02'):
                continue
            d.box(b,x,y,scale,'#eef3f4')
        for b in s.items:
            if b.group=='Case':
                if not k and 'blank' in b.name:
                    d.box(b,x,y,scale)
                continue
            if not k and b.xyz[2]<=41<b.end[2]:
                d.box(b,x,y,scale)
            if k and (b.group in ('AC','OEM') and b.xyz[2]<=179<b.end[2]
                      or b.group=='T03' and b.kind!='shell'):
                d.box(b,x,y,scale)
        if not k:
            for i in range(3):
                xp=x+(8+BLANK+PITCH*(i+.5))*scale
                d.mark(xp,y+28,'S0'+str(i+1))
                d.mark(xp,y+119,'112 × 194')
                d.mark(xp,y+185,'P1 / P2')
            d.mark(x+504,y+99,'K')
            d.mark(x+114,y+349,'6 × 10 mF')
            d.mark(x+335,y+349,'DC   370 × 90')
            d.text(x,y+466,'View at Z = 41   •   K is the passive end cap',15,MUTE)
            d.text(x,y+491,'Three mated sources, travel guards and detached DC bay',15,MUTE)
        else:
            for c in s.cables:
                if c.lead.startswith('T03') or not c.lead.startswith('T'):
                    d.cable(c,x,y,scale)
            d.mark(x+190,y+108,'NTS   264 × 148 cradle')
            d.mark(x+447,y+108,'AC guard')
            d.mark(x+91,y+262,'Positive')
            d.mark(x+91,y+365,'Negative')
            d.mark(x+470,y+310,'Boot')
            d.text(x,y+466,'Third of three lead trays   •   362 × 134 × 34 each',15,MUTE)
            d.text(x,y+491,'Cord tiers shown over OEM   •   hidden forms in native model',15,MUTE)
    d.rect(42,724,1196,71,'#faeae6','none',1,5)
    d.text(59,753,'ALL FITTINGS',13,FAIL,True)
    d.text(59,778,f'394 × 328 × 266   /   {stacks[3][4]:.2f} L',19,INK,True)
    d.text(459,753,'SIMULTANEOUS UPPER LIMIT',13,FAIL,True)
    d.text(459,778,' × '.join(f'{q:.2f}' for q in stacks[4][1:4])+f'   /   {stacks[4][4]:.2f} L',19,INK,True)
    d.text(960,753,'OVER TARGET',13,FAIL,True)
    d.text(960,778,f'+{-stacks[4][5]:.2f} L',20,FAIL,True)
    return d.finish()


def deployed(s):
    d=Page('Six independent leads with the inverter unfolded','02    /    BENCH CLEARANCE',910)
    ox,oy,k=792,518,.588
    zone_colors={'AC':'#684b83','OEM':'#276187','DC':'#2079a5','Key':'#9f7328'}
    for b in s.items:
        if b.group=='Clear':
            d.box(b,ox,oy,k,'#d4ebf2')
        if b.group.startswith('T') and b.kind!='shell':
            d.box(b,ox,oy,k)
    for b in s.zones:
        d.box(b,ox,oy,k,zone_colors.get(b.name,TEAL))
        x,y,_=b.xyz
        w,h,_=b.size
        if b.name!='Key':
            d.text(ox+(x+w*.5)*k,oy+(y+h*.5)*k+5,b.name,13,'white',True,'middle')
    for c in s.cables:
        d.cable(c,ox,oy,k)
    for i,c in enumerate(s.cables[:6]):
        x,y,_=c.path[-1]
        d.text(ox+x*k,oy+(y-141)*k,c.lead.replace('T0',''),14,INK,True,'middle')
    for x1,x2,y,label in ((-1028,-628,440,'400   AC and RC'),(-480,0,440,'480   DC and PE'),
                          (0,452,792,'452 assembled width')):
        d.dim(ox+k*x1,ox+k*x2,y,label)
    for x,t in ((-554,'150'),(224,'150')):
        d.text(ox+x*k,oy+(306 if x<0 else 273)*k,t,14,'#276187',True,'middle')
    d.text(42,160,'Separated air paths',22,INK,True)
    d.text(42,194,'The factory inverter stays horizontal. Blue zones reserve',16,MUTE)
    d.text(42,219,'150 mm at both vents and each module discharge.',16,MUTE)
    d.text(42,244,'Keep grilles clear. Operation inside the case is excluded.',16,MUTE)
    d.text(42,299,'Independent cable paths',22,INK,True)
    d.text(42,333,'Each pack has two 500 mm flexible lengths. Jaw locations',16,MUTE)
    d.text(42,358,'illustrate reach only. The positive jaw carries a fuse pod.',16,MUTE)
    d.text(42,383,'Dock ports and complete captive folds still need proof.',16,MUTE)
    d.text(117,638,'Protected AC',15,INK,True,'middle')
    d.text(444,813,'Horizontal OEM',15,INK,True,'middle')
    d.text(117,663,'104 × 148 mm',13,MUTE,False,'middle')
    d.text(42,717,'This view omits the empty case,',14,MUTE)
    d.text(42,741,'retainers and inactive drawers.',14,MUTE)
    d.text(42,765,'All remain in Trial.FCStd.',14,MUTE)
    d.text(1178,579,'Key',13,INK,True)
    d.line(ox+452*k,579,1169,579,INK)
    d.text(1117,710,'Rear air',14,'#276187',True)
    d.text(1117,732,'clearance',14,'#276187',True)
    d.line(1038,680,1105,710,'#276187')
    d.line(42,844,1237,844,GRID)
    d.text(42,877,'Case removed   /   top view   /   X increases to the right, Y toward the exhaust below',15,MUTE)
    d.text(1237,877,'No operation authorized',15,FAIL,True,'end')
    return d.finish()


def interface(station,pins):
    d=Page('One two-board station and its keyed bus face','03    /    C3 CONTACT PROPOSAL',787)
    d.text(44,150,'Section at Z = 30   /   front to rear',19,INK,True)
    d.text(536,150,'A landing   /   installed coordinates',19,INK,True)
    ox,oy,k=55,187,2.56
    d.rect(ox,oy,112*k,194*k,'#edf2f2',INK,1.5)
    for b in station.items:
        if b.xyz[2]<=30<b.end[2]:
            d.box(b,ox,oy,k)
    d.mark(ox+44,oy+81,'S0')
    d.mark(ox+127,oy+90,'F501')
    d.mark(ox+201,oy+90,'F1101')
    d.mark(ox+145,oy+304,'P1   BUS48')
    d.mark(ox+145,oy+344,'P2   return')
    d.mark(ox+145,oy+386,'S1–12')
    d.mark(ox+145,oy+423,'C1–4')
    d.text(360,215,'External',14,INK,True)
    d.text(360,237,'fuse door',14,INK,True)
    d.line(352,217,262,197,INK)
    d.text(360,500,'Permanent',14,INK,True)
    d.text(360,523,'through pair',14,INK,True)
    d.line(350,512,310,512,INK)
    d.dim(ox,ox+112*k,716,'112 pitch')
    def u(y): return 534+(y-96)*7.25
    def v(z): return 456-(z-12)*7.25
    d.rect(u(96),v(47),98*7.25,35*7.25,'#edf2f2',INK,1)
    for b in station.items:
        if b.name.startswith('A ') and b.xyz[2]<47:
            x,y,z=b.xyz
            a,w,h=b.size
            d.rect(u(y),v(z+h),w*7.25,h*7.25,COLOR[b.kind],PAPER,1.2,3,.75)
    for face,_,name,y,z,net,_ in pins:
        if face!='A':
            continue
        width=27 if name.startswith('P') else 20
        fill='white' if net!='NC' else '#b4362a'
        ink=INK if net!='NC' else 'white'
        d.rect(u(y)-width/2,v(z)-10,width,20,fill,INK,.6,2)
        d.text(u(y),v(z)+4,name if not name.startswith('S') else name[1:],
               11,ink,True,'middle')
    for y,t in ((126.5,'Force'),(149,'Micro-Fit'),(165.5,'Cup'),(181,'Role')):
        d.text(u(y),183,t,13,INK,True,'middle')
    d.text(535,493,'S11 and S12 stay empty at A. Only the cap returns TX to C2/C3.',15,FAIL,True)
    d.text(535,531,'P1 / P2',15,INK,True)
    d.text(634,531,'15 mm pitch   •   10 AWG force   •   two blank cap wells',15,MUTE)
    d.text(535,565,'S1–10',15,INK,True)
    d.text(634,565,'CAN, RUN A, RUN B, HEALTH and DOCK in order',15,MUTE)
    d.text(535,599,'C1–4',15,INK,True)
    d.text(634,599,'Reference test, clock A/B and floating return',15,MUTE)
    d.text(535,633,'Mechanics',15,INK,True)
    d.text(634,633,'Separate latch witnesses, polarized guide and dual cap cams',15,MUTE)
    d.text(535,685,'Window shows Y = 96…194, Z = 12…47. Y increases right, Z up.',14,MUTE)
    d.text(535,710,'Confirm moulded numbers before mapping either mating face.',14,MUTE)
    d.text(44,762,'Engineering gauges only   /   Pins.csv is authoritative for this trial. The CAD and drawing do not certify any mating sequence.',14,MUTE)
    return d.finish()
