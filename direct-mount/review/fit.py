"""DP2 registration sensitivities. Millimetres. Process trials are assumptions."""
from itertools import product
from math import radians,cos,sin,hypot,sqrt
from common import table


def registration():
    # All four blade corners against the nearest point of the tool centreline.
    # Both ends of the two-blade pattern rotate around the SAME package centre.
    for trial,err,yaw,loss,oversize in [
            ('centred',0.,0.,0.,0.),('shift',.15,0.,0.,0.),
            ('registered',.05,.25,.025,.025),('tilted',.10,.5,.025,.025),
            ('loose',.15,1.,.025,.025),('offset',.45,0.,0.,0.)]:
        a = radians(yaw)
        side,end = .38+oversize,1.905+oversize
        blade = []
        support = []
        for angle,x,y in product((-a,a),(-err,err),(-err,err)):
            def move(u,v):
                return (u*cos(angle)-v*sin(angle)+x,u*sin(angle)+v*cos(angle)+y)
            for sign,i,j in product((-1,1),repeat=3):
                u,v = -sign*2.615,sign*8.255
                X,Y = move(u+side*i,v+end*j)
                blade.append(.77-loss-hypot(X-u,max(0.,abs(Y-v)-1.645)))
                u,v = 5.69*i,7.95*j
                X,Y = move(u,v)
                support.append(1.12-loss-.61-oversize-hypot(X-u,Y-v))
        yield [trial,err,yaw,loss,oversize,min(blade),min(support),
               'interference' if min(blade+support)<0 else 'clear at sampled corners']


def cap():
    for label,hole,wire,spread,misplace in [('catalog ends',1.4,1.,1.,0.),
                ('nominal',1.4,1.,0.,0.),('selected stock',1.40,1.05,.08,.10),
                ('small bore',1.35,1.05,.08,.10),('tighter centring',1.35,1.05,.08,.06),
                ('extra displacement',1.35,1.05,.08,.12)]:
        free = (hole-wire-spread)/2-misplace
        yield [label,hole,wire,10-spread,10+spread,misplace,free,
               'interference' if free<0 else 'under .030' if free<.03 else 'inside trial']


def bound():
    # Reverse triangle inequality about the worst incoming blade corner,
    # valid throughout the continuous XY/yaw box and both lead patterns.
    for name,w,h,drill,r in [('blade',.405,.285,.745,hypot(3.020,10.185)),
                              ('post',.635,0.,1.095,hypot(5.69,7.95))]:
        for shift,angle in ((.05,.25),(.05,.50),(.10,.25)):
            turn=2*r*sin(radians(angle)/2)
            clearance=drill-hypot(w,h)-sqrt(2)*shift-turn
            yield [name,shift,angle,turn,clearance-.05-.08,clearance-.05-.03]


if __name__=='__main__':
    table('Insertion','trial per_axis_mm yaw_deg bore_inset_mm pin_growth_per_edge_mm blade_gap_mm support_gap_mm result',registration())
    table('Capacitor','trial bore_mm wire_mm pitch_min_mm pitch_max_mm radial_misplacement_mm free_mm result',cap())
    table('Guide','feature per_axis_mm yaw_deg rotation_mm min_plate_mm min_board_mm',bound())
