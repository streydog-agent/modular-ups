"""Catalog views from native L3.2 tessellations. Text and edge highlights are illustrative."""
import bpy,bmesh,sys,os,math,json
from pathlib import Path
from mathutils import Vector
os.chdir(Path(__file__).resolve().parents[1])
args=sys.argv[sys.argv.index('--')+1:]
view=args[0];draft=len(args)>1
packed=view in ('Packed','Open','Lower','Layers')
state='Packed' if packed else 'Upgrade' if view in ('Upgrade','Large','Future','Banks') else 'Expansion' if view=='Expansion' else 'Deployed'
cfg=json.load(open('build/'+state+'_mesh.json'))
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=3 if draft else (12 if view in ('Row','Exploded') else 9);s.cycles.use_denoising=False
s.render.resolution_percentage=36 if draft else 75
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
dims={
    'Banks':(1780,960,(-.9,.5,1.44)),'Packed':(1470,1230,(.58,-1,.85)), 'Open':(1470,1230,(.25,-1,2.35)),
    'Lower':(1470,1230,(.25,-1,2.35)), 'Layers':(1610,1900,(.67,-1,.66)),
    'Deployed':(1980,1780,(-.39,-1,1.45)), 'Upgrade':(2220,1740,(-.42,-1,1.45)),
    'Row':(2250,1010,(-.33,-1,.89)), 'Large':(2200,860,(-.28,-1,.91)),
    'Exploded':(2480,1010,(.47,-1,.65)), 'Expansion':(2970,630,(-.18,-1,1.05)),
    'Branch':(1500,1080,(-.6,.92,.78)),'Source':(1450,1150,(.85,-.92,.93)),'Dock':(1700,1120,(.86,-1,.72)), 'Future':(1660,990,(.86,-1,.89))}
W,H,look=dims[view];s.render.resolution_x=W;s.render.resolution_y=H
def include(g):
    core=g.startswith('Source') or g in ('Tail','Head','CoverA','CoverB')
    if view=='Packed':return g in ['Lid','Chest']
    if view=='Open':return not core and g!='Lid'
    if view=='Lower':return g=='Chest' or core
    if view=='Layers':return g not in ['Chest','Tray']
    if view in ('Exploded','Row','Large'):return not g.startswith('Harness')
    if view in ('Branch','Source'):return g=='Source1'
    if view=='Dock':return g in ('Source1','Source2','Tail')
    if view=='Future':return g in ('Head','Upgrade')
    return True
def delta(g):
    if view=='Layers':
        return Vector((0,0,dict(Lid=360,Inverter=70,Leaf1=115,Leaf2=217,Harness1=55,Harness2=158,Harness3=261).get(g,0)))
    if view=='Exploded':
        dx=60*int(g[6:]) if g.startswith('Source') else {'Tail':240,'Inverter':-95}.get(g,0)
        return Vector((dx,0,0))
    if view=='Dock':return Vector((dict(Source2=97,Tail=78).get(g,0),0,0))
    if view=='Future' and g=='Head':return Vector((138,0,0))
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
    if view=='Branch':
        if m['group']=='Source1' and m['label'].startswith(('M18','M12','C50','K501','L501','Q50','D50','J180','F501','F1101','J104','HV_LOCAL','M01 |')):addMesh(m)
    elif view=='Banks':
        if m['group'] in ['Upgrade','Head'] and any(n in m['label'] for n in ('LLS1','Snap pin','carrier,','vertical carrier','J40','outrigger base','Bank outrigger base','S05')):addMesh(m)
    elif include(m['group']):addMesh(m)
font=bpy.data.fonts.load('/usr/share/fonts/truetype/open-sans/OpenSans-Bold.ttf')
def text(g,x,y,z,t,size,c='mark',face='top'):
    if view in ('Banks','Branch'):return
    if not include(g) or not any(m['group']==g for m in cfg['meshes']):return
    co=Vector((x,y,z))+delta(g)
    if packed:
        if g.startswith('Source') or g=='Tail':co+=Vector((21,6,6))
        if g=='Head':co=Vector((299-y,262+x,z+6))+delta(g)
        if g=='Inverter':co+=Vector((307,133.5,124))
    if not packed and g in ('Inverter','Upgrade'):co.x-=80
    curve=bpy.data.curves.new('Study print','FONT');curve.body=t;curve.font=font
    curve.size=size*scale;curve.align_x='CENTER';curve.align_y='CENTER';curve.extrude=.0002
    obj=bpy.data.objects.new(t,curve);s.collection.objects.link(obj);obj.location=co*scale
    if face=='front':obj.rotation_euler=(math.pi/2,0,0)
    obj.data.materials.append(mats[c])
    if packed and g=='Head':obj.rotation_euler.z=math.pi/2
for i in range(1,15 if state=='Expansion' else 4):
    x=43+86*(i-1)
    g='Source'+str(i)
    text(g,x+20,47,112.15,str(i).zfill(2),12)
    text(g,x+20,36,112.15,'SYNC',4.3,'metal')
    text(g,x,4.93,87,'INPUT   '+str(i).zfill(2),6.2,'mark','front')
text('Head',-40,36,105.13,'CONTROL',8.1)
text('Head',-39,90,107.12,'3.2',14,'metal')
text('Head',-40,144,105.12,'48 V    /    DC',6.4)
text('Head',-40,-.12,70,'STOP',7.5,'mark','front')
for x in (-56,-24):text('Head',x,.9,28,'TEST',4.2,'metal','front')
text('Inverter',-131,72,61.16,'450 W    /    INVERTER',13.2)
text('Inverter',-131,59,61.16,'48 V      +      DRY LOCATION      +      AC',6,'metal')
text('Upgrade',-240,107,76.14,'1,500 W    /    INVERTER',20)
text('Upgrade',-240,88,76.14,'48 V      +      DRY LOCATION      +      AC',8,'metal')
text('Upgrade',-53,239,98.1,'DC',9,'ink')
text('Lid',160,161,223.12,'L3.2',43)
text('Lid',160,127,223.12,'MODULAR    /    POWER',10)
text('Lid',160,103,223.12,'48 V      +      THREE SOURCES      +      AC',6,'orange')
if view in ('Packed','Open','Lower'):
    text('Chest',157,-.09,104,'L3.2    /    FIELD KIT',11,'mark','front')
    text('Chest',157,-.09,90,'ISOLATE BEFORE PACKING',5.4,'orange','front')
    for x in (50,264):text('Chest',x,-.09,195,'=',12,'dark','front')
center=rot@Vector(tuple((limits[2*i+1]+limits[2*i])/2 for i in range(3)))
span=max(limits[1]-limits[0],(limits[3]-limits[2])*W/H)
bpy.ops.object.camera_add(location=center+camdir*48)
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
