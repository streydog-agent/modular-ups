"""Source housing M01. Load the saved two-board study as an immutable insert."""
from core import *
from joint import interface, barrier, perimeter

def electronics(a):
    for g,n,s in load('consolidation/mechanical/Source.FCStd'):
        if g in ['Control','Power','Harness']:
            color='pcb' if n.startswith('Laminate') else 'gold' if ('copper' in n or 'terminal' in n or 'pad' in n) else 'ink'
            if n.startswith('C502'): color='blue'
            if g=='Harness':color='orange'
            a.refpart(g,n,color,s)
        if g=='Reserved' and not n.startswith('R502'):a.refpart(g,n,'blue',s)
        if g=='Interfaces' and 'heat interface' not in n:a.refpart(g,n,'trim',s)
        if g=='Dock' and (bounds(s)[0]>=5.99 and bounds(s)[3]<=80):
            a.refpart('Trunk',n,'seal' if n.startswith('RT') else 'trim',s)
        if g=='Cooling' and n.startswith(('B14','M14 | flow proof')):a.refpart('Fan',n,'orange' if 'flow' in n else 'ink',s)
        if g=='Housing' and n.startswith(('EMPTY','ON ','WAIT','REMOVE','FAULT','Guarded force','Access lock','Arm key','Captive retainer','Latch witness')):
            a.refpart('Panel',n,'orange' if 'key' in n or 'witness' in n else 'ink',s)
    lin=a.line
    lin('S21','Control edge block','PEEK 450G',3,'orange','Boards','Included upper bondline 0.15. Validate peel.').block(6,28.2,9,3.15,5.6,5).place(*[(x,y,0) for x,y in product([0,70.85],[0,93])])
    lin('S22','Power shelf','PEEK 450G',3,'orange','Boards','Fixture against side wall. Bond to Power underside with 0.1 included.').block(6,111,87.9,4,3,1).place(*[(x,y,0) for x,y in product([0,70],[0,35])])
    lin('S23','C502 open sleeve','Nomex 410',2,'signal','Boards','Form 0.25 sheet on mandrel 24.5 x 8.5. Butt seam clear of seats. Both ends open.').block(11.2,135,77.5,54.3,25,9).block(11,135.25,77.75,55,24.5,8.5,cut=True).place()
    lin('S24','C502 isolating collar','VMQ 50A',6,'orange','Boards','Die cut 4 thick. Installed maximum case shown. Confirm take-up against supplier minimum.').block(22,134.25,76.75,4,26.5,10.5).block(21.9,135,77.5,4.2,25,9,cut=True).place((0,0,0),(33,0,0))
    lin('S25','C502 insulated seat','PEEK 450G',3,'signal','Boards','Net height 1.65 including two 0.15 bonds. Machine 1.35 solid.').block(22,141,87.25,4,13,1.65).place((0,0,0),(33,0,0))
    lin('S26','Tab dielectric pad','GAP PAD TGP 3000',4,'seal','Cooler','Cut 15 x 25. Target seated thickness 1.00 from 1.27. Verify dielectric puncture, TIM force and compression.').block(10,135,96,15,25,1).place(*[(16*i,0,0) for i in range(4)])
    # Insulating shoe carries L501 to floor without a load path through Control.
    lin('S27','L501 base shoe','PEEK 450G',14,'signal','Boards','Bond footprint above floor 0.20 included. Verify peel, magnetic gap and actual body contact.').block(10,132.6,9,58,31,7,1.3).place()
    # Insulated termination sensor departures at the four retained crimp allowances.
    for x in (30,56):
        for y in (56,71):
            for off in (-.5,.5):a.refpart('Trunk','Sensor lead start','gold',cyl(x+off,y,61,.35,2))
    for x,y,z in [(47,30,49),(73.5,142,48)]:
        # 2512 body, two copper landings and insulator. The overmold is cut around
        # the embedded metal. Final forming die, pads, potting and tab junctions open.
        body=box(x+2.75,y-1.717,z-3.302,.889,3.434,6.604)
        tabs=[box(x-.30,y-2.5,z+d,.6,5,15) for d in (-17,2)]
        lands=[box(x+.30,y-2.5,z+d,2.45,5,3) for d in (-5,2)]
        metal=tabs+lands+[body]
        lf=box(x-4,y-8,z-17,8,16,34)
        for item in metal:lf=lf.cut(item)
        a.lines['SH-LF-02'].shapes.append(compound([lf]+metal))
        for sign in (-1,1):
            a.refpart('Wiring',('R8400' if x==47 else 'R502')+' Kelvin start','blue',cyl(x,y+8,z+sign,.5,4,'Y'))
            a.refpart('Wiring','Formed bus departure','gold',box(x-.3,y-2.5,z+(17 if sign==1 else -21),.6,5,4))
    strap=lin('S28','Leadframe retaining collar','VMQ 50A',4,'orange','Boards','2.5 wide installed at z +/-10. Measure preload 4 to 8 N. Keep off terminations.')
    strap.block(42.5,21.5,37.75,9,17,2.5).block(43,22,37.65,8,16,2.7,cut=True).place((0,0,0),(0,0,20),(26.5,112,-1),(26.5,112,19))
    # Two dedicated dielectric pedestals, bonded to rigid end panels.
    lin('S29','Post frame seat','PEEK 450G',8,'signal','Boards','Front rail bond. Verify edge isolation to sensing zone.').block(41.3,15,31,1.2,24,36).place()
    lin('S30','Output frame seat','PEEK 450G',8,'signal','Boards','Rear rail bond. Thin section, verify proof load.').block(68.15,133,30,.85,31.5,36).place()

def make():
    a=Kit('source')
    interface(a)
    barrier(a)
    lin=a.line
    front=lin('S01','Field rail','6061-T651',55,'shell','Frame','Panel cutout corners R2. Armature and lamp wells are through bores. Keep all seats bare of overspray.')
    front.block(4,7,9,78,8,88).block(25,6.9,33,36,8.2,33,2,'Y',True,'Force and sense')
    for x in (14,72):front.bore(x,6.9,46,3.25,8.2,'Y',True,'Local key')
    for x in [22+i*10.5 for i in range(5)]:front.bore(x,6.9,76,1.8,8.2,'Y',True,'Lamp')
    rear=lin('S02','Rear rail with posts','6061-T651',47,'case','Frame','Centre panel 2.50. Seal outside sidewall joints. Pressure vent faces rear.')
    rear.block(4,164.5,9,78,2.5,88)
    for x in (4,77.2):rear.block(x,158.5,9,4.8,6,88)
    rear.bore(43,164.4,50,4,2.7,'Y',True,'Vent')
    lin('S03','Service sidewall','6061-T651',36,'trim','Frame','Matched side pair. Gauge R5 at service opening.').block(4,15,9,2,143.5,88).block(3.9,41,21,2.2,92,66,5,'X',True,'Service port').place((0,0,0),(76,0,0))
    base=lin('S04','Insulated floor','6061-T651',50,'case','Base','Bed feet at specified pads. Keep frame shoulder and adhesive tracks clear.')
    base.block(4,7,5,78,160,4)
    roof=lin('S05','Roof and fan pocket','6061-T651',120,'shell','Cooler','Front pocket 19 deep. Stepped corner 14 deep. Mill R1.5. Keep TIM face flat within 0.05.')
    roof.block(4,7,97,78,160,5)
    perimeter(a,roof,base)
    roof.block(6.5,15,81,46,49,16)
    roof.block(5,41,79.5,24,24,7,cut=True,note='Dock relief')
    roof.block(8,16.5,88,43,46,14.1,1.5,cut=True,note='Upper pocket')
    roof.block(8,16.5,83,43,23,6,1.5,cut=True,note='Deep front')
    roof.block(30.5,20,83,20.5,42.5,6,1.5,cut=True,note='Deep rear')
    lidholes(a,roof,base,front,rear)
    lin('S06','Isolation foot','VMQ 50A',4,'ink','Base','PSA 0.20 included. Replace as matched set.').block(10,18,0,18,24,5,3).place(*[(x,y,0) for x,y in product((0,48),(0,114))])
    lin('S07','Lamp escutcheon','UV PC FR',12,'dark','Panel','Mark from left EMPTY / ON / WAIT / REMOVE / FAULT. Seal rear optics before bonding.').block(12,5,70,62,2,25,1.5,'Y').place()
    lin('S08','Port bumper','VMQ 50A',11,'case','Panel','Qualified mated entry and cable support remain open.').block(19,3,30,48,4,39,2,'Y').block(25,2.9,33,36,4.2,33,2,'Y',True).place()
    vent=lin('S09','Shielded vent seat','PEEK 450G',6,'trim','Panel','Membrane 14 diameter under shield. Exhaust at sides.').block(34,167.6,41,18,2.4,18,2,'Y')
    for z in (42,56):vent.block(36,167,z,14,.6,2)
    vent.place()
    m=lin('M01V','Pressure vent patch','ePTFE PSA',4,'signal','Panel','Candidate adhesive vent. Flow and ingress rating unknown.',cat='BUY')
    m.shapes.append(cyl(43,167,50,6,.25,'Y'))
    lin('S10','Duct fin','6061-T6',2,'metal','Cooler','Bond 0.10 included. Pitch 5.0. Gauge each clear channel 3.6.').block(7.3,68,102,1.4,92,9).place(*[(i*5,0,0) for i in range(15)])
    lin('S11','Plenum cheek','6061-T6',2,'trim','Cooler').block(7.3,13,102,1.4,55,9).place((0,0,0),(70,0,0))
    lin('S12','Plenum lip','6061-T6',2,'trim','Cooler').block(8.7,13,102,68.6,1.4,9).place()
    guide=lin('S13','Duct cap and intake grille','5052-H32',28,'trim','Cooler','Laser cut slots 3.2 clear, bridges 0.8. Deburr. Do not allow rub under load.')
    guide.block(7.3,13,111,71.4,147,1)
    for j in range(9):
        w=3.2
        depth=2*math.sqrt(18**2-(abs(j-4)*4+1.6)**2)
        guide.block(29.5+4*(j-4)-1.6,37.5-depth/2,110.9,w,depth,1.2,.9,cut=True,note='Inlet')
    guide.place()
    # Four isolating support pads around the retained 40 mm fan.
    lin('S14','Fan post','VMQ 50A',3,'seal','Cooler','Bond fan frame. Avoid rotor path.').block(11,19,83,5,5,7.7).place((0,0,0),(32,0,0),(32,32,0))
    lin('S15','Short fan post','VMQ 50A',3,'seal','Cooler','At stepped pocket only.').block(11,51,88,5,5,2.7).place()
    lin('SH-LF-02','Shunt frame with WSK25122L000DEA','Cu/PEEK RFQ',28,'blue','Boards','Populated RFQ assembly. One each R8400 and R502. Includes resistor. Do not buy again.',cat='BUY')
    electronics(a)
    return a
