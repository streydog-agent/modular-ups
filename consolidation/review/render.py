"""Render the FreeCAD envelope mesh of each revised PCB."""
import bpy, json
from pathlib import Path
from mathutils import Vector
D=Path(__file__).resolve().parent
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.engine='CYCLES'
scene.cycles.use_denoising=False;scene.cycles.samples=12;scene.cycles.max_bounces=3
scene.render.resolution_percentage=100;scene.render.resolution_x=1450;scene.render.resolution_y=1320
scene.world=bpy.data.worlds.new('Studio');scene.world.use_nodes=True
scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.72,.81,.92,1)
scene.world.node_tree.nodes['Background'].inputs[1].default_value=.75
scene.render.film_transparent=True
colors={}
def material(rgb):
    if rgb in colors:return colors[rgb]
    m=bpy.data.materials.new(rgb);m.use_nodes=True
    node=m.node_tree.nodes['Principled BSDF']
    node.inputs['Base Color'].default_value=[(int(rgb[i:i+2],16)/255.)**2.2 for i in (0,2,4)]+[1]
    node.inputs['Metallic'].default_value=.42 if rgb in ('D5A354','93A9AC') else .04
    colors[rgb]=m
    return m
for obj in sum([json.loads((D.parent/f/'mesh.json').read_text()) for f in ['mechanical','tail']],[]):
    me=bpy.data.meshes.new(obj['ref']);me.from_pydata(obj['points'],[],obj['faces']);me.update()
    me.materials.append(material(obj['color']))
    o=bpy.data.objects.new(obj['card']+' '+obj['ref'],me);scene.collection.objects.link(o)
    o['group']=obj['group'];o['card']=obj['card'];o['ref']=obj['ref']
    if obj.get('kind') in ('lands','laminate','lead','link','cover','mark','bond','pair','stub') or obj['ref']=='Laminate':continue
    mod=o.modifiers.new('Edge break','BEVEL');mod.width=.09;mod.segments=2
for v,power in [((140,-80,240),510000),((190,90,-160),410000),((-140,160,180),450000)]:
    bpy.ops.object.light_add(type='AREA',location=v)
    light=bpy.context.object;light.data.energy=power;light.data.size=170
    light.rotation_euler=(Vector((20,90,55))-Vector(v)).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add()
cam=bpy.context.object;scene.camera=cam;cam.data.type='ORTHO'
for g,center,vec,scale,cards in [
    ('Source1',(43,95,55),(1,-.75,.63),185,['Power','Control','Supports','Harness']),
    ('Power',(43,133,86),(.35,-.78,-1.35),99,['Power']),
    ('Reservoir',(42,139,85),(.72,-.45,-1.4),92,['Power','Supports']),
    ('Driver',(34,119,88),(-.28,-.6,-1.45),32,['Power']),
    ('Control',(43,78,13),(.8,-.4,-1.25),139,['Control']),
    ('ControlRear',(43,78,16),(.18,-.54,1.38),139,['Control']),
    ('Tail',(8,46,52),(1,-.35,.48),83,['Tail','Supports'])]:
    for o in scene.objects:
        if o.type=='MESH':o.hide_render=o['group']!=('Source1' if g!='Tail' else g) or o['card'] not in cards
    if g=='Reservoir':
        for o in scene.objects:
            if o.type=='MESH' and o['card']=='Supports' and not o['ref'].startswith('C502'):
                o.hide_render=True
    cam.location=Vector(center)+Vector(vec)*360
    cam.rotation_euler=(-Vector(vec)).to_track_quat('-Z','Y').to_euler()
    cam.data.ortho_scale=scale
    scene.render.filepath=str(D/(g+'.png'))
    bpy.ops.render.render(write_still=True)
