"""Nominal independent front access with its threaded and rotating parts."""
from service import *
from stop import switch,drive,gauges,table,HERE
from radii import regression
import sys


def tool(x,y,z):
    tip=block(x-1.95,y-4.,z-.375,x+1.95,y,z+.375)
    return union(cyl(4.,(x,y-103.,z),100.*Y),tip)


def without(m,pred):
    n=Model('Fixed')
    for k,val in m.items.items():
        if not pred(val):
            n.items[k]=val
    return n


def separate(part,m):
    limit=bounds(part)
    errors=[]
    for p in m.items.values():
        if positive_overlap(bounds(p.shape),limit):
            v=part.common(p.shape).Volume
            if v>1.e-5:
                errors.append((p.ref,v))
    assert not errors,errors


def service_check(station=None):
    """Power remains inhibited. Test clearances, never electrical permission."""
    full=station or service()
    if station is None:
        full.add('Hood','Underside',block(1.,2.40,85.1,80.,20.,86.30))
        full.add('Front','Panel',block(1.,.7,.6,80.,2.2,56.8))
        assert full.check()==([],[])
        assert not full.strict()
    # Cold cover occupies independent screw access without reaching the carrier.
    separate(tool(39.,2.60,80.25),full)
    carrier=tool(FUSE_X[0],7.10,MATE_Z)
    assert intersection(carrier,full.items['Door_Panel'].shape)>3.
    static=without(full,lambda p:p.role in ('door','captive'))
    leaf=cover(0.,FREE)
    # Slide to the captive limit. Check against door bearing as well as seat.
    fixed=without(full,lambda p:p.role=='captive')
    for shift_mm in (0.,.50,1.80,3.5,FREE,4.05):
        fast=shift(full.items['Door_Screw'].shape,-shift_mm*Y)
        separate(fast,fixed)
    over=shift(full.items['Door_Screw'].shape,-4.35*Y)
    assert intersection(over,full.items['Door_Retainer'].shape)>.01
    # Sample the complete moving cover, both knuckles and the retained screw.
    angles=[.25,.50,1.,1.50,2.]+[n*2.5 for n in range(66)]
    bounds_fixed=[(p,bounds(p.shape)) for p in static.items.values()]
    for a in sorted(angles):
        for p in leaf.items.values():
            s=p.shape.copy()
            s.rotate(HINGE,X,a)
            b=bounds(s)
            for q,c in bounds_fixed:
                if positive_overlap(b,c):
                    v=s.common(q.shape).Volume
                    assert v<1.e-5,(a,p.ref,q.ref,v)
    print('Cover',len(angles),'angles through',OPEN_ANGLE,'degrees, captive limit and blade',flush=True)
    opened=cover(OPEN_ANGLE,FREE)
    static.merge(opened,prefix='Open_')
    for x,suffix in zip(FUSE_X,('501','1101')):
        # Continuous withdrawal bound for ANY angle. Cartridge OD at high end.
        fixed=without(static,lambda p:p.role=='pull'+suffix)
        separate(cyl(24.,(x,0.,MATE_Z),-102.*Y),fixed)
        envelope=union(cyl(11.85,(x,-96.5,MATE_Z),136.50*Y),
                       cyl(6.65,(x,39.98,MATE_Z),7.77*Y))
        separate(envelope,fixed)
        separate(tool(x,7.10,MATE_Z),static)
        # The withdrawn cap and link cannot be credited as contained until
        # their whole travel and retained relationship are established.
        for angle,draw in ((0.,0.),(90.,0.),(180.,6.),(360.,20.),(360.,102.)):
            for part in full.items.values():
                if part.role!='pull'+suffix:
                    continue
                body=part.shape.copy()
                body.rotate(V(x,0,MATE_Z),Y,angle)
                body.translate(-draw*Y)
                assert body.cut(envelope).Volume<1.e-5,(part.ref,angle,draw)
        print('F'+suffix,'full angular and 102 axial withdrawal envelope with second position seated',flush=True)


def stop_check(save=False):
    path=HERE/'Stop.csv'
    if save:
        path.write_text(table())
    assert path.read_text()==table()
    m=Model('STOP')
    switch(m)
    m.merge(gauges()[0])
    # One slotted driver at a time, with both blocks fitted.
    for p in drive().items.values():
        separate(p.shape,m)
    assert m.check()==([],[])
    assert not m.strict()
    regression()


if __name__=='__main__':
    stop_check('--write' in sys.argv)
    service_check()
