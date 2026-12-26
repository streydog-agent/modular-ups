"""Shared A / B interface. Supplier receptacles stay unfrozen, without pin cuts."""
from core import *
import dock
def interface(a):
    h=a.name=='controller'
    b=0 if h else P['source_pitch']
    o=P['body_offset']; r=P['land_depth']
    xyz=P['guides_y_z_r']
    stage='Dock'
    def line(i,name,mat,est,c='trim',note=''):
        return a.line('D'+str(i),name,mat,est,c,stage,note)
    stop=line(10,'Insulated load stop','PEEK 450G',3,'metal','Match grind after bonding. Total height from wall 4.00 +/-0.03.')
    stop.block(b-o,11,16,o,7,7,1.4,'X')
    stop.place(*[(dx,y-11,z-16) for dx in ([0] if h else [0,o-b]) for y,z in product(P['stop_y'],P['stop_z'])])
    for j,(y,z,rad) in enumerate(xyz):
        # Shoulder represents a PTFE isolated base in the interface test.
        length=o-.35
        pin=line(11+j,'Pilot '+str(j+1),'PEEK 450G',12,'metal','Turn coaxial to 0.02. No grease on face.')
        pin.bore(b-o,y,z,rad+2,length,'X',False).bore(b-.35,y,z,rad,P['pilot_land']+.35,'X',False)
        pin.taper(b+P['pilot_land'],y,z,rad,rad-P['pilot_taper'],P['pilot_tip']-P['pilot_land']).place()
        if not h:
            ring=line(13+j,'Pilot bushing '+str(j+1),'PEEK 450G',7,'trim','Ream after fixturing. Bore radius +/-0.02.')
            ring.bore(0,y,z,rad+2.25,o,'X',False).bore(-.1,y,z,rad+P['pilot_clearance'],o+.2,'X').place()
    for side in (['B'] if h else ['B','A']):
        x=b-o if side=='B' else o-r
        rim=line(15 if side=='B' else 16,side+' cassette land','PEEK 450G',25,'case','Face Ra 0.8. Continuous bed and dry rear barrier required.')
        rim.block(x,35,15,r,104,78,5,'X').block(x-.1,40,20,r+.2,94,68,.6,'X',True).place()
    thickness=2*(o-r)
    seal=line(17,'Face seal / seated','VMQ sponge',9,'seal','Knife cut from 2.55 +/-0.08 stock. Model shows compressed height. Inner and outer radii 1.5 / 5.')
    seal.block(b-o+r,36,16,thickness,102,76,5,'X').block(b-o+r-.1,39.5,19.5,thickness+.2,95,69,1.5,'X',True).place()
    if not h:
        rec=line(18,'Latch keeper','17-4 PH H1150',12,'metal','Recessed bond face to end rails. Verify pull proof after conditioning.')
        rec.block(4,4.3,53,5,2.7,14).place((0,0,0),(0,162.7,0))
    # Captured lever and over-centre cartridge are a procurement requirement,
    # not a released mechanism. The outer link and return hook are actual solids.
    for rear in (False,True):
        end='rear' if rear else 'front'
        y=171.5 if rear else 1.0
        l=line(19+int(rear),end.capitalize()+' latch hook','17-4 PH H1150',18,'metal',
               'Wire EDM profile. Finish R0.20 max inside return. Pivot hole 3.10 +0.03/-0. Model in seated position.')
        l.block(b-17,y,56,28.5,1.5,8).block(b+9,167.8 if rear else 2.5,56,2.5,3.7,8)
        l.bore(b-11,y-.1,60,1.55,1.7,'Y').place()
    cartridge=a.line('D21','Draw cartridge with captive lock','RFQ dual proof',48,'case',stage,
                     'Provisional space only. Require two isolated proof channels per latch plus independent seat detector. No release.',cat='BUY')
    for y,lock in [(2.5,.25),(167,173)]:
        shaft=cyl(b-11,1 if y==2.5 else 171.5,60,1.5,1.5,'Y')
        cartridge.shapes.append(compound([box(b-19,y,53,15,4.5,14),shaft,cyl(b-11,lock,60,2.55,.75,'Y')]))
    # Reuse supplier envelopes only. The native parts above supersede all matching L3.2 primitives.
    t=dock.Assembly()
    if not h:dock._upstream(t,'Source','J105A')
    dock._downstream(t,'Head' if h else 'Source',b,'J106' if h else 'J105B')
    for g,n,c,s in t.items:
        if n.startswith(('J18','J38','Floating attachment','Fixed attachment')) or any(
            k in n for k in ['Fixed flange','Insulating plug','Unmapped plug','Floating mount','receiver shroud','Mating envelope']):
            a.refpart('Connector',n,c,s)

def barrier(a):
    """Service aperture, blank cassette and installed elastomer record the rear dry boundary."""
    h=a.name=='controller'
    stage='Dock'
    tag='H' if h else 'S'
    x=-7 if h else 4
    w=3 if h else 2
    copies=[(0,0,0)] if h else [(0,0,0),(76,0,0)]
    cap=a.line(tag+'18','Insulated service cassette','PEEK 450G',21,'dark',stage,
               'Blank until controlled contact and bellows drawings. Remove to service. No wiring holes authorized.')
    cap.block(x,41.25,21.25,w,91.5,65.5,4.75,'X').place(*copies)
    gasket=a.line(tag+'19','Dry cassette edge bead','RTV 3145',2,'seal',stage,
                  'In situ bead. Model installed 0.25 radial joint. Cut away and replace after service, validate cure and adhesion.')
    gasket.block(x,41,21,w,92,66,5,'X').block(x-.1,41.25,21.25,w+.2,91.5,65.5,4.75,'X',True).place(*copies)

def perimeter(a,upper,lower):
    """Recessed closed loops at both horizontal parting lines."""
    h=a.name=='controller'
    x,y,w,d,z=(-75.6,7.4,71.2,256.2,99) if h else (4.4,7.4,77.2,159.2,97)
    # 1.20 x 0.45 compressed foam, shoulder joint. Machine groove at the mating side.
    for l,b in [(upper,z-.1),(lower,8.55)]:
        l.block(x,y,b,w,d,.55,1.65,cut=True,note='Rebate 0.45')
        l.block(x+1.2,y+1.2,b+.10 if l==upper else b,w-2.4,d-2.4,.45,.45,note='Retained island')
    gasket=a.line(('H' if h else 'S')+'20','Lid and base seal','VMQ sponge',11,'seal','Frame',
                  'Cut one closed loop from 0.60 +/-0.03 sheet. Model compressed 0.45. Groove depth +/-0.02. Check squeeze.')
    gasket.block(x,y,8.55,w,d,.45,1.65).block(x+1.2,y+1.2,8.45,w-2.4,d-2.4,.65,.45,cut=True)
    gasket.place((0,0,0),(0,0,z-8.55))
