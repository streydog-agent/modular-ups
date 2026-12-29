"""Cold carriage, opening and detached guard parking. No live transitions."""
from datum import *
import pan,locks,keys,handwell
from composition import tab
from sources import imported,files
from clamp import blind
from gauge import frame_box,contained


def driver():
    # Release all three resilient jaws simultaneously +X. Translate the key
    # under the hook, yaw about the upright, then raise through the clear gap.
    p=handwell.pocket()
    lip=bore(block(60.,44.,H-METAL,188.,95.,H),handwell.hole())
    fixed=combine(p,lip,handwell.pad())
    for af in (3.,1.5):
        a=keys.wrench(af)
        a.check(True)
        b=dim(a)
        r=af/sqrt(3.)
        assert 2.*r<(3.7 if af==3. else 2.10)
        assert 2.*r>(2.4 if af==3. else 1.30)
        # The horizontal leg sweeps inside this lower box. Upright and
        # elbow above the cheek occupy the shorter rear rectangle.
        q=123.
        floor=block(b[0],50.1,b[2],q+2.,86.,103.5)
        upright=block(b[0],77.,100.,q+2.,86.,120.)
        rise=block(q-33.,81.,b[2],q+2.,86.,180.)
        for s in (a,floor,upright,rise):
            assert intersection(fixed,s)<1.e-6
        assert intersection(fixed,shift(a,20.*Z))>1.
    # Is the short limb long enough for full socket engagement with full
    # handle rotation outside the iron? Work with the shorter straight.
    assert 17.5-3./sqrt(3.)>locks.RELEASE+2.6
    print('Drivers: pull inboard, turn under hook, lift. Direct lift blocked.')


def takeup():
    # Wall and collar have a common Ø8.50 bore ending at X2.40.
    # The cone bears there first. The maximum lift drops linearly until
    # the cylindrical shoulder enters. The drive follows the rising axis.
    wall=bore(block(0.,-10.,98.,METAL,10.,H-METAL),locks.panel_bore())
    fixed=combine(wall,locks.bush())
    lift=(locks.WALL_BORE-locks.MOUTH)/2.-(locks.AXIS_Z-locks.SEAT_Z)
    throat=locks.WALL_BORE/2.-(locks.AXIS_Z-locks.SEAT_Z)-lift-3./sqrt(3.)
    assert throat>.56
    for d in (0.,.60,1.20,1.475,1.75,2.025,2.30,2.50,locks.RELEASE):
        h=lift*min(1.,max(0.,(d-1.20)/1.10))
        shoulder=shift(locks.reverse(d),h*Z)
        driver=cyl(6./sqrt(3.),V(-20.,0.,locks.AXIS_Z+h),(22.60+d)*X)
        assert intersection(fixed,driver)<1.e-6
        assert intersection(fixed,shoulder)<1.e-6
        if d<2.30:
            assert intersection(fixed,shift(shoulder,.10*Z))>1.e-4
    print('Pilot capture and rotating drive clearance mm',round(lift,3),round(throat,4))


def release():
    for end in (False,True):
        locks.trial(end)
        post=locks.receiver(end)
        wall=bore(block(0.,-10.,98.,METAL,10.,H-METAL),locks.panel_bore())
        context=combine(wall,locks.bush(),post,locks.peg())
        for d in (0.,.26,.60,1.20,1.80,2.4,locks.RELEASE):
            screw=locks.reverse(d)
            assert intersection(screw,context)<1.e-6
            if d>.26:
                assert intersection(screw,locks.inhibit())>.05
        if end:
            for z in (0.,.60,1.80,2.70,3.60):
                assert intersection(locks.closure(z),combine(post,locks.keeper()))<1.e-6
            tool=combine(locks.inhibit(),locks.keeper(),locks.closure(3.60))
        else:
            tool=locks.inhibit()
        for z in (0.,.5,3.5,11.,18.):
            assert intersection(shift(tool,z*Z),combine(context,locks.reverse()))<1.e-6
        assert intersection(shift(locks.reverse(),2.*Z),wall)>1.
    print('Roof and tray release states pass. Closed locks reject inward travel.')


def corridor(deck):
    # The complete carrier is narrower than the inner bush faces with
    # the shoulder screws retracted. Pin tips move straight off their lands.
    safe=(2.*METAL,METAL,-1.e3,L-2.*METAL,D-METAL,1.e3)
    barriers=[]
    for k,p in deck.items.items():
        b=dim(p.shape)
        if k.startswith('Barrel'):
            b=frame_box(dict((tag,f) for tag,f,e in locks.stations())[k[-2:]],dim(locks.reverse(locks.RELEASE)))
        assert contained(b,safe),(k,b)
        if b[2]<SHELF-.001:
            barriers.append(k)
            assert k.startswith(('Button','Hold')),k
            assert b[4]<=208.1 or b[1]>=209.1
    assert len(barriers)==24
    assert contained(frame_box(LOAD,RESERVE),safe)
    print('Clear carrier and load withdrawal inside',safe[0],safe[1],safe[3],safe[4])


def parking(base):
    # All off-row covers and jaw blinds rest in the empty lower pan. The
    # installed tray and lid retain their ordinary locations. No transit.
    hold=tr((620.,270.,2.1))
    parked=Model('Parking')
    for ref,k,f,layer in tab('Deployed'):
        if layer!='Park' or k in ('Base','Roof','Shelf','Seats','Folded'):
            continue
        assert k in files() or k=='JawBlind',k
        origin=imported(k) if k!='JawBlind' else blind()
        parked.merge(origin,prefix=ref+'_',basis=hold.inverse().at(f).basis())
    b=dim(parked.shape)
    assert b[2]>=1.70-1.e-5 and b[5]<85.70,b
    problems=parked.check()
    assert problems==([],[]),problems
    hits=list(parked.collisions(base))
    assert not hits,hits
    print('Parking',len(parked.items),'pieces',b)


if __name__=='__main__':
    driver()
    takeup()
    release()
    corridor(pan.shelf())
    parking(pan.bowl().merge(pan.tapes.folded()))
