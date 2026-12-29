"""Section of C3-SOURCE-314 and matching return conductor in jaw coordinates."""
from datum import *

COPPER='silver on C110'
CENTER=62.
LENGTH=31.75
DIAMETER=6.35
SEATS=((48.25,50.65),(73.35,75.75))
STOPS=(45.45,78.55)
LINK='0314020.MXP'


def height(d):
    return -1.+d/sqrt(2.)


def fuse(d=DIAMETER,length=LENGTH,x=CENTER):
    return cyl(d,(x-length/2.,0.,height(d)),length*X)


def lug(start,end):
    """Two contact flanks cut in one fixed electrode."""
    prof=[(-4.2,-2.2),(4.2,-2.2),(4.2,3.2),(0.,-1.),(-4.2,3.2)]
    return prism([(start,y,z) for y,z in prof],(end-start)*X)


def leads(positive):
    # One open crimp envelope. A cylindrical neck and constant-area throat
    # reserve the jaw terminal after application, before supplier validation.
    barrel=bore(cyl(5.2,(36.,0.,.715),8.95*X),
                cyl(2.794,(35.85,0.,.715),7.90*X))
    shank=block(44.7,-3.65,-2.2,45.45,3.65,3.50)
    tooth=block(81.,-8.20,-2.20,102.,-3.50,-1.00)
    if positive:
        proximal=union(barrel,shank,block(44.7,-3.65,-2.2,50.65,3.65,-1.),
                       block(44.7,-3.65,-2.2,STOPS[0],3.65,5.50),lug(*SEATS[0]))
        distal=union(block(73.35,-3.65,-2.20,87.5,3.65,-1.00),
                     block(STOPS[1],-3.65,-2.20,79.30,3.65,5.50),tooth,lug(*SEATS[1]))
        return (proximal,distal)
    return (union(barrel,shank,block(44.7,-3.65,-2.2,87.5,3.65,-1.),tooth),)


def cartridge(m):
    x=CENTER-LENGTH/2.
    ferrule=5.6
    for end,x1 in enumerate((x,x+LENGTH-ferrule)):
        m.add('F101cap'+str(2-end),'F101 • ferrule '+str(2-end),
              cyl(DIAMETER,(x1,0.,height(DIAMETER)),ferrule*X),TIN,'supplier ferrule',PURCHASE,
              'Included with '+LINK,note='Conductive length 5.60 assumed pending detail.')
    m.add('F101','F101 • 3AB 20 A jaw fuse',
          cyl(DIAMETER,(x+ferrule,0.,height(DIAMETER)),(LENGTH-2.*ferrule)*X),
          WHITE,'ceramic',PURCHASE,LINK,origin='Littelfuse 314/324 pp 2–3')


def pressure(lo,hi,d):
    return bore(block(lo,-1.2,5.65,hi,1.2,8.60),fuse(d))


def install(m,i):
    if not i:
        prox,dist=leads(True)
        m.add('PostEnd','F101.1 • TOOTH_P',dist,TIN,COPPER,CUT,'CK-F101-1')
        m.add('CableEnd','F101.2 • FUSED_P',prox,TIN,COPPER,CUT,'CK-F101-2')
        cartridge(m)
        for k,(lo,hi) in enumerate(SEATS):
            m.add('Retain'+str(k),'F101 • insulating pressure rib',pressure(lo,hi,DIAMETER),
                  ACCENT,'closed cell silicone','die cut','CK-F101-pad',role='cover',
                  note='Bonded to underside of cover. Installed profile, free 2.95.')
    else:
        m.add('Direct','JAW2.2 • TOOTH_N',leads(False)[0],TIN,COPPER,CUT,'CK-Return')


def retention():
    prox,dist=leads(True)
    for length in (30.63,31.75,32.87):
        for d in (6.05,6.35,6.65):
            for x in (45.45+length/2.,62.,78.55-length/2.):
                a=fuse(d,length,x)
                z=height(d)
                assert x-length/2.>=STOPS[0]-1e-6 and x+length/2.<=STOPS[1]+1e-6
                assert max(abs(a.distToShape(b)[0]) for b in (prox,dist))<1e-5
                assert max(intersection(a,b) for b in (prox,dist))<1e-5
                cap=5.60
                for (lo,hi),x0 in zip(SEATS,(x-length/2.,x+length/2.-cap)):
                    assert lo>=x0+.25 and hi<=x0+cap-.25
                    zmin=height(d)+sqrt(.25*d*d-1.20**2)
                    zmax=height(d)+d/2
                    for z1 in (zmin,zmax):
                        strain=1.-(8.6-z1)/2.95
                        assert .12<strain<.48
    # Retain one physical rejection. Excess end length hits both stops.
    extra=fuse(6.35,33.30)
    v=[intersection(extra,s) for s in (prox,dist)]
    assert min(v)>.50,v
    print('Existing 33.10 axial pocket rejects 33.30, overlap mm³',v)


if __name__=='__main__':
    for i in (0,1):
        m=Model('F101' if not i else 'Return')
        install(m,i)
        assert not m.strict()
        assert m.check()==([],[])
    retention()
