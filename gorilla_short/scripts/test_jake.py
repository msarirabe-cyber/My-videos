"""quick check of Jake's mocap: trajectory + small renders at key times.  python test_jake.py -- OUTDIR"""
import bpy, sys, os, time
sys.path.insert(0, '/home/user/My-videos/gorilla_short/scripts')
import g_scene as GS, sg_set as SG
from mathutils import Vector
OUT = sys.argv[sys.argv.index('--') + 1]; os.makedirs(OUT, exist_ok=True)
t0 = time.time(); S = GS.build(270, 480, 8, light=True, gorilla=False); print('BUILD s', round(time.time() - t0))
sc, cam, arm, ms = S['sc'], S['cam'], S['arm'], S['ms']
print('FACEKEYS', S['face_keys'])
pb = arm.pose.bones
for f in range(1, GS.LAST + 1, 6):
    sc.frame_set(f); h = arm.matrix_world @ pb['CC_Base_Hip'].head; hd = arm.matrix_world @ pb['CC_Base_Head'].head
    l = arm.matrix_world @ pb['CC_Base_L_Thigh'].head; r = arm.matrix_world @ pb['CC_Base_R_Thigh'].head
    fwd = (l - r).cross(Vector((0, 0, 1))); fwd.z = 0; fwd.normalize()
    rh = arm.matrix_world @ pb['CC_Base_R_Hand'].head
    print(f'TRAJ t={(f-1)/24:5.2f} hip=({h.x:5.2f},{h.y:5.2f},{h.z:4.2f}) headz={hd.z:4.2f} fwd=({fwd.x:4.1f},{fwd.y:4.1f}) Rhandz={rh.z:4.2f}')
lo, hi = SG.bounds([o for o in ms if not o.hide_render]); print('HEIGHT', round(hi.z - lo.z, 3))
for t in (0.5, 1.2, 1.9, 2.6, 3.6, 5.0, 7.5, 10.0, 11.6, 12.4, 13.2, 14.5):
    f = GS.fr(t); sc.frame_set(f); hd = arm.matrix_world @ pb['CC_Base_Hip'].head
    SG.aim(cam, hd + Vector((1.2, -3.6, 0.4)), hd + Vector((0, 0, 0)), 30)
    sc.render.filepath = f'{OUT}/t{t:05.2f}.png'; bpy.ops.render.render(write_still=True)
os._exit(0)
