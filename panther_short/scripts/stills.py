"""Checkpoint stills.  python stills.py -- OUTDIR"""
import bpy, sys, os, time, math
sys.path.insert(0, '/home/user/My-videos/panther_short/scripts')
import pt_scene as PS, sg_set as SG
from mathutils import Vector
OUT = sys.argv[sys.argv.index('--') + 1]; os.makedirs(OUT, exist_ok=True)
t0 = time.time(); S = PS.build(540, 960, 12); print('BUILD s', round(time.time() - t0))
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
lo, hi = SG.bounds([o for o in ms if not o.hide_render]); sc.frame_set(1); print('HEIGHT jake', round(hi.z - lo.z, 3))
for v in S['vis']:
    lo, hi = SG.bounds([o for o in v['ms'] if not o.hide_render]); print('HEIGHT', v['arm'].name, round(hi.z - lo.z, 3))
h = head(30); shot('01_face_scared', 30, h + Vector((-0.12, -0.9, 0.03)), h + Vector((0, 0, 0.03)), 50)
h = head(PS.fr(7.8)); shot('02_face_yell', PS.fr(7.8), h + Vector((-0.12, -0.9, 0.0)), h + Vector((0, 0, 0.03)), 50)
h = head(PS.fr(11.3)); shot('03_face_stare', PS.fr(11.3), h + Vector((-0.12, -0.9, 0.03)), h + Vector((0, 0, 0.03)), 50)
h = head(PS.fr(6.4)); shot('04_arms_wide', PS.fr(6.4), h + Vector((-0.4, -3.6, -0.5)), h + Vector((0, 0, -0.65)), 30)
h = head(PS.fr(5.3)); shot('05_arms_up_back', PS.fr(5.3), h + Vector((1.6, 3.0, 0.3)), h + Vector((0, 0, -0.5)), 30)
shot('06_topdown_ring', 30, (0.3, -0.8, 10), (0, -1.0, 0), 24)
h = head(40); shot('07_panther_close', 40, h + Vector((0.5, -0.3, -0.6)), Vector((0, -3.2, 0.55)), 35)
shot('08_jake_side', PS.fr(2.0), (-3.6, -0.6, 1.3), (0, -1.0, 0.9), 30)
shot('09_zoo_reveal', PS.fr(19), (0.4, -16.5, 6.0), (0, -1.5, 0.5), 26)
shot('10_visitors_front', PS.fr(19), (0.3, -7.5, 1.6), (0, -11.8, 1.2), 30)
shot('11_visitors_back', PS.fr(19), (1.0, -15.5, 1.7), (0, -10.0, 1.2), 32)
os._exit(0)
