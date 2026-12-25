"""Catalog views from native C3 tessellations. Text and edge highlights are illustrative."""
import bpy,bmesh,sys,os,math,json
from pathlib import Path
from mathutils import Vector
os.chdir(Path(__file__).resolve().parents[1])
args=sys.argv[sys.argv.index('--')+1:]
view=args[0];draft=len(args)>1
packed=view not in ('Deployed','DC')
cfg=json.load(open('build/'+('Packed' if packed else 'Deployed')+'_mesh.json'))
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=4 if draft else 28;s.cycles.use_denoising=False
s.render.resolution_percentage=36 if draft else 84
s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
s.cycles.max_bounces=3;s.cycles.diffuse_bounces=1;s.cycles.glossy_bounces=2;s.cycles.sample_clamp_indirect=2
s.view_settings.exposure=-.24
s.world=bpy.data.worlds.new('Studio');s.world.use_nodes=True
s.world.node_tree.nodes['Background'].inputs[0].default_value=(.76,.83,.9,1)
s.world.node_tree.nodes['Background'].inputs[1].default_value=.69
s.world.cycles.sampling_method='NONE'
def rgb(h):
    def lin(x):return ((x+.055)/1.055)**2.4 if x>.04045 else x/12.92
    return tuple(lin(int(h[i:i+2],16)/255) for i in (0,2,4))+(1,)
def mat(n,h):
    m=bpy.data.materials.new(n);m.use_nodes=True
    shader=m.node_tree.nodes['Principled BSDF'];shader.inputs['Base Color'].default_value=rgb(h)
    shader.inputs['Roughness'].default_value=.46 if n not in ['trim','metal','glass'] else .29
    shader.inputs['Metallic'].default_value=.56 if n in ['metal','trim','gold'] else .10
    return m
cfg['palette'].update(floor='DCE2E1',case='294555',metal='A9BAC4',red='DC3127',ink='112330',orange='FF8227',blue='008599')
mats={k:mat(k,h) for k,h in cfg['palette'].items()}
dc=['Cradle','Control','Source1','Source2','Source3']
dims={'Packed':(1580,1350,(.58,-1,.85)),'Open':(1760,1500,(.18,-1,2.6)),'Deployed':(2100,1830,(-.41,-1,1.68)),'DC':(1780,1190,(.52,-1,.65)),'Layers':(1460,1900,(.53,-1,.64)),'Tray':(1500,1270,(0,-.0001,1))}
W,H,look=dims[view];s.render.resolution_x=W;s.render.resolution_y=H
def include(g):
    if view=='Packed':return g in ['Lid','Chest']
    if view=='Open':return g not in dc+['Lid']
    if view=='Tray':return g in ['Tray','Harness3','Feed','ACguard','Inverter','Leaf2']
    if view=='Layers':return g not in ['Chest','Tray']
    if view=='DC':return g in dc
    return True
def delta(g):
    if view=='Layers':
        return Vector((0,0,dict(Lid=355,Inverter=38,ACguard=38,Feed=112,Leaf1=115,Leaf2=217,Harness1=55,Harness2=158,Harness3=261).get(g,0)))
    return Vector((0,0,0))
scale=.01
camdir=Vector(look).normalized()
rot=(-camdir).to_track_quat('-Z','Y')
inv=rot.inverted()
limits=[1e6,-1e6,1e6,-1e6,1e6,-1e6]
def addMesh(m):
    g=m['group'];dd=delta(g)
    mesh=bpy.data.meshes.new(m['label'])
    points=[(Vector(p)+dd)*scale for p in m['xyz']]
    mesh.from_pydata(points,[],m['tri'])
    vec=[inv@v for v in points]
    for i in range(3):
        limits[i*2]=min(limits[i*2],min(v[i] for v in vec))
        limits[i*2+1]=max(limits[i*2+1],max(v[i] for v in vec))
    bm=bmesh.new();bm.from_mesh(mesh);bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=.000001)
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
    if len(m['tri'])<4000:bmesh.ops.dissolve_limit(bm,angle_limit=.001,verts=bm.verts[:],edges=bm.edges[:])
    for edge in bm.edges:
        if edge.is_manifold:edge.smooth=edge.calc_face_angle(0)<.50
    for f in bm.faces:f.smooth=True
    bm.to_mesh(mesh);bm.free();mesh.update()
    o=bpy.data.objects.new(m['label'],mesh);s.collection.objects.link(o);o.data.materials.append(mats[m['color']])
    base=m['bounds'];size=min(base[i+3]-base[i] for i in range(3))
    if len(m['tri'])<2300 and size>.2:
        b=o.modifiers.new('Edge highlight','BEVEL');b.width=min(.009,size*.0016);b.segments=3;b.harden_normals=True
        o.modifiers.new('Surface','WEIGHTED_NORMAL')
for m in cfg['meshes']:
    if include(m['group']):addMesh(m)
font=bpy.data.fonts.load('/usr/share/fonts/truetype/open-sans/OpenSans-Bold.ttf')
def text(g,x,y,z,t,size,c='mark',face='top'):
    if not include(g):return
    co=Vector((x,y,z))+delta(g)
    if packed:
        if g in dc:co+=Vector((7,8,6))
        elif g in ('Inverter','ACguard'):co+=Vector((7,126,124))
    elif g in ('Inverter','ACguard'):co.x+=527
    curve=bpy.data.curves.new('Study print','FONT');curve.body=t;curve.font=font
    curve.size=size*scale;curve.align_x='CENTER';curve.align_y='CENTER';curve.extrude=.0002
    obj=bpy.data.objects.new(t,curve);s.collection.objects.link(obj);obj.location=co*scale
    if face=='front':obj.rotation_euler=(math.pi/2,0,0)
    obj.data.materials.append(mats[c])
for i,x in enumerate((40,116,192),1):
    g='Source'+str(i)
    text(g,x+3,46,103.12,'0'+str(i),20)
    text(g,x+3,32,103.12,'SOURCE',5.0,'metal')
    text(g,x,4.9,87,'INPUT   0'+str(i),6.1,'mark','front')
text('Control',264,34,106.7,'CONTROL',6.8)
text('Control',264,-.08,73,'STOP',7.5,'mark','front')
for x,k in [(249,'A'),(279,'B')]:text('Control',x,1.87,25,'12 V  '+k,4.2,'mark','front')
text('Cradle',227,193,105.12,'C3    /    DC HUB',11,'case')
text('Cradle',227,181,105.12,'48 V      •      ISOLATE BEFORE SERVICE',4.0,'case')
text('Inverter',126,84,55.63,'48 V       /       INVERTER       /       AC',6)
text('Inverter',126,49,55.63,'DRY LOCATION     •     KEEP VENTS CLEAR',4.7,'metal')
text('ACguard',267,111,61.1,'AC GUARD',6)
text('Lid',160,153,223.12,'C3',51)
text('Lid',160,119,223.12,'MODULAR    /    POWER',10)
text('Lid',160,95,223.12,'48 V      +      THREE SOURCES      +      AC',6,'orange')
if view=='Packed':
    text('Chest',157,-.09,104,'C3    /    FIELD KIT',11,'mark','front')
    text('Chest',157,-.09,90,'ISOLATE BEFORE PACKING',5.4,'orange','front')
for x in (50,264):
    if view in ('Packed','Open'):text('Chest',x,-.09,195,'=',12,'dark','front')
center=rot@Vector(tuple((limits[2*i+1]+limits[2*i])/2 for i in range(3)))
span=max(limits[1]-limits[0],(limits[3]-limits[2])*W/H)
bpy.ops.object.camera_add(location=center+camdir*36)
cam=bpy.context.object;cam.rotation_euler=rot.to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=span*1.11*max(1,H/W);s.camera=cam
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.002));bpy.context.object.data.materials.append(mats['floor'])
def area(p,w,r,col):
    fac=span/6
    bpy.ops.object.light_add(type='AREA',location=center+Vector(p)*fac)
    o=bpy.context.object;o.data.energy=w*fac**2;o.data.shape='DISK';o.data.size=r*fac;o.data.color=col;o.rotation_euler=(center-o.location).to_track_quat('-Z','Y').to_euler()
area((-3,-4,7),740,5,(1,.96,.90));area((6,-2,4),480,4,(.82,.94,1));area((1,5,5),710,3.8,(.85,.94,1))
shader=mats['floor'].node_tree.nodes['Principled BSDF']
shader.inputs['Base Color'].default_value=rgb('BFCBCB')
shader.inputs['Emission Color'].default_value=rgb('E4EAEA')
shader.inputs['Emission Strength'].default_value=.36
s.render.filepath=os.path.abspath(('build/' if draft else 'review/')+view+'.png')
bpy.ops.render.render(write_still=True)
