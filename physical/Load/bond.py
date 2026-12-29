"""Guarded breaker PE shelf. One uncut conductor, two dedicated studs."""
from branch_leads import *
from sheet import Plate,Metal
import solistrand as te

SHELF_Z=64.18
SHELF_T=1.0
LEVEL=SHELF_Z+SHELF_T
STUD1=V(-389.35,73.6,LEVEL)
STUD2=V(-380.7,PEY,LEVEL)
TAP_X=EARTH_X[0]
TAP_START=TAP_X-4.70
TAP_Z=PE_UPPER
LUG_T=te.CODES['No10'][2]
LUG_END=STUD1+(te.END+te.RELIEF)*X+te.AXIS*Z
LUG_STRIP=te.STRIP
LUG_CORE=2.36
FEED_OD=3.023
EARS=[V(x,64.45,SHELF_Z) for x in (-391.35,-377.6)]

def shelf(m):
    # Positive attachment to metal. No reliance on paint or the rail.
    face=block(-402.1,61.,0.,-366.95,91.,SHELF_T)
    stock=Metal(SS,SHELF_T,1.6,.4,8.)
    p=Plate(stock,V(0,0,SHELF_Z),X,Y,Z,face)
    for x in EARTH_X:
        p.window(slot(V(x,60.,-.1),V(x,66.8,-.1),6.6,(SHELF_T+.2)*Z))
    for i,e in enumerate(EARS,1):
        p.drill('Shelf return',e.x,e.y,3.3)
        q=e+1.5*Z
        m.add('BondRetainer'+str(i),'M3 stud shelf retainer',
              screw(3.,q,-5*Z,head=5.5,h=3.,hexsize=2.),STEEL,SS,
              PURCHASE,'ISO 4762 M3 x 5')
        add_washer(m,'BondSeat'+str(i),e+SHELF_T*Z,Z,d=3.2,od=7.,h=.5)
        ear=block(e.x-4.,Y0+T,e.z-4.5,e.x+4.,69.,e.z)
        ear=bore(ear,cyl(3.,e+.1*Z,-5.*Z))
        m.add('Ear'+str(i),'Welded lug support · M3',ear,STEEL,SS,CUT,'LD-15')
    a=p.finish(m,'StudShelf','Two-stud earth shelf',AL)
    a.part='LD-16'
    a.note='Projection weld studs. Require qualified low-impedance ear bond.'

def stud(m,label,p,od,ring_t):
    h=9.5
    shank=cyl(od,p,h*Z)
    m.add(label+'Stud','Weld stud · bare projection',shank,STEEL,SS,
          PURCHASE,'No.10-32 × 3/8 weld stud' if od<5. else 'M5 x 9.5 weld stud',
          note='Keep weld bead and heat tint clear of contact annulus')
    s=p+ring_t*Z
    m.add(label+'Washer','Serrated contact washer',ring(9.2,od+.25,s,.8*Z),
          TIN,SS,PURCHASE,'Serrated washer '+('No.10' if od<5. else 'M5'))
    n=s+.8*Z
    nut=bore(regular(8.,n,4.4*Z),cyl(od,n-.1*Z,4.6*Z))
    m.add(label+'Nut','Bond locknut',nut,STEEL,SS,PURCHASE,
          'No.10-32 all-metal locknut' if od<5. else 'M5 all-metal locknut')

def groundtee(m):
    # Catalog LIAC4-22-C envelope 1.06 × .39 × .78. Slot height and
    # set-screw travel are drawing requests on the selected conductor.
    p=V(TAP_START,PEY-.39*12.7,LEVEL)
    shoe=xy(*p,1.06*25.4,.39*25.4,3.)
    shoe=bore(shoe,cyl(5.7,STUD2-.1*Z,3.3*Z))
    upper=xy(*p,14.1,.39*25.4,19.812)
    head=V(TAP_X,PEY,LEVEL+19.812)
    channel=block(p.x-.1,p.y-.1,TAP_Z-1.18,TAP_X,p.y+10.,TAP_Z+4.2)
    upper=bore(upper,channel,
               cyl(2.42,(TAP_X,p.y-.1,TAP_Z),10.2*Y),
               cyl(8.35,head+.1*Z,-11.20*Z))
    m.add('PEClamp','Unbroken green · lay-in tap',union(shoe,upper),AL,
          'tin-plated aluminium',PURCHASE,'LIAC4-22-C',origin=SADDLE,
          note='Gauge #12 stud clearance and AL/Cu contact finish. Class K acceptance open')
    adjust=bore(cyl(8.33,head,(TAP_Z+1.18-head.z)*Z),
                regular(6.35,head+.2*Z,-4.6*Z))
    m.add('PESetScrew','Lay-in pressure screw',adjust,STEEL,'zinc plated',
          PURCHASE,'Included with LIAC4-22-C',origin=SADDLE)
    stud(m,'PEClamp',STUD2,5.,3.)

def terminal(m):
    axis=te.terminal(m,'PE90001','No10',STUD1,X,Z)
    assert (axis-LUG_END).Length<1e-6
    stud(m,'PERing',STUD1,4.83,LUG_T)

def bond():
    m=Model('Bond',EARTH)
    shelf(m)
    groundtee(m)
    terminal(m)
    return m

if __name__=='__main__':
    m=bond()
    print('Ring exit',pstr(LUG_END))
    m.check()
    print('Cable',list(m.collisions(paths())))
    print('ABB',list(m.collisions(popup(Model('Branch')))))
