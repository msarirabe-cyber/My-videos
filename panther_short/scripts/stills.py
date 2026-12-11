"""Checkpoint stills.  python stills.py -- OUTDIR"""
import bpy, sys, os, time, math
sys.path.insert(0, '/home/user/My-videos/panther_short/scripts')
import pt_scene as PS, sg_set as SG
from mathutils import Vector
OUT = sys.argv[sys.argv.index('--') + 1]; os.makedirs(OUT, exist_ok=True)
t0 = time.time(); S = PS.build(540, 960, 24); print('BUILD s', round(time.time() - t0))
sc, cam, arm, ms = S['sc'], S['cam'], S['arm'], S['ms']
print('FACEKEYS', S['face_keys'])
print('MESHES', [o.name for o in ms])
for f in range(1, PS.LAST + 1, 24):
    sc.frame_set(f); h = arm.matrix_world @ arm.pose.bones['CC_Base_Hip'].head
    p0 = S['pans'][0]['arm']; ph = p0.matrix_world @ p0.pose.bones['Bip001 Head'].head
    print('TRAJ', f, round((f - 1) / 24, 2), [round(x, 2) for x in h], 'P0head', [round(x, 2) for x in ph])
def shot(name, f, loc, tgt, lens):
    sc.frame_set(f); SG.aim(cam, loc, tgt, lens); sc.render.filepath = f'{OUT}/{name}.png'
    t = time.time(); bpy.ops.render.render(write_still=True); print('RENDER', name, round(time.time() - t, 1))
def head(f):
    sc.frame_set(f); return arm.matrix_world @ arm.pose.bones['CC_Base_Head'].head
h = head(30)
shot('01_jake_face_scared', 30, h + Vector((0.25, 1.0, 0.05)), h + Vector((0, 0, 0.05)), 45)
h = head(PS.fr(7.6)); shot('02_jake_yell', PS.fr(7.6), h + Vector((0.6, 2.6, -0.4)), h + Vector((0, 0, -0.5)), 35)
h = head(PS.fr(6.4)); shot('03_jake_arms_wide', PS.fr(6.4), h + Vector((-0.5, 3.2, -0.3)), h + Vector((0, 0, -0.6)), 30)
shot('04_topdown_ring', 30, (0.3, 0.2, 11), (0, 0.5, 0), 28)
shot('05_panther_close', 30, (-0.9, 1.6, 0.8), (0, 3.2, 0.6), 35)
shot('06_jake_back_side', 30, (2.6, -1.8, 1.4), (0, 0.6, 0.9), 30)
shot('07_zoo_reveal', PS.fr(19), (0.5, -13.5, 5.5), (0, -2.0, 0.5), 26)
shot('08_visitors', PS.fr(19), (0.0, -2.5, 1.6), (0, -7.0, 1.3), 30)
os._exit(0)
