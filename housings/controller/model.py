"""M01 head. X=0 first seam. AC hardware remains independently supported."""
from core import *
from joint import interface, barrier, perimeter

def supervisor(a):
    parts=list(csv.DictReader((ROOT/'consolidation/controller/Parts.csv').open()))
    x,y,z=P['supervisor_base'];w,d=P['supervisor_size']
    t=P['supervisor_thickness']
    board=box(x,y,z,w,d,t)
    assert sorted([list(map(float,(r['X_mm'],r['Y_mm']))) for r in parts if 'Hole_' in r['Footprint']])==sorted(P['supervisor_holes'])
    for u,v in P['supervisor_holes']:board=board.cut(cyl(x+u,y+v,z-.2,1.2,t+.4))
    a.refpart('Supervisor','Supervisor R0 laminate','pcb',board)
    packages={'0603':(1.6,.8),'0805':(2,1.25),'1206':(3.2,1.6),'LQFP':(10,10),'SOIC-16W':(7.5,10.3),
              'SOIC-8':(7.5,5.85),'SOIC-14':(3.9,8.7),'SOT-23':(1.6,2.9),'VSSOP-8_2.3':(2.3,2),
              'VSSOP-8_3x':(3,3),'Oscillator':(3.2,2.5)}
    for r in parts:
        if r['Compact']!='FIT':continue
        sx,sy=next(size for k,size in packages.items() if k in r['Footprint'])
        u,v,h,angle=[float(r[k]) for k in ['X_mm','Y_mm','Max_height_mm','Deg']]
        assert angle%90==0 and h<=P['supervisor_front_limit']
        if angle%180:sx,sy=sy,sx
        s=box(x+u-sx/2,y+v-sy/2,z+t,sx,sy,h)
        a.refpart('Supervisor',r['Reference']+' '+r['Value'],'ink' if r['Reference'][0]=='U' else 'gold',s)
    for r in csv.DictReader((ROOT/'studies/controller-architecture/Ports.csv').open()):
        X,Y=x+float(r['X_mm']),y+float(r['Y_mm'])
        nm=r['reference']+'.'+r['pin']+' '+r['signal']
        if r['exit']=='+Z':
            a.tools.append((nm,cyl(X,Y,z+t,.55,28)))
            a.refpart('Supervisor',nm,'gold',cyl(X,Y,z+t,.55,.05))
        else:
            a.refpart('Supervisor',nm,'orange',cyl(X,Y,z+t,.45,1.75))
            # 0.8 OD cable departure. Reserve 2.0 minimum straight pilot above fillet.
            a.refpart('Supervisor',nm+' jacket','blue',cyl(X,Y,z+t+1.75,.4,2))
    for xoff in (-73,-15.6):
        left=xoff==-73
        # Boss attaches to inside wall. Its very top is 5.2 square.
        p=a.line('H14' if left else 'H15',('Left' if left else 'Right')+' board cleat','6061-T651',9,'trim','Frame','M2 x 0.4-6H through, minor 1.6. Front right clips 5 mm of J106 upper rear allowance.')
        p.block(xoff,45.4,81,8.6,5.2,6.5)
        X=-67 if left else -13
        p.block(X-2.6,45.4,87.5,5.2,5.2,.5).bore(X,48,80.9,1,7.2,note='M2 through').place((0,0,0),(0,106,0))
    a.line('F06','M2 x 6 socket screw','A4-70 ISO 4762',.32,'metal','Fasteners','M2 x 0.4-6g. PCB torque limit awaits coupon.',cat='BUY')

def circuits(a):
    for g,n,s in load('consolidation/head/Head.FCStd'):
        if g in ['Board','Joints','Insert','Wires']:
            a.refpart('S18',n,'pcb' if n.startswith('Clock') else 'orange' if g in ['Joints','Insert'] else 'ink',s)
        elif g=='Support' and 'bonded strain' in n:
            a.refpart('S18',n,'seal',s)
        elif g=='Controller':
            if n.startswith(('C2101','S01 |')):a.refpart('Bank',n,'pcb' if 'carrier' in n else 'gold' if 'pin' in n else 'dark',s)
            if n.startswith(('RT120','J106 | Crimp','J106 wiring')) or '/ reserved' in n:
                if n.startswith('Metering'):s=s.common(box(-54,45,66,25,90,20.5))
                for p in a.lines['H14'].shapes+a.lines['H15'].shapes:
                    if positive(bounds(s),bounds(p)):
                        x,y,z,X,Y,Z=bounds(p)
                        s=s.cut(box(x-.4,y-.4,z-.4,X-x+.8,Y-y+.8,Z-z+.8))
                if n.startswith('Fuse, limiter'):
                    # Subdivide the existing block rather than overlay two volumes.
                    for i,(y,d,name) in enumerate([(46,19,'F_HEAD'),(67,14,'R_SUM'),(83,14,'R_LOAD'),(99,34,'DC cutoff')]):
                        q=box(-51,y,23,19,d,37)
                        s=s.cut(q)
                        a.refpart('Distribution',name+' reservation','gold' if i in (1,2) else 'orange',q)
                    for i,name in enumerate(['BUS_RET','AUX_R']):
                        q=box(-53+13*i,46,16,9,87,5)
                        s=s.cut(q)
                        a.refpart('Distribution',name+' copper route reserve','trim',q)
                a.refpart('Reserved',n,'seal' if n.startswith('RT') else 'trim',s)
            if n.startswith(('J406 | Shrouded','J406 | Cold','J405 | Isolated','Keyed 48','Flush DC','Inverter draw',
                             'Monitored seat','Top actuator','Isolation key')):
                a.refpart('Shutter',n,'orange' if n.startswith(('Keyed','J406 | Shrouded','Isolation')) else 'dark',s)
            if n.startswith(('Stop ','Head | Dead','Head | Captive','J406 | Dead','J406 | Captive','Supervisor label','Display boot',
                             'Unpowered','Window divider','Status lens','Recessed function','Selector','Reset','Identification')):
                a.refpart('Panel',n,'red' if n=='Stop mushroom' else 'gold' if n=='Stop backing plate' else 'orange' if n in ['Reset','Selector'] else 'ink',s)
    lin=a.line
    lin('H16','S18 dielectric tray','FR4 G10',14,'signal','Base','41.2 x 78.2. Bond 0.10 included. Maintain clock isolation domains.').block(-51.6,45.4,7.4,41.2,78.2,1.7,1).place()
    # The two cradles support the lower row. A compliant web intercepts each upper sleeve.
    cleat=lin('H17','Bank lower saddle','VMQ 50A',16,'seal','Bank supports','Supported OD 31.5. With 31.8 bore allow 0.15 radial adhesive. Keep vent ends unobstructed.')
    cleat.block(-62,162,9,10,96,12)
    for y in [178,210,242]:cleat.bore(-62.1,y,27,15.9,10.2,'X',note='Saddle')
    cleat.place((0,0,0),(27,0,0))
    for i,y in enumerate([194,226]):
        line=lin('H'+str(21+i),'Bank interstitial web '+str(i+1),'VMQ 50A',8,'seal','Bank supports','Adhesive bedding 0.15 radial. Validate pressure, shock and movement. No restraint through terminals.')
        line.block(-62,y-9,34,10,18,18)
        for Y,Z in product([y-16,y+16],[27,59]):line.bore(-62.1,Y,Z,15.9,10.2,'X')
        line.place((0,0,0),(27,0,0))

def make():
    a=Kit('controller')
    interface(a)
    barrier(a)
    supervisor(a)
    lin=a.line
    front=lin('H01','Stop and service rail','6061-T651',45,'shell','Frame','Cut to provisional stop and captive port envelopes. Verify anti-rotation and true projection before machining.')
    front.block(-76,7,9,72,8,90).bore(-40,6.9,70,11.25,8.2,'Y',note='Stop stem')
    for x in (-56,-24):front.bore(x,6.9,28,9,8.2,'Y',note='Dead check')
    rear=lin('H02','Bank rear spreader','6061-T651',46,'trim','Frame','Rear and top fins bedded. Hold 0.05 flat to frame.')
    rear.block(-76,258,9,72,6,90)
    rear.block(-22,257.9,9.5,6,1.6,67,1,'Y',True,'Carrier relief 1.5')
    east=lin('H03','J106 and clock wall','6061-T651',53,'trim','Frame','Clock holes 1.8 square with R0.35 corners. Seal around isolated inserts. Rear relief for latch.')
    east.block(-7,15,9,3,243,90).block(-7.1,41,21,3.2,92,66,5,'X',True,'Service port')
    for z in (34.5,38.5,42.5,46.5):east.block(-7.1,23.6,z-.9,3.2,1.8,1.8,.35,'X',True,'Clock')
    east.block(-7.1,166,52,3.2,7,18,1,'X',True,'Rear latch').place()
    west=lin('H04','Inverter wall','6061-T651',61,'case','Frame','Six reliefs behind sealed vent panel. No battery dock on this side. Confirm key and contact locations before routing.')
    west.block(-76,15,9,3,243,90)
    for y,z in product((178,210,242),(27,59)):west.bore(-76.1,y,z,11,3.2,'X',note='Bank relief')
    west.block(-76.1,58,26,3.2,44,44,3,'X',True,'DC port')
    west.block(-76.1,75,14,3.2,10,5,1,'X',True,'J405')
    west.bore(-76.1,143,48,4,3.2,'X',note='Vent').place()
    base=lin('H05','Pocketed floor','6061-T651',74,'metal','Base','Recess lower face z7.40. Leave 2.40 metal. Do not deepen. Hold +/-0.05 to laminate carrier.')
    base.block(-76,7,5,72,257,4)
    roof=lin('H06','Supervisor cover','6061-T651',72,'shell','Lid','Gasket on underside. Key and display dimensions provisional.')
    roof.block(-76,7,99,72,257,5)
    perimeter(a,roof,base)
    base.block(-52,45,7.4,42,79,1.7,1,cut=True,note='S18 pocket 1.60')
    roof.block(-63,62,98.9,46,46,5.2,2,cut=True,note='Display')
    for x in (-55,-40,-25):roof.bore(x,125,98.9,4.5,5.2,note='Function key')
    lidholes(a,roof,base,front,rear)
    lin('H07','Isolation foot','VMQ 50A',4,'ink','Base','PSA 0.20 included. Replace as set.').block(-72,18,0,14,32,5,3).place(*[(x,y,0) for x,y in product((0,48),(0,208))])
    lin('H08','Rear fin','6061-T6',3,'case','Frame','Pitch 6.8. Bond 0.10 included.').block(-72,264,11,2.4,20,86).place(*[(6.8*j,0,0) for j in range(10)])
    lin('H09','Lid fin','6061-T6',3,'trim','Lid','Pitch 6.8. Top limit 112.').block(-72,159,104,2.4,98,8).place(*[(6.8*j,0,0) for j in range(10)])
    lin('H10','Vent relief closure','FR4 G10',10,'dark','Frame','Bonded closure, isolates bank vent wells from external docking face. Relief access subject to pressure review.').block(-77,162,10,1,96,65).place()
    lin('H11','Inverter blank feedthrough','PEEK 450G',14,'orange','Frame','Fit sealed blank pending coupler selection. No access through closed shutter.').block(-76,58.2,26.2,3,43.6,43.6,3,'X').place()
    lin('H12','Monitor blank feedthrough','PEEK 450G',6,'blue','Frame','J405 isolated. Fill 0.20 radial gap with RTV.').block(-76,75.2,14.2,3,9.6,4.6,1,'X').place()
    m=lin('M01V','Pressure vent patch','ePTFE PSA',4,'signal','Panel','Candidate adhesive vent. Flow and ingress rating unknown.',cat='BUY')
    m.shapes.append(cyl(-76.25,143,48,6,.25,'X'))
    guard=lin('H13','Shielded vent seat','PEEK 450G',6,'trim','Panel','Keep lower drain open. Vent on y143 z48.')
    guard.block(-78.8,134,39,2.2,18,18,1,'X')
    for y in (135,149):guard.block(-76.6,y,41,.6,2,14)
    guard.place()
    circuits(a)
    return a
