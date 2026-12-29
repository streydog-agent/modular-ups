"""Load power pair, insulated terminations and PP window in installed coordinates.

The 196 mm translation is paid out by two nested rolling bends. The starting
leg grows by half the travel and the return leg loses exactly that amount.
Only external geometry of supplier contacts is known. Smooth crush and lap
gauges have no current or pressure rating.
"""
from appliance import *
from leads import *
from math import tan
import solistrand as te
from cord import OEM_MOVE

NOMINAL={10:(6719,3.455,2.794),20:(6714,1.448,.9144),24:(6712,1.144,.6096)}
ENTRY={r['Terminal']:V(*[float(r[a+'_mm']) for a in 'XYZ'])
       for r in read(STATION/'Anchors.csv') if r['Group']=='INV'}
FUSE=V(-79.5,64.5,74)
LAPTX=V(-82.25,114.,80.40)
TAG_Y=109.05
TAG_N=V(0,-sin(radians(10)),-cos(radians(10)))
TAG=FUSE+45.5*Y-6.*Z
LAPRX=V(-76.75,TAG_Y,TAG.z-(TAG_Y-TAG.y)*tan(radians(10))+
         (1.397+.4+.105)/TAG_N.z)
ANGLE={'DCP':7.,'DCN':-4.}
ELBOW=21.
FAR_X=-221.5
TOPZ=79.
DECK_Z=67.5
PP_INSIDE=3.70
PP_STRIP=5.50
TAG_STRIP=6.85
FEED_GROUP='DC feed'
BOOT_GROUP='DC jacket retention'
SPLICE=V(-29.,134.,71.5)
SPLICE_LEN=11.5
W5_END=V(-30.5,135.80,71.5)
W5_STRIP=8.2

def along(a,x):
    return a.to(V(x,a.pos.y,a.pos.z))

def offset(a,y,z,r=24.):
    return transition(a,V(0,y-a.pos.y,z-a.pos.z),r,53.)

def pp(pin):
    return Run(ENTRY['J9106.'+pin]+(PP_STRIP+PP_INSIDE)*X,-X)

def p1():
    a=along(pp('P1'),-44.)
    offset(a,LAPTX.y,LAPTX.z)
    return a.to(LAPTX)

def lug_frame(pole,travel):
    tilt=radians(ANGLE[pole])
    p=POLES[pole]-travel*X
    return p,V(0.,sin(tilt),cos(tilt)),X

def axis(pole,travel):
    p,t,n=lug_frame(pole,travel)
    return p+te.AXIS*n,t

def fixed(pole):
    if pole=='DCP':
        a=along(Run(LAPRX,-X),-85.)
        offset(a,112.5,62.15,21.)
        along(a,-120.)
        offset(a,109.4,69.)
    else:
        assert pole=='DCN'
        a=along(pp('P2'),-44.)
        offset(a,122.,70.)
        along(a,-76.)
        offset(a,117.5,62.25)
        along(a,-128.)
        offset(a,103.,62.)
        along(a,-163.)
        offset(a,103.,69.)
    along(a,-189.)
    return offset(a,a.pos.y,TOPZ)

def roll(pole,travel):
    assert 0.<=travel<=-OEM_MOVE.x
    a=fixed(pole)
    along(a,FAR_X-travel/2.)
    c,t=axis(pole,travel)
    knee=c+t*((DECK_Z-c.z)/t.z)
    u=V(0.,knee.y-a.pos.y,knee.z-a.pos.z)
    a.turn(X,.5*u.Length,u)
    along(a,c.x-ELBOW)
    a.turn(-t,ELBOW)
    return a.to(c+(te.END+te.RELIEF-te.STRIP)*t)

def lead(m,key,net,a,awg,hue,start,end,b,e,colour,origin,note=''):
    """Intervals include both stripped tips, excluding process trim."""
    sku,d,metal=NOMINAL[awg]
    wire(m,key,net,a,d,colour,'MPPE · '+mm(awg)+' AWG Cu',origin,
         'Alpha '+str(sku)+' '+hue,role='loom')
    a.cut=(net,start,end,awg,hue,b,e,note)
    if b:
        bare(m,key,a.start,a.reaches[0].tangent,b,metal,d)
    if e:
        bare(m,key,a.pos,-a.tangent,e,metal,d)
    return a

def pairs(travel):
    m=Model('Power wires',FEED_GROUP)
    lead(m,'INV48_P','INV48_P',roll('DCP',travel),10,'Red',
         'F2101.2','INV90001.DCP',TAG_STRIP,te.STRIP,RED,'FEC tag + TE 130191')
    a=lead(m,'DCN','P2',roll('DCN',travel),10,'Black',
         'J9106.P2','INV90001.DCN',PP_STRIP,te.STRIP,BLACK,'261G3-LPBK + TE 130191',
         'Keep continuous. Expose W5 from '+mm((SPLICE-pp('P2').pos).Length)+
         ' for '+mm(SPLICE_LEN)+' mm from J9106 copper end.')
    bare(m,'DCN',SPLICE,-X,SPLICE_LEN,*reversed(NOMINAL[10][1:]))
    return m

def rings():
    m=Model('DC terminals',FEED_GROUP)
    for pole in POLES:
        tip=te.terminal(m,pole+'_Ring','M5',*lug_frame(pole,0.))
        a=roll(pole,0.)
        assert (tip-a.pos+a.tangent*te.STRIP).Length<1e-6
    return m

def seat(m,key,p,n,hot):
    """A compact solder lap centered at the unaltered FEC eye."""
    # Measured from the underside of the conductor to the tag. Add a
    # fillet at either side of the lapped strands within the tab width.
    q=p+(1 if hot else -1)*.4*X
    ax=(1 if hot else -1)*X
    outside=V(q)-(1.500 if hot else 1.502)*n
    bead=orient(block(0,-.85,0,4.67,.85,.75),outside,ax,n.cross(ax),n)
    bead=bore(bead,cyl(2.794,p-.1*ax,6.*ax))
    m.add(key,'FEC lap · gauge SAC',bead,TIN,'SAC305','solder','LD-SOL',
          note='Cross-section after wetting. Reject wicking into bend.')

def fixed_feed():
    m=Model('Fuse takeoff',FEED_GROUP)
    lead(m,'P1','P1',p1(),10,'Red','J9106.P1','F2101.1',PP_STRIP,TAG_STRIP,
         RED,'261G3-LPBK + FEC tag')
    seat(m,'EntryLap',LAPTX,Z,True)
    seat(m,'ExitLap',LAPRX,TAG_N,False)
    return m

if __name__=='__main__':
    from cord import stowed,deployed
    from dock import populated
    from appliance_base import bed
    a=populated().merge(station(True)).merge(fixed_feed())
    for i in (1,2,3,4):
        a.add('Dock'+str(i),'Case bearing',bearings.head(bearings.LOCS['Dock'+str(i)]))
    b=bed().merge(oem()).merge(rings())
    for t in (0.,196.):
        d=pairs(t)
        print('Wires',t,deep(d),flush=True)
        m=Model('Check').merge(a).merge(b,v=-t*X).merge(deployed() if t else stowed())
        print('Local',d.check(),list(d.collisions(m)))
        for name,p in d.items.items():
            u=p.shape
            bb=u.BoundBox
            bb.enlarge(1.25)
            for label,q in m.items.items():
                if bb.intersect(q.shape.BoundBox):
                    dist=u.distToShape(q.shape)[0]
                    if dist<1.25:print(name,label,mm(dist))
    print('Fixed feed',list(fixed_feed().collisions(populated().merge(station(True)))))
    print('Ring assembly',list(rings().collisions(oem())))
