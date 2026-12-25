"""Provisional insulated, formed flat copper exits. Source-frame coordinates in mm."""
from base import Part, V
from screen import rows
from math import radians, sin, cos, hypot, pi

R=1.35                           # bend radius at neutral axis
A=radians(48)
Z0=90.90                         # 90.50 board + .05 land + .20 bond + .15 foil midplane
Z1=95.50                         # midway between the side logic reserve and roof
Y_FOOT=115.8
Y_START=111.
Y_END=100.                       # section into future harness
W=3.20
H=.30
RUN=(Z1-Z0-2*R*(1-cos(A)))/sin(A)
Y_HIGH=Y_START-2*R*sin(A)-RUN*cos(A)
DX={'J551':-3.50,'J552':0.,'J553':0.,'J554':3.00}

def folded(center,shift,width,thickness):
    """Blank with skewed central panel. Both bend axes remain parallel to X."""
    lo=center-.5*width
    cross=V(width,0,0)
    def tangent(x,y,z,a,orientation,offset):
        return V(x,y+(offset-orientation*R)*sin(a),
                 z+orientation*R+(offset-orientation*R)*cos(a))
    def bend(x,y,z,orientation):
        def at(a,k):return tangent(x,y,z,a,orientation,k*.5*thickness)
        one=Part.Arc(at(0,-1),at(A/2,-1),at(A,-1)).toShape()
        two=Part.Arc(at(A,1),at(A/2,1),at(0,1)).toShape()
        shape=Part.Wire([one,Part.makeLine(at(A,-1),at(A,1)),two,Part.makeLine(at(0,1),at(0,-1))])
        return Part.Face(shape).extrude(cross),at(A,-1),at(A,1)
    base=Part.makeBox(width,Y_FOOT-Y_START,thickness,V(lo,Y_START,Z0-.5*thickness))
    low,a,b=bend(lo,Y_START,Z0,1)
    high,c,d=bend(lo+shift,Y_HIGH,Z1,-1)
    assert ((d-b)-(c-a)).Length < 1e-7
    ramp=Part.Face(Part.makePolygon([a,b,b+cross,a+cross,a])).extrude(c-a)
    end=Part.makeBox(width,Y_HIGH-Y_END,thickness,V(lo+shift,Y_END,Z1-.5*thickness))
    shape=base.fuse([low,ramp,high,end]).removeSplitter()
    assert len(shape.Solids)==1 and shape.isValid()
    return shape.Solids[0]

def build(pin,add):
    table=[]
    for ref,dx in DX.items():
        pt=pin('Power',ref,1)
        x=pt.x
        assert abs(pt.y-112.5)<.01 and abs(pt.z-90.5)<.01, (ref,pt)
        copper=folded(x,dx,W,H)
        # Post-form insulation surround, 0.15 mm nominal faces and 0.20 mm sides.
        # Keep the underside contact window free for a 3.20 x 4.80 solder foot.
        outer=folded(x,dx,W+.40,H+.30)
        joint=Part.makeBox(W,Y_FOOT-Y_START,.20,V(x-.5*W,Y_START,90.55))
        jacket=outer.cut(copper).cut(joint).removeSplitter()
        assert jacket.isValid() and len(jacket.Solids)==1
        add('Power',ref+'   /   formed copper','gold',copper,'link')
        add('Power',ref+'   /   joint allowance','metal',joint,'bond')
        add('Power',ref+'   /   insulation','blue',jacket,'cover')
        straight=Y_FOOT-Y_START+Y_HIGH-Y_END
        midpoint=straight+2*R*A+hypot(RUN,dx)
        # The oblique web narrows in the direction normal to the conductor path.
        w_min=W*RUN/hypot(RUN,dx)
        assert abs(copper.Volume-(straight+2*R*A+RUN)*W*H)<.001
        rho=1.724e-5*(1+.00393*80) # ohm mm at 100 C
        r=(straight+2*R*A)*rho/(W*H)+hypot(RUN,dx)*rho/(w_min*H)
        table.append([ref,*[round(q,6) for q in (x,x+dx,dx,W,H,w_min,H*w_min,R-.5*H,
                      Y_HIGH,Y_END,midpoint,copper.Volume,r*1e3,100*r*1e3)],'HOLD'])
    rows('Links.csv','reference,pad_x_mm,exit_x_mm,shift_mm,copper_width_mm,copper_thickness_mm,web_normal_width_mm,web_section_mm2,inner_radius_mm,upper_tangent_y_mm,exit_y_mm,centerline_mm,copper_mm3,hot_dc_mohm,at_10A_mW,release',table)
