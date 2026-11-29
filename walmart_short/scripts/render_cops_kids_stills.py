import bpy, sys, math
sys.path.insert(0,'/home/user/My-videos/walmart_short/scripts'); import chars, mocap
from mathutils import Vector
SAMPLES=int(sys.argv[-3]); RES=int(sys.argv[-2]); OUT=sys.argv[-1]
LINE=[('teen',0),('teen',1),('teen',2),('teen',3),('girl',0),('girl',1),('girl',2),('girl',3),('kid',0),('kid',1),('kid',2),('kid',3),('kid',4),('kid',5)]
for view,hd in (('front',0),('side',90),('back',180)):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    x=0
    for n,v in LINE:
        r={'idiot':lambda v:chars.make_idiot(),'copman':chars.make_cop_man,'teen':chars.make_cop_teen,'girl':chars.make_cop_girl,'kid':chars.make_kid}[n](v)
        seq=mocap.Sequence(fps=30); seq.add('idle',end=3.0)
        mocap.apply(r[1],seq,at=(0,0),heading=0)
        from mathutils import Matrix
        r[0].matrix_world=Matrix.Translation((x,0,0))@Matrix.Rotation(math.radians(hd),4,'Z')@r[0].matrix_world
        bpy.context.view_layer.update()
        x+= 0.62 if n=='kid' else 0.78
    scn=bpy.context.scene; scn.frame_set(45)
    scn.render.engine='CYCLES'; scn.cycles.device='CPU'; scn.cycles.samples=SAMPLES; scn.cycles.use_denoising=True
    scn.render.resolution_x=RES; scn.render.resolution_y=int(RES*0.26); scn.render.film_transparent=False
    scn.view_settings.view_transform='AgX'
    w=bpy.data.worlds.new('w'); scn.world=w; w.use_nodes=True
    w.node_tree.nodes['Background'].inputs[0].default_value=(0.8,0.85,0.95,1); w.node_tree.nodes['Background'].inputs[1].default_value=0.8
    bpy.ops.object.light_add(type='SUN',rotation=(math.radians(50),0,math.radians(-25))); bpy.context.object.data.energy=3.5
    bpy.ops.object.light_add(type='AREA',location=(x/2,4,3)); L=bpy.context.object; L.data.energy=1500; L.data.size=8
    L.rotation_euler=(Vector((x/2,0,1))-L.location).to_track_quat('-Z','Y').to_euler()
    bpy.ops.mesh.primitive_plane_add(size=80); fl=bpy.context.object
    m=bpy.data.materials.new('fl'); m.use_nodes=True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(0.55,0.55,0.53,1); fl.data.materials.append(m)
    cam=bpy.data.objects.new('C',bpy.data.cameras.new('C')); scn.collection.objects.link(cam); scn.camera=cam
    cx=(x-0.7)/2; cam.data.lens=50
    cam.location=(cx,-15.5,1.1); cam.rotation_euler=(math.radians(90),0,0)
    scn.render.filepath=f'{OUT}_{view}.png'; bpy.ops.render.render(write_still=True)
