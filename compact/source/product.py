"""C3 concept, dedicated three-slot architecture. All coordinates in mm."""
from base import *
def roundxy(x,y,z,w,d,h,r):
    s=Part.makeBox(w,d,h,V(x,y,z))
    return s.makeFillet(r,[e for e in s.Edges if e.BoundBox.ZLength>h-.01])
def frame(x,y,z,w,d,h,r,t):
    return roundxy(x,y,z,w,d,h,r).cut(roundxy(x+t,y+t,z-1,w-2*t,d-2*t,h+2,max(.5,r-t)))
def ring(x,y,z,R,r,d,axis='y'):
    v=dict(y=V(0,1,0),z=V(0,0,1),x=V(1,0,0))[axis]
    return Part.makeCylinder(R,d,V(x,y,z),v).cut(Part.makeCylinder(r,d,V(x,y,z),v))
def xy(a,g,n,c,*q):return a.add(g,n,c,roundxy(*q))
def core(a):
    g='Cradle';b=a.box;c=a.cyl
    xy(a,g,'Common thermal floor','trim',0,10,5,300,222,4,5)
    for x in (9,265):
        for y in (20,202):xy(a,g,'Non-slip foot','ink',x,y,0,26,20,5,4)
    for x in (0,296):
        cheek=Part.makeBox(4,212,91,V(x,16,9))
        cheek=cheek.makeFillet(.9,cheek.Edges)
        if x:cheek=cheek.cut(Part.makeCylinder(16,6,V(295,167,46),V(1,0,0)))
        a.add(g,'Cheek / cold service','case',cheek)
    for x in (77,153,229):
        b(g,'Insulating bay separator','trim',x,15,9,2,152,90,.45)
    b(g,'Rear spine / thermally coupled','trim',4,228,9,292,4,91,1)
    for x in range(10,290,8):b(g,'Convection fin','case',x,232,10,2.4,18,89,.8)
    b(g,'Keyed power and signal backplane / hold','pcb',5,169,12,290,5,85,.8)
    for i,x in enumerate((40,116,192)):
        b(g,'Recessed mating block '+str(i+1),'ink',x-24,165,25,48,4,56,.8)
    # Blind-mate interfaces are envelopes only. Rear gallery belongs to the controller.
    xy(a,g,'Rear gallery closure','shell',1,168,100,298,63,5,4)
    for x in (10,288):
        c(g,'Retained fastener','case',x,177,105,2.7,1)
        c(g,'Retained fastener','case',x,218,105,2.7,1)
    b(g,'Collector stripe','blue',20,175,105,133,5,0.5,.2)
    for j in range(3):
        b(g,'Status tick','orange',157+j*5,175,105,2,5,.5)
    g='Control'
    # Four separate allocations. No claim that a scaled release of the 1.5 kW head fits.
    for x,w,z,h,n,col in [(7,98,14,80,'Bus storage and signed metering','trim'),(107,78,14,80,'Load interruption and dump','orange'),(187,105,14,80,'Isolated accessories and auxiliary','blue')]:
        b(g,n+' / allowance',col,x,177,z,w,48,h,2)
    b(g,'S02 S06 supervisor / isolation allowance','pcb',235,37,15,55,111,74,1)
    b(g,'Feed socket internal keepout','dark',257,150,20,38,35-17,50,1)
    xy(a,g,'Control roof','case',232,13,100,65,154,6,4)
    xy(a,g,'Identification strip','blue',238,24,106,53,21,.6,2)
    for j in range(7):b(g,'Grip rib','trim',242,76+j*10,106,46,3,1.5,.65)
    b(g,'Controller panel','dark',232,12,9,64,24,90,2.7)
    b(g,'Guard band','blue',234,10,41,60,2,7,.7)
    c(g,'Stop collar','gold',264,8,73,20,4,'y')
    c(g,'Stop mushroom','red',264,0,73,16,8,'y')
    for x in (249,279):
        c(g,'12 V isolated socket shroud','trim',x,5,25,13,7,'y')
        c(g,'Tethered outlet cap','ink',x,2,25,11,3,'y')
    # Side cap flush with outside edge.
    c(g,'Feed bulkhead / inner collar','ink',295,167,46,16,4,'x')
    c(g,'Feed socket shield','orange',299,167,46,14,1,'x')
    for i,x in enumerate((40,116,192),1):cartridge(a,i,x)

def cartridge(a,i,x):
    g='Source'+str(i)
    b=a.box;c=a.cyl
    # U-shaped enclosure with a separate visible top heat spreader.
    b(g,'Isolated base plate','case',x-35,15,10,70,150,3,.6)
    for xx in (x-35,x+33):b(g,'Side shell','trim',xx,16,13,2,147,84,.6)
    b(g,'Rear coupler plane','dark',x-33,162,13,66,3,84,.5)
    xy(a,g,'Finned cartridge top','shell',x-35,15,97,70,150,5,3)
    for j in range(9):b(g,'Heat rejection rib','trim',x-29+7*j,68,102,2.3,92,10,1)
    xy(a,g,'Identification field','dark',x-30,22,102,60,37,1,4)
    xy(a,g,'Channel accent','blue',x-28,25,103,4,30,.6,1.5)
    b(g,'Field face','shell',x-35,7,10,70,8,89,2.4)
    b(g,'Telemetry recess','dark',x-31,5,70,62,2,25,.85)
    for j in range(5):
        c(g,'Unpowered indicator '+str(j+1),'seal' if j==0 else 'trim',x-21+j*10.5,4.3,76,1.5,.7,'y')
    b(g,'Port mounting escutcheon','case',x-24,3,30,48,4,39,1.6)
    b(g,'Guarded force and sense interface','ink',x-19,0,32,38,3,36,1.4)
    # Positive keying and touch barriers still require a vendor drawing.
    for j,xx in enumerate((x-29,x+29)):
        c(g,'Access lock boss','trim',xx,4,46,4.7,3,'y')
        c(g,'Arm key / local proof','orange' if not j else 'metal',xx,2,46,3,2,'y')
    b(g,'Captive retainer','case',x-27,4,14,54,3,10,1.3)
    b(g,'Latch witness','orange',x-12,2,16,24,2,6,.8)
    # Board and components are explicitly space reservations, not PCB artwork.
    b(g,'Board boundary / hold','pcb',x-31,20,17,62,138,1.6,.5)
    for name,off,d,h,col in [('M02 and M03 isolated metrology',22,34,32,'blue'),('M04 M08 disconnect and contact proofs',60,43,58,'case'),('M05 boost and heat interface',107,49,73,'trim')]:
        b(g,name+' / allowance',col,x-29,off,18.6,58,d,h,1)
    b(g,'Upper logic plane / M06 M07','pcb',x-30,24,81,60,77,1.6,.45)

def storage(a):
    start=len(a.items)
    b=a.box;g='Chest'
    # Lid and lower tub are hollow. Two slim over-centre catches fit within the depth.
    xy(a,g,'Lower impact plate','dark',0,1,0,314,264,4,11)
    outer=roundxy(0,1,4,314,264,204,11)
    inner=roundxy(3,3,3,308,260,207,8)
    a.add(g,'Moulded tub','case',outer.cut(inner))
    for x in (20,269):
        for y in (13,224):xy(a,g,'Bottom support pad','seal',x,y,4,25,27,2,3)
    for x in (3,308):
        for y in (26,196):b(g,'Replaceable lower packing rail','trim',x,y,6,3,41,111,.7)
    for y in (3,258):
        for x in (27,121,231):b(g,'End cushion','trim',x,y,7,51,5,110,.8)
    for x in (29,105,181):
        for y in (83,147):b(g,'Soft pad / on thermal ribs','seal',x,y,118,32,17,2,.6)
    for x in (35,258):
        b(g,'Support / over rear gallery','seal',x,204,111,21,16,9,1)
    # Outside labeling and shallow ribs. Raised details kept within the stated box.
    for x in (16,78,234,296):b(g,'Front reinforcing flute','trim',x,0,14,2,1,174,.4)
    for x in (39,253):
        b(g,'Latch bridge','metal',x,0,172,22,1,39,.4)
        b(g,'Back hinge','trim',x,265,187,22,1,24,.4)
    b(g,'Front ID plate','dark',99,0,80,116,1,38,.4)
    g='Tray'
    xy(a,g,'Removable divider shelf','trim',5,5,120,304,256,3,7)
    a.add(g,'Cartridge tray perimeter','dark',frame(5,5,123,304,256,88,7,2))
    b(g,'Interbay gap wall','case',7,123,123,300,2,87,.45)
    for y,d in ((7,115),(126,133)):b(g,'Liner','seal',10,y+2,123,294,d-4,1,.35)
    for k,z in enumerate((29.95,60.45)):
        xy(a,'Leaf'+str(k+1),'Harness separator','trim',8,8,124+z,298,113,.6,4)
    g='Lid'
    a.add(g,'Witness band','orange',roundxy(0,1,202,314,264,2,11).cut(roundxy(3,3,201,308,260,4,8)))
    a.add(g,'Inner lid lip','case',roundxy(0,1,204,314,264,9,11).cut(roundxy(3,3,203,308,260,11,8)))
    xy(a,g,'Transport lid','case',0,1,213,314,264,3,11)
    for x in (15,27,39,51,258,270,282,294):xy(a,g,'Protective ridge','trim',x,18,216,5,230,2,2)
    xy(a,g,'Equipment label','dark',69,76,216,176,114,1,9)
    xy(a,g,'Index stripe','orange',76,86,217,6,94,1,2)
    for x in (79,213):xy(a,g,'Webbing strap anchor','metal',x,34,216,22,24,2,3)
    xy(a,g,'Flat transport webbing','ink',101,36,216,112,20,1.8,2)

    for g,n,_,s in a.items[start:]:
        if g=='Lid' or n in ['Latch bridge','Back hinge']:s.translate(V(0,0,6))
    for x in (7,305.9):
        for z in (153.95,184.45):
            b('Tray','Separator ledge','trim',x,12,z-.8,1.1,102,.8)
