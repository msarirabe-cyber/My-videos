import sys; sys.path.insert(0,'/home/user/chess_work'); sys.path.insert(0,'/home/user/My-videos/mocap')
import bpy, mocap
from mathutils import Vector
import lib_c_people as CP
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene; coll=sc.collection
sa=CP.make_inventor(coll)
seq=mocap.Sequence(30); seq.add('idle_still',start=0.5,end=3.0)
mocap.apply(sa['arm'],seq,start_frame=1,at=(0,0),heading=0); sc.frame_set(30)
cols=[(1,0,0),(0,1,0),(0,0,1),(1,1,0),(1,0,1),(0,1,1),(1,.5,0),(.5,0,1),(0,.5,.2),(.3,.3,.3),(1,1,1)]
i=0
for o in bpy.data.objects:
    if o.type=='MESH' and o.visible_get():
        o.data.materials.clear(); o.data.materials.append(CP.P.mat('d'+o.name,cols[i%len(cols)],0.5)); print('COL',o.name,cols[i%len(cols)]); i+=1
sc.render.engine='CYCLES'; sc.cycles.samples=8; w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[1].default_value=3
cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam')); coll.objects.link(cam); sc.camera=cam
cam.location=(0.2,-1.6,1.0); cam.rotation_euler=(Vector((0,0,1.1))-cam.location).to_track_quat('-Z','Y').to_euler(); cam.data.lens=50
sc.render.resolution_x=400; sc.render.resolution_y=600; sc.render.filepath='/home/user/chess_work/dbg_inv.png'; bpy.ops.render.render(write_still=True)
