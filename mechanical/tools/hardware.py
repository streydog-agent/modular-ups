"""DP1 off-board active hardware in the M01 right-handed station frame.

X to tail, Y to rear, Z from feet to fan. Lengths in mm. All dimensions are
review proposals. Each blade is a through lead in a slotted metal termination
on a PEEK yoke. There is no printed circuit in this carrier.
"""
import math
from collections import Counter
from model import App,Part,V,Piece,rows,write,palette,bounds,positive,apply
import loom
from loom import box,fillets,X,Y,Z
CU='DC8542';TIN='CDD9D6';PEEK='E4D8B9';VMQ='43A6AB'
BODY='26353D';AL='9DAEB3';COAT='086284'
coils={'L501':(57.885,1),'L502':(18.85,-1)}
# Direction signs give XY transforms for the inverted supplier mounting diagram.
# X = Xc + sign * y_down, Y = Yc - sign * x_right.
YC=148.5
BASE=40.5
SEAT=BASE+23.24
PLATE=1.50
JACKET=.15
TOP=SEAT+PLATE+JACKET
LINK=TOP+.15
WIDTH=3.2
EDGE=133.1
def skew(points,z,t):
    return Part.Face(Part.makePolygon([V(x,y,z) for x,y in points+[points[0]]])).extrude(V(0,0,t))

def bend(points,r,w,t):
    """Sheet with constant section normal to planar neutral line, radii measured to centre."""
    p=[V(*q) for q in points];line=fillets(p,[r]*(len(p)-2))
    v=(p[1]-p[0]).normalize().cross(X)
    assert abs(v.Length-1)<1e-7
    rect=[p[0]+X*(i*w/2)+v*(j*t/2) for i,j in ((1,1),(-1,1),(-1,-1),(1,-1))]
    s=line.makePipeShell([Part.makePolygon(rect+[rect[0]])],True,False)
    assert s.isValid() and len(s.Solids)==1 and abs(s.Volume-w*t*line.Length)<1e-4
    return s,line.Length
def join(*items):
    s=items[0].multiFuse(list(items[1:])).removeSplitter()
    assert s.isValid() and len(s.Solids)==1
    return s.Solids[0]

def insulated(copper,outer,joint,openings=()):
    shell=outer.cut(copper)
    for q in [joint,*openings]:shell=shell.cut(q)
    shell=shell.removeSplitter()
    assert shell.isValid() and len(shell.Solids)==1
    return shell

def mounting(shape,x,y,wx,wy,z,h):
    if shape=='round':return Part.makeCylinder(wx/2,h,V(x,y,z))
    return box(x-wx/2,y-wy/2,z,wx,wy,h)

def create(parts,D):
    def add(family,key,title,s,color,part=''):
        assert s.isValid() and len(s.Solids)>0,(key,title)
        parts.append(Piece('Source',family,'MP_'+key,title,color,s,part))
        return s
    def link(key,title,s,color,part=''):return add('Conductors',key,title,s,color,part)
    terminals=rows(D.parents[1]/'verification/magnetics/Terminals.csv')
    contacts=[p for p in rows(D/'Lands.csv') if p['board']=='Power']
    lines=[];reg=[];endpoints=[];clips=[]
    for ref,(xc,sign) in coils.items():
        def put(suffix,label,s,color,part=''):
            return add(ref,ref+'_'+suffix,ref+' / '+label,s,color,part)
        def slab(w,d,z,h):return box(xc-w/2,YC-d/2,z,w,d,h)
        # Package and bobbin extents are filled. Colour boundaries are illustrative.
        # 16.97 maximum short dimension. 26.92 and 23.24 nominal from 932-2.
        put('Body','AGP2923-103KL / occupied body',slab(16.97,26.92,BASE,21.74),BODY,ref)
        put('Base','terminal shoulder',slab(16.97,26.92,SEAT-1.5,1.5),'4B5958')
        # Split pedestal supplies a conduction path without a wraparound metal clamp.
        # The insulating foot and cap carry the entire body. Pins are unloaded.
        put('Bond','floor bond',slab(15,25,9,.2),VMQ,'A1')
        pedestal=slab(15,25,9.2,30.5)
        pedestal=pedestal.cut(box(xc-4.5,YC-13,12,9,26,24.8)).removeSplitter()
        put('Pedestal','hollow floor pedestal',pedestal,AL,'P1')
        put('Bed','compliant dielectric thermal bed',slab(15,25,39.7,.8),VMQ,'P2')
        plate=slab(19.0,27.8,SEAT,PLATE)
        # Two independent keeps and bonded sidewalls take load to the pedestal.
        for side,direction in [('L',-1),('R',1)]:
            xx=xc+direction*9.0
            keep=box(xx-.5,YC-10,30,1,20,SEAT-30)
            toe=box(xc+(7.5 if direction==1 else -8.5),YC-10,30,1,20,8.5)
            put('Side'+side,'pedestal side stay',join(keep,toe),PEEK,'P3')
        for p in terminals:
            k=p['pin'];c=p['shape']
            x=round(xc+sign*float(p['y_down_mm']),6)
            y=round(YC-sign*float(p['x_right_mm']),6)
            a,b,u,v=(float(p[k]) for k in ['lead_y_mm','lead_x_mm','opening_y_mm','opening_x_mm'])
            h=float(p['projection_nom_mm'])
            plate=plate.cut(mounting(c,x,y,u,v,SEAT-.1,PLATE+.2))
            lead=put(k,p['role'],mounting(c,x,y,a,b,SEAT,h),TIN)
            reg.append([ref,k,x,y,round(SEAT,4),c,a,b,u,v,round((u-a)/2,4),round((v-b)/2,4),h,'HOLD'])
            if c=='round':continue
            shunt=k=='1'
            j=('J591' if shunt else 'J551') if ref=='L501' else ('J592' if shunt else 'J590')
            row,=[p for p in contacts if p['ref']==j]
            net=row['net'].lstrip('/')
            assert row['face']=='B.Cu' and (net==('L'+ref[-1]+'_IN' if shunt else 'SW'+ref[-1]))
            cx=77-float(row['u'])+{'J590':.47,'J551':.55}.get(j,0.);cy=107+float(row['v'])
            assert (float(row['width']),float(row['depth']))==(5.,7.)
            # Side by side against the J105A/B allocations, then both turn down
            # in the clear slot between the dock keepouts and C502 sleeve.
            tx=cx if not shunt else (55.07 if sign==1 else 18.50)
            start=cy-(2.6 if shunt else 1.85)
            foot=4.4
            joint=link(j+'_Joint',j+' / '+net+' pad bond',box(cx-1.6,start,88.65,3.2,foot,.20),TIN,'A2')
            def form(w,t):
                tang=cy+1.8
                if shunt:
                    head=skew([(cx-w/2,start),(cx+w/2,start),(cx+w/2,tang),
                               (tx+w/2,125.6),(tx+w/2,127),(tx-w/2,127),(tx-w/2,125.6),
                               (cx-w/2,tang)],88.5-t/2,t)
                    entry=127
                else:head=None;entry=start
                s,l1=bend([(tx,entry,88.5),(tx,EDGE,88.5),(tx,EDGE,84)],1.30,w,t)
                q,l2=bend([(x,EDGE,69),(x,EDGE,LINK),(x,y+3.5,LINK)],1.30,w,t)
                # Offset the web of the second pair, keeping its bends parallel.
                bx=[V(tx+i*w/2,EDGE+j*t/2,84) for i,j in ((1,1),(-1,1),(-1,-1),(1,-1))]
                mid=Part.Face(Part.makePolygon(bx+[bx[0]])).extrude(V(x-tx,0,-15))
                pieces=[s,mid,q]
                if head is not None:pieces.append(head)
                total=l1+l2+math.hypot(15,x-tx)-3.5
                if shunt:total+=foot+math.hypot(125.6-tang,tx-cx)+1.4
                return join(*pieces),total
            blank,length=form(WIDTH,.30)
            slot=mounting('rect',x,y,u,v,TOP-.1,.5)
            copper=link(j+'_Cu',j+' / '+net+' to '+ref+'.'+k,blank.cut(slot),CU,j)
            outer,_=form(3.6,.6)
            guard=box(x-1.8,y-3,TOP+.3,3.6,6.5,.25)
            opening=mounting('rect',x,y,u,v,SEAT,PLATE+2)
            jacket=link(j+'_Jacket',j+' / insulation',insulated(copper,outer,joint,[guard,opening]),COAT if shunt else 'E88531','I1')
            # Solder volume represented inside the aperture and up to a witness lip.
            toe=mounting('rect',x,y,u,v,TOP,.3)
            lip=mounting('rect',x,y,u+.6,v+.6,TOP+.3,.5)
            link(j+'_Toe',j+' / '+ref+'.'+k+' terminal fill',join(toe,lip).cut(lead),TIN,'A3')
            lines.append([j,net,ref+'.'+k,length,3.2,.3,1.3,math.hypot(3.8,tx-cx) if shunt else 0])
            endpoints.append((j,cx,cy,x,y))
            # Bond each jacket to the yoke just ahead of its exposed toe.
            clips.append((j,x,y,ref))
        put('Plate','slotted insulating yoke',plate,PEEK,'P4')
    for j,x,y,ref in clips:
        # Cured saddles wrap the insulated strip, clear both blade and support holes.
        ret=box(x-2.2,y-5.8,TOP-JACKET,4.4,1.6,1.1)
        jacket=next(p.shape for p in parts if p.key=='MP_'+j+'_Jacket')
        cu=next(p.shape for p in parts if p.key=='MP_'+j+'_Cu')
        ret=ret.cut(jacket).cut(cu).removeSplitter()
        add(ref,j+'_Stay',j+' / bonded saddle',ret,VMQ,'P5')
    input_path(link,lines)
    return_path(add,D)
    cooler(add)
    if D is not None:
        write(D/'Registration.csv','part pin X Y seat_Z shape width depth cut_width cut_depth X_inset Y_inset projection status',reg)
        output=[]
        for j,n,d,l,w,t,r,oblique in lines:
            # Correct for oblique webs by conservative normal cross section.
            eff=(8.3 if j=='J589' else 3.8)/oblique if oblique else 1
            resistance=1.724e-5*1.3144*((l-oblique)+oblique/eff)/(w*t)*1000
            output.append([j,n,d,round(l,5),w,t,r,round(w*eff,4),round(resistance,6),'HOLD'])
        write(D/'Formed.csv','start net end length_mm width_mm thickness_mm radius_mm min_width_mm hot_Cu_mOhm status',output)
        write(D/'Terminations.csv','pad station_X station_Y blade_X blade_Y',endpoints)

def return_path(add,D):
    # PGND W01. Pull the under-board passage toward the left wall, allowing
    # a free rear drop for the L502 pair. Other transitions follow W01.
    path=[(20.5,100,95.5),(20.5,94.5,95.5),(7.4,94.5,95.5),(7.4,94.5,87.15),
          (10.46,94.5,87.15),(10.46,134.4,87.15),(7.1,134.4,87.15),(7.1,134.4,22),
          (7.1,128.6,16.2),(7.1,128.6,10.25),(33,128.6,10.25),(42,128.6,11.95),
          (72,128.6,11.95),(72,122.5,11.95)]
    route=loom.Loom()
    route.sweep('M06','PGND','J552.1','J563.1',path,[3.5,1.6,1.1,1.94,1.94,1.35,3,3,1.6,3,3,3],3.6,.6,X)
    add('Conductors','M06','M06 / revised insulated PGND envelope',route.parts['M06'],'C89645','M06')
    write(D/'Return.csv','route vertex X Y Z radius',route.vertices)

def input_path(link,lines):
    # One common total-current blank. An S offset dips below adjacent small
    # parts. A broad transverse flat at the rear bridges from X28 to X62.
    x=21.5;z=86.85;X1=27.8;Y1=132.85
    joint=link('J589_Joint','J589 / L_IN bond',box(x-1.6,109.4,88.65,3.2,4.4,.2),TIN,'A2')
    bottom=link('J562_Joint','J562 / L_IN bond',box(60.4,121.4,13.35,3.2,4.8,.6),TIN,'A2')
    def form(w,t):
        top,l=bend([(x,109.4,88.5),(x,114.3,88.5),(x,116.8,z),(x,117.3,z)],1.30,w,t)
        panel=skew([(x-w/2,117.3),(x+w/2,117.3),(X1+w/2,125.6),(X1-w/2,125.6)],z-t/2,t)
        high,a=bend([(X1,125.6,z),(X1,Y1,z),(X1,Y1,23)],1.30,w,t)
        low,b=bend([(62,Y1,18),(62,Y1,13.20),(62,121.4,13.20)],1.30,w,t)
        # Rounded outside corners may be added after forming trials.
        extra=(w-3.2)/2
        section=[(X1-w/2,23),(X1+w/2,23),(X1+w/2,22+extra),(62+w/2,22+extra),
                 (62+w/2,18),(62-w/2,18),(62-w/2,18.6-extra),(X1-w/2,18.6-extra)]
        pts=[V(q,Y1-t/2,r) for q,r in section]
        bar=Part.Face(Part.makePolygon(pts+[pts[0]])).extrude(V(0,t,0))
        return join(top,panel,high,bar,low),l+a+b+math.hypot(6.3,8.3)+5+62-X1
    strip,length=form(3.2,.30)
    link('J589_Cu','J589 / L_IN to J562',strip,CU,'J589')
    shell=link('J589_Jacket','J589 / double-sided insulation',insulated(strip,form(3.6,.6)[0],joint,[bottom]),'087368','I1')
    # Anchors on the floor and the right-hand L502 yoke. Form in place.
    for ident,host,blank in [('Lower','S04',box(42,131.65,9,6,2.6,14.4)),
                              ('Upper','L502 stay',box(27.6,132.48,47,3.2,6.02,4.5))]:
        anchor=blank.cut(strip).cut(shell).removeSplitter()
        assert len(anchor.Solids)==1 and anchor.Volume < blank.Volume
        link('J589_'+ident,'J589 / anchor to '+host,anchor,VMQ,'P6')
    lines.append(['J589','L_IN','J562',length,3.2,.30,1.30,math.hypot(6.3,8.3)])

def cooler(add):
    def sink(key,title,shape,color,part):add('Cooling',key,title,shape,color,part)
    # One insulated copper shoe across the reverse under channel drains,
    # returning to the roof outside the left edge. No direct drain common.
    sink('Collector','Cu shoe / lateral path to S05',
         join(box(6.55,135.0,87.75,35.1,5.6,.70),box(6.55,135.0,88.45,1.6,5.6,8.35)),CU,'T1')
    sink('CollectorBond','collector to S05',box(6.55,135.0,96.8,1.6,5.6,.20),VMQ,'T2')
    for x,r in [(13.5,'Q602'),(22.2,'Q603'),(30.5,'Q502'),(39.2,'Q503')]:
        sink(r+'_Lower',r+' / lower dielectric TIM',box(x-2.55,135.1,88.45,4.9,5.4,.45),VMQ,'T3')
        sink(r+'_Upper',r+' / upper dielectric TIM',box(x-2.45,135,91.85,4.3,4,.45),VMQ,'T4')
    sink('Bridge','Al bridge to S05',box(10,134.7,92.30,31.15,4.6,4.5),AL,'T5')
    sink('BridgeBond','bridge / S05 bond',box(10,134.7,96.8,31.15,4.6,.2),VMQ,'T6')
    sink('Guard','bridge dielectric skirt',box(9.65,134.35,92.05,31.85,5.3,4.75).cut(
            box(10,134.7,92.0,31.15,4.6,5)),PEEK,'T7')
