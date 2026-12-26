"""Deterministic vector timing sheet for offline review."""
from schedule import launch


def timing_sheet():
    ink='#142c42'
    muted='#485f71'
    gold='#a3500b'
    blue='#16548b'
    teal='#007769'
    svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1500" height="825" viewBox="0 0 1500 825">',
         '<title>Three DP1 sources at 100 kHz with six interleaved legs</title>',
         '<desc>Timing markers for the three first phases, three internal partners and separate oscillator returns.</desc>',
         '<rect width="1500" height="825" fill="white"/>',
         '<g font-family="DejaVu Sans, sans-serif">']
    def text(x,y,s,size=21,color=ink,bold=False,align='start'):
        svg.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{700 if bold else 400}" '
                   f'fill="{color}" text-anchor="{align}">{s}</text>')
    def line(x,y,xx,yy,color,width=2):
        svg.append(f'<path d="M{x} {y} L{xx} {yy}" stroke="{color}" stroke-width="{width}"/>')
    def mark(x,y,kind):
        if kind==1:
            svg.append(f'<circle cx="{x}" cy="{y}" r="11" fill="{blue}"/>')
        elif kind==2:
            svg.append(f'<path d="M{x-12} {y+10} l12 -22 l12 22z" fill="{teal}"/>')
        else:
            svg.append(f'<path d="M{x-11} {y} l11 -11 l11 11 l-11 11z" fill="white" stroke="{gold}" stroke-width="3"/>')
    def pos(t):
        return round(223+1.185*t,2)
    svg.append(f'<rect width="1500" height="147" fill="{ink}"/>')
    text(48,43,'DP1     /     MODULAR UPS     •     SOURCE TIMING',19,'#98decd',True)
    text(1448,43,'HOLD     /     NO DRIVE',19,'#ffd09a',True,'end')
    text(46,105,'Six phase slots across three battery modules',44,'white',True)
    text(48,189,'100 kHz per leg     •     10 µs cycle     •     10 ns per tick     •     Common launch delay omitted',22,muted)
    for x,k,s in [(65,1,'CH1  /  external SYNCIN'),(513,2,'CH2  /  internal +180°'),(967,3,'SYNCOUT  /  monitor +90°')]:
        mark(x,240,k)
        text(x+25,248,s,22,[gold,blue,teal,gold][k],True)
    text(48,311,'Nominal',19,muted)
    for t,deg in zip([0,167,333,500,667,833,1000],range(0,361,60)):
        x=pos(t)
        text(x,311,f'{deg}°',20,muted,True,'middle')
        line(x,327,x,660,'#d7e0e7')
    edges=[]
    for i in range(3):
        y=377+94*i
        text(48,y+7,f'Source {i+1}',23,ink,True)
        line(pos(0),y,pos(1000),y,'#b7c6d2')
        for k,d in ((1,0),(2,500),(3,250)):
            t=(launch(3,i)+d)%1000
            x=pos(t)
            if k!=3:
                edges.append((x,i,k))
            mark(x,y,k)
            text(x,y+34,str(t),19,[gold,blue,teal,gold][k],True,'middle')
    text(48,656,'Order',20,ink,True)
    for x,i,k in edges:
        text(x,656,f'S{i+1} · CH{k}',20,blue if k==1 else teal,True,'middle')
    svg.append('<rect x="34" y="700" width="1432" height="100" rx="9" fill="#edf3f6"/>')
    text(53,740,'A cold vacancy leaves both slots empty. Loss during operation requires all sources and the inverter to stop.',21,ink,True)
    text(53,775,'Markers show nominal ticks modulo 1,000. Confirm both gate pairs, both switch nodes and both winding currents.',21,muted)
    return '\n'.join(svg+['</g></svg>',''])
