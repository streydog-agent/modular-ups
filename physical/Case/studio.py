"""Blender lighting for the OCC triangle export. All model coordinates in mm."""
from pathlib import Path
from collections import defaultdict
from mathutils import Vector,Matrix
from functools import lru_cache
import bpy,sys,json,numpy as np
from math import sqrt

args=sys.argv[sys.argv.index('--')+1:]
FOLDER=Path(args[0])
VIEW=args[1]
WIDTH=int(args[2]) if len(args)>2 else 1600
RAYS=int(args[3]) if len(args)>3 else 10
OUT=Path(args[4]) if len(args)>4 else FOLDER/(VIEW+'.png')
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.engine='CYCLES'
scene.cycles.samples=RAYS
scene.cycles.max_bounces=6
scene.cycles.diffuse_bounces=3
scene.cycles.glossy_bounces=3
scene.cycles.use_denoising=False
scene.cycles.device='CPU'
scene.cycles.use_adaptive_sampling=True
scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_mode='RGB'
scene.render.image_settings.compression=65
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - Medium High Contrast'
scene.view_settings.exposure=.35
scene.world=bpy.data.worlds.new('Daylight')
scene.world.use_nodes=True
bg=scene.world.node_tree.nodes.get('Background')
bg.inputs['Color'].default_value=(.68,.81,1.,1.)
bg.inputs['Strength'].default_value=.43


# This Debian release lacks Open Image Denoise. The Blender compositor
# uses material colour and geometric normals as an edge guide so it can
# reduce path sampling noise without blurring the copper and plastic edges.
def filter_samples():
    layer=scene.view_layers[0]
    layer.use_pass_normal=True
    layer.use_pass_diffuse_color=True
    layer.use_pass_glossy_color=True
    scene.use_nodes=True
    tree=scene.node_tree
    tree.nodes.clear()
    render=tree.nodes.new('CompositorNodeRLayers')
    composite=tree.nodes.new('CompositorNodeComposite')
    link=tree.links.new
    def add(a,b,ratio):
        node=tree.nodes.new('CompositorNodeMixRGB')
        node.blend_type='ADD'
        node.inputs[0].default_value=ratio
        link(a,node.inputs[1])
        link(b,node.inputs[2])
        return node.outputs[0]
    guide=add(render.outputs['DiffCol'],render.outputs['GlossCol'],.8)
    guide=add(guide,render.outputs['Normal'],.3)
    blur=tree.nodes.new('CompositorNodeBilateralblur')
    blur.iterations=1
    blur.sigma_space=2.35
    blur.sigma_color=.1
    link(render.outputs['Image'],blur.inputs[0])
    link(guide,blur.inputs[1])
    link(blur.outputs[0],composite.inputs[0])


filter_samples()


def linear(v):
    x=int(v,16)/255.
    return x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.40


def rgb(t):
    return tuple(linear(t[i:i+2]) for i in range(0,6,2))+(1.,)


@lru_cache(None)
def material(code,description):
    s=description.lower()
    m=bpy.data.materials.new(description+' '+code)
    m.use_nodes=True
    m.diffuse_color=rgb(code)
    bs=m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=m.diffuse_color
    metal=any(c in s for c in (' ss','steel','aluminium','5052','brass','bronze','nickel','copper','spring','6061','metal insert'))
    if any(c in s for c in ('vinyl','mppe','jacket','insulated','insulation')):
        metal=False
    coat=metal and code in ('102D43','345169','213A49','D0DAE0','3BA795')
    bs.inputs['Metallic'].default_value=.23 if coat else .73 if metal else .016
    bs.inputs['Roughness'].default_value=.34 if coat else .32 if metal else .43
    return m


def model(file):
    with open(file,'rb') as f:
        while line:=f.readline():
            k,part,c,desc,n,m=json.loads(line)
            vertices=np.frombuffer(f.read(n*12),dtype='<f4').reshape((-1,3))
            faces=np.frombuffer(f.read(m*12),dtype='<u4').reshape((-1,3))
            yield k,c,desc,vertices,faces


@lru_cache(None)
def meshes(key):
    groups=defaultdict(list)
    for k,c,desc,v,tri in model(FOLDER/(key+'.tri')):
        groups[(c,desc)].append((v,tri))
    result=[]
    for (c,desc),items in groups.items():
        vs=[];ids=[];n=0
        for a,b in items:
            vs.append(a)
            ids.append(b+n)
            n+=len(a)
        a=np.concatenate(vs);b=np.concatenate(ids)
        g=bpy.data.meshes.new(key+' '+c)
        g.vertices.add(len(a))
        g.vertices.foreach_set('co',a.ravel())
        g.loops.add(b.size)
        g.loops.foreach_set('vertex_index',b.astype(np.int32).ravel())
        g.polygons.add(len(b))
        g.polygons.foreach_set('loop_start',np.arange(0,b.size,3,dtype=np.int32))
        g.polygons.foreach_set('use_smooth',np.zeros(len(b),dtype=bool))
        g.update(calc_edges=True)
        g.materials.append(material(c,desc))
        result.append(g)
    return result


def pose(x):
    mat=Matrix.Identity(4)
    for i in range(3):
        for j in range(3):
            mat[i][j]=x[3+3*j+i]
        mat[i][3]=x[i]
    return mat


def offset(label,component,layer):
    if layer in ('Park','Internal'):
        return
    if layer=='Lid' and VIEW not in ('Closed','Exploded'):
        return
    if VIEW in ('Lower','Front') and layer in ('Leads','Tray'):
        return
    if VIEW=='Front' and layer=='Base':
        return
    if VIEW in ('Upper','Detail') and layer not in ('Leads','Tray'):
        return
    if VIEW=='Exploded':
        if layer in ('Leads','Tray'):
            return (0.,60.,270.)
        if layer=='Lid':
            return (0.,120.,590.)
    if VIEW=='Reach' and layer=='Inverter':
        return
    if VIEW=='Split' and layer in ('Tray','Leads'):
        return (450.,0.,-87.30)
    if VIEW in ('Upper','Detail'):
        return (0.,0.,-85.70)
    return (0.,0.,0.)


books=json.loads((FOLDER/'Views.json').read_text())
state='Deployed' if VIEW in ('Deployed','Use','Reach') else 'Packed'
bodies=[]
for label,k,f,layer in books[state]:
    shift=offset(label,k,layer)
    if shift is None:
        continue
    mat=Matrix.Translation(Vector(shift))@pose(f)
    for g in meshes(k):
        obj=bpy.data.objects.new(label,g)
        scene.collection.objects.link(obj)
        obj.matrix_world=mat
        bodies.append(obj)

# The view extents are measured from the transformed triangles.
directions={
    'Split':(-.06,-.73,1.38),'Deployed':(-.5,-1.,1.35),
    'Reach':(.16,-1.,1.20),'Exploded':(.12,-1.,.80),'Packed':(.22,-.90,1.35),
    'Use':(.36,-1.,.76),'Front':(.3,-1.,.52),
    'Lower':(.09,-.6,1.42),'Upper':(.16,-.66,1.55),
    'Closed':(.66,-1.,.74),'Detail':(.47,-1.,.91)
}
d=Vector(directions[VIEW]).normalized()
q=(-d).to_track_quat('-Z','Y')
camera=bpy.data.cameras.new('Axonometric')
eye=bpy.data.objects.new('Camera',camera)
scene.collection.objects.link(eye)
scene.camera=eye
eye.rotation_euler=q.to_euler()
camera.type='ORTHO'
bpy.context.view_layer.update()
pts=[q.inverted()@(obj.matrix_world@Vector(p)) for obj in bodies for p in obj.bound_box]
lo,hi=[Vector([fn(p[i] for p in pts) for i in range(3)]) for fn in (min,max)]
center=q@((lo+hi)/2)
w,h,z=hi-lo
if VIEW=='Detail':
    center=Vector((304.,172.,15.))
    w,h=233.,153.
if VIEW=='Use':
    center=Vector((115.,-90.,60.))
    w,h=727.,536.
eye.location=center+2300.*d
camera.clip_end=10000.
camera.ortho_scale=w*1.077
scene.render.resolution_x=WIDTH
scene.render.resolution_y=2*round(WIDTH*h/w/2)
scene.render.resolution_percentage=100
scene.render.filepath=str(OUT)

level=-1.7 if VIEW in ('Closed','Packed','Split','Lower','Exploded') else -.1
bpy.ops.mesh.primitive_plane_add(size=30000.,location=(0.,0.,level))
floor=bpy.context.object
floor.data.materials.append(material('D8DEDF','studio base'))


def light(label,delta,power,radius,colour):
    a=bpy.data.lights.new(label,'AREA')
    a.energy=power
    a.shape='DISK'
    a.size=radius
    a.color=colour
    o=bpy.data.objects.new(label,a)
    scene.collection.objects.link(o)
    o.location=center+Vector(delta)
    o.rotation_euler=(center-o.location).to_track_quat('-Z','Y').to_euler()


scale=1.45 if VIEW=='Deployed' else 1.
light('Key',(-370.*scale,-520.*scale,830.*scale),9.e6*scale**2,560.*scale,(1.,.95,.87))
light('Fill',(430.*scale,-200.*scale,570.*scale),3.55e6*scale**2,615.*scale,(.86,.92,1.))
light('Rim',(165.*scale,640.*scale,625.*scale),6.e6*scale**2,490.*scale,(1.,.98,.92))
bpy.ops.render.render(write_still=True)
