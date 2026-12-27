"""DP2. Render each pose from its CAD tessellation in Blender 4.3."""
from pathlib import Path
import bpy,numpy as np,sys,json,math
from mathutils import Vector
D=Path(__file__).resolve().parents[1]
scratch,job=sys.argv[sys.argv.index('--')+1:][:2]
draft='--draft' in sys.argv
cases={
    'Startup':('Startup',1870,1120,(.53,-1,.64)),
    'Auxiliary':('Auxiliary',1750,1450,(.11,-.57,1.65)),
    'Front':('Source',1540,1600,(.32,-1,.22)),
    'Service':('Service',1840,1420,(.96,-1,.48)),
    'Nest':('Nest',1410,1480,(-.66,1.4,.95)),
    'Duct':('Source',1540,1220,(1.25,-.77,.82)),
    'Station':('Source',1640,1480,(-.83,1.45,.80)),
    'Exploded':('Source',1600,1520,(-.63,1,.32)),
    'Cooling':('Source',1570,1360,(-.56,-1,.96)),
    'Mount':('Source',1600,1480,(-.65,1,-.8)),
    'Direct':('Source',1640,1480,(-.58,1,.43)),
    'Power':('Source',1500,1200,(.33,-.58,1.9)),
    'Packed':('Packed',1380,1210,(.35,-1,2.30)),
    'Deployed':('Deployed',1600,1520,(-.45,-1,1.65)),
}
name,W,H,look=cases[job]
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
s=scene
s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=3 if draft else (20 if job in ('Power','Station','Mount','Exploded','Direct') else 15)
if job in ('Deployed','Station') and not draft:s.cycles.samples=9
if job=='Auxiliary' and not draft:s.cycles.samples=28
s.cycles.use_denoising=False
s.render.resolution_percentage=32 if draft else (89 if job in ('Power','Station','Mount') else 84)
s.render.resolution_x=W;s.render.resolution_y=H
s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
s.cycles.max_bounces=2;s.cycles.diffuse_bounces=1;s.cycles.glossy_bounces=2;s.cycles.sample_clamp_indirect=2
s.view_settings.exposure=-.24
s.world=bpy.data.worlds.new('Studio');s.world.use_nodes=True
s.world.node_tree.nodes['Background'].inputs[0].default_value=(.76,.83,.9,1)
s.world.node_tree.nodes['Background'].inputs[1].default_value=.69
s.world.cycles.sampling_method='NONE'
def rgb(h):
    def lin(x):return ((x+.055)/1.055)**2.4 if x>.04045 else x/12.92
    return tuple(lin(int(h[i:i+2],16)/255) for i in (0,2,4))+(1,)
materials={}
def material(code):
    if code in materials:return materials[code]
    m=bpy.data.materials.new(code);m.use_nodes=True
    shader=m.node_tree.nodes['Principled BSDF']
    shader.inputs['Base Color'].default_value=rgb(code)
    shader.inputs['Roughness'].default_value=.4
    shader.inputs['Metallic'].default_value=.60 if code in ('93A9AC','455E6C','D5A354','DC8542','9DAEB3','CDD9D6','D38351') else .08
    materials[code]=m
    return m
def include(g,f,k,n):
    if job in ('Nest','Auxiliary','Startup'):return True
    if job=='Duct':return f in ('Cooler','Fan')
    if job=='Direct':return f in ('Power','Cooling','Supports') and not n.startswith('J55')
    if job in ('Power','Mount','Cooling','Exploded'):
        if f=='Cooling' and k.endswith(('_Film','_Copper','_Mask')):return True
        if job=='Cooling' and f=='Cooling':return True
        if job=='Exploded' and (f=='Supports' or f=='Cooling' and k.startswith('MP_Collector')):return True
        if job=='Mount' and f=='Cooling' and (k.startswith('MP_Collector') or k.endswith('_Lower')):return True
        if f!='Power' or n.startswith(('J55',)):return False
        if job in ('Power','Cooling') and k in ('DP2_C502','DP2_L501','DP2_L502'):return False
        return True
    if job=='Station':return f in ('Cartridges','Sockets','FuseLeads','Control','Power','Conductors','Base','Harness','Cooling','Supports') or n.startswith(('J104','S30','SH-LF-02'))
    if job in ('Front','Service'):return f not in ('Reserved','Trunk','Tee drive','Fan supply')
    if job=='Packed':return g in ('Chest','Tray','Leaf1','Leaf2','Harness3','Inverter','BlankAC')
    if g.startswith('Source') and f not in ('Frame','Fasteners','Base','Panel','Cooler','Fan','Dock','Connector','Hatch','Sockets','Cartridges'):return False
    if g=='Head' and f in ('Head bias','Supervisor','S18','Reserved','I1','Distribution','Bank','Bank supports'):return False
    return g not in ('Chest','Tray','Lid','Clips','Leaf1','Leaf2') and not g.startswith(('Blank','Cover'))
def shift(g,f,k):
    if job=='Nest' and g=='Card':return (0,0,14)
    if job=='Duct':
        if k=='MECH_Cooler019':return (-19,5,-14)
        if k=='MP_FanSeal':return (0,0,-49)
        if f=='Fan' and k not in ('MECH_Fan004','MECH_Fan005'):return (0,0,-61)
        return (0,0,-81)
    if job=='Exploded':
        if f=='Supports':
            if k.endswith('Seat'):return (0,0,20)
            if k.endswith('Bed'):return (0,0,6)
            if k.startswith('MP_L'):return (0,0,0)
            return (4,0,10)
        if f=='Cooling' and not k.endswith(('_Film','_Copper','_Mask')):return (-8,0,18)
        if k in ('DP2_C502','DP2_L501','DP2_L502'):return (4 if k=='DP2_C502' else 0,0,10)
        if k.endswith('_Solder'):return (0,0,34)
        return (0,0,30)
    if job=='Cooling':
        dz=0
        if f=='Cooling':
            if k in ('MP_Cap','MP_Skirt','MP_CapBond'):dz=17
            elif k.endswith('_Upper'):dz=5
            elif k.endswith('_Top'):dz=10
            elif k.endswith('_Tile'):dz=7
            elif k.endswith('_Bond'):dz=3
            elif k.startswith('MP_D50'):dz=7
        return (0,0,dz-86.4)
    if job=='Power':return (0,0,-87.8)
    return (0,0,0)
direction=Vector(look).normalized();rot=(-direction).to_track_quat('-Z','Y')
matrix=np.array(rot.inverted().to_matrix()).T
low=np.full(3,1e9);high=-low
with open(Path(scratch)/(name+'.tri'),'rb') as file:
    while head:=file.readline():
        g,f,k,n,c,N,M=json.loads(head)
        if not include(g,f,k,n):
            file.seek((N+M)*12,1);continue
        pts=(np.frombuffer(file.read(N*12),dtype=np.float32).reshape(-1,3)+shift(g,f,k))*.01
        tri=np.frombuffer(file.read(M*12),dtype=np.uint32)
        proj=pts@matrix
        low=np.minimum(low,proj.min(axis=0));high=np.maximum(high,proj.max(axis=0))
        mesh=bpy.data.meshes.new(k)
        mesh.vertices.add(N);mesh.vertices.foreach_set('co',pts.astype(np.float32).ravel())
        mesh.loops.add(M*3);mesh.loops.foreach_set('vertex_index',tri)
        mesh.polygons.add(M);mesh.polygons.foreach_set('loop_start',np.arange(M,dtype=np.int32)*3)
        mesh.polygons.foreach_set('use_smooth',np.zeros(M,dtype=np.bool_))
        mesh.update()
        ob=bpy.data.objects.new(g+' / '+n,mesh);s.collection.objects.link(ob)
        if job=='Duct' and k=='MP_FanSeal':c='03735B'
        if job=='Duct' and k=='MECH_Fan003':c='5F828C'
        ob.data.materials.append(material(c))
        if k in ('DP2_L501','DP2_L502','DP2_C502'):
            ob.data.materials.append(material('CDD9D6'))
            body_top=84.9 if k=='DP2_C502' else 88.75
            centers=pts[tri.reshape((-1,3))].mean(axis=1)
            choices=(centers[:,2]>(body_top+shift(g,f,k)[2]+1e-4)*.01)
            mesh.polygons.foreach_set('material_index',choices.astype(np.int32))
            bevel=ob.modifiers.new('Break edge','BEVEL');bevel.width=.0007;bevel.segments=3
        if M<25 and min(ob.dimensions)>.003:
            bevel=ob.modifiers.new('Break edge','BEVEL');bevel.width=.0014;bevel.segments=2
def lettering(msg,point,size,c='F9FBFB',front=False):
    txt=bpy.data.curves.new('Legends','FONT')
    txt.body=msg;txt.size=.01*size;txt.align_x='CENTER';txt.align_y='CENTER'
    obj=bpy.data.objects.new(msg,txt);s.collection.objects.link(obj)
    obj.location=Vector(point)*.01
    if front:obj.rotation_euler[0]=math.pi/2
    txt.materials.append(material(c))
if job=='Auxiliary':
    for label,x,y,z,size in [
        ('U90010',23.1,13,16.5,3),('SCWN03A-12',23.1,9,16.5,2.6),
        ('U90007',57.5,13,16.5,3),('SCWN03A-05',57.5,9,16.5,2.6),
        ('U90138',12.1,44.1,3.95,1.22),('TPSI3052',12.1,42.65,3.95,1.1),
        ('U90137',11.25,52.7,3.15,.95),('U90170',66.5,32.5,2.9,1),
        ('U90145',55,44,2.9,1),('L90011',58,36,4.48,1.7),
        ('10 uH',58,33.9,4.48,1.4),('D90012',47.1,47,4.02,1.1)]:
        lettering(label,(x,y+(9 if y>27 else 0),z+.015),size)
    for label,x,y in [('P1   /   TEE DRIVE',10,34),('B1401   /   FAN SUPPLY',52,34),('HEAD   /   BRAKE AND METER',38,-3)]:
        lettering(label,(x,y,.1),2.4,'182F3E')
if job in ('Front','Service'):
    ink='12222C'
    for x,msg in zip((22,32.5,43,53.5,64),('EMPTY','ON','WAIT','REMOVE','FAULT')):
        lettering(msg,(x,4.92,93),1.65,'E9E5D8',True)
    lettering('BATTERY     /     J101',(43,-.06,66),3.1,'FFFFFF',True)
    lettering('ISOLATE  BEFORE  SERVICE',(43,-.06,62),1.65,'E9E5D8',True)
    if job=='Front':
        lettering('DANGER    /    COLD ONLY',(46.5,.54,30.4),3.2,ink,True)
        lettering('ISOLATE BATTERY + BUS',(46.5,.54,26.9),2.75,ink,True)
        lettering('STORED CHARGE   /   VERIFY ZERO',(46.5,.54,23.5),2.25,ink,True)
        lettering('10 A    125 VDC    0314010.MXP',(46.5,.54,20.2),2.1,ink,True)
        for x,t in [(32.5,'F501  SOURCE'),(61,'F1101  TEE')]:
            lettering(t,(x,.54,37.8),2.15,'FFFFFF',True)
    else:
        lettering('F501',(32.5,4.38,36.2),1.9,'FFFFFF',True)
        lettering('F1101',(61,4.38,36.2),1.9,'FFFFFF',True)
        lettering('10 A',(61,4.38,20.7),1.8,'FFFFFF',True)
if job=='Deployed':
    for j,x in enumerate((43,129,215),1):
        lettering('S 0'+str(j),(x,-.12,79),4,front=True)
        lettering('DANGER   /   ISOLATE',(x+3.5,.54,28),4.1,'142332',True)
        lettering('BATTERY  +  BUS',(x+3.5,.54,23),3.4,'142332',True)
    lettering('STOP',(-40,-.12,70),6.8,front=True)
    lettering('450 W    /    DRY DOCK',(-131,72,61.1),12)
    lettering('ISOLATE   BEFORE   SEPARATION',(-131,59,61.1),5.6,'93A9AC')
    lettering('DP2',(-40,36,105.1),10)
if job=='Packed':
    lettering('DP2    /    HOLD',(157,-.09,105),12,front=True)
    lettering('PACK ONLY WHEN ISOLATED',(157,-.09,91),5.4,'FF892E',True)
if job in ('Power','Cooling'):
    for x,q in [(13.5,'602'),(22.2,'603'),(30.5,'502'),(39.2,'503')]:
        lettering('Q'+q,(x,132,4.12 if job=='Power' else 5.52),1.62)
    for x,q in [(23.475,592),(47.475,591)]:lettering('R'+str(q),(x,121,5.55 if job=='Power' else 6.95),1.48)
    for x,q in [(52.5,503),(66.8,504)]:lettering('D'+str(q),(x,142,8.25 if job=='Power' else 9.65),1.9)
    if job=='Power':
        for x,r in [(20.8,'L502'),(38.4,'L501')]:
            lettering(r,(x,149,2.8),2.5)
            lettering('10 uH',(x,146,2.8),1.7,'F5CF85')
    else:lettering('DP2   /   HOLD',(25.5,132,27.66),2.25)
if job in ('Exploded','Station','Mount','Nest'):
    def rear(msg,x,y,z,size,tint):
        txt=bpy.data.curves.new('Label','FONT')
        txt.body=msg;txt.align_x='CENTER';txt.align_y='CENTER';txt.size=.01*size
        ob=bpy.data.objects.new(msg,txt);s.collection.objects.link(ob)
        ob.location=Vector((x,y,z))*.01
        ob.rotation_euler=(math.pi/2,0,math.pi);txt.materials.append(material(tint))
    for x,r in [(19,'L502'),(38,'L501')]:
        for words,z,tint,size in [(r,81,'FFFFFF',4.1),('10 uH',75.8,'F5B670',3.1)]:
            rear(words,x,162.27,z+(10 if job=='Exploded' else 0),size,tint)
    rear('C502',64 if job=='Exploded' else 60,160.05 if job!='Mount' else 159.81,45+(10 if job=='Exploded' else 0),2.25,'173948' if job!='Mount' else 'FFFFFF')
if job=='Front':
    # Inspection crop around the front face and ledge.
    bounds=np.array([[x,y,z] for x in (.08,.78) for y in (0,.6) for z in (.02,1.10)])@matrix
    low=bounds.min(axis=0);high=bounds.max(axis=0)
if job=='Service':
    bounds=np.array([[x,y,z] for x in (.08,.78) for y in (-.06,.12) for z in (.025,.91)]+
                    [[x,y,z] for x in (.26,.39) for y in (-1.14,-.66) for z in (.2,.4)])@matrix
    low=bounds.min(axis=0);high=bounds.max(axis=0)
center=rot@Vector((low+high)/2)
span=max(high[0]-low[0],(high[1]-low[1])*W/H)
bpy.ops.object.camera_add(location=center+direction*48)
cam=bpy.context.object;cam.rotation_euler=rot.to_euler();cam.data.type='ORTHO'
cam.data.ortho_scale=span*1.10*max(1,H/W);s.camera=cam
bpy.ops.mesh.primitive_plane_add(size=240,location=(0,0,1.05 if job=="Mount" else -.002))
floor=material('7D9DA3' if job=='Service' else 'B7CECF')
bpy.context.object.data.materials.append(floor)
shader=floor.node_tree.nodes['Principled BSDF']
shader.inputs['Emission Color'].default_value=rgb('E4EAEA')
shader.inputs['Emission Strength'].default_value=.19 if job=='Service' else .45
def area(p,w,r,col):
    fac=span/6
    bpy.ops.object.light_add(type='AREA',location=center+Vector((p[0],p[1],-p[2] if job=="Mount" else p[2]))*fac)
    o=bpy.context.object;o.data.energy=w*fac**2;o.data.shape='DISK';o.data.size=r*fac;o.data.color=col
    o.rotation_euler=(center-o.location).to_track_quat('-Z','Y').to_euler()
area((-3,-4,7),740,5,(1,.96,.90));area((6,-2,4),480,4,(.82,.94,1));area((1,5,5),710,3.8,(.85,.94,1))
if job=='Startup':
    # Flat leaders on the orthographic camera plane, authored for this
    # inspection angle. Positions are in 598 x 358 design units.
    scale=cam.data.ortho_scale/598
    def flatink(code):
        m=bpy.data.materials.new(code+'Ink');m.use_nodes=True
        n=m.node_tree.nodes
        emission=n.new('ShaderNodeEmission')
        emission.inputs['Color'].default_value=rgb(code)
        m.node_tree.links.new(emission.outputs[0],n['Material Output'].inputs['Surface'])
        return m
    ink=flatink('102937')
    jade=flatink('006771')
    def pixel(x,y,depth=0):
        return center+rot@Vector(((x-299)*scale,(179-y)*scale,4+.01*depth))
    def note(x,y,title,detail='',point=None,side='LEFT'):
        def label(x,y,text,size,color):
            q=bpy.data.curves.new(text,'FONT')
            q.body=text;q.align_x=side;q.align_y='CENTER';q.size=size*scale
            o=bpy.data.objects.new(text,q);s.collection.objects.link(o)
            o.visible_shadow=False;o.visible_diffuse=False;o.visible_glossy=False
            o.location=pixel(x,y,1);o.rotation_euler=rot.to_euler()
            q.materials.append(color)
        label(x,y,title,10.3,ink)
        if detail:label(x,y+10,detail,8.4,jade)
        if point:
            xx,yy=point
            sx=x+(5 if side=='RIGHT' else -5)
            line=bpy.data.curves.new('Leader','CURVE')
            line.dimensions='3D';line.bevel_depth=.45*scale
            spline=line.splines.new('POLY');spline.points.add(2)
            for pt,xy in zip(spline.points,[(sx,y),(sx+(xx-sx)*.46,y),(xx,yy)]):
                pt.co=(*pixel(*xy),1)
            o=bpy.data.objects.new('Guide',line);s.collection.objects.link(o)
            o.visible_shadow=False;o.visible_diffuse=False
            line.materials.append(jade)
            bpy.ops.mesh.primitive_uv_sphere_add(segments=12,ring_count=6,radius=1.8*scale,location=pixel(xx,yy))
            dot=s.view_layers[0].objects.active;dot.visible_shadow=False;dot.visible_diffuse=False
            dot.data.materials.append(jade)
    note(104,59,'12 V output','2 × 1,200 µF',(142,65),'RIGHT')
    note(155,86,'Input bank','4 × 180 µF',(197,77),'RIGHT')
    note(95,147,'U91001','Cincon 100 W',(153,161),'RIGHT')
    note(73,257,'H01 plate','Thermal path',(133,267),'RIGHT')
    note(497,49,'Bus switches','48 V feed',(458,116))
    note(526,133,'Cold path','Module 1',(458,139))
    note(319,170,'J91005','Head only',(333,224),'RIGHT')
    note(485,222,'F9671','Battery tap',(442,263))
    note(483,282,'K9671','Two poles',(412,280))
    note(320,300,'START','Hold to start',(375,298),'RIGHT')
out=Path(scratch) if draft else D/'views';out.mkdir(exist_ok=True)
s.render.filepath=str(out/(job+'.png'))
bpy.ops.render.render(write_still=True)
