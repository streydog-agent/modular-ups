"""Eight possible Leviton husk settings on each GFCI gauge opening."""
from appliance import *
from cord import *

def slots(reach=151.):
    """Unoccupied axial prisms at the US slits, as a conditional check."""
    return combine(*(slot(V(ACX,y,z),V(ACX,y+8,z),2.5,-reach*X)
                     for y,z in VENTS))

def dcvent(reach=151.):
    return combine(cyl(34.6,VENT_X,reach*X),
                   *(slot(V(DCX,176.,z),V(DCX,185.,z),2.1,reach*X)
                     for z in (47.,51.,55.)))

def rc_gauge():
    return combine(*(cyl(1.55,(RC_X,RC_Y,RC_Z+s*1.25),-10.*X) for s in (-1,1)))

def button(d=6.):
    return combine(*(cyl(d,(ACF-1.2,BUTTON_Y,z),-90.*X) for z in BUTTON_Z))

def lamps():
    return combine(*(cyl(4.5,(ACX,RC_Y,z),-90.*X) for z in (28.,35.,42.)))

def reserve(p,e):
    # Necessity only. With curvature <= 1/R, travel along the initial
    # tangent is >= R by the first point with perpendicular tangent.
    # Also test each individual axis at its first tangent reversal.
    a=[]
    b=-BEND-JACKET/2
    for i in (1,2):
        d=e[i]
        if abs(d)<1.e-6: continue
        room=LIMITS[i+3]-p[i] if d>0 else p[i]-LIMITS[i]
        a.append(room-JACKET/2-BEND*(1.-sqrt(max(0.,1.-d*d))))
        b+=abs(d)*room
    return min(*a,b)

def study():
    profile=plug_profile()
    gauges=[slots(),button(),lamps(),rc_gauge()]
    for y in (FACE_Y,SPARE):
        p=V(ACF,y,GFCIZ)
        for fig in range(1,9):
            e=App.Rotation(X,45.*(fig-5)).multVec(-Y)
            grip=p-17.9*X+34.2*e
            if y==FACE_Y and fig==5:
                assert (grip-PLUG_W).Length<1.e-6
            shape=orient(profile,p-32.9184*X,(-e).cross(X),-e,X)
            # First straight portion presumed supported in operating pose.
            test=combine(shape,cyl(JACKET,grip,17.*e))
            hits=[intersection(test,b) for b in gauges]
            gap=reserve(grip,e)
            yield [mm(y),fig,pstr(e),pstr(grip),mm(gap),*[mm(h) for h in hits],
                'SELECT OPEN ONLY' if fig==5 and y==FACE_Y else 'ALTERNATIVE']

def record(write=False):
    rows=list(study())
    schedule(HERE/'Clocking.csv',
        'GaugeY_mm Figure ExitVector Grip_mm ColdReserve_mm Vent_mm3 Buttons6_mm3 Lamps_mm3 RC_mm3 Use',
        rows,write)
    chosen=rows[4]
    assert all(float(n)<1.e-5 for n in chosen[5:9]),chosen
    assert float(chosen[4])<0.
    return rows

if __name__=='__main__':
    for row in record('--write' in sys.argv):
        print(*row)
