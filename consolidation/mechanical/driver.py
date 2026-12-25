"""U501 mounting geometry from physical pad centers and PHP0048C drawing 4226381/A."""
from base import V,Part
from screen import rows

def package(board,part,loc,add,body):
    # All coordinates use the same top-view projection on both sides of the board.
    pin={int(row[1]):row for row in board['pads'] if row[0]=='U501' and row[1]}
    assert list(sorted(pin))==list(range(1,50)),pin.keys()
    face=part['face']
    assert face=='B.Cu' and part['package']=='PHP0048C',(face,part['package'])
    assert all(face in row[-1] for row in pin.values())
    u,v=part['origin']
    assert [u,v]==pin[49][3:5]
    # Extract the two in-plane axes from the four side centers, including reflection.
    def axis(i,j):
        return [(pin[j][k]-pin[i][k])/5.5 for k in (3,4)]
    ex,ey=axis(13,24),axis(1,12)
    assert abs(ex[0]*ey[1]-ex[1]*ey[0]+1.)<1e-6, (ex,ey)
    def xy(dx,dy): return u+dx*ex[0]+dy*ey[0], v+dx*ex[1]+dy*ey[1]
    def at(dx,dy,z): return loc(*xy(dx,dy),-1.68-z)
    # Maximum molded body and lead length. Optical index recess is illustrative.
    block=body(loc,u-3.6,v-3.6,-2.88,7.2,7.2,1.04)
    mark=Part.makeCylinder(.43,.10,at(-2.55,-2.55,1.12),V(0,0,-1))
    add('Power','U501   /   '+part['value']+'  PHP0048C','ink',block.cut(mark),'component')
    add('Power','U501   /   pin one','signal',Part.makeCylinder(.41,.08,
         at(-2.55,-2.55,1.12),V(0,0,-1)),'mark')
    # Nominal package exposed pad. Pad 49 is electrically grounded in KiCad.
    ep=body(loc,u-2.3,v-2.3,-1.84,4.6,4.6,.16)
    add('Power','U501.49   /   exposed pad','metal',ep,'lead')
    audit=[];leads=[]
    for i in range(1,49):
        side=(i-1)//12
        along=(i-1)%12*.5-2.75
        def point(radius,x):
            return [(-radius,x),(x,radius),(radius,-x),(-x,-radius)][side]
        px,py=point(4.25,along)
        a,b=xy(px,py)
        assert max(abs(pin[i][3]-a),abs(pin[i][4]-b))<1e-5,(i,pin[i][3:5],[a,b])
        # Section approximates a gull wing within a 1.2 mm max height, 9.2 mm span.
        contour=[(3.60,.47),(3.70,.47),(3.83,.13),(3.93,0.),(4.60,0.),
                 (4.60,.13),(4.00,.13),(3.96,.21),(3.82,.60),(3.60,.60)]
        pts=[at(*point(r,along-.135),z) for r,z in contour]
        vector=at(*point(0,.27),0)-at(*point(0,0),0)
        lead=Part.Face(Part.makePolygon(pts+pts[:1])).extrude(vector)
        leads.append(lead)
        audit.append([i,pin[i][2],a,b,*loc(a,b,-1.6),.27,'HOLD'])
    add('Power','U501.1-48   /   gull wings','metal',Part.Compound(leads),'lead')
    audit.append([49,pin[49][2],u,v,*loc(u,v,-1.6),4.6,'HOLD'])
    rows('U501.csv','pin,net,u_mm,v_mm,x_mm,y_mm,z_mm,lead_width_mm,release',audit)

def passive(part,loc,add,body):
    # Bounding box of the device including terminations. Vendor-specific packages
    # must fall inside these nominal allowances or the assembly needs a new check.
    family=part['package']
    ref=part['ref']
    allowances={'0603':(1.75,.95,1.),'0805':(2.20,1.40,1.45),
                '1206':(3.40,1.80,1.9),'SOD-323':(2.70,1.35,1.00),
                'SOT-323':(2.45,2.20,1.10),'PowerDI-123':(3.90,1.93,1.00)}
    dimensions=next((v for k,v in allowances.items() if k in family),None)
    assert dimensions,(ref,family)
    w,d,h=dimensions
    if round(part['angle'])%180:w,d=d,w
    x,y=part['origin']
    dz=.08 if part['face']=='F.Cu' else -1.68-h
    color={'R':'signal','C':'gold','D':'ink','Q':'ink'}[ref[0]]
    add('Power',ref+'   /   '+part['value'],color,body(loc,x-w/2,y-d/2,dz,w,d,h))
