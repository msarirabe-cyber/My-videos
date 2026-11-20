import sys; sys.path.insert(0,'/home/user/chess_work'); sys.path.insert(0,'/home/user/My-videos/mocap')
import bpy, mocap, numpy as np
import lib_c_people as CP, lib_c_anim as AN
bpy.ops.wm.read_factory_settings(use_empty=True)
coll=bpy.context.scene.collection
for hd in (0,180,130):
    inv=CP.make_inventor(coll,name=f'Inv{hd}')
    seq=mocap.Sequence(30); seq.add('idle_still',start=0.5,end=3.5)
    r=mocap.apply(inv['arm'],seq,start_frame=1,at=(0,5.85),heading=hd,floor_z=0.15)
    bpy.context.scene.frame_set(30)
    p=AN.part_points(inv['arm'],{'hips','torso','head'},30)
    print('HD',hd,'hips',r.hips[29].round(2),'mesh',p.mean(0).round(2), 'top',tuple(round(x,2) for x in AN.top_of(inv['arm']).location))
