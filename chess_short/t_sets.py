import sys; sys.path.insert(0,'/home/user/chess_work')
import bpy, math
from mathutils import Vector
import lib_c_sets as S
which=sys.argv[-1]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene; coll=sc.collection
sc.render.engine='CYCLES'; sc.cycles.samples=24; sc.cycles.use_denoising=True; sc.view_settings.view_transform='AgX'
cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam')); coll.objects.link(cam); sc.camera=cam; cam.data.clip_end=5000
def shot(loc,tgt,lens,fn,res=(540,960)):
    cam.location=loc; cam.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); cam.data.lens=lens
    sc.render.resolution_x,sc.render.resolution_y=res; sc.render.filepath='/home/user/chess_work/'+fn; bpy.ops.render.render(write_still=True)
if which=='room':
    S.world(sc, 0.6, sun_dir=(0.85,0.0,2.6), sun_energy=5)
    R=S.throne_room(coll); S.room_lights(sc,coll)
    cs=S.chess_set(coll,(0,6.5,0.15),0)
    S.treasure(coll,Vector((2.6,10.8,0.687)))
    S.treasure(coll,Vector((-2.6,10.8,0.687)),seed=5)
    shot((0,-6,2.2),(0,10,1.8),24,'ts_room_a.png')
    shot((3.5,4.0,1.4),(0,12,1.4),28,'ts_room_b.png')
    shot((0.25,5.95,1.15),(0,6.5,0.83),40,'ts_chess.png')
if which=='castle':
    S.world(sc, 0.9, sun_dir=(0.95,0.0,2.3), sun_energy=4.5)
    C=S.castle(coll)
    shot((60,-90,55),(0,0,5),35,'ts_castle_a.png')
    shot((0,-9,1.7),(0,8,5),18,'ts_castle_b.png'); shot((-7,6,1.7),(6,-6,4),18,'ts_castle_c.png')
    shot((0,0,60),(0,0.01,0),30,'ts_castle_top.png')
