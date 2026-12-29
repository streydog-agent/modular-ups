"""Supplier envelopes in the final straight cable basis.

There is only one inline holder. Backshell details allocate contact space,
not a second BOM or instructions to build or modify a purchased item.
"""
from lead import *
from loom import trace

TAIL_OD=3.80                   # fit gauge, verify actual #14 loop before cutting
TAIL_BARE=2.00
STRIP=7.14
WET=5.
A_END=SPLICE_X+BARREL/2.
B_END=SPLICE_X-BARREL/2.
FUSE_LEN=31.75
FUSE_X=10.75
CAP=8.20
SPLICE_L=45.72
SPLICE_D=8.5852
AZ=Z_POWER


def ax(x):
    return V(x,0.,AZ)


def splice(m):
    """SCB-646, blue stripe towards 14. Maximum unshrunk CAD silhouette."""
    a=SPLICE_X-SPLICE_L/2.
    b=a+SPLICE_L
    barrel=cyl(6.96,ax(B_END),BARREL*X)
    barrel=bore(barrel,cyl(3.51,ax(B_END-.1),10.4*X),
                cyl(2.49,ax(SPLICE_X),10.4*X))
    m.add('StepBarrel','B 12–10 • A 16–14 • tinned copper',barrel,TIN,'tinned copper',
          PURCHASE,SPLICE,note='OD allocation. Model is before forming. No crimp die geometry.')
    tube=ring(SPLICE_D,6.96,ax(a),SPLICE_L*X)
    mark=ring(SPLICE_D,SPLICE_D-.2,ax(b-6.5),2.8*X)
    for k,s,c in [('Seal',bore(tube,mark),AMBER),('AEnd',mark,BLUE)]:
        m.add('Step'+k,'Perma-Seal • '+k,s,c,'lined polyolefin',PURCHASE,SPLICE,
              note='Same article as StepBarrel. Unrecovered extents from supplier STEP.')


@lru_cache(None)
def hardware():
    """Exchange layout. Working seats, lug, groove and knurl are inferred."""
    m=Model('Inline','F101 • 150603 • covered bayonet')
    def add(k,s,c=BLACK,mat='thermoset'):
        m.add('HV'+k,'150603 • '+k,s,c,mat,PURCHASE,HOLDER,
              note='Included in 01500603Z. Layout based on drawing and photo. Verify on stock.')
    def section(start,end,d):
        return cyl(d,ax(start),(end-start)*X)
    knob=section(0.,CAP,16.10)
    # Molded grip ribs. Keep within the factory overall diameter.
    tabs=[]
    for n in range(24):
        a=2*pi*n/24.
        p=ax(.45)+7.98*(cos(a)*Y+sin(a)*Z)
        tabs.append(cyl(1.35,p,(CAP-1.)*X))
    add('Knob',bore(union(knob,*tabs),section(-1.,5.,5.08),section(5.,CAP+.1,9.5)),'2C3038')
    capmetal=bore(section(5.,7.9,9.5),section(4.,6.5,4.))
    capmetal=union(capmetal,section(7.9,FUSE_X,7.30),
                   ring(9.20,7.50,ax(7.9),5.5*X))
    add('Bayonet',capmetal,TIN,'metal insert')
    flange=section(CAP,17.60,BODY_D)
    body=union(flange,section(17.60,30.50,11.60),section(30.50,31.50,10.8),
               section(31.50,32.80,11.6),section(32.80,33.8,10.8),
               section(33.8,BODY_L,11.6))
    body=bore(body,section(CAP-.1,14.50,10.4),section(14.50,49.,7.50),
              section(49.,BODY_L+.5,5.08))
    add('Body',body,'171D25')
    end=FUSE_X+FUSE_LEN
    seat=bore(section(47.8,49.,6.40),section(48.8,50.,4.))
    add('SpringSeat',seat,TIN,'tin plated brass')
    # The supplier's spring space is shown as a hollow cylinder.
    add('SpringSpace',ring(6.60,5.10,ax(end+.80),(47.80-end-.80)*X),STEEL,'spring space')
    add('Contact',section(end,end+.80,6.8),TIN,'tin plated brass')
    for k,p,q,c,material in (
            ('F101_2',0.,5.70,TIN,'nickel plated brass'),
            ('F101',5.70,FUSE_LEN-5.70,WHITE,'ceramic'),
            ('F101_1',FUSE_LEN-5.70,FUSE_LEN,TIN,'nickel plated brass')):
        m.add(k,'F101 • 314 20 A 3AB',section(FUSE_X+p,FUSE_X+q,6.35),c,
              material,PURCHASE,LINK,note='One removable fuse. Ferrule length schematic.')
    return m


def keeper(m):
    """Removable, nonstructural loom wrap on the fixed barrel only."""
    # The strip loops around the insulated bypass and barrel, aft of
    # the twist knob and clear of the moulded travel seat and end lands.
    start=BODY_X+36.
    p=ax(start)
    q=V(start,-9.55,-5.35)
    n=(q-p).normalize()
    a=(5.90-1.50)/(q-p).Length
    side=sqrt(1.-a*a)*X.cross(n)
    u,v=a*n+side,a*n-side
    def envelope(thickness,width):
        r,s=5.90+thickness,1.50+thickness
        link=prism([p+r*u,q+s*u,q+s*v,p+r*v],width*X)
        return union(cyl(2.*r,p,width*X),link,cyl(2.*s,q,width*X))
    strip=bore(envelope(.35,8.),shift(envelope(0.,8.2),-.10*X))
    m.add('Dress','Lift-off jacket wrap • fixed barrel',strip,'585B64',
          'woven loom tape','wrap','CK-Dress',
          note='Installed envelope. Do not bridge the bayonet. Remove for cold separation.')


def inline(m):
    m.merge(hardware(),v=BODY_X*X)
    splice(m)
    keeper(m)


def supplied(m,f,piece,bare=False):
    shape,records=trace(f)
    m.add(f.tag,piece+' • factory loop',shape,BRASS if bare else RED,
          'stranded copper' if bare else 'copper + vinyl',PURCHASE,HOLDER,
          note='Included in one holder. Trim in fixture. No secondary upstream splice.')
    return records


def tails(m):
    """Return two external trim lengths. Factory encapsulated ends stay put."""
    data=[]
    a=Bend(ax(A_END-STRIP),X,TAIL_BARE,'FusedStrip')
    a.line(STRIP)
    b=Bend(a.p,X,TAIL_OD,'FusedLeg')
    b.line(BODY_X-A_END)
    data+=supplied(m,a,'FUSED_P',True)
    data+=supplied(m,b,'FUSED_P')
    f=Bend(ax(BODY_X+BODY_L),X,TAIL_OD,'SourceLeg')
    f.line(approach(0)-f.p.x)
    f.toward(-Y,R_GLAND,WING-YAW[0])
    f.line(LEADIN+12.)
    assert (f.p-plugged(0).p).Length<1.e-6
    t=Bend(f.p,f.t,TAIL_BARE,'SourceStrip')
    t.line(WET)
    data+=supplied(m,f,'TOOTH_P')
    data+=supplied(m,t,'TOOTH_P',True)
    # Continuous chafe sleeve. Ends outside the OEM thermoset and just
    # before the nipple. The red PVC jacket continues inside the grip.
    start=ax(BODY_X+BODY_L+.60)
    shapes=[]
    for d in (5.50,TAIL_OD):
        path=Bend(start,X,d,'Guard')
        path.line(approach(0)-start.x)
        path.toward(-Y,R_GLAND,WING-YAW[0])
        path.line(LEADIN-.60)
        shapes.append(trace(path)[0])
    m.add('SourceGuard','Positive • flexible chafe tube',bore(*shapes),'B9242E',
          'silicone tubing','sleeve','CK-Guard',
          note='Use flexible dielectric secondary covering. Keep off the grip hinge.')
    return b.length+a.length,f.length+t.length,data


if __name__=='__main__':
    m=Model('Holder')
    inline(m)
    print('Factory loop external branches',tails(m)[:2])
    print(m.strict())
    assert m.check()==([],[])
