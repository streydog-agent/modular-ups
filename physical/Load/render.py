"""Blender Cycles studio. Call with a folder emitted by photo.py then view names."""
import bpy
from pathlib import Path
import sys,json
from functools import lru_cache
from collections import defaultdict
import numpy as np
from mathutils import Vector

ARGS=sys.argv[sys.argv.index('--')+1:]
SRC=Path(ARGS[0])
VIEWS={
    # pose, viewing direction, centre, width mm, image width and height
    'Packed':('Packed',(-.62,-1.,1.),(-159,128,39),421,1660,1110),
    'Extended':('Deployed',(-.45,-1.,1.12),(-258,130,42),610,1980,1080),
    'Factory':('Packed',(-1.,-.18,.18),(-293,133.5,38),173,1440,940),
    'Rear':('Deployed',(1.,-.38,.55),(-308,133.,39),205,1490,960),
    'Latch':('Packed',(.85,-.65,.67),(-31.,128.,55.),222.,1470,1210),
    'Wiring':('Packed',(.42,-.82,1.),(-58,139,42),244,1470,1150),
    'Board':('Packed',(-1.,-1.08,.18),(-4.5,182.8,46.),124.,1410,1270),
}
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.render.engine='CYCLES'
s.cycles.samples=12
s.cycles.max_bounces=5
s.cycles.diffuse_bounces=3
s.cycles.glossy_bounces=3
s.cycles.use_denoising=False
s.cycles.use_adaptive_sampling=True
s.cycles.device='CPU'
# Debian Cycles omits OpenImageDenoise. Keep depth and discontinuities crisp
# with a single small bilateral pass on the linear radiance output.
s.use_nodes=True
tree=s.node_tree
tree.nodes.clear()
layers=tree.nodes.new('CompositorNodeRLayers')
smooth=tree.nodes.new('CompositorNodeBilateralblur')
smooth.iterations=1
smooth.sigma_color=.112
smooth.sigma_space=1.6
for port in smooth.inputs:tree.links.new(layers.outputs['Image'],port)
target=tree.nodes.new('CompositorNodeComposite')
tree.links.new(smooth.outputs[0],target.inputs['Image'])

s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG'
s.render.image_settings.compression=80
s.render.image_settings.color_mode='RGB'
s.view_settings.view_transform='AgX'
s.view_settings.look='AgX - Medium High Contrast'
s.view_settings.exposure=.28
s.world=bpy.data.worlds.new('Workshop')
s.world.use_nodes=True
env=s.world.node_tree.nodes.get('Background')
env.inputs['Color'].default_value=(.83,.9,1.,1.)
env.inputs['Strength'].default_value=.58

def channel(v):
    a=int(v,16)/255.
    return a/12.92 if a<=.04045 else ((a+.055)/1.055)**2.4

@lru_cache(None)
def pigment(col,desc):
    m=bpy.data.materials.new(col+' • '+desc)
    m.use_nodes=True
    bs=m.node_tree.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value=tuple(channel(col[i:i+2]) for i in (0,2,4))+(1.,)
    metal=any(x in desc.lower() for x in ('steel','ss','alum','6061','5052','alloy','brass','copper','nickel','tin'))
    bs.inputs['Metallic'].default_value=.64 if metal else .02
    bs.inputs['Roughness'].default_value=.33 if metal else .44
    return m

groups=defaultdict(list)
with (SRC/'Models.tri').open('rb') as f:
    while line:=f.readline():
        key,col,m,n,k=json.loads(line)
        coords=np.frombuffer(f.read(n*12),dtype='<f4')
        tris=np.frombuffer(f.read(k*12),dtype='<u4')
        g=bpy.data.meshes.new(key)
        g.vertices.add(n)
        g.vertices.foreach_set('co',coords)
        g.loops.add(3*k)
        g.loops.foreach_set('vertex_index',tris.astype(np.int32))
        g.polygons.add(k)
        g.polygons.foreach_set('loop_start',np.arange(0,3*k,3,dtype=np.int32))
        g.update(calc_edges=True)
        g.materials.append(pigment(col,m))
        o=bpy.data.objects.new(key,g)
        s.collection.objects.link(o)
        groups[key].append(o)
views=json.loads((SRC/'Views.json').read_text())
cam=bpy.data.cameras.new('Orthographic')
eye=bpy.data.objects.new('Eye',cam)
s.collection.objects.link(eye)
s.camera=eye
cam.type='ORTHO'
cam.clip_end=9000.
bpy.ops.mesh.primitive_plane_add(size=30000.,location=(0.,0.,.02))
base=bpy.context.object
base.data.materials.append(pigment('DBE5E8','Floor'))
positions=[]
for name,delta,energy,size,c in [
    ('Softbox',(-290.,-440.,675.),6.6e6,480.,(1.,.95,.91)),
    ('Left bounce',(470.,-230.,470.),3.3e6,540.,(.87,.92,1.)),
    ('Edge',(110.,500.,490.),4.6e6,520.,(1.,.98,.92))]:
    l=bpy.data.lights.new(name,'AREA')
    l.energy=energy
    l.shape='DISK'
    l.size=size
    l.color=c
    o=bpy.data.objects.new(name,l)
    s.collection.objects.link(o)
    positions.append((o,Vector(delta)))

def offset(view,label,n,unit,role,group):
    # Isolated or sectioned views are illustrations. Geometry always at
    # product scale in the assembly axes. The two bridge groups lift.
    if view in ('Latch','Board','Wiring'):
        if unit=='LoadOEM' or n=='SwitchDoor':return
    if view=='Latch':
        if n.startswith(('INVlock_','INVrear_')) or role=='lift':return (0,0,37.)
        if role=='transfer' or n.startswith('INVguard_') or unit=='LoadParking':return (35.,0.,0.)
        if unit in ('LoadStored','LoadExpanded'):return
    if view=='Wiring':
        if unit in ('LoadStored','LoadExpanded','LoadParking'):return
        if n.startswith(('INVguard_','INVlock_','INVrear_','DockRoof','FrontStop','SideBand','FrontBand','FaceSet','RoofSet','FuseBlank','FuseShoulder','Web','Beam','LidBoss','LidBolt','Dock1','Dock2','Dock3','Dock4')):return
        if role in ('transfer','lift'):return
    if view=='Board':
        if n=='Mask' or n.startswith('Bond'):return (49.,0.,0.)
        if n.startswith(('C4Bolt','RearFrame','SignalGrip','RemoteGrip')):return (-42.,0.,0.)
        if not (n=='Inverter' or n.startswith('Post')):return
    if view=='Rear' and (unit not in ('LoadOEM','LoadStored') or n=='SwitchDoorActive'):return
    if view=='Factory' and unit not in ('LoadOEM','LoadStored'):return
    return (0.,0.,0.)

for view in ARGS[1:] or VIEWS.keys():
    pose,d,p,w,n,h=VIEWS[view]
    c=Vector(p)
    d=Vector(d).normalized()
    eye.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler()
    eye.location=c+2200.*d
    cam.ortho_scale=w*max(1.,h/n)
    for o,v in positions:
        o.location=c+v
        o.rotation_euler=(-v).to_track_quat('-Z','Y').to_euler()
    for group in groups.values():
        for o in group:o.hide_render=True
    for label,name,unit,role,group,loc in views[pose]:
        extra=offset(view,label,name,unit,role,group)
        if extra is None:continue
        for o in groups[label]:
            o.hide_render=False
            o.location=Vector(loc)+Vector(extra)
    s.render.resolution_x=n
    s.render.resolution_y=h
    s.render.filepath=str(SRC/(view+'.png'))
    bpy.ops.render.render(write_still=True)
