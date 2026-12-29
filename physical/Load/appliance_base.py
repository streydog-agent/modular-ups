"""Independent horizontal bed and rear service shield cheek."""
from outlet import *

MOUNT='Appliance mount'
A30=Metal(CASE,3.,3.6,.4,24)
BASE=OEMBASE-A30.thickness
ANCHOR_X=(-307.10,-300.1)
ANCHOR_Y=193.55
FRAME_X=(-312.,-94.2)
FRAME_Y=(67.,200.0)

def pedestal(m,bed):
    # External to the common 110 wide case. The slot on the rear edge
    # keeps the retained low-energy pair below both M3 screw ends.
    x0,x1=PAD,-296.0
    y0,y1=188.95,196.85
    stock=block(x0,y0,OEMBASE,x1,y1,48.8)
    clearance=prism([(-301.2,188.8,4.1),(-295.0,195.28,4.1),
                      (-294.5,195.28,4.1),(-294.5,188.8,4.1)],2.8*Z)
    stock=bore(stock,clearance)
    slotwall=block(x0-.2,191.45,11.7,x1+.2,197.1,19.90)
    slotwall=slotwall.makeFillet(.95,[e for e in slotwall.Edges
              if e.CenterOfMass.y<191.5 and abs(e.tangentAt(0).x)>.99])
    stock=bore(stock,slotwall)
    for p in ANCHORS:
        stock=bore(stock,cyl(3.,p+5.3*X,8.4*X))
    for i,x in enumerate(ANCHOR_X,1):
        bed.drill('Rear support',x,ANCHOR_Y,3.4,6.8)
        p=V(x,ANCHOR_Y,BASE)
        m.add('BedBolt'+str(i),'Flush M3 to rear post',
              screw(3.,p+.08*Z,8.*Z,flat=True,head=6.,hexsize=2.),STEEL,SS,
              PURCHASE,'DIN 7991 M3 x 8')
        stock=bore(stock,cyl(3.,p+2.8*Z,6.5*Z))
    m.add('RearPost','Rear GFCI shield post',stock,AL,'6061-T6',CUT,'LD-58',
          note='Bore after fixturing shield. RC side relief y191.45 z11.70…19.90')

def bed():
    m=Model('Appliance bed',MOUNT)
    stock=plane(A30,Z*BASE,X,Y,FRAME_X[0],FRAME_Y[0],FRAME_X[1],FRAME_Y[1],2.4)
    for i,(x,y) in enumerate(SLOTS,1):
        # .70 outward along each open slot keeps the clamp bar off the
        # case side. Seat pressure acts across the slot, not at its lip.
        sy=y+(.70 if y>OEMY else -.70)
        p=V(x,sy,BASE+.10)
        stock.drill('NTS mount',x,sy,5.5,10.9)
        m.add('ShoeScrew'+str(i),'Appliance hold-down',
              screw(5.,p,10*Z,flat=True,head=10.,hexsize=3.),STEEL,SS,
              PURCHASE,'DIN 7991 M5 x 10')
        pad=lever_plate(x-9.,sy-3.9,OEMBASE+2.,18.,7.8,5.5,1.0)
        pad=union(pad,bearings.yoke(i))
        # Wire-EDM the integral two-plane profile, radius the inside elbows
        # before finishing the seat and locator. The old through-tap is now
        # a blind M5, with drill relief beyond the thread.
        # Keep only concave edges. Convex corners stay at the stock datum.
        tr=bearings.yoke_stock(i)
        f=1 if i<3 else 0
        edge_axis=1 if tr[0][f]<tr[2][f] else -1
        joins=(tr[0][f+(3 if edge_axis==1 else 0)],tr[2][f+(0 if edge_axis==1 else 3)])
        edges=[e for e in pad.Edges if abs(e.Length-(14. if i<3 else 7.6))<1e-5 and
               any(abs(e.CenterOfMass.z-h)<1e-5 and abs(e.CenterOfMass[f]-w)<1e-5
                   for w,h in zip(joins,(tr[1][2],tr[1][5])))]
        assert len(edges)==2
        pad=pad.makeFillet(1.,edges)
        pad=bore(pad,cyl(5.,p+4.8*Z,8.*Z),cyl(4.2,p+12.*Z,3.*Z))
        m.add('ShoeBar'+str(i),'M5 cross shoe and restraint',pad,STEEL,SS,CUT,'LD-59-'+str(i),
              note='M5x0.8 blind from bottom. Gauge 7 deep. Do not modify appliance.')
    pedestal(m,stock)
    item=ready(m,'Bed',stock,'LD-60','Horizontal bearing plate',AL,
        note='From top recess four Ø13.6 × .80 at X−261.75/−141.75 Y88.50/178.50')
    pockets=[cyl(13.6,(x,y,OEMBASE+.1),-.90*Z) for x in (DCX-165.,DCX-45.)
             for y in (OEMY-45.,OEMY+45.)]
    item.shape=bore(item.shape,*pockets)
    stock.shape=item.shape
    item.process='laser + spotface'
    for i,y in enumerate((99.5,157.5),1):
        skid=lever_plate(-285.,y,.5,166.,12.,BASE-.5,2.5)
        m.add('Foot'+str(i),'Insulated skid',skid,BLACK,'VMQ + adhesive .80',LASER,'LD-61')
    return m

if __name__=='__main__':
    from branch_fit import branch
    from earth import earth
    from collar import cradle
    other=branch().merge(keeper()).merge(cradle()).merge(parkwell()).merge(face()).merge(oem())
    other.merge(stowed()).merge(earth(True))
    a=bed()
    print(deep(a))
    print(a.check(),list(a.collisions(other)))
