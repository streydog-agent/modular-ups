"""L3.1 separately supported inverter assemblies. All units mm, left of supervisor.

Only the OEM body dimensions and flange patterns use case drawings 282A / 286B.
No wiring, terminal contact mapping, airflow rating or AC safety release is implied.
See ../interfaces/README.md. The two assemblies are alternatives, never a stacked load.
"""
import math
import FreeCAD as App, Part
V=App.Vector
X=V(1,0,0); Y=V(0,1,0); Z=V(0,0,1)

# installed width, depth, height, DC bay length, OEM body L/W/H
SIZES={False:(300,133,91,26,210,130,55), True:(520,200,109,40,400,184,70)}

def _rounded(x,y,z,w,d,h,r):
    s=Part.makeBox(w,d,h,V(x,y,z))
    return s.makeFillet(r,s.Edges) if r else s

def _ring(x,y,z,w,d,h,r,inner):
    """Aperture cut axially through a rounded outer frame."""
    b=_rounded(x,y,z,w,d,h,r)
    round_y,round_z=inner
    return b.cut(Part.makeBox(w+2,d-2*round_y,h-2*round_z,V(x-1,y+round_y,z+round_z)))

def build(a,large=False):
    g='Upgrade' if large else 'Inverter'
    W,D,H,bay,L,B,h=SIZES[large]
    y0=(D-B)*.5
    mid=D*.5
    x0=-bay-L
    cx=-bay-L*.5
    top=8+h
    def box(*p):return a.box(g,*p)
    def add(*p):return a.add(g,*p)
    def cyl(*p):return a.cyl(g,*p)
    # One self-supporting spine. The mating connector carries no structural load.
    carrier=_rounded(-W,0,5,W-3,D,3,1.2)
    for x in (-W+17,-bay-15):
        for y in (16,D-16):
            cyl('Independent elastomer foot','dark',x,y,0,9,5)
    if large:
        for y in (16,D-16):cyl('Midspan support','dark',cx,y,0,9,5)
    # Catalog case plan. Front/rear plate slots at the supplier pitch.
    flange=Part.makeBox(L,B,1.5,V(x0,y0,8))
    stations=[56.5,90.5,276.5,293.5] if large else [45,165]
    for st in stations:
        # DC input end is on +X. Source drawing measures from this edge.
        x=-bay-st
        for y,dy in ((y0+5.5,-8),(y0+B-5.5,0)):
            pocket=Part.makeCylinder(3.5,4,V(x,y,7))
            slot=Part.makeBox(7,8,4,V(x-3.5,y+dy,7))
            flange=flange.cut(pocket.fuse(slot))
            # The end extrusion rules out a vertical round head from above.
            # A low plate slides in from the edge and is driven from below.
            # Clearance cylinders stand in for tapped holes.
            bore=Part.makeCylinder(2.35,11,V(x,y,4))
            carrier=carrier.cut(bore)
            bridge=_rounded(x-5.5,y-3.5,9.5,11,7,4,.3).cut(bore)
            add('Edge nut / thread reserve', 'gold',bridge)
            cyl('Underside M4 stud allocation','metal',x,y,5,2,8)
            cyl('Underside M4 head allocation','trim',x,y,1.8,4.5,3.2)
    add('Insulated carrier / cold exchange only','case',carrier)
    add('286B / slotted footprint' if large else '282A / slotted footprint','metal',flange)
    model='NTS-1700-148' if large else 'NTS-450-148'
    box(model+' / supplier envelope core','metal',x0+6,y0+10,9.5,L-12,B-20,h-5.5,4)
    for x in (x0,-bay-6):
        box('OEM end plate','trim',x,y0+9,9.5,6,B-18,h-1.5,2.3)
    n=6 if large else 4
    for side in (-1,1):
        for i in range(n):
            y=mid+side*(B/2-14-5*i)
            box('Extrusion rib','shell',x0+10,y-1.45,top-4,L-20,2.9,4,1)
    # Front case relief and unobstructed contrast panel for module ID.
    for j in range(6 if large else 4):
        box('Front rib','trim',x0+13,y0+8,16+5*j,L-26,2,2.5,.75)
    cardw,cardd=(282,56) if large else (174,39)
    box('Nameplate / unqualified module','case',cx-cardw/2,mid-cardd/2,top-4,cardw,cardd,2,.9)
    for dx in (-cardw/2+6,cardw/2-6):
        for dy in (-cardd/2+6,cardd/2-6):
            cyl('Nameplate fastener','metal',cx+dx,mid+dy,top-2,1.45,.55)
    box('Module-family mark','orange',cx-cardw/2+13,mid-cardd/2+5,top-2,3,cardd-10,.5,.22)

    # DC input end. The exhaust opens through the intervening upward plenum.
    radius=26 if large else 16.5
    fy=mid-2;fz=8+h/2
    cyl('Exhaust fan face','ink',-bay,fy,fz,radius,1,'x')
    cyl('Axial fan hub','trim',-bay+1,fy,fz,radius*.24,1.8,'x')
    for scale in (.45,.70,.96):
        ro=radius*scale
        p=V(-bay+1,fy,fz)
        crown=Part.makeCylinder(ro,1,p,X).cut(Part.makeCylinder(ro-1,2,p-X*.5,X))
        add('Exhaust guard','metal',crown)
    for i in range(6):
        strut=Part.makeBox(.8,radius*.75,1.5,V(-bay+2,fy+radius*.25,fz-.75))
        strut.rotate(V(-bay,fy,fz),X,i*60)
        add('Cooling fan spoke','shell',strut)
    # Direct the fan discharge upward and isolate it from the terminal chase.
    # Clear throats span 48.5 x 18 and 67 x 32 above the fan diameters.
    a0,a1=(61,128) if large else (38.5,87)
    for y in (a0-1,a1):
        box('Exhaust chimney cheek','trim',-bay,y,8,bay-8,1,80,.3)
    # A factory-input guard replaces any external loose DC cable. Keep terminal
    # projections clear of the protected face and the fan path.
    ty=mid+(44 if large else 37)
    dx=22 if large else 15
    box('DC terminal guard / crimp hold','dark',-bay,ty-15,10,dx,30,h-7,2)
    for n,col in enumerate(('red','metal')):
        cyl('Polarity key','%s'%col,-bay+dx,ty-7+14*n,26,3.2,1,'x')
        # Keep side facing lugs out of the closing plane. These are guards,
        # not an assertion of installed wire bend or crimp access.
        cyl('Vertical DC termination chase / '+col,col,-bay+dx/2,
            ty-7+14*n,h+3,5 if large else 4,16)
    oy=mid-(50 if large else 39)
    box('Operating switch bezel','ink',-bay,oy-10,30,2.5,20,21,1)
    box('Factory switch / inhibited','red',-bay+2.5,oy-7,34,3,14,13,.9)
    cyl('Chassis bond reservation','gold',-bay,oy,19,4.2,8.3,'x')
    # Flat mating plane. No metal projects beyond the enclosed shutter.
    box('Cold-interface support','trim',-8,31,8,5,98,80,1.3)
    box('J405 | Isolated monitor feed shutter','blue',-3,74,13,3,12,7,.6)
    for which,y in enumerate((42,118)):
        box('Interlock target '+str(which+1),'dark',-3,y-9,29,3,18,38,1.3)
        # Independent lock witness sits outside the latch target.
        cyl('Seat proof target','gold',-3,y,74,3,3,'x')
    add('48 V shroud / isolated data and ID','orange',_ring(-3,56,24,3,48,48,1.1,(3,3)))
    add('Inner polarized bezel','ink',_ring(-3,59,27,2.6,42,42,.6,(2,2)))
    # ID profile represented by a shared coding contact window behind the plane.
    for side,clr in enumerate(('dark','case')):
        box('Captive split shutter / transport','%s'%clr,-3,61+side*19,29,1.8,19,38,.5)
        box('Recessed shutter rib','trim',-1.2,64+side*19,34,.5,13,3,.2)
    box('Supervised variant and lock sensing','glass',-3,63,75,2,34,8,.8)
    box('DC witness','orange',-1,67,77,.5,8,4,.2)
    for k in range(2 if large else 1):
        box('Passive ID indication','gold',-1,81+6*k,77,.5,4,4,.2)
    # Two open cheeks bound the airflow corridor. Supply outlet is inaccessible
    # inside the coupling housing. All exposed receptacles are downstream only.
    guardW=W-bay-L
    throat=22 if large else 17
    panel=guardW-throat
    ox=-W+panel/2
    box('External AC safety allocation / HOLD','case',-W,5,8,panel,D-10,H-13,3)
    box('Sealed OEM access / coupler hold','dark',x0-throat,mid-29,11,throat,58,h-5,2)
    for y in (y0+11,y0+B-15):
        box('Output inlet plenum edge','trim',x0-throat,y,11,throat,4,h-5,1.2)
    # Coupling overhang and top exit clearances are reviewed separately.
    box('Independent protection lid','trim',-W+2,7,H-5,panel-4,D-14,3,1)
    for x in (-W+8,-W+panel-8):
        for y in (15,D-15):
            cyl('Tamper-resistant fastener','metal',x,y,H-2,2,.7)
    box('AC trip indicator panel','ink',ox-15,27,H-2,30,16,1,.4)
    for i,color in enumerate(('metal','gold','red')):
        cyl('Isolated status lens / unlit',color,ox-9+9*i,35,H-1,2.7,1)
    for j in range(9 if large else 6):
        box('Guard stiffener','shell',-W+8,52+j*(D-82)/(8 if large else 5),H-2,panel-16,3,1.9,.8)
    # North American study. Surface indications carry no contact geometry.
    oz=H-31
    box('Outlet surround','orange',ox-21.5,3,oz-22,43,2,44,.8)
    box('Guarded outlet fascia','ink',ox-20,2,oz-20.5,40,1,41,.4)
    cyl('120 V US outlet study','signal',ox,.7,oz,17.5,1.3,'y')
    for x,length in ((ox-6.35,10),(ox+6.35,8)):
        box('Line slot indication','ink',x-1.4,.3,oz+4-length/2,2.8,.4,length,.15)
    cyl('Protective earth indication','ink',ox,.3,oz-8,2.7,.4,'y')
    for xx,col,tag in ((ox-10,'shell','Manual test'),(ox+10,'red','Trip reset')):
        cyl('Button guard','trim',xx,2.5,22,7,2.5,'y')
        cyl(tag,col,xx,1,22,5,1.5,'y')
