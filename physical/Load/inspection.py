"""Clear access gauges for an unmodified NTS-450-148GFCI."""
from appliance import *

def touch(m,shape,eps=.00001):
    b=bounds(shape)
    hits=[]
    for key,p in m.items.items():
        if positive_overlap(b,bounds(p.shape)):
            h=shape.common(p.shape).Volume
            if h>eps:
                hits.append((key,round(h,6)))
    return hits

def slots(reach=151.):
    """Unoccupied axial prisms at the US slits, as a conditional check."""
    return combine(*(slot(V(ACX,y,z),V(ACX,y+8,z),2.5,-reach*X)
                     for y,z in VENTS))

def dcvent(reach=151.):
    return combine(cyl(34.6,VENT_X,reach*X),
                   *(slot(V(DCX,176.,z),V(DCX,185.,z),2.1,reach*X)
                     for z in (47.,51.,55.)))

def buttons(d=10.):
    return combine(*(cyl(d,(ACF-1.2,BUTTON_Y,z),-90.*X) for z in BUTTON_Z))

def lamps():
    return combine(*(cyl(4.5,(ACX,RC_Y,z),-90.*X) for z in (28.,35.,42.)))

def mouths(d=38.):
    """Insertion space only. No attached mains load supplied with this kit."""
    return combine(*(cyl(d,(ACF,y,GFCIZ),-151.*X) for y in (FACE_Y,SPARE)))
