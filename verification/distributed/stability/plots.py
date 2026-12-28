"""Deterministic, standalone engineering plots. Generation needs only NumPy."""
from html import escape
import numpy as np

ink='#13273c'
teal='#007b75'
rust='#ba4323'
blue='#3a59af'
slate='#52657b'

class Figure:
    def __init__(self,title,subtitle):
        self.svg=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1180 810" role="img">',
                  f'<title>{escape(title)}</title><desc>{escape(subtitle)}</desc>',
                  '<rect width="1180" height="810" fill="#eef2f6"/>',
                  '<g font-family="DejaVu Sans, sans-serif">']
        self.text(30,40,title,26,ink,bold=True)
        self.text(30,67,subtitle,15,slate)
        self.text(1150,37,'#108    /    HOLD',16,rust,'end',True)

    def text(self,x,y,label,size,color,align='start',bold=False):
        weight='700' if bold else '400'
        self.svg.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" '
                        f'font-weight="{weight}" text-anchor="{align}" fill="{color}">'
                        f'{escape(str(label))}</text>')

    def line(self,x,y,a,b,color,dashed=False,width=1):
        dash=' stroke-dasharray="6 4"' if dashed else ''
        self.svg.append(f'<path d="M{x:.1f},{y:.1f} L{a:.1f},{b:.1f}" stroke="{color}" '
                        f'stroke-width="{width}"{dash}/>')

    def panel(self,k,title,xt,yt,xlabel,series,levels=(),logx=False,logy=False):
        left=20+k%2*577
        top=87+k//2*354
        x0=left+61; y0=top+83
        width=479; height=204
        self.svg.append(f'<rect x="{left}" y="{top}" width="563" height="340" rx="10" fill="white"/>')
        self.text(left+20,top+28,title,17,ink,bold=True)
        def scale(v,t,log):
            if log: return np.log10(v/t[0])/np.log10(t[-1]/t[0])
            return (v-t[0])/(t[-1]-t[0])
        def xx(v): return x0+width*scale(v,xt,logx)
        def yy(v): return y0+height*(1-scale(v,yt,logy))
        for v in xt:
            x=xx(v)
            self.line(x,y0,x,y0+height,'#e1e7ec')
            self.text(x,y0+height+18,f'{v:g}',12,slate,'middle')
        for v in yt:
            y=yy(v)
            self.line(x0,y,x0+width,y,'#dbe3ea')
            self.text(x0-7,y+4,f'{v:g}',12,slate,'end')
        self.text(x0+width/2,y0+height+40,xlabel,13,slate,'middle')
        for v in levels:
            self.line(x0,yy(v),x0+width,yy(v),slate,True,1.5)
        self.svg.append(f'<clipPath id="window{k}"><rect x="{x0}" y="{y0-2}" '
                        f'width="{width}" height="{height+4}"/></clipPath>')
        leg=left+21
        for name,color,(t,q) in series:
            self.line(leg,top+54,leg+18,top+54,color,False,3)
            self.text(leg+25,top+58,name,13,color)
            leg+=40+8*len(name)
            a,b=np.searchsorted(t,[xt[0],xt[-1]])
            view=slice(max(a-1,0),min(b+2,len(t)))
            x,y=xx(t[view]),yy(q[view])
            # Preserve both extrema per plot pixel in chronological order.
            if len(x)>700:
                marks=np.flatnonzero(np.diff(np.floor(x)))+1
                idx=[0]
                for i,j in zip(np.r_[0,marks],np.r_[marks,len(x)]):
                    idx.extend(sorted({i+np.argmin(y[i:j]),i+np.argmax(y[i:j])}))
                idx.append(len(x)-1)
                x=x[idx]; y=y[idx]
            points=' '.join(f'{a:.1f},{b:.1f}' for a,b in zip(x,y))
            self.svg.append(f'<polyline points="{points}" fill="none" stroke="{color}" '
                            f'stroke-width="2.2" stroke-linejoin="round" clip-path="url(#window{k})"/>')

    def render(self):
        return '\n'.join([*self.svg,'</g></svg>',''])

def frequency(curves,imp,rf):
    a=Figure('Regulator, filter and switching interaction',
             '450 W appliance trial    /    sampled return ratio at 1.5 ms    /    equal-input locked and slipping clocks')
    levels=[.1,.3,1,3,10,30,100]
    for k,title,ys,threshold in [
            (0,'A   Return gain  ·  dB',[-60,-40,-20,0,20,40,60],0),
            (1,'B   Unwrapped phase  ·  degrees',[-270,-225,-180,-135,-90,-45],-180)]:
        lines=[(label,color,(curves[key][0],curves[key][k+1]))
               for key,label,color in [('unstable gain','unstable gain',rust),
                      ('trial held','one held',blue),('trial','trial',teal)]]
        a.panel(k,title,levels,ys,'Outer-loop frequency (Hz)',lines,[threshold],True)
    lines=[(label,col,imp[key]) for key,label,col in
           [('low damping','47 µF, ideal CPL',rust),('1 kHz bandwidth','1 kHz CPL',blue),
            ('trial','10 mF trial',teal)]]
    a.panel(2,'C   Source / load impedance magnitude',[30,100,300,1000,3000,10000,50000],
            [.001,.01,.1,1,10],'Disturbance frequency (Hz)',lines,[1],True,True)
    limit=np.ceil(max(abs(rf['collision'][1]))*10)/10
    a.panel(3,'D   SUM ripple  ·  A',[0,2,4,6,8,10],list(np.linspace(-limit,limit,5)),
            'One 100 kHz switching cycle (µs)',
            [('slip collision',rust,rf['collision']),('locked',teal,rf['locked'])])
    return a.render()

def time(duty,loss):
    fig=Figure('Load pickup, rejection and loss of authority',
        'One rising actor    /    450 W at the inverter    /    current through the last modeled nonzero winding interval')
    def lines(source,i,rows):
        return [(label,color,(source[key][0],source[key][i])) for key,label,color in rows]
    fig.panel(0,'A   Inverter pins  ·  V',[0,5,10,15,20,25,30,35],
              [39,41,43,45,47,49,51],'Time from pickup (ms)  ·  45 V alarm, 41 V stop',
              lines(duty,1,[('B5 rise','B5 +16',rust),('trial no buffer','no buffer',blue),
                          ('trial','trial +300',teal)]),[41,45])
    fig.panel(1,'B   Bank after 120 ms with one pack capped  ·  V',
              [120,145,170,195,220,245,270],[44,46,48,50,52],
              'Time from pickup (ms)  ·  load shed at 120 ms',
              lines(duty,6,[('windup transient','windup',rust),
                            ('curtailment transient','conditional integration',teal)]))
    t=loss['S03 leader']
    fig.panel(2,'C   Leader lost at maximum command  ·  A',[-.2,.5,1,1.5,2,2.5,3,3.5,4],
              [0,5,10,15,20,25,30,35],'Time from leader removal (ms)',
              [(s,c,(t[0],t[i])) for s,c,i in [('raw posts',blue,4),('windings',rust,6),('SUM',teal,5)]])
    fig.panel(3,'D   S02 command if S03 dies after voting  ·  ticks',
              [-.2,0,.5,1,1.5,2,2.5,3],[0,100,200,300,400],
              'Time from failure and load rejection (ms)',
              lines(loss,7,[('late S03 vote shed','late withdrawal',rust),
                            ('veto before compare shed','veto in 80 µs',teal)]))
    return fig.render()
