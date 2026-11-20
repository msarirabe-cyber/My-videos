import sys; sys.path.insert(0,'/home/user/chess_work')
import bpy, math, numpy as np
from mathutils import Vector
import lib_c_sets as S, lib_c_people as CP, lib_c_anim as AN, mocap
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene; coll=sc.collection
AN.render_setup(sc,'preview')
S.world(sc,0.7,sun_dir=(0.85,0,2.6),sun_energy=5); R=S.throne_room(coll); S.room_lights(sc,coll)
k=CP.make_king(coll)
seq=mocap.Sequence(30); seq.add(sys.argv[-2],start=float(sys.argv[-1]),end=float(sys.argv[-1])+0.5,hold=1.0)
res=mocap.apply(k['arm'],seq,start_frame=1,at=(0,13.1),heading=0,floor_z=0.687)
d=AN.seat_on(k['arm'],res,20,1.13,(0,13.12),back_y=13.37)
print('SHIFT',tuple(round(x,3) for x in d)); fs,gap=AN.footstool(k['arm'],coll,20,0.687,CP.brocade('Cushion',(0.35,0.02,0.03),(1,0.75,0.3),60,0.4)); print('GAP',gap)
sc.frame_set(20)
rep=mocap.check(k['arm'],res,obstacles=R['meshes']+R['armrests']+([fs] if fs else []),verbose=False)
print('CHECK',{a:(len(b) if hasattr(b,'__len__') else b) for a,b in rep.items()})
lf=AN.part_points(k['arm'],{'foot'},20); print('FOOTZ',round(lf[:,2].min(),3))
cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam')); coll.objects.link(cam); sc.camera=cam
for n,loc in [('f',(0.6,10.6,1.7)),('s',(2.4,12.6,1.5))]:
    cam.location=loc; cam.rotation_euler=(Vector((0,13.1,1.4))-Vector(loc)).to_track_quat('-Z','Y').to_euler(); cam.data.lens=35
    sc.render.filepath=f'/home/user/chess_work/tk_{n}.png'; bpy.ops.render.render(write_still=True)
