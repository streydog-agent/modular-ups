"""DP1. Studio method adapted from compact-kit/render.py, using each pose's CAD tessellation, using Blender 4.3."""
from pathlib import Path
import bpy,numpy as np,sys,json,math
from mathutils import Vector
D=Path(__file__).resolve().parent
scratch,job=sys.argv[sys.argv.index('--')+1:][:2]
draft='--draft' in sys.argv
cases={
    'Station':('Source',1560,1360,(1,1.5,1.06)),
    'Exploded':('Source',1700,1520,(.43,1,.65)),
    'C02':('C02',1570,1180,(-.62,-1,.95)),
    'Power':('Source',1500,1200,(.48,-.82,1.95)),
    'Packed':('Packed',1380,1210,(.35,-1,2.30)),
    'Deployed':('Deployed',1600,1520,(-.45,-1,1.65)),
}
name,W,H,look=cases[job]
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
s=scene
s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=3 if draft else (14 if job=='Power' else 12)
s.cycles.use_denoising=False
s.render.resolution_percentage=32 if draft else (90 if job=='Power' else 79)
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
    shader.inputs['Metallic'].default_value=.60 if code in ('93A9AC','455E6C','D5A354','DC8542','9DAEB3','CDD9D6','D38351') else .08
    materials[code]=m
    return m
def include(g,f,k,n):
    if job=='C02':
        if f=='Cooling':return True
        return not n.startswith(('J55','C502'))
    if job=='Power':return f=='Power' and not n.startswith(('J55','C502'))
    if job=='Station':return f in ('Control','Power','Conductors','L501','L502','Base','Harness','Cooling') or n.startswith(('F501','F1101','J104','S24','S25'))
    if job=='Exploded':return f in ('L501','L502') or (f=='Conductors' and k.startswith(('MP_J591','MP_J592','MP_J551','MP_J590')) and not k.endswith(('_Joint','_Toe')))
    if job=='Packed':return g in ('Chest','Tray','Leaf1','Leaf2','Harness3','Inverter','BlankAC')
    if g.startswith('Source') and f not in ('Frame','Fasteners','Base','Panel','Cooler','Fan','Dock','Connector'):return False
    if g=='Head' and f in ('Supervisor','S18','Reserved','I1','Distribution','Bank','Bank supports'):return False
    return g not in ('Chest','Tray','Lid','Clips','Leaf1','Leaf2') and not g.startswith(('Blank','Cover'))
def shift(g,f,k):
    if job=='Exploded':
        if k.endswith('Bed'):return (0,0,4)
        if k.endswith(('Bond','Pedestal')):return (0,0,0)
        if k.endswith('Plate'):return (0,0,23)
        if k.endswith(('SideL','SideR')):return (-5 if k.endswith('L') else 5,0,0)
        if f=='Conductors' or k.endswith('Stay'):return (0,0,34)
        return (0,0,11)
    if job=='C02':
        dz=0
        if k.startswith('C02_'):
            if k in ('C02_Cap','C02_Skirt','C02_Bond'):dz=16
            elif k.startswith('C02_Pad_'):dz=4
            elif k.startswith('C02_Top_'):dz=9
            elif k.startswith('C02_Tile_'):dz=7
            elif k.startswith('C02_Bond_'):dz=3
        return (0,0,dz-87)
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
if job=='Deployed':
    for j,x in enumerate((43,129,215),1):
        lettering('S 0'+str(j),(x,4.88,87),8,front=True)
    lettering('STOP',(-40,-.12,70),6.8,front=True)
    lettering('450 W    /    DRY DOCK',(-131,72,61.1),12)
    lettering('ISOLATE   BEFORE   SEPARATION',(-131,59,61.1),5.6,'93A9AC')
    lettering('DP1',(-40,36,105.1),10)
if job=='Packed':
    lettering('DP1    /    HOLD',(157,-.09,105),12,front=True)
    lettering('PACK ONLY WHEN ISOLATED',(157,-.09,91),5.4,'FF892E',True)
if job=='Power':
    for x,q in [(13.5,'602'),(22.2,'603'),(30.5,'502'),(39.2,'503')]:
        lettering('Q'+q,(x,137,4.1),1.67)
    for x,q in [(23.475,592),(47.475,591)]:lettering('R'+str(q),(x,121,5.48),1.45)
    for x,q in [(49.5,503),(65.5,504)]:lettering('D'+str(q),(x,142,8.22),2.0)
    lettering('DP1    ·    POWER',(16,157,2.76),1.57)
if job=='C02':
    lettering('C02    /    HOLD',(25.5,137,26.05),2.25)
    for x,r in [(13.5,'Q602'),(22.2,'Q603'),(30.5,'Q502'),(39.2,'Q503')]:lettering(r,(x,137,4.9),1.5)
    lettering('DP1   /   POWER',(16,157,3.55),1.4)
if job in ('Exploded','Station'):
    for x,r in [(18.85,'L502'),(57.885,'L501')]:
        for words,z,tint,size in [(r,55,'FFFFFF',4.2),('10 uH',49.7,'F5B670',3.25)]:
            txt=bpy.data.curves.new('Label','FONT')
            txt.body=words;txt.align_x='CENTER';txt.align_y='CENTER';txt.size=.01*size
            ob=bpy.data.objects.new(words,txt);s.collection.objects.link(ob)
            ob.location=Vector((x,162.02,z+(11 if job=='Exploded' else 0)))*.01
            ob.rotation_euler=(math.pi/2,0,math.pi);txt.materials.append(material(tint))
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
