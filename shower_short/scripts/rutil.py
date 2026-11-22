import bpy, math, numpy as np
from mathutils import Vector, Matrix
def setup(res=(480,640), samples=16):
    s=bpy.context.scene
    s.render.engine='CYCLES'; s.cycles.device='CPU'; s.cycles.samples=samples
    s.cycles.use_denoising=True; s.cycles.max_bounces=4
    s.render.resolution_x,s.render.resolution_y=res; s.render.resolution_percentage=100
    s.render.fps=30; s.render.use_motion_blur=False
    s.view_settings.view_transform='Standard'
    if not s.world: s.world=bpy.data.worlds.new("W")
    s.world.use_nodes=True
    s.world.node_tree.nodes['Background'].inputs[0].default_value=(0.75,0.8,0.9,1)
    s.world.node_tree.nodes['Background'].inputs[1].default_value=0.8
    return s
def sun(rot=(50,0,30), strength=3):
    d=bpy.data.lights.new("sun",'SUN'); d.energy=strength; d.angle=0.2
    o=bpy.data.objects.new("sun",d); bpy.context.scene.collection.objects.link(o)
    o.rotation_euler=[math.radians(a) for a in rot]; return o
def cam(loc, target, lens=50, name="cam"):
    c=bpy.data.cameras.new(name); c.lens=lens
    o=bpy.data.objects.new(name,c); bpy.context.scene.collection.objects.link(o)
    look(o,loc,target); bpy.context.scene.camera=o; return o
def look(o,loc,target):
    o.location=loc
    d=Vector(target)-Vector(loc)
    o.rotation_euler=d.to_track_quat('-Z','Y').to_euler()
def render(path, frame=None):
    s=bpy.context.scene
    if frame is not None: s.frame_set(frame)
    s.render.filepath=path; s.render.image_settings.file_format='PNG'
    bpy.ops.render.render(write_still=True)
def ground(size=40, color=(0.5,0.5,0.5)):
    bpy.ops.mesh.primitive_plane_add(size=size); o=bpy.context.object
    m=bpy.data.materials.new("gr"); m.use_nodes=True
    m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(*color,1)
    o.data.materials.append(m); return o
def bounds(objs):
    dg=bpy.context.evaluated_depsgraph_get(); pts=[]
    for o in objs:
        e=o.evaluated_get(dg); me=e.to_mesh()
        co=np.empty(len(me.vertices)*3); me.vertices.foreach_get('co',co)
        mw=np.array(e.matrix_world); pts.append(co.reshape(-1,3)@mw[:3,:3].T+mw[:3,3]); e.to_mesh_clear()
    p=np.concatenate(pts); return p.min(0),p.max(0)
