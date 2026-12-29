"""Battery throat, two captive screws and insulating cap removal fixtures."""
from solid import *
import boot,deck,keeper,rail,roof,shields
from connectors import d2f
from structure import tray
from datums import HERE
from joinery import clear


def slide(fixture,m,draws,heights):
    # Use one set of broad phase limits throughout. Check the actual solids
    # of each moved component without suppressing latch and pilot contacts.
    targets=[(q,bounds(q.shape)) for q in fixture.items.values()]
    tools=[(p,bounds(p.shape)) for p in m.items.values()]
    n=0
    for distance,h in [(d,0.) for d in draws]+[(draws[-1],h) for h in heights]:
        delta=-distance*boot.U+h*Z
        for p,b in tools:
            limit=tuple(v+t for v,t in zip(b,tuple(delta)*2))
            near=[q for q,a in targets if positive_overlap(a,limit)]
            if near:
                s=shift(p.shape,delta)
                for q in near:
                    vol=s.common(q.shape).Volume
                    assert vol<1.e-5,(p.ref,q.ref,distance,h,vol)
                    n+=1
    print(m.name,len(draws),'draws and',len(heights),'lift positions.',n,'solid pairs',flush=True)


def fixture(angle=0.,withdraw=0.,key_up=False):
    m=Model('Fixture')
    t,l=tray(),roof.hood()
    deck.install(m,t,l,withdraw=withdraw,angle=angle,key_up=key_up)
    roof.mount(m,l)
    l.finish(m,'Top','Hood',LID)
    m.merge(rail.Rail('A').build(),prefix='A_')
    m.merge(rail.locks(),prefix='Left_')
    return m


def lock_lift():
    # Advance the two captured shoulder screws. Each NO lever must follow
    # its own tip until the spring reaches the 9.30 high free sample.
    for release in (0.,.5,1.5,2.75,4.10,keeper.RETRACTION):
        m=Model('Lift')
        jaws=Model('Jaw')
        source=shields.plug(release)
        moving={k for k,p in source.items.items() if p.role=='bootlock'}
        jaws.items={k:p for k,p in source.items.items() if k in moving}
        source.items={k:p for k,p in source.items.items() if k not in moving}
        clear(source,jaws)
        for ref in ('S9402','S9403'):
            d2f(m,ref,travel=min(deck.FREE,deck.HELD+release))
        jaws.name='Lift'
        boot.deploy(m,jaws)
        assert m.check(verbose=False)==([],[])
        for i,ref in enumerate(('S9402','S9403')):
            pin=m.items['Lift_BootLock'+str(i+1)+'Tip'].shape
            gap=pin.distToShape(m.items[ref+'_act'].shape)[0]
            assert abs(gap-max(0.,release+deck.HELD-deck.FREE))<.001,(release,ref,gap)
    print('Both locks follow the individual screws before release',flush=True)


def latch():
    plug=shields.plug(keeper.RETRACTION)
    held=boot.fixed()
    detent=plug.items['J110_body']
    missed=intersection(shift(detent.shape,-X),held.items['J102_103_body'].shape)
    assert missed>.4,missed
    for k in (0.,2.,4.,6.,8.,10.):
        f=boot.fixed(k)
        assert f.check(verbose=False)==([],[])
        assert f.items['Release'].shape.distToShape(f.items['J102_103_body'].shape)[0]<1.e-5
        clear(f,plug)
    print('Tab retained at 1 mm • overlap',round(missed,5),'mm³',flush=True)
    return plug


def guide(live,deployed):
    # Lift at natural guide release under an upward hand bias. No dwell on a
    # screw head. Check the whole moving fixture along the nominal hand path.
    slide(live,deployed,[10.85],[.25,.50,1.,2.,3.,4.,5.,6.,7.,8.6,10.,12.,15.,25.])


def travel():
    lock_lift()
    plug=latch()
    live=fixture(10.,keeper.RETRACTION)
    assert live.check()==([],[])
    # Cable exit straight segments depart the grip before each R42 reserve.
    for i,(y,z) in enumerate(boot.BATTERY):
        plug.add('Bundle'+str(i),'Lead • Ø6.80 tangent',
                 cyl(6.80,(-43.6,y,-.715),-35.*X),role='exclusion')
    deployed=Model('Plug')
    boot.deploy(deployed,plug)
    contact=V(10.35,89.1,6.15)
    rod=cyl(2.50,contact-boot.release_travel(10.)*Z,32.*Z)
    lever=Model('Tool')
    lever.add('Tip','Insulated release • Ø2.50',orient(rod,*boot.BASIS))
    clear(lever,live)
    clear(lever,deployed)
    # Leave room between the relieved grip and the S90072 fasteners.
    # Wirecheck exercises the original 13 mm clash and both stroke limits.
    slide(live,deployed,[0.,.5,1.,1.5,2.,2.5,3.,3.5,4.,5.,6.,7.,8.,9.,10.,11.,
                         boot.DRAW-boot.DRAW_TOL,boot.DRAW],
          [1.,3.,5.,7.,9.,10.,11.,12.,15.,20.,25.])
    guide(live,deployed)
    cold=fixture(0.,keeper.RETRACTION)
    guard=shields.station_cap()
    clear(cold,guard)
    raised=shields.station_cap(2.65)
    assert raised.check(verbose=False)==([],[])
    slide(cold,raised,[0.,1.,2.,3.,4.,5.,6.,7.,8.,9.,10.,11.,12.,13.],
          [1.,3.,6.,12.,18.,25.])
    print('Guard withdrawn without closing the retention proofs',flush=True)


if __name__=='__main__':
    travel()
