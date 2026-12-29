"""The two lead ends in the final straight cable basis, millimetres.
An assembly rotates with its tail. Only the lower stock arm moves.
"""
from datum import *

CLIPS=('BU-111-2','BU-111-0')
HOLDER='01500603Z'
LINK='0314020.MXP'
SPLICE='19164-0077'
BARREL=20.6
SPLICE_X=55.
BODY_X=130.
BODY_L=52.8
BODY_D=17.5
PIVOT=V(58.,0.,0.)
# Manufacturer envelope, not manufacturing tolerances.
SIZE=(106.68,53.34,22.35)
EXIT=V(1.20,22.9,0.)
WING=18.
TIP=96.
GAP=.30
YAW=(9.,9.)
ENTRY=(206.,32.)
LEADIN=4.
R_GLAND=23.
Z_POWER=.715
SLEEVE=2.
FLOAT=3.
NAMES=('JAW1','JAW2')
GAUGES=(6.,8.,10.,12.,16.,18.,20.)
OPENING=25.


def rotate(deg,p=O):
    a=radians(deg)
    return Frame(p,V(cos(a),sin(a),0.),V(-sin(a),cos(a),0.),Z)


def stock(i):
    # The OEM entry points left and up. The insulated wire emerges from the
    # holder along +X and turns through WING-YAW before reaching the nipple.
    a=radians(WING-YAW[i])
    p=V(ENTRY[i],-(R_GLAND*(1.-cos(a))+LEADIN*sin(a)),Z_POWER)
    return rotate(YAW[i],p).at(tr(-EXIT))


def approach(i):
    a=radians(WING-YAW[i])
    return ENTRY[i]-R_GLAND*sin(a)-LEADIN*cos(a)


def plugged(i):
    """First point of the 5 mm solder witness on the cabled arm."""
    return stock(i).at(rotate(-WING,EXIT)).at(tr(12.*X))


def angle(d):
    """A rod tangent to one tooth and its rotated twin, in the ideal profile."""
    assert 2.*GAP<d<=OPENING
    return 2.*degrees(atan2(d/2.-GAP,TIP-PIVOT.x))


def arm(deg):
    return rotate(-deg,PIVOT).at(tr(-PIVOT))


def post(i,d):
    return stock(i).move((TIP,GAP-.5*d,0.))


def max_angle():
    # The tip gap limit is measured on the longer, front tooth. Quoting
    # that gap at the deeper seat would overstate available travel.
    r=105.-PIVOT.x
    return 2.*degrees(asin(.5*OPENING/sqrt(r*r+GAP*GAP))-atan2(GAP,r))


def allowed(d):
    return angle(d)<=max_angle()
