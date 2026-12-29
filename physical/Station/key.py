"""Passive end cap and fully local terminations in key coordinates, X0 at B."""
from math import sqrt
from datums import HERE, INTERCONNECT, read
from solid import *
from boot import Bend
from rail import Rail
from role import cams
from sheet import Channel


DIAM=1.30
COPPER=.60
STRIP=2.70
CRIMP=7.25


def axial(m,ref,x,y,z):
    # MRS25 maximal 6.50 x 2.50 with the two 0.60 leads retained separately.
    core=cyl(2.50,(x,y,z-3.25),6.5*Z)
    m.add(ref,ref+' • 120 Ω ±1%',core,'5990B8',
          'coated film',PURCHASE,'MRS25000C1200FCT00',origin='Vishay 28724 p3')


def wire(m,k,p,note,colour):
    a=union(*p.shapes)
    assert len(a.Solids)==1 and a.isValid(),k
    m.add(k,k+' • '+note,a,colour,'stranded Cu, insulated',
          'wire','C3-FLEX-24',origin='Interconnect/Wires.csv',note=note)
    return p.length


def socket_tail(m,key,y,z):
    # Jacket to X7.25, conductor-only exposure sized to the proposed crimp.
    m.add(key+'Core','43030-0002 • stripped end',
          cyl(COPPER,(CRIMP,y,z),-STRIP*X),TIN,'tinned copper','wire',
          'Included with '+key)


def pair(m,group,paths):
    """Two independent lap splices on the CAN termination, no shared ferrule."""
    axial(m,'R1801',21.10,122.,69.50)
    for j,(tag,z) in enumerate((('END_H',64.),('END_L',67.))):
        side=2*j-1
        y=146.
        rz=69.50+5.50*side
        # Ø.60 resistor lead follows a mandrel bend to a 2.60 mm lap.
        lead=Bend((21.10,122.,69.50+3.25*side),side*Z,.60,'R1801.'+str(j+1))
        lead.line(1.25)
        lead.toward(Y,1.,90.)
        lead.line(4.0)
        m.add(lead.tag,'R1801 • trimmed lead',union(*lead.shapes),TIN,
              'tinned copper',PURCHASE,'Included with R1801')
        f=Bend((CRIMP,y,z),X,DIAM,tag)
        socket_tail(m,tag,y,z)
        f.line(12.50-CRIMP)
        if not j:
            f.toward(-Y,8.,90.)
        else:
            f.toward((-Y+Z).normalize(),8.,90.)
            f.toward((-Y-Z).normalize(),8.,45.)
        assert abs(f.p.z-rz)<1.e-6
        f.line(f.p.y-127.30)
        total=wire(m,tag,f,'J9107.S'+str(j+1)+' to '+lead.tag,RED if j==0 else BLUE)
        land=cyl(COPPER,f.p,-2.80*Y)
        fillet=block(20.675,124.6,rz-.25,20.925,126.95,rz+.25)
        fillet=bore(fillet,land,lead.shapes[-1])
        m.add(tag+'Tip','Sealed lap • copper',land,TIN,'tinned copper','wire','Included with '+tag)
        m.add(tag+'Fill','Sealed lap • solder allowance',fillet,STEEL,'SAC305','join','ST-Lap')
        m.add(tag+'Sleeve','Sealed lap • adhesive sleeve',
              ring(2.45,2.00,V(20.80,123.65,rz),5.60*Y),BLACK,
              'polyolefin lined','shrink','ST-Lap-sleeve')
        paths.extend(f.rows+lead.rows)
        group.append([tag,'J9107.S'+str(j+1),lead.tag,'',24,round(total+STRIP+2.80,3),
                      STRIP,2.80,round(lead.length,3),'sealed lap',42,HOLD])


def clock_pair(m,group,paths):
    """Each clock wire is continuous between a crimp and its matching gold cup.

    T contacts are internal solder lapped at the stripped cup transition and
    clamped in a split dielectric housing. No second wire enters a contact.
    """
    axial(m,'R1802',12.9,176.,72.)
    for j,(tag,z) in enumerate((('END_Y',76.),('END_Z',79.))):
        side=2*j-1
        rz=72.+side*2.
        y=149.
        lead=Bend((12.9,176.,72.+side*3.25),side*Z,.60,'R1802.'+str(j+1))
        lead.line(1.50)
        lead.toward(-Y,1.25,90.)
        lead.line(.90)
        lead.shift(-side*Z,2.20,4.)
        lead.line(lead.p.y-(166.10+3.1))
        lead.toward(-X,3.1,90.)
        lead.line(lead.p.x-7.90)
        m.add(lead.tag,'R1802 • returned lead',union(*lead.shapes),TIN,
              'tinned copper',PURCHASE,'Included with R1802')
        f=Bend((CRIMP,y,z),X,DIAM,tag)
        socket_tail(m,tag,y,z)
        f.line(11.80-CRIMP)
        turn=V(0.,165.50-y,rz-z)
        f.toward(turn/turn.Length,turn.Length/2.,180.)
        f.line(f.p.x-11.70)
        contact='J1803.C'+str(j+2)
        source='J9107.S'+str(j+11)
        total=wire(m,tag,f,source+' to '+contact,AMBER if j==0 else WHITE)
        land=cyl(COPPER,f.p,-6.40*X)
        fillet=bore(block(8.02,165.68,rz-.25,9.70,165.92,rz+.25),land,lead.shapes[-1])
        m.add(tag+'Tip','Tee • wire to cup',land,TIN,'tinned copper','wire','Included with '+tag)
        m.add(tag+'Fill','Tee • lap solder allowance',fillet,STEEL,'SAC305','join','ST-Tee')
        m.add(tag+'CupFill','Tee • cup fillet',
              ring(1.35,COPPER,V(5.32,165.5,rz),2.10*X),
              STEEL,'SAC305','join','ST-Cup-solder')
        paths.extend(f.rows+lead.rows)
        group.append([tag,source,contact,lead.tag,24,round(total+STRIP+6.40,3),
                      STRIP,6.40,round(lead.length,3),'cup and separate branch',42,HOLD])


def cables():
    m=Model('Cap','Passive terminations')
    table=[]
    paths=[]
    pair(m,table,paths)
    clock_pair(m,table,paths)
    schedule={row['Net']:row for row in read(INTERCONNECT/'Wires.csv') if row['Scope']=='Cap'}
    assert set(schedule)=={r[0] for r in table}
    for row in table:
        wire=schedule[row[0]]
        assert set(wire['Terminals'].split(' / '))==set(filter(None,row[1:4]))
        assert row[5]<=int(wire['mm_each'])==42 and row[8]<28,row
    return m,table,paths


def enclosure(m):
    # Folded spine. Flanges terminate short of the polymer cheeks so the
    # metalwork lifts off along +X after its five recessed screws are out.
    c=Channel(-25.10)
    c.span(80.,192.50,59.5,83.,9.0,9.0)
    frame=[block(7.5,80.,59.5,16.,192.5,61.0),
           block(7.5,80.,81.87,16.,192.5,83.),
           block(7.55,155.65,74.4,10.55,157.55,82.40),
           block(7.5,80.,60.5,16.,82.,82.15),
           block(7.5,190.5,60.5,16.,192.5,82.15)]
    tool=[block(7.95,152.4,81.50,12.15,155.7,83.30)]
    for j,(y,positions) in enumerate(((85.,(66.,77.)),(114.,(71.5,)),(187.5,(66.,77.)))):
        frame.append(block(7.5,y-2.85,62.60,23.90,y+2.85,79.90))
        for i,z in enumerate(positions):
            p=V(25.10,y,z)
            c.drill('Cap M2','web',(z,y,-25.1),Z,3.0,4.484)
            tool.append(cs(2.,2.54,p-1.19*X,-5.80*X))
            m.add('SkinBolt'+str(j)+str(i),'End • recessed spine M2',
                  screw(2.,p-.04*X,-6.*X,flat=True,head=4.,hexsize=1.30),
                  STEEL,SS,PURCHASE,'DIN 7991 M2 x 6')
    # Moulded cap incorporates guides and cam bosses in one registration.
    body=m.items['Body']
    body.shape=bore(union(body.shape,m.items.pop('CamCarrier').shape,*frame),*tool)
    body.label='Passive end • cam and shroud frame'
    cover=c.finish(m,'Cover','End • folded spine',LID)
    cover.shape=orient(cover.shape,O,Z,Y,-X)
    c.basis=(O,Z,Y,-X)
    c.formed=[orient(s,*c.basis) for s in c.formed]
    c.shape=cover.shape


def retain(m):
    # Compliant fixture-cast pads anchor the two light resistor bodies. The
    # separate split fillet around the sleeved tee avoids bridging C2 and C3.
    regions=[('CAN',block(7.65,119.50,67.,22.75,124.2,72.),('R1801',)),
             ('CLK',block(7.65,173.85,69.75,14.65,178.25,74.25),('R1802',)),
             ('C2',block(7.65,163.80,68.65,13.85,168.05,71.35),
              ('R1802.1','END_Y','END_YTip','END_YFill')),
             ('C3',block(7.65,163.80,72.65,13.85,168.05,75.35),
              ('R1802.2','END_Z','END_ZTip','END_ZFill'))]
    for k,part,refs in regions:
        if k in ('C2','C3'):
            # Mask the soldered tee itself to make the joint inspectable.
            z=70. if k=='C2' else 74.
            a=bore(part,block(7.55,164.24,z-.80,14.0,167.35,z+.99),
                   block(11.55,166.90,z-.48,13.38,168.10,z+.48))
        else:
            a=bore(part,*(m.items[ref].shape for ref in refs))
        m.add('Anchor'+k,'End • compliant '+k+' carrier',a,ACCENT,
              'silicone V-0','pot','ST-Anchor-'+k,
              note='Meter and mask. No compound in terminals or latch.')


def cap():
    m=Rail('Cap').build()
    cams(m)
    enclosure(m)
    harness,table,paths=cables()
    m.merge(harness)
    retain(m)
    return m
