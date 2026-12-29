"""Rigid loading paths in the two-piece jaw carrier. No cable spring model."""
from operate import *


def obstacle(m,s):
    b=s.BoundBox
    for k,p in m.items.items():
        if b.intersect(p.shape.BoundBox):
            vol=intersection(s,p.shape)
            assert vol<1.e-5,(k,vol)


def series(owner,s,positions,label):
    for v in positions:
        obstacle(owner,shift(s,v))
    print(label,len(positions),'positions',flush=True)


def closure(i):
    m=jaw(i)
    fixed=subset(m,lambda k,p:k in ('Boot','Tooth','PostEnd','CableEnd','Direct','Base'))
    bare=subset(m,lambda k,p:k in ('Boot','Tooth','PostEnd','CableEnd','Direct'))
    top=subset(m,lambda k,p:k=='Body')
    sole=subset(m,lambda k,p:k=='Base')
    both=subset(m,lambda k,p:k in ('Base','Body'))
    # Before the insulated probe and baffle, the complete force insert lays
    # down in the base. Lift each subshape through the split.
    up=[v*Z for v in (.30,1.50,3.50,6.,9.,14.,26.)]
    for k,p in bare.items.items():
        series(sole,p.shape,up,k)
    # The gland is split on centre; the power shelf steps down 2.20.
    for k,p in fixed.items.items():
        series(top,p.shape,[-d for d in up],k)
    # Trial assembly of the sensing components prewired on the bench.
    probe=Model('Probe')
    bead.install(probe,i)
    for k,p in probe.items.items():
        series(both,p.shape,[-d for d in up],k)
    for state in ('Packed','Deployed'):
        heel,_,_=mouth(i,state)
        s=heel.items['W10'+str(i+1)+'_F_Heel'].shape
        series(top,s,[-d for d in up],'Force insulation '+state)
        series(sole,s,up,'Force insulation '+state)
    # Slide the lock from its wider forward opening into the drilled bore.
    if not i:
        plunger=shift(slider(),-10.*Y)
        series(top,plunger,up,'Pawl vertical entry')
        series(top,plunger,[n*Y for n in range(11)],'Pawl longitudinal entry')
        guide=m.items['PawlGuide'].shape
        seat=m.items['Mandrel'].shape
        for name,s in [('Pilot',seat),('Cover',guide)]:
            series(top,s,up,name)
        # Shaft and foot go in separately from opposite sides before the
        # bridge is closed. The threaded wheel goes in before the spindle.
        slide=subset(m,lambda k,p:k in ('Body','Base','Wheel','Boss'))
        clear(slide,key(24.50,103.,6.))
        clear(both,cyl(8.,axle(24.5),90.*Y))
        foot=m.items['Foot'].shape
        series(both,foot,[-v for v in up],'Pad entry')
    for k,p in m.items.items():
        if k.startswith(('SplitLock','HeelLock','Yoke0','Yoke1')):
            b=p.shape.BoundBox
            if k.startswith('Yoke'):
                u=V(.5*(b.XMin+b.XMax),42.70,.5*(b.ZMin+b.ZMax))
                tool=cyl(3.,u,65.*Y)
            else:
                u=V(.5*(b.XMin+b.XMax),.5*(b.YMin+b.YMax),-11.)
                tool=cyl(3.6,u,-65.*Z)
            obstacle(both,tool)


if __name__=='__main__':
    for i in (0,1):
        closure(i)
