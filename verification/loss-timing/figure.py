"""Build the static trace plate from the #50 and #51 CSV readbacks."""
from argparse import ArgumentParser
from csv import DictReader
from html import escape
from pathlib import Path
from xml.etree.ElementTree import fromstring

HERE=Path(__file__).resolve().parent
BLUE='#145b95'
RED='#a64024'
TEAL='#047368'
INK='#122e44'
DIM='#486076'
RULE='#cbd9df'


def read(name):
    with (HERE/name).open() as stream:
        rows=list(DictReader(stream))
    if not all(q['status']=='HOLD' and q['authorized_J']=='0' for q in rows):
        raise ValueError(name)
    return rows


def curve(rows,key,field,units=1.):
    return [(float(q['t_us'])/units,float(q[field])) for q in rows if q['case']==key]


def build():
    projection=read('../outer-loop/Projection.csv')
    corners=read('../outer-loop/Corners.csv')
    sustained={q['case']:q for q in read('../outer-loop/Sustained.csv')}
    switched=read('Switched.csv')
    on='appointment_slow_1_200_39000_650'
    late='late_slow_1_800_39000_600'
    g='G_AAA_slow'
    stock='actual_fitted'
    solid='AAA_standard'
    svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1440" height="1050" viewBox="0 0 1440 1050" role="img">',
         '<title>Transfer, 450 W step and physical withdrawal</title>',
         '<desc>Offline samples of a cold transfer, the head step response, and two distinct current cut schedules at the remote branch. The timings are unverified assumptions.</desc>',
         '<rect width="1440" height="1050" fill="#ffffff"/>',
         '<g font-family="DejaVu Sans, sans-serif">']
    def text(x,y,value,size=18,color=INK,bold=False,align='start'):
        svg.append(f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size}" font-weight="{700 if bold else 400}" text-anchor="{align}" fill="{color}">{escape(str(value))}</text>')
    def line(x,y,X,Y,col=RULE,w=1,dash='none'):
        svg.append(f'<path d="M{x:.2f} {y:.2f} L{X:.2f} {Y:.2f}" fill="none" stroke="{col}" stroke-width="{w}" stroke-dasharray="{dash}"/>')
    def panel(x,y,title,series,xt,yt,xlab,note,limit=None,mark=None):
        text(x,y,title,22,INK,True)
        left=x+65
        right=x+640
        top=y+63
        bottom=y+281
        X=lambda a:left+(right-left)*(a-xt[0])/(xt[-1]-xt[0])
        Y=lambda b:bottom-(bottom-top)*(b-yt[0])/(yt[-1]-yt[0])
        for a in xt:
            line(X(a),top,X(a),bottom)
            text(X(a),bottom+23,a,16,DIM,align='middle')
        for b in yt:
            line(left,Y(b),right,Y(b))
            text(left-10,Y(b)+5,b,16,DIM,align='end')
        if mark is not None:
            line(X(mark),top,X(mark),bottom,DIM,2,'4 5')
        if limit is not None:
            line(left,Y(limit),right,Y(limit),INK,1.8,'7 5')
        for n,(label,col,trace) in enumerate(series):
            xk=x+10+n*309
            dash='8 4' if n==1 else 'none'
            line(xk,y+32,xk+30,y+32,col,3.5,dash)
            text(xk+40,y+38,label,17,col,True)
            if trace[0][0]>xt[0] or trace[-1][0]<xt[-1]:
                raise ValueError('Insufficient horizontal data')
            xy=[]
            for a,b in trace:
                if xt[0]<=a<=xt[-1]:
                    if b<yt[0] or b>yt[-1]:
                        raise ValueError(f'Out-of-frame trace in {title}')
                    xy.append(f'{X(a):.2f},{Y(b):.2f}')
            svg.append(f'<polyline points="{" ".join(xy)}" fill="none" stroke="{col}" stroke-width="3.2" stroke-dasharray="{dash}" stroke-linejoin="round"/>')
        text((left+right)/2,bottom+47,xlab,17,DIM,align='middle')
        text(x+6,bottom+80,note,17,INK)
    text(40,47,'BUS48 from pilot transfer through physical cutoff',32,INK,True)
    text(1395,44,'OFFLINE    /    HOLD    /    0 J',18,RED,True,'end')
    text(41,81,'Each panel starts at its own event. Lines connect selected model samples. The hardware timing remains unverified.',20,DIM)
    line(40,102,1398,102,INK,2)
    line(718,125,718,911)
    line(40,514,1398,514)
    a=float(sustained[on]['sustained_BUS_us'])*.001
    b=float(sustained[late]['sustained_BUS_us'])*.001
    panel(40,142,'A    First pilot power delivered to BUS48  /  W',
          [('Timed forecast',TEAL,curve(projection,on,'BUS_W',1000.)),
           ('Late forecast',RED,curve(projection,late,'BUS_W',1000.))],
          [-1,0,1,2,3,4,5],[0,40,80,120,160],
          'Milliseconds from starter break   ·   2 ms target',
          f'Sustained 81.23 W by {a:.3f} ms and {b:.3f} ms in these trials.',81.231,2)
    new=curve(corners,g,'head_V',1000.)
    prior=curve(corners,stock,'head_V',1000.)
    panel(750,142,'B    450 W linear step at the head  /  V',
          [('Revised, 39 mF',TEAL,new),('Fitted loop, 36 mF',RED,prior)],
          [0,5,10,15,20,25],[44.5,45.5,46.5,47.5,48.5],
          'Milliseconds from appliance step   ·   46.10 V guard',
          f'Sampled lows of {min(v for _,v in new):.3f} V and {min(v for _,v in prior):.3f} V at different frame offsets.',46.10)
    panel(40,554,'C    Assumed demand and solved exports  /  A',
          [('Head demand',BLUE,curve(switched,solid,'load_A')),
           ('Three exports',TEAL,curve(switched,solid,'sum_A'))],
          [0,10,20,30,40,50],[0,5,10,15,20,25],
          'Microseconds from visible fault   ·   35 µs export deadline',
          'DC taper at 20–40 µs leaves 2.6 A of auxiliary demand.',None,35)
    coord=curve(switched,solid,'J104_3_V')
    early=curve(switched,'early','J104_3_V')
    panel(750,554,'D    Remote S03 terminal pair at J104  /  V',
          [('Coordinated cut',TEAL,coord),('Early source cut',RED,early)],
          [0,10,20,30,40,50],[46,46.2,46.4,46.6,46.8,47],
          'Microseconds from visible fault   ·   46.10 V guard',
          f'Sampled lows of {min(v for _,v in coord):.3f} V and {min(v for _,v in early):.3f} V with the same DC taper.',46.10)
    svg.append('<rect x="40" y="940" width="1358" height="88" rx="5" fill="#eaf2f5"/>')
    text(56,968,'Assumed electronic response   /   C and D',17,INK,True)
    text(56,993,'At 46.65 V internal, gates stop at +8 µs and the export ceiling falls from +10 to +32 µs. The early comparison',17,INK)
    text(56,1016,'uses immediate gate loss, normal freewheel and a +4 to +24 µs ceiling. Silent appliance loss has a separate detection delay.',17,INK)
    svg.extend(['</g>','</svg>',''])
    s='\n'.join(svg)
    fromstring(s)
    return s.encode('utf-8')


def main():
    parser=ArgumentParser(description=__doc__)
    action=parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--check',action='store_true')
    action.add_argument('--write',action='store_true')
    args=parser.parse_args()
    out=HERE/'Response.svg'
    data=build()
    if args.write:
        out.write_bytes(data)
    elif data!=out.read_bytes():
        raise ValueError('Regenerate Response.svg from checked CSVs')
    print('Response.svg',len(data),'bytes. HOLD, 0 J.')


if __name__=='__main__':
    main()
