"""Blender Cycles rendering of the FreeCAD tessellation. Text is a concept overlay."""
import bpy,bmesh,json,math,sys,os
from pathlib import Path
from mathutils import Vector
os.chdir(Path(__file__).parent)
cfg=json.load(open('build/meshes.json'))
view=sys.argv[-1]
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=24;s.cycles.use_denoising=False
s.render.resolution_percentage=100;s.render.resolution_x=2080;s.render.resolution_y=1420
s.render.film_transparent=True;s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGBA'
s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
def rgb(h):
    def lin(x):return ((x+.055)/1.055)**2.4 if x>.04045 else x/12.92
    return tuple(lin(int(h[i:i+2],16)/255) for i in (0,2,4))+(1,)
s.world=bpy.data.worlds.new('Studio')
s.world.use_nodes=True;s.world.node_tree.nodes['Background'].inputs[0].default_value=(.66,.72,.8,1)
s.world.node_tree.nodes['Background'].inputs[1].default_value=.72
def mat(n,h):
    m=bpy.data.materials.new(n);m.use_nodes=True
    shader=m.node_tree.nodes['Principled BSDF'];shader.inputs['Base Color'].default_value=rgb(h)
    shader.inputs['Roughness'].default_value=.34 if n not in ['trim','metal','glass'] else .24
    shader.inputs['Metallic'].default_value=.64 if n in ['metal','trim'] else .12
    return m
mats={k:mat(k,h) for k,h in cfg['palette'].items()}
def addMesh(m,offset):
    mesh=bpy.data.meshes.new(m['label'])
    mesh.from_pydata([(Vector(p)+Vector((offset,0,0)))*.01 for p in m['xyz']],[],m['tri'])
    bm=bmesh.new();bm.from_mesh(mesh);bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-6)
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
    bmesh.ops.dissolve_limit(bm,angle_limit=.002,verts=bm.verts[:],edges=bm.edges[:])
    bm.to_mesh(mesh);bm.free();mesh.update()
    o=bpy.data.objects.new(m['label'],mesh);s.collection.objects.link(o);o.data.materials.append(mats[m['color']])
    base=m['bounds']
    size=min(base[i+3]-base[i] for i in range(3))
    b=o.modifiers.new('Illustration edge highlights','BEVEL');b.width=min(.018,size*.002);b.segments=3;b.harden_normals=True
    n=o.modifiers.new('Machined surface','WEIGHTED_NORMAL')
    return o
font=bpy.data.fonts.load('/usr/share/fonts/truetype/open-sans/OpenSans-Bold.ttf')
def label(x,y,z,txt,size,c='mark',side=0):
    curve=bpy.data.curves.new('Print','FONT');curve.body=txt;curve.font=font
    curve.size=size*.01;curve.align_x='CENTER';curve.align_y='CENTER';curve.extrude=.0001
    obj=bpy.data.objects.new(txt,curve);s.collection.objects.link(obj);obj.location=Vector((x,y,z))*.01
    obj.rotation_euler=(math.pi/2,0,side*math.pi/2);obj.data.materials.append(mats[c])
for m in cfg['meshes']:
    if view!='chain' and m['group']!='Module':continue
    if view=='interior' and not any(f in m['label'] for f in ['envelope','M02','M04','M05','crimp','through','tee','fuse','Signal','Standoff','allowance','J105A','J105B']):continue
    addMesh(m,0)
if view=='chain':
    label(108,-6.11,234,"48 V     /     SUPERVISOR",8)
    label(73,-7.11,209,"BUS 48",13,'blue')
    label(73,-7.11,196,"COLD  •  LOCKED",6,'metal')
    for x,t in ((53,'12 V    A'),(103,'12 V    B'),(158,'INV   /   DC')):label(x,-5.1,53,t,6)
    label(163,-33.1,203,'STOP',9)
    label(576.2,130,164,'CODED    END',16,'metal',1)
    label(576.2,130,145,'LOCKED   •   DRY SERVICE',8,'mark',1)
if view!='interior':
    for x,idx in [(300,'01'),(456,'02')][:2 if view=='chain' else 1]:
        label(x,-6.12,234,'BOOST     /     '+idx,8)
        for i,t in enumerate(['EMPTY','ON','WAIT','REMOVE','FAULT']):label(x-42+21*i,-5.1,193,t,4.1)
        label(x,-11.1,57,'LOCKED   /   BATTERY',4.3,'dark')
        label(x-13,-31.05,86,'DC',6)
        label(x,-.1,144,'SOURCE  '+idx,10,'trim')
    if view=='dock':
        label(378.1,130,140,'B     /     J105B',10,'mark',1)
        label(378.1,130,127,'ENVELOPE  ONLY',6,'metal',1)
if view=='chain':target=(288,122,134);dir=(.49,-1,.43);scale=7.32
elif view=='dock':target=(300,122,155);dir=(1,-.45,.29);scale=5.46;s.render.resolution_x=1360;s.render.resolution_y=1340
else:target=(300,127,83);dir=(-.56,-.8,.8);scale=3.95;s.render.resolution_x=1500;s.render.resolution_y=1200
def orient(o,v):o.rotation_euler=v.to_track_quat('-Z','Y').to_euler()
center=Vector(target)*.01
bpy.ops.object.camera_add(location=center+Vector(dir).normalized()*14)
cam=bpy.context.object;orient(cam,center-cam.location);cam.data.type='ORTHO';cam.data.ortho_scale=scale;s.camera=cam
def area(p,w,r,c):
    bpy.ops.object.light_add(type='AREA',location=p);o=bpy.context.object;o.data.energy=w;o.data.shape='DISK';o.data.size=r;o.data.color=c;orient(o,center-o.location)
area((-1,-3,7),630,4,(1,.955,.9));area((7,-1,5),430,5,(.88,.95,1));area((2,4,5),530,3,(.7,.86,1))
s.render.filepath=os.path.abspath(view+'.png')
bpy.ops.render.render(write_still=True)
