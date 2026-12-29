"""Positive and return probes, smooth post gauges and inhibited cold service."""
from clamp import *
from breakout import mouth
from adjust import WHEEL,STAKE,TRAVEL,PAWL_OD,LOCK_X,LOCK_Z,slider,axle,key,screwseat,safety,wheel
from well import fuse,height,retention


def subset(m,test):
    a=Model(m.name+'_selection')
    a.items={k:t for k,t in m.items.items() if test(k,t)}
    return a


def clash(m,s,eps=1.e-5):
    a=Model('Tool')
    a.add('Gauge','Swept space',s)
    return list(m.collisions(a,threshold=eps))


def clear(m,s):
    hits=clash(m,s)
    assert not hits,hits


def axle_cycle(m):
    # Exclude translating and rotating parts from the complete fixed ends.
    fixed=subset(m,lambda k,p: p.role not in ('shoe','nut','slider') and k!='Spring')
    opened=20.75
    dmin=6.
    low=drive_y(dmin)
    high=drive_y(opened)
    assert low+32.30>38.60 and high+2.<24.5
    clear(fixed,key(low+2.,high+32.30,6.))
    clear(fixed,cyl(10.,axle(low-.25),(high-low+2.25)*Y))
    # Full material envelope of the indexed wheel through all angles.
    rotating=ring(WHEEL,6.,axle(33.80),4.80*Y)
    clear(fixed,rotating)
    unlocked=Model('Released')
    safety(unlocked,TRAVEL)
    clear(unlocked,rotating)
    assert not list(unlocked.collisions(fixed))
    # One entire retraction enclosed by the union of each slider feature.
    x=LOCK_X
    spaces=(block(x-1.4,26.-TRAVEL,6.45,x+1.4,28.,9.20),
            block(x-.8,26.-TRAVEL,9.,x+.8,28.,11.20),
            cyl(PAWL_OD,(x,27.60-TRAVEL,LOCK_Z),(9.8+TRAVEL)*Y),
            block(x-3.,24.-TRAVEL,11.2,x+3.,29.,11.8))
    for s in spaces:
        clear(fixed,s)
        assert intersection(m.items['Wheel'].shape,s)<1.e-5
    # A wrong stop angle must be rejected when the slider is engaged.
    bad=Model('Attempt')
    wheel(bad,7.50)
    hit=intersection(m.items['Pawl'].shape,bad.items['Wheel'].shape)
    assert hit>.5,hit
    print('Blocked half index',round(hit,5),'mm³',flush=True)
    for d in (6.,8.,10.,12.,16.,18.,20.):
        target=plug_stop(d,True)
        clear(fixed,target)
        assert fixed.items['Tooth'].shape.distToShape(target)[0]<1.e-6
        grip=Model('Clamp')
        screwseat(grip,d)
        assert not grip.strict()
        assert not list(grip.collisions(fixed))
        clear(grip,target)
        assert grip.items['Cushion'].shape.distToShape(target)[0]<1.e-6
        # Move the gauge 0.15 away from the V and insert from below.
        y=post_y(d)+.15
        corridor=cyl(d,(AXIS,y,-45.),49.*Z)
        clear(fixed,corridor)
        assert drive_y(d)+.15<high-.25
        print('Gauge and post axis',d,round(post_y(d),5),round(drive_y(d),5),flush=True)
    assert drive_y(5.)+32.3<38.60
    assert clash(fixed,plug_stop(22.1,True))
    assert 22.1>2*(AXIS-89.)
    # The old top-mounted plunger blocked the touch gauge. Moving the
    # guided bore to 135° clears the crown for a complete index stroke.
    for a in (-7.5,0.,7.5):
        p=V(100.,38.,0.)+20.2*(cos(radians(a))*Z+sin(radians(a))*X)
        tip=Part.makeSphere(10.,p)
        clear(fixed,tip)
        clear(unlocked,tip)
    old=block(97.25,29.50,9.,102.75,33.50,11.8)
    assert intersection(old,Part.makeSphere(6.,V(100.,36.2,16.2)))>1.
    print('Clear crown Ø20 at rear, ±7.5 degrees')
    print('Old width 16.0 rejected Ø20. New Ø22.1 rejected by shoulders, Ø5 loses full engagement.')


def service(m):
    cover=subset(m,lambda k,p: p.role=='cover' or k=='LinkMarker')
    remainder=subset(m,lambda k,p: k not in cover.items)
    assert len(cover.items)==12
    lift=Model('Release')
    for k,p in cover.items.items():
        op=k.startswith('Cap')
        a=p.at(v=2.15*Z if op else O)
        lift.items[k]=a
        if op:
            q=a.shape.optimalBoundingBox(False,False)
            x=(q.XMin+q.XMax)/2.
            y=(q.YMin+q.YMax)/2.
            clear(remainder,cyl(4.60,(x,y,11.),90.*Z))
            # Shank fully clear of female thread but still captive.
            assert q.ZMin>7.00
            keeper=cover.items['Catch'+k[-2:]].shape
            assert intersection(shift(p.shape,2.42*Z),keeper)>.03
    assert lift.check()==([],[])
    assert not list(lift.collisions(remainder))
    # Above the recessed pocket, collar ferrules and withdrawal path see
    # no crossing parts up to 60 mm clear. Pressure is off in this pose.
    clear(remainder,block(35.,-7.5,11.02,89.,7.5,72.))
    for dz in (2.,10.,60.):
        moved=Model('Lid').merge(lift,v=dz*Z)
        assert not list(moved.collisions(remainder))
    shell=subset(remainder,lambda k,p: not k.startswith('F101'))
    d=6.65
    a=fuse(d,32.87)
    sweep=block(62.-32.87/2.,-d/2.,height(d),62.+32.87/2.,d/2.,64.)
    clear(shell,a)
    clear(shell,sweep)
    assert clash(cover,sweep)
    # Dressed insulated puller approaches at the middle, around the cylinder.
    clear(shell,block(58.,-5.70,1.,66.,5.70,100.))
    print('F101 • 4 captive screws, 2.15 release, 60 mm withdrawal and closed-cover rejection')


def clamps():
    for i in (0,1):
        m=jaw(i)
        assert not m.strict()
        assert m.check()==([],[])
        plug=blind()
        assert not list(m.collisions(plug))
        for state in ('Packed','Deployed'):
            conductors,_,_=mouth(i,state)
            issues=list(m.collisions(conductors))
            assert not issues,(i,state,issues)
            assert m.items['Tooth'].shape.distToShape(m.items['Direct' if i else 'PostEnd'].shape)[0]<1.e-6
            lead=conductors.items['W10'+str(i+1)+'_F_Joint'].shape
            assert lead.distToShape(m.items['Direct' if i else 'CableEnd'].shape)[0]<1.e-6
            for j,k in enumerate('AB'):
                base='R'+str(10106+10*i+j)
                resistor=m.items[base].shape
                sensor=m.items['RT10'+str(i+1)+'_'+str(j+1)].shape
                core=conductors.items['W10'+str(i+1)+'_'+k+'_Joint'].shape
                for ref,end in [('Outer',core),('Inner',sensor)]:
                    lap=m.items[base+ref+'_lap'].shape
                    assert lap.distToShape(end)[0]<1.e-6
                    assert lap.distToShape(resistor)[0]<1.e-6
        if i==0:
            axle_cycle(m)
            service(m)
    retention()


if __name__=='__main__':
    clamps()
