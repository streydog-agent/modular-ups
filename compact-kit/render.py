"""Studio views from each pose's CAD tessellation, using Blender 4.3."""
from pathlib import Path
import bpy,numpy as np,sys,json,math
from mathutils import Vector
D=Path(__file__).resolve().parent
scratch,job=sys.argv[sys.argv.index('--')+1:][:2]
draft='--draft' in sys.argv
cases={
    'Row':('Deployed',2048,830,(-.34,-1,.84)),
    'Deployed':('Deployed',1640,1610,(-.35,-1,1.75)),
    'Open':('Packed',1360,1170,(.21,-1,2.7)),
    'Lower':('Packed',1360,1170,(.21,-1,2.7)),
    'Case':('Packed',1360,1170,(.62,-1,.9)),
    'Layers':('Packed',1370,1800,(.74,-1,.74)),
    'Station':('Deployed',1420,1350,(1,-1.25,1.08)),
    'Control':('Deployed',1460,1240,(-1,-.88,1.1)),
    'Tail':('Deployed',1400,1100,(1,-.45,.6)),
}
name,W,H,look=cases[job]
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
s=scene
s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=3 if draft else 20
s.cycles.use_denoising=False
s.render.resolution_percentage=32 if draft else 86
s.render.resolution_x=W;s.render.resolution_y=H
s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
s.cycles.max_bounces=3;s.cycles.diffuse_bounces=1;s.cycles.glossy_bounces=2;s.cycles.sample_clamp_indirect=2
s.view_settings.exposure=-.1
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
    shader.inputs['Metallic'].default_value=.60 if code in ('93A9AC','455E6C','D5A354') else .08
    materials[code]=m
    return m
def include(g,f,k,n):
    source=g.startswith('Source')
    case=g in ('Chest','Tray','Lid','Clips','Leaf1','Leaf2')
    blank=g.startswith(('Blank','Cover'))
    base=source or g in ('Head','Tail') or blank
    if job=='Station':return g=='Source1' and f not in ('Frame','Cooler','Fan','Fasteners','Reserved','Dock','Connector','Trunk','Panel')
    if job=='Control':return g=='Head' and f not in ('Lid','Frame','Fasteners','Panel','Dock','Reserved','Shutter','Connector')
    if job=='Tail':return g=='Tail' and k!='Item016'
    if job=='Case':return g in ('Chest','Lid','Clips')
    if job=='Open':return g in ('Chest','Tray','Leaf1','Leaf2','Harness3','Inverter','BlankAC')
    if source and f in ('Power','Control','Wiring','Harness','Reserved','Boards','Trunk','Loom','W01'):return False
    if g=='Head' and f in ('Supervisor','S18','Reserved','I1','Distribution','Bank','Bank supports'):return False
    if job=='Lower':return g=='Chest' or (base and g!='BlankAC')
    if job=='Layers':return g not in ('Chest','Clips','Lid')
    if case or blank:return False
    if job=='Row':return not g.startswith('Harness')
    return True
def shift(g):
    if job=='Layers':
        return (0,0,{'Tray':32,'Inverter':102,'BlankAC':102,'Harness1':70,'Leaf1':123,'Harness2':167,'Leaf2':215,'Harness3':265}.get(g,0))
    return (0,0,0)
direction=Vector(look).normalized();rot=(-direction).to_track_quat('-Z','Y')
matrix=np.array(rot.inverted().to_matrix()).T
low=np.full(3,1e9);high=-low
with open(Path(scratch)/(name+'.tri'),'rb') as file:
    while head:=file.readline():
        g,f,k,n,c,N,M=json.loads(head)
        if not include(g,f,k,n):
            file.seek((N+M)*12,1);continue
        pts=(np.frombuffer(file.read(N*12),dtype=np.float32).reshape(-1,3)+shift(g))*.01
        tri=np.frombuffer(file.read(M*12),dtype=np.uint32)
        proj=pts@matrix
        low=np.minimum(low,proj.min(axis=0));high=np.maximum(high,proj.max(axis=0))
        mesh=bpy.data.meshes.new(k)
        mesh.vertices.add(N);mesh.vertices.foreach_set('co',pts.astype(np.float32).ravel())
        mesh.loops.add(M*3);mesh.loops.foreach_set('vertex_index',tri)
        mesh.polygons.add(M);mesh.polygons.foreach_set('loop_start',np.arange(M,dtype=np.int32)*3)
        mesh.update()
        ob=bpy.data.objects.new(g+' / '+n,mesh);s.collection.objects.link(ob)
        ob.data.materials.append(material(c))
        if M<25 and min(ob.dimensions)>.003:
            bevel=ob.modifiers.new('Break edge','BEVEL');bevel.width=.0014;bevel.segments=2
def lettering(msg,point,size,c='F9FBFB',front=False):
    txt=bpy.data.curves.new('Legends','FONT')
    txt.body=msg;txt.size=.01*size;txt.align_x='CENTER';txt.align_y='CENTER'
    obj=bpy.data.objects.new(msg,txt);s.collection.objects.link(obj)
    obj.location=Vector(point)*.01
    if front:obj.rotation_euler[0]=math.pi/2
    txt.materials.append(material(c))
if job in ('Row','Deployed'):
    for j,x in enumerate((43,129,215),1):
        lettering('S 0'+str(j),(x,4.88,87),8,front=True)
    lettering('STOP',(-40,-.12,70),6.8,front=True)
    lettering('450 W    /    DRY DOCK',(-131,72,61.1),12)
    lettering('ISOLATE   BEFORE   SEPARATION',(-131,59,61.1),5.6,'93A9AC')
    lettering('K 01',(-40,36,105.1),10)
if job in ('Case','Open','Lower'):
    lettering('K 01    /    HOLD',(157,-.09,105),12,front=True)
    lettering('PACK ONLY WHEN ISOLATED',(157,-.09,91),5.4,'FF892E',True)
if job=='Case':
    lettering('K 01',(157,155,223.1),40)
    lettering('MODULAR    /    UPS',(157,125,223.1),10)
    lettering('DRY REVIEW ONLY',(157,106,223.1),7,'FF892E')
center=rot@Vector((low+high)/2)
span=max(high[0]-low[0],(high[1]-low[1])*W/H)
bpy.ops.object.camera_add(location=center+direction*48)
cam=bpy.context.object;cam.rotation_euler=rot.to_euler();cam.data.type='ORTHO'
cam.data.ortho_scale=span*1.10*max(1,H/W);s.camera=cam
bpy.ops.mesh.primitive_plane_add(size=240,location=(0,0,-.002))
floor=material('B7CECF')
bpy.context.object.data.materials.append(floor)
shader=floor.node_tree.nodes['Principled BSDF']
shader.inputs['Emission Color'].default_value=rgb('E4EAEA')
shader.inputs['Emission Strength'].default_value=.45
def area(p,w,r,col):
    fac=span/6
    bpy.ops.object.light_add(type='AREA',location=center+Vector(p)*fac)
    o=bpy.context.object;o.data.energy=w*fac**2;o.data.shape='DISK';o.data.size=r*fac;o.data.color=col
    o.rotation_euler=(center-o.location).to_track_quat('-Z','Y').to_euler()
area((-3,-4,7),740,5,(1,.96,.90));area((6,-2,4),480,4,(.82,.94,1));area((1,5,5),710,3.8,(.85,.94,1))
out=Path(scratch) if draft else D/'views';out.mkdir(exist_ok=True)
s.render.filepath=str(out/(job+'.png'))
bpy.ops.render.render(write_still=True)
