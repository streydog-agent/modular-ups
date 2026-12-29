"""Offline orthographic illustrations from the indexed FreeCAD bodies."""
import gzip,hashlib,json,sys
from functools import lru_cache
from pathlib import Path
from math import radians
import bpy
import numpy as np
from mathutils import Matrix,Vector


HOME=Path(__file__).resolve().parent
ARGS=sys.argv[sys.argv.index('--')+1:]
STAGE=Path(ARGS[0])
# camera direction toward observer, centre, transverse span, pixel width and height
VIEWS={
 'Assembly':((.90,-1.16,.93),(68,101,42),282,1750,1350),
 'Inside':((-.86,-1.04,1.42),(60,100,43),268,1760,1470),
 'Insertion':((.83,-1.25,.52),(64,101,11),240,1440,1650),
 'Service':((.79,-1.36,.68),(50,4,49),164,1620,1150),
 'Cap':((1.,-.38,.72),(149.27,136.04,82.11),158,1660,1040),
 'Front':((.4,-1.,.22),(63,16,45),154,1460,1060),
 'Rear':((-.3,1.,.32),(63,188,43),171,1460,1060),
 'Carrier':((.65,-.72,.91),(61,102,30),254,1580,1300),
 'Pressure':((-.52,1.,.42),(106,106,39),94,1540,1200),
 'Key':((.95,.60,.92),(11.39,146.47,71.39),65,1460,1120),
 'Boot':((-.48,-.69,.90),(43,89,87),117,1450,1030),
}
STILL={'Tray','Spreader','WallBond','FloorBond','HotFilm','FloorFilm','Pad1Seat',
       'Pad2Seat','Pad1Bar','Pad2Bar','Pad1Film','Pad2Film','Doubler'}
CLOSING={r.split(',')[0] for r in (HOME/'Approaches.csv').read_text().splitlines()[1:]}
assert len(CLOSING)==31
I=Matrix.Identity(4)


def move(x=0,y=0,z=0):
    return Matrix.Translation((x,y,z))


def position(view,unit,key,parent,role):
    if view=='Key':
        if unit!='Cap':return
        if key.startswith(('Cover','Body','Skin','Nut','Cam','Signal')):return
        return I
    if view=='Cap':
        if unit=='Cap':return move(154)
        if unit=='Keylock':return move(140,0,23)
        if unit=='Station' and parent=='Rail_B':return I
        return
    if view=='Boot':
        if unit=='Plug':return move(34,0,97) @ Matrix.Rotation(radians(15.),4,'Y')
        if unit=='Station' and (parent=='Dock' or key=='Lid'):return I
        return
    if view=='Pressure':
        if unit=='Power' and key=='C502':return I
        if unit=='Station' and key.startswith(('C502','TS9413','TS9414','SenseBolt','CanSide')):return I
        return
    if view=='Carrier':
        if unit=='Power':return I
        if unit=='Station' and (key in STILL or parent in ('Supports','Heat') or
                                key.startswith(('Comb','Fan','B1401','R414','R415','R503','R504','TS'))):return I
        return
    if view=='Insertion':
        if unit=='Station' and key in STILL:return move(0,0,-76.)
        if key in CLOSING:return
        if unit in ('Station','Harness','Control','Power','Pilot','VacantRole','Disengaged'):return I
        return
    if view=='Inside':
        if unit=='Station' and parent in ('Roof','Rail_A','Rail_B','Stop','Dashboard','Dock'):return
        if unit in ('Station','Harness','Control','Power'):return I
        return
    if unit in ('Cap','Keylock'):return move(126.)
    if unit not in ('Station','Harness','Control','Power','Member','EndRole','Disengaged',
                    'InletGuard','Aguard','Aguardlock','Aguardrear'):return
    if view=='Service':
        if role in ('door','captive'):
            return (move(0,1.7,58.6) @ Matrix.Rotation(radians(162.50),4,'X') @
                    move(0,-1.7-(3.85 if role=='captive' else 0.),-58.60))
        if role=='pull501':return move(0,-69.,0)
    return I


def linear(pair):
    v=int(pair,16)/255.
    return v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4


@lru_cache(None)
def paint(rgb,material):
    m=bpy.data.materials.new(rgb+' / '+material)
    m.use_nodes=True
    s=m.node_tree.nodes.get('Principled BSDF')
    s.inputs['Base Color'].default_value=tuple(linear(rgb[i:i+2]) for i in (0,2,4))+(1.,)
    metal=any(k in material.lower() for k in ('steel','ss','17-4','5052','6061','brass','copper','nickel','tin'))
    s.inputs['Metallic'].default_value=.54 if metal else .01
    s.inputs['Roughness'].default_value=.42 if metal else .46
    return m


def meshes():
    # Combine PCB children that move together and share a material. All
    # remaining mechanical children retain their original instance names.
    shapes={}
    cap_count=0
    with gzip.open(STAGE/'meshes.gz','rb') as f:
        assert f.readline().decode().strip()==hashlib.sha256((HOME/'Station.FCStd').read_bytes()).hexdigest()
        while line:=f.readline():
            unit,key,group,role,rgb,stock,n,m=json.loads(line)
            points=np.frombuffer(f.read(n*12),'<f4').reshape((n,3))
            tris=np.frombuffer(f.read(m*12),'<i4').reshape((m,3))
            if unit=='Budget':continue
            # Jacket cues in the cap view follow Harness/Blanks.csv.
            if unit=='Cap' and key in ('END_H','END_L','END_Y','END_Z'):
                rgb='E47715' if key in ('END_H','END_Y') else '2268AF'
            # Isolate the seven C502 bodies for the reaction-path detail.
            if (unit=='Power' and rgb=='CCCCE6' and points[:,0].min()>91 and points[:,0].max()<116
                    and points[:,1].min()>95 and points[:,1].max()<105):
                key='C502'
                cap_count+=1
            elif unit in ('Power','Control','Harness'):
                key=group=unit
            slot=shapes.setdefault((unit,key,group,role,rgb,stock),[0,[],[]])
            slot[1].append(points)
            slot[2].append(tris+slot[0])
            slot[0]+=n
    assert cap_count==7,cap_count
    result=[]
    for tag,(n,ps,ts) in shapes.items():
        name=tag[0]+' / '+tag[1]
        s=bpy.data.meshes.new(name)
        pts=np.concatenate(ps)
        triangles=np.concatenate(ts)
        s.vertices.add(n)
        s.vertices.foreach_set('co',pts.ravel())
        s.loops.add(3*len(triangles))
        s.loops.foreach_set('vertex_index',triangles.ravel())
        s.polygons.add(len(triangles))
        s.polygons.foreach_set('loop_start',np.arange(0,3*len(triangles),3,dtype=np.int32))
        s.update(calc_edges=True)
        s.set_sharp_from_angle(angle=radians(24.))
        s.materials.append(paint(*tag[4:]))
        o=bpy.data.objects.new(name,s)
        scene.collection.objects.link(o)
        result.append((tag[:4],o))
    return result


bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.engine='CYCLES'
scene.cycles.device='CPU'
scene.cycles.samples=11
scene.cycles.max_bounces=5
scene.cycles.diffuse_bounces=3
scene.cycles.glossy_bounces=3
scene.cycles.use_denoising=False
scene.use_nodes=True
t=scene.node_tree
t.nodes.clear()
layers=t.nodes.new('CompositorNodeRLayers')
denoise=t.nodes.new('CompositorNodeBilateralblur')
denoise.iterations=1
denoise.sigma_color=.106
denoise.sigma_space=1.6
for inp in denoise.inputs:t.links.new(layers.outputs['Image'],inp)
output=t.nodes.new('CompositorNodeComposite')
t.links.new(denoise.outputs[0],output.inputs['Image'])
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_mode='RGB'
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - Medium High Contrast'
scene.view_settings.exposure=.16
scene.world=bpy.data.worlds.new('Bench')
scene.world.use_nodes=True
env=scene.world.node_tree.nodes['Background']
env.inputs['Color'].default_value=(.85,.92,1.,1.)
env.inputs['Strength'].default_value=.60
cam=bpy.data.cameras.new('Orthographic')
eye=bpy.data.objects.new('Eye',cam)
scene.collection.objects.link(eye)
scene.camera=eye
cam.type='ORTHO'
cam.clip_end=10000.
bpy.ops.mesh.primitive_plane_add(size=20000.)
floor=bpy.context.object
floor.data.materials.append(paint('DCE7EB','Mat'))
lights=[]
for name,offset,energy,size,colour in [
        ('Diffuser',(-260.,-420.,625.),6.e6,480.,(1.,.95,.91)),
        ('Fill',(450.,-225.,444.),3.5e6,500.,(.87,.94,1.)),
        ('Edge',(105.,450.,390.),3.9e6,470.,(1.,.97,.92))]:
    light=bpy.data.lights.new(name,'AREA')
    light.energy=energy
    light.shape='DISK'
    light.size=size
    light.color=colour
    obj=bpy.data.objects.new(name,light)
    scene.collection.objects.link(obj)
    lights.append((obj,Vector(offset)))
models=meshes()
for name in ARGS[1:] or VIEWS.keys():
    direction,centre,span,n,h=VIEWS[name]
    for key,obj in models:
        p=position(name,*key)
        obj.hide_render=p is None
        if p is not None:obj.matrix_world=p
    floor.location.z={'Insertion':-76.,'Key':58.,'Cap':52.}.get(name,0.)
    c=Vector(centre)
    d=Vector(direction).normalized()
    eye.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler()
    eye.location=c+2100.*d
    cam.ortho_scale=span*max(1.,h/n)
    for lamp,delta in lights:
        lamp.location=c+delta
        lamp.rotation_euler=(-delta).to_track_quat('-Z','Y').to_euler()
    scene.render.resolution_x=n
    scene.render.resolution_y=h
    scene.render.filepath=str(STAGE/(name+'.png'))
    bpy.ops.render.render(write_still=True)
