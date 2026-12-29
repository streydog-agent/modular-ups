"""Dimensioned development sheets. Refer to Profiles.csv for every contour."""
from drawing import *
from math import ceil

PROFILE=by('Profiles.csv')
PIERCE=by('Pierce.csv')
BRAKE=by('Brake.csv')
BASE=by('BOM.csv')
NAMES=[
  ('Bed and terminal supports','LD-60 LD-95 LD-99 LD-61'),
  ('Dock and removable shell','LD-70 LD-71 LD-83 LD-84'),
  ('Service panels','LD-11 LD-12 LD-88 LD-85'),
  ('Carrier and rail','LD-13 LD-79 LD-80 LD-81'),
  ('Stiffening webs and fascia','LD-73 LD-74 LD-75 LD-85F'),
  ('Upper links and front mask','LD-76 LD-77 LD-78 LD-06'),
  ('Low-voltage guide and film','LD-65 LD-66 LD-67 PL-01'),
]
COMMENTS={
 'LD-06':'Two isolated pads only. Clear PC. Register to carrier in calibrated nest.',
 'LD-11':'Dress Ø22.5 operator bore. Keep lower rebate clear of the shield.',
 'LD-12':'Keyed FEC mouth. Preserve flat per DXF. Fit shoulders at V2.4 and 31.4, U13.',
 'LD-13':'Clip relief is open on +U. Finish on a backing plate. Gauge actual wing.',
 'LD-60':'Keep both faces flat. Attach lugs and dress before loading. Gauge 0.20 web at post seats.',
 'LD-61':'Thickness includes bond. Two skids. Support only over registered strips.',
 'LD-65':'Pair walls on narrow edges. Deburr and polish all wire-facing surfaces.',
 'LD-66':'Bond both spacers between liners. Keep bore clean and height constant.',
 'LD-67':'Die cut. Register to outer shoe. No proud edges or adhesive in wire lane.',
 'LD-70':'Form first. Gauge OD from bottom. Two wall drills at formed Z44.',
 'LD-71':'Seat on Z0.50. Fit to right of partition. Keep post reliefs open and sole flat.',
 'LD-73':'Partition side support at X-89.8. True the head joint after tacking.',
 'LD-74':'Front inside web at X-71.0. Keep aligned with LD-77.',
 'LD-75':'Rear inside web at X-71.0. Keep aligned with LD-77 and LD-78.',
 'LD-76':'Top edge Z80. Fit between web and head in nest.',
 'LD-77':'Top edge Z80. Join on common X plane with both adjacent webs.',
 'LD-78':'Small link. Fixture on parent, cut last. Dress microtabs to finished size.',
 'LD-79':'Keep two M4 tool approaches open. Join to LD-80 at Z57.5.',
 'LD-80':'Overlap LD-79 and LD-81. Match LD-13 before welding. Preserve rail datum.',
 'LD-81':'Stop at Z78.45 under lid seat. Fit after LD-79 and LD-80.',
 'LD-83':'Spot through fitted cover into LD-82 before tapping. Cones continue below sheet.',
 'LD-84':'Preweld to load-side frame. Keep transfer cheek clear. Do not distort in weld.',
 'LD-85':'Recheck access hole on assembled frame. Protect all exposed window edges.',
 'LD-85F':'Stand clear of operator and FEC service motion. True front edge after tacking.',
 'LD-88':'Mate with tapped shoulders LD-87. Face together. Verify screws below flush.',
 'LD-95':'Fit to bed before finishing taps in pole frame. Seat bottom heads flush.',
 'LD-99':'Fit to bed before finishing taps in rocker shield. Seat bottom heads flush.',
 'PL-01':'Four clear annular adhesive retainers. No squeeze into pilot or onto copper.',
}
def slot(i):
    return (14+199*(i%2),141 if i<2 else 16)

def frame(b,i,k,name,rhs):
    x,y=slot(i)
    b.box(x,y,193,119,None,LINE,.18)
    b.box(x,y+106,193,13,MIST)
    b.box(x,y+106,30,13,DEEP)
    b.text(x+15,y+110.85,k,11,'Bold',WHITE,'center')
    b.text(x+34,y+110.85,name,11,'Bold',INK,limit=100)
    b.text(x+189,y+111,rhs,9,'Bold',DEEP,'right',limit=58)
    return x,y

def vec(p):
    return [float(t) for t in p.split()]

def axis(p):
    return next(('+' if f>0 else '-')+'XYZ'[i] for i,f in enumerate(vec(p)) if abs(f)>.9)

def title(s):
    # Short readable part labels. The instance name remains on each panel.
    import re
    return re.sub(r'(?<=[a-z])(?=[A-Z0-9])',' ',s)

def diagram(b,x,y,w,h,unit):
    k=unit['Part']
    W,H=map(float,[unit['Width_mm'],unit['Height_mm']])
    scale=min((w-17)/W,(h-21)/H)
    u=x+w*.5+6-W*scale*.5
    v=y+h*.5+2-H*scale*.5
    X=lambda a:u+scale*float(a)
    Y=lambda a:v+scale*float(a)
    p=b.doc.beginPath()
    spots=[]
    prev=None
    for r in PROFILE[k]:
        if r['Loop']!=prev:
            if prev is not None:p.close()
            prev=r['Loop']
            p.moveTo(X(r['X1']),Y(r['Y1']))
        if r['Kind']=='LINE':
            p.lineTo(X(r['X2']),Y(r['Y2']))
        else:
            a0,delta=map(float,(r['Start_deg'],r['Sweep_deg']))
            rr=scale*float(r['Radius'])
            cx,cy=X(r['Cx']),Y(r['Cy'])
            if r['Kind']=='CIRCLE':spots.append((cx,cy,rr))
            count=max(5,ceil(abs(delta)/3))
            for j in range(1,count+1):
                a=radians(a0+j*delta/count)
                p.lineTo(cx+rr*cos(a),cy+rr*sin(a))
    p.close()
    b.doc.drawPath(p,fillMode=0,**b.paint(SOFT,INK,.29))
    for x0,y0,r in spots:b.cross(x0,y0,min(r+.5,2.4))
    for q in PIERCE[k]:
        x0,y0=X(q['X_mm']),Y(q['Y_mm'])
        clr=RUST if q['Stage']!='Mill blind' else BLUE
        if q['Stage']!='In CUT':
            b.cross(x0,y0,1.35,clr)
            if float(q['Diameter_mm']):b.circle(x0,y0,float(q['Diameter_mm'])*scale*.5,None,clr,.20)
        if float(q['Counter_mm']):b.circle(x0,y0,float(q['Counter_mm'])*scale*.5,None,clr,.21,[.7,.48])
    if k in BRAKE:
        p=BRAKE[k][0]
        z=X(p['X_mm'])
        b.line(z,Y(p['Y0_mm'])-1.4,z,Y(p['Y1_mm'])+1.4,BLUE,.22,[3,.65,.5,.65])
        b.dim(u,v,z,v,p['X_mm'],v-6.6,ink=BLUE)
        b.text(z+3,v+12,'UP  90°',8.7,'Bold',BLUE,rotation=90)
    b.dim(u,Y(H),X(W),Y(H),val(W,4),Y(H)+4.4)
    b.dim(u,v,u,Y(H),val(H,4),u-5.6,True)
    b.circle(u,v,.68,PETROL)
    b.text(u-.7,v-3.4,'0',7.6,'Mono',PETROL,'right')

def notes(b,x,y,unit):
    k=unit['Part']
    w=72.
    def text(t,col=INK,style='Mono',size=8.7,dy=4.55):
        nonlocal y
        b.text(x,y,t,size,style,col,limit=w)
        y-=dy
    def label(t):
        text(t,PETROL,'Bold',8.4,5)
    label('FLAT    /    U RIGHT     V UP')
    mat=unit['Material']
    text('t '+unit['Thickness_mm']+'    '+mat,INK,'Bold',9.2)
    text('U '+axis(unit['U'])+'    V '+axis(unit['V'])+'    W '+axis(unit['W']),GREY)
    text('O  '+unit['Origin_XYZ'],GREY)
    y-=1.4
    features=PIERCE[k]
    if features:
        label('CENTRES    /    U, V    ·    Ø AND SEAT')
        for f in features:
            a=f['X_mm']+', '+f['Y_mm']
            d='Ø'+f['Diameter_mm']
            c=RUST
            if f['Stage']=='Mill blind':
                d='Ø'+f['Counter_mm']+' x '+f['Depth_mm']+' W'
                c=BLUE
            elif float(f['Counter_mm']):
                d+=' / '+f['Counter_mm']+' '+('W' if f['Entry']=='W side' else 'D')
            elif f['Stage']=='In CUT':c=INK
            text(f'{a:<16}{d}',c,size=8.4,dy=4.25)
    else:
        circles=[r for r in PROFILE[k] if r['Kind']=='CIRCLE']
        radii=sorted(set(float(r['Radius']) for r in PROFILE[k] if r['Kind']=='ARC'))
        if circles:label('CUT    /    U, V    ·    DIAMETER')
        for f in circles:
            a=f['Cx']+', '+f['Cy']
            text(f'{a:<16}Ø'+val(float(f['Radius'])*2))
        if radii:
            text('R  '+' / '.join(val(r) for r in radii),INK)
        text(unit['Loops']+' closed loop'+('s' if unit['Loops']!='1' else ''),GREY,'Plain',9.0)
    if k in BRAKE:
        z=BRAKE[k][0]
        y-=1.4
        label('BEND 01    /    UP 90°')
        text('Ri 1.6    K 0.40    V8')
        text('BA 3.0159   BD 1.7841')
        text('Bend CL at U30.108')
        text('Outside height 83.95')
    y-=1.5
    return b.paragraph(x,y,w,COMMENTS[k],9,4.2,colour=GREY)

def platebook():
    data={r['Part']:r for r in rows('Stock.csv')}
    assert set(data)=={k for _,parts in NAMES for k in parts.split()}==set(COMMENTS)
    b=Book('Fabrication.pdf','Load flat patterns and forming',code='LF',series='Sheet and film')
    for caption,keys in NAMES:
        b.heading(caption,'Face W toward viewer. Green 0 marks the lower-left blank datum. O is its packed XYZ position, except LD-70 at Z0 before forming. Contours use Profiles.csv.','A3     /     DEVELOPMENT')
        for i,k in enumerate(keys.split()):
            p=data[k]
            x,y=frame(b,i,k,title(p['Instance']),p['Profile'].upper()+'      /      '+p['Qty']+' EA')
            diagram(b,x+3,y+3,107,100,p)
            b.line(x+112,y+7,x+112,y+99,LINE,.14)
            q=notes(b,x+116,y+98,p)
            assert q>y+1.,(k,q-y)
        b.end('mm   /   Do not scale   /   Black CUT  ·  Orange secondary bore or 90° seat D datum, W opposite  ·  Blue pocket or bend reference  /  Pierce.csv governs operations')
    b.close()

if __name__=='__main__':platebook()
