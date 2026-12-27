"""Millimetre sections of installed B-reps, annotated in a reproducible SVG."""
from html import escape
from assemble import V

INK='#11303d'
TEXT='#375263'
RULE='#c9d7dc'
BLUE='#086981'
AMBER='#a55012'
RED='#ad3329'


class Sheet:
    def __init__(self,code,title,subtitle,w=1440,h=1000):
        self.w,self.h=w,h
        self.data=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">',
                   f'<title>{escape(title)}</title>',f'<desc>{escape(subtitle)}</desc>',
                   '<g font-family="DejaVu Sans, sans-serif">']
        self.box(0,0,w,h,'#ffffff')
        self.box(0,0,w,9,BLUE)
        self.text(38,44,code,16,BLUE,bold=True)
        self.text(38,86,title,34,INK,bold=True)
        self.text(38,119,subtitle,17,TEXT)
        self.box(w-272,24,234,42,'#fff1df')
        self.text(w-155,51,'ENGINEERING HOLD',17,AMBER,'middle',True)
        self.line(38,142,w-38,142,RULE,1.7)
        self.line(38,h-56,w-38,h-56,RULE,1.7)
        self.text(38,h-23,'Dimensions in mm    /    Model section    /    Do not scale    /    0 units, 0 J',16,TEXT)
        self.text(w-38,h-23,'MODULAR UPS    ·    MECHANICAL',15,BLUE,'end',True)

    def text(self,x,y,label,size=16,color=INK,anchor='start',bold=False,rotation=0):
        f='bold' if bold else 'normal'
        self.data.append(f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size}" font-weight="{f}" '
                         f'fill="{color}" text-anchor="{anchor}" '
                         f'transform="rotate({rotation},{x:.2f},{y:.2f})">{escape(str(label))}</text>')

    def line(self,x1,y1,x2,y2,c=TEXT,t=1.2,dash='none'):
        self.data.append(f'<path d="M{x1:.2f},{y1:.2f} L{x2:.2f},{y2:.2f}" stroke="{c}" '
                         f'stroke-width="{t}" stroke-dasharray="{dash}" fill="none"/>')

    def box(self,x,y,w,h,c='none',edge='none',thick=1):
        self.data.append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" '
                         f'fill="{c}" stroke="{edge}" stroke-width="{thick}"/>')

    def arrow(self,x,y,u,v,c=BLUE,t=2):
        self.line(x,y,u,v,c,t)
        d=((u-x)**2+(v-y)**2)**.5
        dx,dy=(u-x)/d,(v-y)/d
        for f in (-1,1):
            self.line(u,v,u-9*dx+f*dy*4,v-9*dy-f*dx*4,c,t)

    def hdim(self,x,u,y,ref,label=None):
        for a in (x,u):
            self.line(a,ref,a,y+6*(1 if y>ref else -1),BLUE)
            self.line(a-4,y+5,a+4,y-5,BLUE,1.6)
        self.line(x,y,u,y,BLUE)
        self.text((x+u)/2,y-6,label or f'{abs(x-u):g}',15,BLUE,'middle',True)

    def vdim(self,y,v,x,ref,label):
        for a in (y,v):
            self.line(ref,a,x+6*(1 if x>ref else -1),a,BLUE)
            self.line(x-5,a+4,x+5,a-4,BLUE,1.6)
        self.line(x,y,x,v,BLUE)
        self.text(x-7,(y+v)/2,label,15,BLUE,'middle',True,-90)

    def section(self,q,axis,offset,fx,fz,style,stroke=.75):
        """Horizontal x for Y section, y for X section. Vertical z for both."""
        direction={'X':V(1,0,0),'Y':V(0,1,0),'Z':V(0,0,1)}[axis]
        for solid in q.Solids:
            paths=[]
            for wire in solid.slice(direction,offset):
                pts=wire.discretize(Deflection=.015)
                if len(pts)<3:
                    continue
                coords=[(p.y if axis=='X' else p.x,p.y if axis=='Z' else p.z) for p in pts]
                paths.append('M'+' L'.join(f'{fx(x):.2f},{fz(z):.2f}' for x,z in coords)+' Z')
            if paths:
                path=' '.join(paths)
                self.data.append(f'<path fill="{style}" stroke="{INK}" stroke-width="{stroke}" '
                                 f'fill-rule="evenodd" d="{path}"/>')

    def finish(self,path,record):
        body='\n'.join(self.data+['</g>','</svg>','']).encode()
        if record:
            path.write_bytes(body)
        elif path.read_bytes()!=body:
            raise SystemExit('Drawing differs: '+str(path))
