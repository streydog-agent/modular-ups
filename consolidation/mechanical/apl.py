"""C502 / KEMET APL90A821LH080. Envelope and retention study, all lengths in mm."""
from base import Part, V
from screen import rows
from math import pi

PART = 'APL90A821LH080'
PACKAGE = 'CP_APL90_LH_Formed_P10'
# Type A exits are straight. Assumed custom lead form, not termination B.
# Body and overall length use the maximum L and L2 independently from
# KEM_A4121_APL90 page 2. The vent profile and end insulators are proxies.
X, Y, Z = 65.5, 147.5, 82.0   # terminal end face centre
L, L2, W, H = 54.3, 56.9, 24.5, 8.5
BANDS = (24., 57.)
RADIUS = 1.5

def block(x, length, width=W, height=H):
    return Part.makeBox(length,width,height,V(x,Y-width/2,Z-height/2))

def package(pin, add, elbow):
    pads = [pin('Power','C502',i) for i in (1,2)]
    assert all(abs(p.x-73)<.001 for p in pads) and abs(pads[0].y-Y-5)<.001 and abs(pads[1].y-Y+5)<.001,pads
    case = block(X-L,L)
    # An inlaid polarity marker visible from below keeps the external bound exact.
    mark = Part.makeBox(3,.55,.05,V(X-5,Y+5-.275,Z-H/2)).fuse(
        Part.makeBox(.55,3,.05,V(X-3.5-.275,Y+3.5,Z-H/2))).removeSplitter()
    add('Power','C502   /   '+PART+' 820u 80V','blue',case.cut(mark))
    add('Power','C502   /   positive mark','mark',mark,'index')
    add('Power','C502   /   vent end','metal',block(X-L2,L2-L,10,H),'vent')
    for i,p in enumerate(pads,1):
        a=V(X,p.y,Z)
        b=V(p.x,p.y,Z)
        c=V(p.x,p.y,91.4)
        # Eyelet/seal dimensions are proxy clearances; lead stock is 42/40.
        wire=elbow(a,b,c,RADIUS,.5)
        seal=Part.makeCylinder(2.5 if i==1 else 1.2,2.5,a,V(1,0,0))
        add('Power','C502.'+str(i)+'   /   seal envelope','trim',seal.cut(wire),'seal')
        add('Power','C502.'+str(i)+'   /   formed lead','gold',wire,'lead')

def install(board, pin, add, elbow):
    part=next(p for p in board['parts'] if p['ref']=='C502')
    assert part['package']==PACKAGE and PART in part['value'] and part['face']=='B.Cu'
    assert not any(p['ref']=='C503' for p in board['parts'])
    pp=sorted(row for row in board['pads'] if row[0]=='C502')
    assert len(pp)==2 and [p[2].lstrip('/') for p in pp]==['HV_LOCAL','PGND']
    package(pin,add,elbow)
    # Insulating open-ended 0.25 wall around case, no coverage at either end.
    # Model a 0.75 mm radial clamp at each station plus the nonconductive
    # carrier and bond between the clamp and laminate. The clamp and film
    # are sized to the maximum case. Nominal or smaller parts need take-up.
    add('Supports','C502   /   dielectric jacket','case',
        block(X-L,L,W+.5,H+.5).cut(block(X-L,L)),'insulator')
    clamps=[]
    for index,x in enumerate(BANDS,1):
        collar=block(x-2,4,W+2,H+2).cut(block(x-2,4,W+.5,H+.5))
        seat=Part.makeBox(4,13,1.65,V(x-2,Y-6.5,87.25))
        # Screen projected holes, including tab holes omitted from the copper
        # solids. The B.Cu planes require a qualified insulating adhesive.
        def edge(u,v):return (max(0,abs(77-u-x)-2)**2+max(0,abs(107+v-Y)-6.5)**2)**.5
        holes=[edge(p[3],p[4])-p[9]/2 for p in board['pads'] if p[9]]
        holes.extend(edge(v[1],v[2])-v[4]/2 for v in board['vias'])
        assert min(holes)>0,(x,'bond intersects a hole')
        add('Supports','C502   /   clamp '+str(index),'orange',collar,'clamp')
        add('Supports','C502   /   insulated seat '+str(index),'trim',seat,'bond')
        force=.014*30*9.80665
        clamps.append([index,x,77-x,34,47,4,13,round(min(holes),4),round(force,3),round(force/(4*13*.5),4),'HOLD'])
    rows('Clamps.csv','seat,x_mm,u_mm,v_min,v_max,width_mm,length_mm,nearest_hole_mm,body_30g_N,single_seat_half_area_MPa,release',clamps)
    # Keep the relief path open to the housing. The physical gap to the wall is
    # 2.6 mm. A release distance and safe direction are not yet established.
    add('Reserved','C502   /   open vent path','trim',block(X-L2-2,2,12,9),'reservation')
    leads=[]
    for p in pp:
        i=int(p[1])
        assert abs(p[9]-1.4)<.001
        dx=77-p[3]-X
        dz=91.4-Z
        length=dx+dz+(pi/2-2)*RADIUS
        stock=42 if i==1 else 40
        radial=(p[9]-1)/2
        leads.append([p[1],p[2],p[3],p[4],round(dx,3),RADIUS,round(dz,3),round(length,4),stock,
                      round(stock-length,4),round(radial,4),round(.5-radial,4),'HOLD'])
    rows('APLLeads.csv','pin,net,u_mm,v_mm,preform_mm,axis_R_mm,rise_mm,axis_mm,stock_mm,trim_mm,radial_mm,max_pitch_error_per_side_beyond_radial_mm,release',leads)
