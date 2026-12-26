"""CAD-based views only. Use with Blender 4.3 headless Cycles."""
from pathlib import Path
import bpy, numpy as np, json,sys
from mathutils import Vector
scratch=sys.argv[sys.argv.index('--')+1]
HERE=Path(__file__).resolve().parent
def rgba(c):
    return tuple(((int(c[i:i+2],16)/255+.055)/1.055)**2.4 for i in [0,2,4])+(1,)
def select(job,u,g,k):
    if job=='Base':return True
    shell=g in ('case','Structure','Base','Frame','Cooler','Fan','Panel','Lid','Shutter','Dock')
    if job=='Stow':
        if g in ('transit','local','matched','key','separation'):return True
        if g=='tote':return k!='Tote closure'
        return (u=='Harness3' or (u=='Inverter' and 171<=int(k[1:])<230))
    if job=='Loose':return g in ('transit','local','matched','separation','key')
    if job=='Row':
        if u.startswith('Harness'):return False
        if u=='Head' and g in ('Frame','Lid','Panel','Shutter'):return False
        if u.startswith('Source') and g in ('Panel','Frame','Cooler','Fan'):return False
        if u=='Inverter' and k.startswith('K') and k[1:].isdigit() and int(k[1:])>=230:return False
        return True
    if job=='Key':return g=='key'
    if job=='Bay':return u=='AC'
    if job=='Jaws':return u=='S1' and (k.endswith('Reserved003') or g=='separation')
def render(job,pose,w,h,direction):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=10
    s.cycles.max_bounces=3;s.cycles.diffuse_bounces=1;s.cycles.use_denoising=False
    s.render.resolution_percentage=100;s.render.resolution_x=w;s.render.resolution_y=h
    s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
    s.world=bpy.data.worlds.new('Neutral');s.world.use_nodes=True
    s.world.node_tree.nodes['Background'].inputs[0].default_value=(.83,.87,.88,1)
    s.world.node_tree.nodes['Background'].inputs[1].default_value=.65
    s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
    materials={}
    def mat(c):
        if c not in materials:
            m=bpy.data.materials.new(c);m.use_nodes=True
            node=m.node_tree.nodes['Principled BSDF']
            node.inputs['Base Color'].default_value=rgba(c)
            node.inputs['Roughness'].default_value=.48
            materials[c]=m
        return materials[c]
    direction=Vector(direction).normalized()
    r=(-direction).to_track_quat('-Z','Y')
    proj=np.array(r.inverted().to_matrix()).T
    lo=np.full(3,np.inf);hi=-lo;floor=np.inf
    with open(Path(scratch)/(pose+'.tri'),'rb') as f:
        while line:=f.readline():
            u,g,k,c,n,m=json.loads(line)
            if not select(job,u,g,k):
                f.seek((n+m)*12,1);continue
            v=np.frombuffer(f.read(12*n),np.float32).reshape((-1,3)).copy()
            if job=='Key':
                if k.startswith('M3501'):v[:,0]-=14
                if k.startswith('B03'):v[:,0]-=23
                if k.startswith('S900'):v[:,0]-=6
                if k.startswith('B01'):v[:,0]+=4
            if job=='Bay' and k=='Meter substrate reserve':v[:,2]+=9
            elif job=='Bay' and v[:,2].min()>64:v[:,2]+=9
            if job=='Jaws' and v[:,0].min()>=25:v[:,0]+=6
            v=v*.01;floor=min(floor,v[:,2].min())
            low=v@proj;lo=np.minimum(lo,low.min(axis=0));hi=np.maximum(hi,low.max(axis=0))
            tri=np.frombuffer(f.read(m*12),np.uint32)
            mesh=bpy.data.meshes.new(k)
            mesh.vertices.add(n);mesh.vertices.foreach_set('co',v.ravel())
            mesh.loops.add(3*m);mesh.loops.foreach_set('vertex_index',tri)
            mesh.polygons.add(m);mesh.polygons.foreach_set('loop_start',np.arange(m,dtype=np.int32)*3)
            mesh.update()
            obj=bpy.data.objects.new(k,mesh);s.collection.objects.link(obj);obj.data.materials.append(mat(c))
            if m==12:
                b=obj.modifiers.new('Presentation edge','BEVEL')
                b.width=.0015;b.segments=2
    centre=r@Vector((lo+hi)*.5)
    span=max(hi[0]-lo[0],(hi[1]-lo[1])*w/h)
    bpy.ops.object.camera_add(location=centre+direction*32)
    cam=bpy.context.object;cam.rotation_euler=r.to_euler();cam.data.type='ORTHO'
    cam.data.ortho_scale=span*1.09;s.camera=cam
    bpy.ops.mesh.primitive_plane_add(size=120,location=(0,0,floor-.025))
    bpy.context.object.data.materials.append(mat('D8E6E6'))
    for xyz,power in [((-3,-4,6),830),((4,-2,4),420),((.5,5,4),530)]:
        fac=span/5
        bpy.ops.object.light_add(type='AREA',location=centre+Vector(xyz)*fac)
        light=bpy.context.object;light.data.energy=power*fac*fac;light.data.size=4*fac
        light.rotation_euler=(centre-light.location).to_track_quat('-Z','Y').to_euler()
    s.render.filepath=str(HERE/'views'/(job+'.png'))
    bpy.ops.render.render(write_still=True)
for args in [('Base','Base',1400,700,(-.4,-1,1.25)),('Key','Deployed',980,700,(-1,-.85,.67)),('Bay','Deployed',980,700,(-1,-.68,.8)),
             ('Jaws','Deployed',850,700,(1,-1.1,.68)),('Stow','Packed',1300,920,(-.4,-1,1.65)),
             ('Loose','Packed',1300,920,(-.4,-1,1.25)),('Row','Deployed',1680,700,(-.4,-1,.85))]:
    if len(sys.argv)==sys.argv.index('--')+2 or args[0] in sys.argv[sys.argv.index('--')+2:]:render(*args)
