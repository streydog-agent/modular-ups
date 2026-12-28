"""B7 clearance gauges in mm. Distinct physical envelopes, no routed board or release."""
from dataclasses import dataclass
from itertools import combinations
from math import acos, cos, hypot, pi, sin, sqrt

# Gross gauges, with guards, insertion faces split at the mated stop plane.
PITCH, DEPTH, HEIGHT = 112, 194, 130
DC, CAP, BLANK = 90, 26, 12
SPAN = PITCH*3+CAP+BLANK
TRAY = (362, 134, 34)
OEM, AC = (264, 148, 76), (104, 148, 100)
LEAD, OD, DRESS = 500., 6.8, 6.
FRONT = 8  # DC projects ahead of the three station fronts
ROOT = 8  # inner case origin after rim, support and corner allowances
X, Y, Z = SPAN+2*ROOT, (DEPTH+DC+BLANK)+2*ROOT, HEIGHT+4+3*TRAY[2]+2*ROOT


@dataclass(frozen=True)
class Box:
    group: str
    name: str
    kind: str
    xyz: tuple
    size: tuple

    @property
    def end(self):
        return tuple(a+b for a,b in zip(self.xyz,self.size))

    @property
    def volume(self):
        x,y,z = self.size
        return x*y*z


class Module:
    def __init__(self, name, dims):
        self.name, self.dims, self.items = name, dims, []

    def add(self, name, kind, x,y,z, dx,dy,dz):
        box=Box(self.name,name,kind,(x,y,z),(dx,dy,dz))
        assert all(a>=0 and b>0 and a+b<=c+1e-6 for a,b,c in zip(box.xyz,box.size,self.dims)),box
        self.items.append(box)

    def check(self):
        assert len(self.items)==len(set(b.name for b in self.items))
        for a,b in combinations(self.items,2):
            assert not overlap(a,b),(a,b)
        return self


def overlap(a,b):
    return all(min(i,j)-max(p,q)>1e-6 for i,j,p,q in zip(a.end,b.end,a.xyz,b.xyz))


def face(add, x, direction, role):
    """Mated envelopes. Through crimp, latch, land and registration clearances included."""
    def item(label, kind, d,y,z, w,h):
        add(role+' '+label,kind,x if direction>0 else x-d,y+(FRONT if role=='INV' else 0),z,d,w,h)
    for n,y in enumerate((119,134),1):
        item(f'P{n}'+(' blind' if role=='Cap' else ''),'shell' if role=='Cap' else 'force',
             8 if role=='Cap' else 22,y-5,24,10,11)
    item('S1-12','signal',16,142,17,14,25)
    item('C1-4','signal',7,158,19,15,21)
    item('health latch','lock',8,98,26,7,9)
    item('end latch','lock',14,187,26,6,9)
    for i,z in enumerate((19,32),1):
        item(f'role {i}','lock',15 if role=='B' else 6,174,z,12,9)
    item('key and guide','lock',12 if role in ('A','Cap') else 8,105,25,9,12)
    item('anti-legacy wall','shell',1,78,58,41,20)


def station(name='S01'):
    m=Module(name,(PITCH,DEPTH,HEIGHT))
    a=m.add
    a('base and feet','shell',1,2,0,110,190,2)
    a('roof guard','shell',1,2,128,110,190,2)
    a('Control','pcb',4,4,7,104,186,2)
    a('logic ADC and jaw isolation','logic',6,6,2.5,100,180,4.5)
    a('coil gate guard and monitors','logic',6,6,9,100,90,6)
    a('vetoes isolation and clock','logic',6,105,9,100,79,6)
    # Designed to fit one laminate. The left notch admits the cold bypass duct.
    a('Power','pcb',25,4,80,83,186,2)
    a('Power front ear','pcb',4,4,80,21,94,2)
    a('Power rear ear','pcb',4,111,80,21,79,2)
    a('Power low profile drive','logic',5,10,78,102,86,2)
    # Fresh inlet around the guarded rocker. H7 main terminals plus release and exits.
    a('S0 bezel and travel','guard',3,1,18,32,18,59)
    a('S0 3120 H7','relay',6,19,23,25,34,46)
    a('X3120-U J101 wired lugs','relay',5,53,20,27,45,51)
    a('selector travel plus solder','guard',37,1,50,20,45,27)
    a('guarded JBAT J102 J103 J9680','force',59,1,50,49,45,27)
    a('gasketed door hinge and screw','guard',35,1,16,57,7,33)
    for i,x in enumerate((38,66)):
        a(('F501','F1101')[i]+' FEC and boot','fuse',x,8,20,24,59,25)
    a('J104 tabs and closed-door proofs','wire',37,67,18,54,12,29)
    for i,tag in enumerate(('F9671','F9673')):
        a(tag+' covered 3AB','fuse',94,5,20+14*i,13,55 if i==0 else 40,12)
    a('aux two-wire fanout','wire',93,60,19,10,45,27)
    # Three aluminium sandwich plates take five resistor positions incl. FIRE.
    for i,(y,z) in enumerate(((48,47),(48,63),(80,18),(80,34),(80,50))):
        a(('charge +','charge -','R414','R9683','FIRE')[i]+' and spreader',
          'hot',37,y,z,54,29,16 if z!=63 else 15)
    a('fused charge','fuse',37,81,66,53,13,12)
    a('raw fire and reverse harness','wire',92,47,48,15,61,29)
    # Mid-height through aisles. Both physical sides retained on all stations.
    face(a,0,1,'A')
    face(a,PITCH,-1,'B')
    for n,y in enumerate((119,134),1):
        a(f'P{n} through and tee','force',22,y-4,24,68,8,11)
    a('series LEDs and paired through','signal',16,143,28,80,12,10)
    a('C-pair and floating reference','signal',7,162,28,98,7,10)
    for i,x in enumerate((20,45,70)):
        a(('ISO5','RUN A','RUN B')[i]+' EC2SA','bias',x,172,15,24,11,13)
    for i,x in enumerate((23,37)):
        a(('CAN','clock')[i]+' test G6K','relay',x,157,15,12,8,7)
    a('U707 U1801 taps and arm','logic',20,140,15,70,16,6)
    a('P2 and C4 cold test reserve','sense',25,110,15,61,25,7)
    for i,x in enumerate((5,36)):
        a(f'K50{i+1} G9EJH','relay',x,112,43,30,34,37)
    for i,label in enumerate(('K8101 P','K8101 N','K401','K402')):
        a(label+' G2R','relay',5+i*15,149,49,15,32,31)
    for i,x in enumerate((69,89)):
        a(f'launch 2700 uF {i+1}','can',x,111,48,18,18,32)
    a('CQB50W8-36S12N','bias',68,131,61,40,59,19)
    a('brick air and thermal seat','air',68,131,44,40,59,17)
    a('S0 inlet','air',0,1,20,3,18,55)
    a('S0 wash','air',0,19,20,5,59,55)
    a('S0 wash rear','air',1,78,20,4,20,55)
    a('S0 transfer','air',1,98,39,8,13,36)
    a('fuse inlet','air',35,1,50,2,18,26)
    a('fuse wash','air',33,19,20,4,79,56)
    a('fuse transfer','air',25,98,39,12,11,28)
    a('S0 intake bypass','air',9,98,39,16,13,71)
    a('interboard lands and separation','wire',37,96,67,54,14,11)
    # Direct seated winding gauges, APL90 horizontal with end vent, FET pickups.
    for i in range(2):
        a('L50'+str(i+1)+' AGP2923','mag',5+21*i,68,82,20,30,28)
    a('C502 + collar + vent','can',49,48,82,28,65,17)
    a('C502 open exhaust','air',49,113,82,28,10,17)
    for i,tag in enumerate(('Q401','Q402','Q90007','Q90008','Q90009','Q90010',
                            'D501','D503','D504')):
        a(tag+' TO220','switch',5+i%5*13,5+i//5*12,82,12,10,27)
    for i in range(2):
        a('launch LTO '+str(i+1),'hot',73,6+12*i,82,21,10,28)
    for i,tag in enumerate(('C552','C553','C554','C555','primary 1','primary 2')):
        a(tag,'can',79+14*(i%2),36+(i//2)*26,82,13,14,25)
    a('front gate and snubbers','logic',5,30,82,63,16,7)
    a('phase bridge Kelvin and C chips','switch',5,48,82,40,19,7)
    a('auxiliary power and raw veto','logic',5,126,82,102,41,12)
    a('lower return to suction','air',5,111,96,40,13,14)
    a('gate bucks and fan proof','logic',79,104,82,28,20,12)
    a('isolated transfer plate','metal',5,5,110,102,118,3)
    a('fin field','fins',5,5,113,102,118,15)
    a('suction manifold','air',5,124,96,102,46,32)
    a('9GA0412P6G001','fan',35,170,85,42,22,42)
    return m.check()


def endpoint():
    m=Module('DC',(DC,370,HEIGHT))
    a=m.add
    a('guarded chassis','shell',1,2,0,88,362,3)
    a('bank and shunt carrier','pcb',4,4,6,82,173,2)
    for i in range(6):
        x,y=4+39*(i%2),4+39*(i//2)
        a(f'C{2101+i} LLS1K103','can',x,y,8,38,38,54)
        a(f'vent and restraint {i+1}','air',x,y,62,38,38,10)
        a(f'F{2111+i}, bleed and test','fuse',4+10*i,122,8,10,54,13)
    face(a,DC,-1,'INV')
    a('F2101 sense taps and cover','fuse',6,123,43,67,24,27)
    a('F2401 sense taps and cover','fuse',6,150,43,67,24,27)
    a('shunts and copper','force',6,122,23,57,56,16)
    a('auxiliary converter','bias',6,182,11,41,61,18)
    a('lower rails and remote sense','logic',49,182,11,23,61,17)
    for i,x in enumerate((7,23)):
        a(f'primary can {i+1}','can',x,185,31,14,14,26)
    a('isolated CAN supply','bias',44,185,31,25,12,14)
    a('F2501 and eFuse','fuse',7,202,31,60,15,15)
    a('G9EN including lugs','relay',5,247,4,67,47,68)
    a('strain relief and 130 mm leads','wire',73,228,4,13,132,68)
    a('DC BLANK PE variants and lock','guard',5,299,5,65,63,65)
    a('control and isolation','pcb',4,4,73,82,353,2)
    a('endpoint ADC MCU CAN and strobes','logic',6,6,75,78,96,13)
    a('driver banks and pickups','logic',6,105,75,78,46,6)
    for i in range(8):
        a('Q bank '+str(i+1),'switch',8+18*(i%4),109+17*(i//4),81,15,15,5)
    a('split MOS sinks','metal',7,108,86,75,41,23)
    for i in range(4):
        a(('R2401','R2404','drain A','drain B')[i],'hot',6+20*i,154,75,19,14,32)
        a(f'K{(2101,2101,2402,2403)[i]} '+('P','N','pre','bypass')[i],
          'relay',7+(i%2)*37,173+34*(i//2),75,34,32,36)
    a('terminal paths and probe guards','wire',5,245,75,79,63,30)
    a('heated plenum','air',5,309,75,79,29,35)
    a('fin and exhaust channel','fins',5,6,112,79,333,15)
    a('9GA0412P6G001','fan',23,341,85,42,22,42)
    return m.check()


def end_key():
    m=Module('Key',(CAP,DEPTH,HEIGHT))
    face(m.add,0,1,'Cap')
    m.add('termination and TX fold','signal',16,138,15,9,44,32)
    m.add('trapped key mechanism','lock',2,17,52,21,157,21)
    m.add('guarded handle','shell',2,12,84,21,167,26)
    return m.check()


def appliance():
    m=Module('OEM',OEM)
    a=m.add
    a('locked cradle and feet','shell',0,2,0,264,144,4)
    a('NTS-450-148GFCI','oem',15,8,5,212,132,58)
    a('DC right angle boots','wire',0,11,5,15,120,58)
    a('guarded plug and PE','force',227,9,5,37,67,55)
    a('GFCI access blank and switch','guard',227,78,5,37,62,55)
    a('lock and registration','lock',8,4,64,246,12,9)
    a('remote witness and strain relief','sense',10,130,64,236,13,10)
    return m.check()


def outlet():
    m=Module('AC',AC)
    a=m.add
    a('insulated AC guard','shell',1,1,0,102,146,3)
    a('DIN rail and end stops','metal',3,9,4,41,132,7)
    a('ABB SU202M-C6','relay',5,17,11,37,114,71)
    a('trip handle and lock','guard',4,29,82,39,85,16)
    a('wire and lug barrier','guard',44,3,4,3,142,94)
    a('isolated AC metering','pcb',48,4,9,53,140,2)
    for i,ref in enumerate(('KAC1','KAC2','K90002','K90004')):
        a(ref+' SFS2','relay',52,6+i*16,11,44,15,28)
    for i in range(6):
        a('AMC3330 '+str(i+1),'sense',49+25*(i%2),75+16*(i//2),11,23,14,7)
    for i in range(2):
        a('Hall '+str(i+1),'sense',49+i*25,126,11,23,16,7)
    a('RMS comparators and low side','logic',49,5,4,50,138,5)
    a('guarded outlet','guard',49,4,44,52,52,53)
    a('PE stud and permanent bond','force',50,59,47,49,32,23)
    a('emergency stop and dead tests','lock',49,95,40,52,49,55)
    a('U-bends and support','wire',49,70,20,51,74,16)
    return m.check()


def tray(name):
    m=Module(name,TRAY)
    a=m.add
    a('lead divider and restraint','shell',0,0,0,362,134,1)
    for i,y in enumerate((3,77)):
        a(('positive','negative')[i]+' jaw and keeper','pos' if not i else 'neg',4,y,2,116,54,30)
    a('0314020 and covered holder','fuse',51,58,7,54,15,17)
    a('locked plug key boot and gland','guard',315,42,2,46,50,31)
    return m.check()


def packed_lead(i):
    """One turn on each tier, a straight relief then a tangent S into the common boot."""
    sign=1-2*i
    y,z=18+98*i,5.5+16*i
    turn=8.
    bend=43.
    theta=acos(1-40/(2*bend))
    span=2*bend*sin(theta)
    # Smooth pitch avoids a kink where the coil meets either straight.
    length=LEAD-(315-120-span)-2*theta*bend
    lo,hi=40.,56.
    for _ in range(44):
        radius=(lo+hi)/2
        arc=sum(hypot(radius,turn*(1-cos(j*pi/180))/(2*pi)) for j in range(360))*pi/180
        if arc>length:
            hi=radius
        else:
            lo=radius
    start=176
    offset=230
    assert 120 < start-radius-OD/2 and start+radius+OD/2<offset and offset+span+8<315
    path=[(120,y,z),(start,y,z)]
    for j in range(1,361):
        t=2*pi*j/360
        path.append((start+radius*sin(t),y+sign*radius*(1-cos(t)),z+turn*(t-sin(t))/(2*pi)))
    path.append((offset,y,z+turn))
    for j in range(1,61):
        t=theta*j/60
        path.append((offset+bend*sin(t),y+sign*bend*(1-cos(t)),z+turn))
    for j in range(59,-1,-1):
        t=theta*j/60
        path.append((offset+span-bend*sin(t),y+sign*(40-bend*(1-cos(t))),z+turn))
    path.append((315,y+sign*40,z+turn))
    return path,min(bend,radius**2/hypot(radius,turn/(2*pi)))


def extended_lead(n,i):
    """Rotate the S curve into the actual drop and lateral fan-out plane, tangent at both boots."""
    x=DC+PITCH*n+83
    z=61.5+16*i
    start=x+9-18*i
    stop=x+(n-1)*115-48+96*i
    dx,dz=stop-start,-56.
    h=hypot(dx,dz)
    r=104.
    angle=acos(1-h/(2*r))
    straight=(LEAD-2*r*angle)/2
    extent=2*(straight+r*sin(angle))
    assert straight>45
    def xyz(axial,radial):
        return start+dx*radial/h,-45-axial,z+dz*radial/h
    path=[xyz(0,0),xyz(straight,0)]
    for j in range(1,91):
        a=angle*j/90
        path.append(xyz(straight+r*sin(a),r*(1-cos(a))))
    for j in range(89,-1,-1):
        a=angle*j/90
        path.append(xyz(extent-straight-r*sin(a),h-r*(1-cos(a))))
    path.append(xyz(extent,h))
    return path,r


@dataclass
class Cable:
    lead: str
    diameter: float
    length: float
    radius: float
    path: list
    # Only the designated clamp and gland may receive the end of a cable.
    ends: tuple = ()


class Scene:
    def __init__(self, name):
        self.name, self.items, self.zones, self.cables = name, [], [], []

    def add(self, group,name,kind,x,y,z,dx,dy,dz):
        self.items.append(Box(group,name,kind,(x,y,z),(dx,dy,dz)))

    def place(self, m, x,y,z, rotate=False):
        def transform(b):
            u,v,w=b.xyz
            a,c,d=b.size
            if rotate:
                u,v,a,c=v,m.dims[0]-u-a,c,a
            return Box(m.name,b.name,b.kind,(x+u,y+v,z+w),(a,c,d))
        self.zones.append(transform(Box(m.name,m.name,'zone',(0,0,0),m.dims)))
        self.items.extend(map(transform,m.items))

    def check(self):
        for items in (self.items,self.zones):
            assert len(items)==len(set((b.group,b.name) for b in items))
            for a,b in combinations(items,2):
                assert not overlap(a,b),(a,b)
        return self


def shell(s,offset):
    def a(name,kind,x,y,z,w,d,h):
        s.add('Case',name,kind,x+offset,y,z,w,d,h)
    for x in (0,X-3):
        a('side '+str(x),'shell',x,0,3,3,Y,Z-6)
    for y in (0,Y-3):
        a('end '+str(y),'shell',3,y,3,X-6,3,Z-6)
    for z in (0,Z-3):
        a('skin '+str(z),'shell',0,0,z,X,Y,3)
    for x in (3,X-8):
        a('rub rail '+str(x),'guard',x,3,3,5,Y-6,Z-6)
    for y in (3,Y-8):
        a('crush strip '+str(y),'guard',8,y,3,X-16,5,Z-6)
    for z in (3,Z-8):
        a('pad '+str(z),'guard',8,8,z,X-16,Y-16,5)
    a('deck and liners','metal',8,8,138,SPAN,Y-16,4)
    a('A travel blank','guard',8,8,8,BLANK,DEPTH,HEIGHT)
    a('DC travel blank','guard',8,202,8,370,BLANK,HEIGHT)
    a('tray fasteners and lock','lock',370,162,142,12,134,102)
    a('transverse rib','metal',8,156,142,SPAN,6,102)
    a('tray end clamp','guard',8,296,142,362,8,102)
    for x in (24,X-54):
        a('draw catch '+str(x),'lock',x,-8,159,30,8,69)
        a('hinge '+str(x),'metal',x,Y,191,30,6,16)
        for y in (24,Y-54):
            a(f'foot {x} {y}','guard',x,y,-4,30,30,4)
    a('folded strap and anchors','lock',X/2-83,0,Z,166,38,10)
    a('lock hasp','lock',X/2-16,-10,170,32,10,69)
    for x in (-2,X):
        a('end protector '+str(x),'guard',x,0,0,2,Y,Z)


# Four isolated cable compartments at the appliance. U-shaped harnesses include
# the whole flexible span. Rigid ends, crimps and locks count in the port boxes.
CORDS=(
    # label, outer diameter, free length, packed radius, z offset, deployed y,z
    ('DC+',4.45,480,46,4,233,25),
    ('DC-',4.45,480,52,4,239,25),
    ('PE',4.45,480,58,4,245,25),
    ('DC logic',6,480,40,4,255,40),
    ('AC L N PE',9,400,58,16,14,36),
    ('RC and optical',6,400,40,16,60,72),
)


def folded_cord(tag,diameter,length,r,z,y_live,z_live):
    center=70 if length==480 else 100
    tip=center+(length-pi*r)/2
    y0,z0=82,218+z
    path=[(tip,y0-r,z0)]
    for j in range(181):
        t=pi*j/180
        path.append((center-r*sin(t),y0-r*cos(t),z0))
    path.append((tip,y0+r,z0))
    return Cable(tag,diameter,length,r,path)


def packed():
    s=Scene('Packed')
    a=s.add
    shell(s,0)
    for n in range(3):
        s.place(station('S0'+str(n+1)),8+BLANK+n*PITCH,8,8)
    s.place(end_key(),8+BLANK+3*PITCH,8,8)
    s.place(endpoint(),8,202+BLANK,8,True)
    s.place(appliance(),8,8,142)
    s.place(outlet(),274,8,142)
    for n in range(3):
        tag='T0'+str(n+1)
        dz=142+n*34
        s.place(tray(tag),8,162,dz)
        for i in (0,1):
            p,r=packed_lead(i)
            ends=((tag,('positive','negative')[i]+' jaw and keeper'),
                  (tag,'locked plug key boot and gland'))
            s.cables.append(Cable(tag+'+-'[i],OD,LEAD,r,
                                  [(x+8,y+162,z+dz) for x,y,z in p],ends))
    a('Case','AC duct separator','guard',8,8,226,238,148,2)
    a('Case','cord keeper','guard',8,8,240,238,148,4)
    a('Case','outlet and appliance cable turn','wire',251,8,218,21,148,26)
    for spec in CORDS:
        s.cables.append(folded_cord(*spec))
    return s.check()


def deployed():
    s=Scene('Deployed')
    a=s.add
    # Non-running accessories are stowed with the empty case and three trays.
    shell(s,-1600)
    for n in range(3):
        tag='T0'+str(n+1)
        a(tag,'lead divider and restraint','shell',-1592,162,142+n*34,362,134,1)
        x=DC+PITCH*n
        s.place(station('S0'+str(n+1)),x,0,0)
        a(tag,'locked plug key boot and gland','guard',x+58,-45,50,50,46,31)
        for i in (0,1):
            p,r=extended_lead(n,i)
            label=('positive','negative')[i]+' jaw and keeper'
            ends=((tag,'locked plug key boot and gland'),(tag,label))
            s.cables.append(Cable(tag+'+-'[i],OD,LEAD,r,p,ends))
            u,v,w=p[-1]
            a(tag,label,'pos' if not i else 'neg',u-(39,15)[i],v-116,2,54,116,30)
            if i==0:
                a(tag,'0314020 and covered holder','fuse',u-55,v-69,7,15,54,17)
    s.place(end_key(),DC+3*PITCH,0,0)
    s.place(endpoint(),0,-FRONT,0)
    s.place(appliance(),-628,0,0,True)
    s.place(outlet(),-1132,0,0)
    for tag,dia,length,r,zp,y,z in CORDS:
        x=-480 if length==480 else -1028
        s.cables.append(Cable(tag,dia,length,float('inf'),[(x,y,z),(x+length,y,z)]))
    for y in (-150,264):
        a('Clear','NTS '+str(y),'air',-628,y,0,148,150,130)
    for x in range(3):
        a('Clear',f'S0{x+1} discharge','air',DC+x*PITCH,194,0,PITCH,150,130)
    a('Clear','endpoint discharge','air',0,370-FRONT,0,90,150,130)
    # Park the cord separator with its tray in the empty case, account for all pieces.
    a('Case','AC duct separator','guard',-1592,8,226,238,148,2)
    a('Case','cord keeper','guard',-1592,8,240,238,148,4)
    a('Case','outlet and appliance cable turn','wire',-1349,8,218,21,148,26)
    return s.check()

def wound(i, r=41.8, y=30, center=48, pitch=7.8, start_z=5.3):
    sign=1-2*i
    y=82-(82-y)*sign
    z=start_z+i*16
    end_y=82+9*sign
    rise=abs(y+sign*2*r-end_y)
    angle=acos(1-rise/(2*r))
    length=sum(hypot(r,pitch*(1-cos(2*j*pi/180))/(2*pi)) for j in range(540))*pi/180
    start=center+LEAD-length-2*angle*r
    end=center+2*r*sin(angle)
    path=[(start,y,z),(center,y,z)]
    for j in range(1,541):
        t=pi*j/180
        path.append((center-r*sin(t),y+sign*r*(1-cos(t)),z+pitch*(t-sin(2*t)/2)/(2*pi)))
    z+=1.5*pitch
    for j in range(1,61):
        t=angle*j/60
        path.append((center+r*sin(t),y+sign*(2*r-r*(1-cos(t))),z))
    for j in range(59,-1,-1):
        t=angle*j/60
        path.append((end-r*sin(t),end_y+sign*r*(1-cos(t)),z))
    return path,r**2/hypot(r,pitch/pi)


def folded():
    s=Scene('Nested')
    a=s.add
    tag='Fold'
    a(tag,'restraint','shell',0,0,0,208,164,1)
    for i in (0,1):
        p,r=wound(i)
        label=('positive','negative')[i]+' jaw and keeper'
        ends=((tag,label),(tag,'pack boot'))
        a(tag,label,'pos' if not i else 'neg',p[0][0],2+106*i,2,116,54,30)
        s.cables.append(Cable('Nested'+'+-'[i],OD,LEAD,r,p,ends))
    a(tag,'pack boot','guard',p[-1][0],57,7,46,50,31)
    a(tag,'post fuse','fuse',152,57,6,54,15,17)
    return s.check()
