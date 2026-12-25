"""Render the FreeCAD envelope mesh in three installed local frames."""
import bpy, json
from pathlib import Path
from mathutils import Vector
D=Path(__file__).resolve().parent
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.engine='CYCLES'
scene.cycles.use_denoising=False;scene.cycles.samples=8;scene.cycles.max_bounces=3
scene.render.resolution_percentage=100;scene.render.resolution_x=1800;scene.render.resolution_y=1050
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
for obj in json.loads((D/'mesh.json').read_text()):
    me=bpy.data.meshes.new(obj['ref']);me.from_pydata(obj['points'],[],obj['faces']);me.update()
    me.materials.append(material(obj['color']))
    o=bpy.data.objects.new(obj['card']+' '+obj['ref'],me);scene.collection.objects.link(o)
    o['group']=obj['group']
    if obj['ref']=='Laminate':continue
    mod=o.modifiers.new('Edge break','BEVEL');mod.width=.09;mod.segments=2
for v,power in [((140,-80,240),650000),((-140,160,180),450000)]:
    bpy.ops.object.light_add(type='AREA',location=v)
    light=bpy.context.object;light.data.energy=power;light.data.size=170
    light.rotation_euler=(Vector((20,90,55))-Vector(v)).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add()
cam=bpy.context.object;scene.camera=cam;cam.data.type='ORTHO'
for g,center,vec,scale in [('Source1',(43,106,59),(1,-1,.83),258),('Head',(-31,84,11),(.8,-.24,1),101),('Tail',(8,66,51),(1,-.3,.32),116)]:
    for o in scene.objects:
        if o.type=='MESH':o.hide_render=o['group']!=g
    cam.location=Vector(center)+Vector(vec)*360
    cam.rotation_euler=(-Vector(vec)).to_track_quat('-Z','Y').to_euler()
    cam.data.ortho_scale=scale
    scene.render.filepath=str(D/(g+'.png'))
    bpy.ops.render.render(write_still=True)
