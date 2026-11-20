import sys; sys.path.insert(0,'/home/user/chess_work')
import bpy, math, numpy as np
from mathutils import Vector
import lib_c_sets as S, lib_c_people as CP, lib_c_anim as AN, mocap
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene; coll=sc.collection
AN.render_setup(sc,'still')
S.world(sc,0.7,sun_dir=(0.85,0,2.6),sun_energy=5); R=S.throne_room(coll); S.room_lights(sc,coll)
B=S.bvh_of(R['meshes'])
# precise seat probe
for y in np.arange(12.8,13.7,0.05):
    h=B.ray_cast(Vector((0,y,1.8)),Vector((0,0,-1))); print('SEAT y=%.2f'%y, round(h[0].z,3) if h[0] else None)
for z in np.arange(1.2,2.6,0.2):
    h=B.ray_cast(Vector((0,12.0,z)),Vector((0,1,0))); print('BACK z=%.2f'%z, round(h[0].y,3) if h[0] else None)
for x in np.arange(-0.6,0.61,0.1):
    h=B.ray_cast(Vector((x,13.1,1.8)),Vector((0,0,-1))); print('SEATX x=%.2f'%x, round(h[0].z,3) if h[0] else None)
