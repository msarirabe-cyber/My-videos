import sys, os; sys.path.insert(0,'/home/user/chess_work'); sys.path.insert(0,'/home/user/My-videos/mocap')
import bpy, math
from mathutils import Vector
import lib_c_people as CP, lib_char as C, mocap
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene; coll=sc.collection
chars=[CP.make_inventor(coll), CP.make_king(coll)]+[CP.make_servant(coll,k) for k in range(3)]
for i,ch in enumerate(chars):
    arm=ch['arm']
    seq=mocap.Sequence(30); seq.add('idle_still',start=0.5,end=3.0)
    res=mocap.apply(arm,seq,start_frame=1,at=((i-2)*1.0,0),heading=0)
    CP.blink_track(ch,1,80,seed=i)
sc.frame_set(int(sys.argv[-1]) if sys.argv[-1].isdigit() else 30)
fl=bpy.data.meshes.new('fl'); import bmesh; bm=bmesh.new(); bmesh.ops.create_grid(bm,x_segments=1,y_segments=1,size=20); bm.to_mesh(fl)
fo=bpy.data.objects.new('floor',fl); coll.objects.link(fo); fo.data.materials.append(CP.P.mat('fl',(0.8,0.75,0.65),0.5))
sc.render.engine='CYCLES'; sc.cycles.samples=32; sc.cycles.use_denoising=True
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(0.9,0.8,0.65,1); w.node_tree.nodes['Background'].inputs[1].default_value=0.6
sun=bpy.data.objects.new('sun',bpy.data.lights.new('sun','SUN')); coll.objects.link(sun); sun.rotation_euler=(0.9,0,-0.5); sun.data.energy=4; sun.data.color=(1,0.9,0.75)
cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam')); coll.objects.link(cam); sc.camera=cam
sc.view_settings.view_transform='AgX'
def shot(loc,tgt,lens,res,fn):
    cam.location=loc; cam.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); cam.data.lens=lens
    sc.render.resolution_x,sc.render.resolution_y=res; sc.render.filepath=fn; bpy.ops.render.render(write_still=True)
shot((0,-7.5,1.3),(0,0,0.95),45,(1280,640),'/home/user/chess_work/tc_all.png')
for i,ch in enumerate(chars[:2]):
    x=(i-2)*1.0; shot((x+0.25,-1.1,1.7),(x,0,1.62),70,(480,480),f'/home/user/chess_work/tc_head{i}.png')
sc.frame_set(1+ [k for k in range(1,80)][0])
