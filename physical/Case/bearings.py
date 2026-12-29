"""Case restraint interface in millimetres. Split of ownership in Lands.csv.

Load coordinates throughout proposed legs, bosses and lands. Do not add
alternative supports on the case side. One existing M5 thread per shoe.
"""
from datum import *
from math import hypot


@dataclass(frozen=True)
class Land:
    name:str
    owner:str
    part:str
    x:float
    y:float
    z:float
    width:float
    depth:float
    press:float
    low:float
    high:float
    proof:float
    seat:str='Flat'
    angle:float=0.

    @property
    def upper(self):
        return self.z>20.

    @property
    def local(self):
        return (self.x,self.y,self.z)

    def centres(self):
        if self.owner=='Station':
            return [(f'S0{i+1}_'+self.name,ROW.move(self.local)+126.*i*X) for i in range(3)]
        return [(self.name,LOAD.move(self.local))]

    @property
    def pin(self):
        return self.seat in ('Round','Slot')


def angle(dx,dy):
    return degrees(atan2(dy,dx))


# Additional opposite edge bearing strips. A frame wall or section of
# equivalent stiffness can occupy the stock. Protect the entire driver path.
OUTER={3:(-21.90,65.20,7.50,9.),4:(-19.00,190.,10.,10.)}


def lands():
    # OEM post, switchgear dead front and two adapter frame beams.
    q=angle(-25.5,91.)
    a=angle(147.75,81.70)
    def add(name,owner,part,x,y,z,w,d,lo,hi,test,seat='Flat',turn=0.):
        return Land(name,owner,part,x,y,z,w,d,(lo+hi)/2.,lo,hi,test,seat,turn)
    for i,(x,y,kind,rot) in enumerate(((-261.75,112.,'Round',0.),(-261.75,162.,'Flat',0.),
                                        (-114.,73.30,'Flat',0.),(-114.,193.70,'Slot',a)),1):
        yield add('OEM'+str(i),'LoadOEM','ShoeBar'+str(i),x,y,86.50,12.,6.,18.,26.,50.,kind,rot)
    for i,(y,seat) in enumerate(((125.,'Round'),(171.,'Slot')),1):
        yield add('Dock'+str(i),'LoadAdapter','Frame head '+str(i),-79.50,y,86.50,
                  18.,9.,11.,15.,65.,seat,90. if i==2 else 0.)
    for i,(x,y,w,h) in OUTER.items():
        yield add('Dock'+str(i),'LoadAdapter','Frame head '+str(i),x,y,86.5,w-2.,h-2.,11.,15.,65.)
        yield add('Base'+str(i),'LoadAdapter','Frame sole '+str(i),x,y,.5,w-2.,h-2.,11.,15.,100.)
    for i,(x,y,kind,rot) in enumerate(((-399.8,100.,'Flat',0.),(-371.50,90.,'Round',0.),
                                      (-397.,181.,'Slot',q),(-368.7,152.,'Flat',0.)),1):
        yield add('QF'+str(i),'LoadBranch','QLid',x,y,86.40,5.5 if kind=='Flat' else 8.,
                  12.,11.,17.,35.,kind,rot)
    # Sole contact, including thickness of adhesive. Reactions include
    # distributed preload, excluding weight. Balance on the actual cold jig.
    for i,y in enumerate((105.5,163.5),1):
        yield add('Skid'+str(i),'LoadOEM','Foot'+str(i),-202.,y,.50,157.,9.50,
                  36.,52.,130.)
    for i,y in enumerate((125.,171.),1):
        yield add('Base'+str(i),'LoadAdapter','Dock reserved landing',-79.50,y,.5,
                  19.,19.,11.,15.,100.)
    for i,(x,y) in enumerate(((-398.7,89.),(-369.6,89.),(-398.7,165.),(-369.6,165.)),1):
        yield add('Rim'+str(i),'LoadBranch','QFloor',x,y,.50,5.5,42.,11.,17.,65.)
    for i,x in enumerate((8.15,117.85)):
        for j,y in enumerate((53.,187.)):
            n=str(2*i+j+1)
            yield add('Top'+n,'Station','Lid',x,y,86.30,7.,12.,14.,20.,50.)
            yield add('Foot'+n,'Station','Tray',x,y,.60,7.,12.,14.,20.,75.)


LOCS={item.name:item for item in lands()}
CUP=4.20
EXT=1.40
DEPTH=3.50


def recess(item):
    """Blind, closed-bottom pocket. Slot axis points to the round datum."""
    assert item.pin
    p=V(item.local)
    z=p.z-DEPTH
    if item.seat=='Round':
        return cyl(CUP,(p.x,p.y,z),(DEPTH+.1)*Z)
    theta=radians(item.angle)
    a=V(cos(theta),sin(theta),0.)
    tool=union(cyl(CUP,(-EXT/2.,0.,0.),(DEPTH+.1)*Z),
               cyl(CUP,(EXT/2.,0.,0.),(DEPTH+.1)*Z),
               block(-EXT/2.,-CUP/2.,0.,EXT/2.,CUP/2.,DEPTH+.1))
    return orient(tool,V(p.x,p.y,z),a,Z.cross(a),Z)


def yoke_stock(i):
    # Three adjoining full stocks per post, mill integral with LD-59.
    item=LOCS['OEM'+str(i)]
    x=-261.75 if i<=2 else -141.75
    y=73.30 if i in (1,3) else 193.70
    a,b=(61.5,66.) if i<=2 else (48.,56.)
    cx,cy=item.x,item.y
    return [(x-7.,y-3.8,11.8,x+7.,y+3.8,a),
            (min(x,cx)-7.,min(y,cy)-3.8,a,max(x,cx)+7.,max(y,cy)+3.8,b),
            (cx-7.,cy-3.8,b,cx+7.,cy+3.8,item.z)]


def yoke(i):
    item=LOCS['OEM'+str(i)]
    s=union(*(block(*r) for r in yoke_stock(i)))
    return bore(s,recess(item)) if item.pin else s


def post(item):
    x,y,w,d=OUTER[int(item.name[-1])]
    return (x-w/2.,y-d/2.,.5,x+w/2.,y+d/2.,86.5)


def head(item):
    if item.owner=='LoadAdapter' and not item.pin:
        return block(*post(item))
    assert item.owner in ('LoadAdapter','LoadBranch') and item.pin
    p=V(item.local)
    if item.owner=='LoadAdapter':
        stock=block(-90.,p.y-6.,80.,-69.,p.y+6.,86.50)
    else:
        stock=cyl(8.50,p,-5.40*Z)
    return bore(stock,recess(item))


def table(directory):
    columns=['Ref','Owner','Feature','Contact','LocalX','LocalY','LocalZ','SizeX','SizeY',
             'PinSeat','SlotAngle_deg','SeatOD','SeatLength','Depth',
             'CaseX','CaseY','CaseZ','Preload_N','Min_N','Max_N','Proof_N','Revision']
    with (directory/'Lands.csv').open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(columns)
        for land in lands():
            for code,c in land.centres():
                pin=land.pin
                w.writerow([code,land.owner,land.part,'Upper' if land.upper else 'Sole',
                  *land.local,land.width,land.depth,land.seat,
                  round(land.angle,7) if land.seat=='Slot' else '',
                  CUP if pin else '',(CUP+(EXT if land.seat=='Slot' else 0.)) if pin else '',
                  DEPTH if pin else '',*[round(a,4) for a in c],land.press,land.low,land.high,land.proof,'HOLD'])
    with (directory/'Supports.csv').open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['Ref','Owner','Feature','X0_mm','Y0_mm','Z0_mm','X1_mm','Y1_mm','Z1_mm',
                    'Shape','Finish','Revision'])
        for i in range(1,5):
            key='OEM'+str(i)
            for n,r in enumerate(yoke_stock(i)):
                w.writerow([key,'LoadOEM',LOCS[key].part,*[round(a,4) for a in r],
                         ['Leg','Arm','Head'][n],'Integral above LD-59 and subtract locator if marked','HOLD'])
        for item in lands():
            if item.owner=='LoadBranch' and item.pin:
                p=V(item.local)
                w.writerow([item.name,item.owner,'QLid',p.x-4.25,p.y-4.25,81.,p.x+4.25,p.y+4.25,86.4,
                     'Round OD8.50','Close boss flush into lid and subtract locator','HOLD'])
            if item.owner=='LoadAdapter' and item.upper and not item.pin:
                w.writerow([item.name,item.owner,item.part,*post(item),'Flat post',
                            'Two flat lands linked by structural frame, preserve tool path','HOLD'])
            if item.owner=='LoadAdapter' and item.pin:
                w.writerow([item.name,item.owner,item.part,-90.,item.y-6.,80.,-69.,item.y+6.,86.5,
                     'Head','Integral with frame and subtract locator','HOLD'])


def proof():
    # Simple elastic check, one square elbow under axial upper reaction.
    for i in range(1,5):
        item=LOCS['OEM'+str(i)]
        (x,y,z,a,b,c),arm,top=yoke_stock(i)
        e=hypot((a+x)/2.-item.x,(y+b)/2.-item.y)
        h=c-z
        leg_w,leg_t=(a-x,b-y) if i<=2 else (b-y,a-x)
        arm_t=arm[5]-arm[2]
        beam=leg_w*arm_t**3/12.
        post=leg_w*leg_t**3/12.
        F=item.proof
        E=193000.
        moment=F*e
        sigma=max(moment*arm_t/(2.*beam),moment*leg_t/(2.*post))
        delta=F/E*(e**3/(3.*beam)+e*e*h/post)
        print(item.name,'axial proof',F,'N to root',round(moment,1),'N mm',
              round(sigma,2),'MPa',round(delta,4),'mm',flush=True)
        assert delta<.10 and sigma<60.
        if item.pin:
            margin=(7.60-CUP-(EXT*abs(sin(radians(item.angle))) if item.seat=='Slot' else 0.))/2.
            assert margin>1.30


if __name__=='__main__':
    if '--write' in sys.argv:
        table(HERE)
    proof()
