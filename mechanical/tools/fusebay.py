"""Front service bay. Station coordinates, mm. Cold mechanical study only.

SCHURTER FEC / 0031.1631 + 0031.1613, Littelfuse 0314010.MXP. The
manufacturer drawings control the installed outlines. Internal contacts,
relief, capture, boots and service tolerances are engineering allocations.
"""
from math import sqrt
from model import Part,V,Piece,write
from loom import box,Loom,X,Y
from hardware import join,CU,TIN,BODY
AXES={'F501':32.5,'F1101':61.}
HEIGHT=28.5
PIVOT=V(0,2.4,11.2)
SCREW=(46.75,38.5)
RETRACT=3.85
BLACK='172630'
RED='D5432A'
AMBER='FFA72F'
LIGHT='E5ECE8'
TEAL='07877A'

def pin(x,y,z,r,length):
    return Part.makeCylinder(r,length,V(x,y,z),Y)

def rim(x,y,z,r,R,length):
    return pin(x,y,z,R,length).cut(pin(x,y-1,z,r,length+2))

def plate(x,y,z,w,t,h,r):
    s=box(x,y,z,w,t,h)
    return s.makeFillet(r,[e for e in s.Edges if e.BoundBox.YLength>t-.01])

def put(parts,deck,key,label,shape,color,item=''):
    assert shape.isValid() and len(shape.Solids)>0,(key,label)
    parts.append(Piece('Source',deck,'FS_'+key,label,color,shape,item))
    return shape

def front(parts):
    """S01 carries the holders. Keep the original corner counterbores and
    sealing lands. Recut the isolated port, arm keys and lamp penetrations.
    """
    by={p.key:p for p in parts}
    rail=by['MECH_Frame']
    body=join(rail.shape,box(9,7,30,68,8,50))
    body=body.cut(plate(25,6,48,36,10,33,2))
    for x in (14,72):
        body=body.cut(pin(x,6,48,3.25,10))
    for x in (22,32.5,43,53.5,64):
        body=body.cut(pin(x,6,90,1.8,10))
    for x in AXES.values():
        # Single flat alternative in drawing, bore 16 +.15, across 15 +.15.
        bore=pin(x,6,HEIGHT,8.05,10).cut(box(x-10,5,17,3,12,23))
        body=body.cut(bore).cut(pin(x,6,HEIGHT,10.3,2.5)).cut(pin(x,12,HEIGHT,11.65,4))
    x,z=SCREW
    rail.shape=body.cut(pin(x,6,z,1.25,6)).removeSplitter()
    rail.title='S01 / raised J101 and recessed fuse seats'
    assert rail.shape.isValid() and len(rail.shape.Solids)==1
    by['MECH_Panel'].shape=plate(12,5,85.5,62,2,10,2)
    by['MECH_Panel'].title='S07 / five lamp strip'
    for n,dz in [(1,15),(9,15),*[(i,14) for i in range(4,9)],*[(i,2) for i in range(10,14)]]:
        p=by['MECH_Panel%03d'%n]
        p.shape=p.shape.translated(V(0,0,dz))
    # Preserve both arm locks. Repackage the J101 retainer clearance above
    # the hooks at the sides of the bumper, separate from the service hatch.
    for n,x in enumerate((10,68)):
        put(parts,'Panel','Keeper'+str(n),'J101 / captive retainer allocation',plate(x,4,69,8,3,14,1),BLACK,'R01')
        put(parts,'Panel','Flag'+str(n),'J101 / latch witness',plate(x+2,2,72,4,2,8,1),AMBER,'R02')

def cover(parts):
    def add(k,label,s,c,item):
        return put(parts,'Hatch',k,label,s,c,item)
    def hinge(x,w,r=1.6):
        return Part.makeCylinder(r,w,V(x,PIVOT.y,PIVOT.z),X)
    for i,x in enumerate((14,76)):
        block=join(hinge(x,3),box(x,2.4,9.9,3,4.6,2.6))
        put(parts,'Panel','Clevis'+str(i),'Fixed hinge block / bond to S01',
            block.cut(hinge(x-1,5,.85)),BODY,'H02')
    put(parts,'Panel','Pivot','Peened hinge pin',
        join(hinge(14,65,.85),hinge(13.5,.5,1.1),hinge(79,.5,1.1)),TIN,'H03')
    face=plate(17.5,.8,14.45,58,5.2,28.1,2)
    for x in (18.5,68):
        ear=join(hinge(x,6),box(x,1.1,11.2,6,2.6,4))
        face=join(face,ear.cut(hinge(x-1,8,1)))
    for ref,x in AXES.items():
        face=face.cut(pin(x,2.5,HEIGHT,10.8,5))
        put(parts,'Panel',ref+'_Seal',ref+' / VMQ face seal 1.25 free, 1.00 seated',
            rim(x,6,HEIGHT,11.15,12.95,1),TEAL,'H04')
    x,z=SCREW
    # Screw captured by reduced neck through .8 web. Threads represented
    # by major diameters. Form tip after capture. One blind hole outside seals.
    face=face.cut(pin(x,0,z,3.2,2)).cut(pin(x,0,z,1,7)).cut(pin(x,2.8,z,1.55,4))
    add('Door','Hinged insulating cover / cold service only',face,BODY,'H01')
    screw=join(pin(x,.1,z,2.9,1.9),pin(x,2,z,.8,4.75),pin(x,6.75,z,1.25,3.75))
    screw=screw.cut(box(x-4,0,z-.6,8,1,1.2))
    add('Lock','M2.5 captive screw / 1.2 slot / 3.85 retract',screw,TIN,'H05')
    add('Danger','DANGER / COLD ONLY / ISOLATE BATTERY + BUS / STORED CHARGE / VERIFY ZERO',
        plate(19,.6,18,55,.2,15,1.2),AMBER,'H06')
    for ref,x in AXES.items():
        add(ref+'_Label',ref+' / 0314010.MXP / 10 A',plate(x-9,.6,35,18,.2,5.5,.8),TEAL,'H07')

def socket(parts,ref,x):
    z=HEIGHT
    tag='FH'+ref[1:]
    def add(k,title,s,c,item=tag):
        return put(parts,'Sockets',tag+'_'+k,tag+' / '+title,s,c,item)
    # Tab ending at 56.5 is drawn below the axis, rotate both 180 degrees.
    # 45 behind the shoulder, 52.5 with the projecting solder tail.
    def cyl(y,r,h):return pin(x,y,z,r,h)
    D=cyl(8.5,7.95,14).cut(box(x-10,8,17,3.15,15,23))
    barrel=join(cyl(4.5,9.5,4),D,cyl(22.5,7.3,22),cyl(44.5,4.65,9))
    barrel=barrel.cut(cyl(4,6.1,35)).cut(cyl(38,3.75,9.75))
    # SW19 nut. Flats are parallel to X, corners 21.94 across.
    t=19/sqrt(3)
    pts=[V(x+u,12,z+v) for u,v in [(t,0),(t/2,9.5),(-t/2,9.5),(-t,0),(-t/2,-9.5),(t/2,-9.5),(t,0)]]
    nut=Part.Face(Part.makePolygon(pts)).extrude(Y*2).cut(cyl(11,8,4))
    add('Nut','SW19 fixing nut',nut,'ABBBBA')
    # Separate keyed tin-plated tab and ferrule contact witnesses. The
    # conductor paths *within* the bought socket are not manufacturer CAD.
    top=box(x-3.15,48,z+3.6,6.3,13,.8)
    s=box(x-3.15,44,z-5.6,6.3,12,.8)
    s.rotate(V(x,44,z-5.2),X,-10)
    for k,tab,tip in [('Deep',top,58.5),('CapTab',s,53)]:
        tab=tab.cut(Part.makeCylinder(1,8,V(x,tip,30 if k=='Deep' else 18)))
        barrel=barrel.cut(tab)
        pos='1' if (k=='Deep')==(ref=='F501') else '2'
        add(k,'.'+pos+' / '+('deep' if k=='Deep' else 'cap')+' solder tab',tab,TIN)
    add('Socket','SCHURTER 0031.1631 FEC / M16x2 P1',barrel,BLACK)
    # 11.85 OD x max 34.5 slotted carrier. Slot per FEC drawing pg 2.
    cap=join(cyl(4.5,5.925,4.5),cyl(9,5.1,2.75),cyl(11.75,5.925,19),cyl(30.75,5.25,4.25))
    cap=cap.cut(box(x-3.5,4,z-.9,7,2.2,1.8)).cut(cyl(12,3.6,24))
    add('Carrier','SCHURTER 0031.1613 / slotted cap',cap,'415361','FC'+ref[1:])
    add('Ferrule','carrier ring / contact allowance',rim(x,35,z,3.6,5.925,4),TIN,'FC'+ref[1:])
    add('Spring','cap spring allowance',cyl(12,2.6,3),CU,'FC'+ref[1:])
    add('Seat','deep spring allowance',cyl(46.75,2.6,1),CU)
    for k,y,r,h,c in [('Front',15,3.175,6,TIN),('Link',21,3.05,19.75,LIGHT),('Rear',40.75,3.175,6,TIN)]:
        put(parts,'Cartridges',ref+'_'+k,ref+' / Littelfuse 0314010.MXP 10 A / '+k,cyl(y,r,h),c,ref)

def replace(p):
    return p.key in ['MECH_Interfaces%03d'%i for i in range(1,7)]+['MECH_Panel014','MECH_Panel015','W01_W01','W01_W02']

def create(parts,D):
    front(parts)
    cover(parts)
    for ref,x in AXES.items():socket(parts,ref,x)
    leads(parts,D)
    relief(parts,D)

def leads(parts,D):
    parts_by={p.key:p.shape for p in parts}
    def add(k,label,s,c,item=''):
        return put(parts,'FuseLeads',k,label,s,c,item)
    # Retain original Kelvin ends. Move the two downlegs clear of the barrels.
    kelvin=Loom()
    for i,(x,y,x1,z) in enumerate([(10.5,42.5,42.4,48),(14.5,44,40.8,50)]):
        n='W0'+str(i+1)
        kelvin.sweep(n,('POST_KP','POST_KN')[i],('R8400.2','R8400.4')[i],'J840'+str(i+1),
            [(47,42,z),(47,48.15,z),(x1,48.15,z),(x1,48.15,37),
             (x1,y,32),(x1,y,18.8),(x,y,18.8),(x,51.4,18.8)],[2.25,2.25,3,3,4,5],1)
        add(n,n+' / '+kelvin.links[n][0]+' / revised drop',kelvin.parts[n],'0069A8')
    # Physical Ø3 jacket. In addition, cover both line sides in independent
    # 0.5 wall dielectric sleeves up to the terminal boots. Lumped joints
    # occupy a finite region of each provisional K501, J104 and tee interface.
    path=Loom()
    path.sweep('T14','OUT_F','K501.2','FH501.1',
               [(32.5,93.5,60),(32.5,93.5,34.5),(32.5,62,34.5)],12,3)
    path.sweep('T15','BUS_TAP','FH501.2','J104.1',
               [(32.5,57,20.75),(32.5,68,20.75),(40,85,22.5),(40,95,22.5)],12,3)
    path.sweep('T16','BUS_TAP','J104.1','FH1101.1',
               [(46,95,22.5),(46,87,22.5),(61,67,20.75),(61,57,20.75)],12,3)
    path.sweep('T17','TEE_F','FH1101.2','Q90009.2',
               [(56,56,34.5),(48,56,34.5)],[],3)
    runs=[]
    full={}
    for k,s in path.parts.items():
        net,a,b=path.links[k]
        add(k,k+' / '+net+' / 16 AWG jacket envelope',s,RED if k in ('T14','T17') else 'D38D49',k)
        full[k]=s
        guard=k in ('T14','T17')
        if guard:
            points=[V(*q[2:5]) for q in path.vertices if q[0]==k]
            wire=path.axes[k]
            section=Part.Wire(Part.makeCircle(2,points[0],points[1]-points[0]))
            full[k]=wire.makePipeShell([section],True,False)
            add(k+'_Guard',k+' / independent dielectric sheath',full[k].cut(s),AMBER,'W02')
        runs.append([k,net,a,b,round(path.axes[k].Length,6),3,4 if guard else 0,'HOLD'])
    write(D/'FuseRuns.csv','id net from to length_mm jacket_mm guard_mm status',runs)
    write(D/'FusePaths.csv','id vertex X Y Z radius',path.vertices+kelvin.vertices)
    for ref,x in AXES.items():
        tag='FH'+ref[1:]
        for end in ('Deep','CapTab'):
            tab=parts_by['FS_'+tag+'_'+end]
            if end=='Deep':
                blank=box(x-2,55,32.9,4,7,3.4) if ref=='F501' else box(56,54,32.9,7,4,3.4)
                side=ref=='F1101'
                skin=box(x-(6 if side else 3.9),47.9,30.7,10 if side else 7.8,14.1 if side else 16.1,6.7)
                skin=skin.cut(full['T17' if side else 'T14'])
            else:
                blank=box(x-2,51,19.25,4,6,3)
                skin=box(x-4,46,18.35,8,11,6.1)
                skin=join(skin,box(x-2.5,55,18.35,5,4,5),box(x-4,43.5,20,8,4,4.5))
                skin=skin.cut(full['T15' if ref=='F501' else 'T16'])
            solder=add(tag+'_'+end+'Joint',tag+' / '+end+' / tinned wire joint',blank.cut(tab),TIN,'W01')
            skin=skin.cut(tab).cut(solder).cut(parts_by['FS_'+tag+'_Socket'])
            add(tag+'_'+end+'Boot',tag+' / '+end+' / dielectric overmold',skin,TEAL,'W03')
    # P1 tee branch is cylindrical, centre X43 Y56 R5 Z33 to 46.
    # Use an insulated output shoe at the lower end of this reserved Q90009 body.
    tee=parts_by['MECH_Trunk005']
    shoe=add('Tee','Q90009.2 / TEE_F joint seat',box(46,54,32.5,2,4,4).cut(tee),TIN,'W04')
    add('TeeBoot','Q90009.2 / insulating shroud',
        box(45,53,31.5,5,6,6).cut(tee).cut(shoe).cut(full['T17']),TEAL,'W10')
    # K501 is a pending device. Insulated contact foot turns 4.5 under
    # its fixed package into the P3/P4 gap without moving any through cable.
    add('Relay','K501.2 / OUT_F insulated flag contact',
        join(box(30.5,91.5,60,4,4,2.75),box(30.5,94,60,4,7,2.75),box(30.5,98,62,4,3,1.5)),TEAL,'W05')
    add('Fork','J104.1 / BUS_TAP insulated dual ferrule',
        plate(37,95,19.5,12,3,6,1),BODY,'W06')
    # Two branch cable stays keyed off the insulated trunk termination
    # housings. Leave P1-P4 and takeoffs untouched.
    add('Guide14','T14 / split insulating cable anchor to A housing',
        box(28,70,31,8,6,7).cut(full['T14']),TEAL,'W07')
    add('Guide15','T15 / insulated cable anchor to A housing',
        box(28,71,18,10,5,7).cut(full['T15']),TEAL,'W08')
    add('Guide16','T16 / insulated cable anchor to B housing',
        box(50,77,18,8,5,7).cut(full['T16']),TEAL,'W09')

def relief(parts,D):
    # The previous solid keepouts did not model any actual connectors,
    # components or terminations. Preserve each booking, exposing the new
    # required free spaces explicitly. Compare volumes after reallocation.
    by={p.key:p for p in parts}
    log=[]
    def change(k,cut,repl):
        p=by[k]
        v=p.shape.Volume
        base=p.shape.cut(cut)
        kept=base.Volume
        p.shape=join(base,repl)
        log.append([k,round(v,5),round(kept,5),round(p.shape.Volume,5),'HOLD'])
        p.title+=' / revised pocket'
        assert p.shape.Volume>=v-1e-5,(k,p.shape.Volume,v)
    change('MECH_Reserved003',pin(32.5,15,28.5,8.65,27),
           box(6.5,18,15.6,2.5,22,65).fuse(box(6.5,15.6,39,34.5,2.4,41.6)))
    change('MECH_Reserved',pin(61,15,28.5,8.65,27),
           box(78,16,16.6,1.6,25,78.4).fuse(box(53,16,89.6,26,25,5.4)))
    change('MECH_Trunk',box(23,41,21,6,22,17),
           box(7,68,18,19,25,4))
    change('MECH_Trunk001',box(57,41,21,14,34,17),
           box(49,66,25,9,32,21).fuse(box(58,75,18,21,24,4)))
    write(D/'BayVolumes.csv','key original_mm3 relieved_mm3 installed_mm3 status',log)
