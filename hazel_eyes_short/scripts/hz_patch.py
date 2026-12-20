"""hazel_eyes_short - fixes from the every-frame scan, applied to the saved scene (no rebuild of the crowd):
  1. the 18 row people: their lively clips (phone look, shrug) swung arms into the next person 0.8 m away -> re-applied
     with the calm standing idle (the same calm windows as the man), each starting at a different window
  2. the man's head tilted sideways up to 37 deg after the phone (the clip's hold pose) -> Locked Track keeps it level
  3. small hand flips after the tap (frames ~300-400) -> light Gaussian smoothing on his arm and hand curves
usage: python hz_patch.py IN.blend OUT.blend"""
import bpy, sys, os, math
import numpy as np
REPO = '/home/user/My-videos/'
sys.path[:0] = [REPO + 'hazel_eyes_short/scripts', REPO + 'six_million_short/scripts', REPO + 'blue_eyes_short/scripts',
                REPO + 'one_in_a_million_short/scripts', REPO + 'mocap']
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
import mocap, hz_scene as S, om_fix
sc = bpy.context.scene; ob = bpy.data.objects
sc.frame_start, sc.frame_end = 1, S.LAST
man = next(o for o in ob if o.type == 'ARMATURE' and 'LeftHandIndex3' in o.data.bones and 'CC_Base_Head' in o.data.bones)
teen = ob['nose_clip'].parent


def meshes_of(arm):
    return [o for o in sc.objects if o.type == 'MESH' and not o.hide_render and (o.parent is arm or o.find_armature() is arm)]


row = [o for o in sc.objects if o.type == 'ARMATURE' and o not in (man, teen) and meshes_of(o)]
# which row spot each rig stands on (nearest ROW point to its hips at frame 1)
sc.frame_set(1)
for i, arm in enumerate(row):
    pb = next(p for p in arm.pose.bones if p.name.split(':')[-1] == 'Hips')
    hp = arm.matrix_world @ pb.head
    k = min(range(2, 20), key=lambda k_: math.hypot(S.ROW[k_][0] - hp.x, S.ROW[k_][1] - hp.y))
    hd = [8.0, -6.0, 5.0, -9.0][i % 4]
    seq, _ = S.calm_idle(S.END + 0.3, k0=(i * 3) % len(S.CALM))
    res = mocap.apply(arm, seq, start_frame=1, at=S.ROW[k], heading=hd)
    om_fix.dejitter(res, 1.0)
    mocap.fix_floor(arm, res, tol=0.008)
    print('ROW', i, arm.name, 'spot', k, flush=True)
# 2. the man's head level (sideways tilt taken out; looking down at the phone is a nod, not a tilt, so it stays)
hb = man.pose.bones['CC_Base_Head']
up = bpy.data.objects.new('man_up', None); sc.collection.objects.link(up)
up.parent = man; up.location = man.matrix_world.inverted() @ (man.matrix_world @ hb.head + __import__('mathutils').Vector((0, 0, 4.0)))
# (an empty high above his head, carried with his armature object; the rig itself moves by its hips, so key it to follow)
for f in range(1, S.LAST + 1, 4):
    sc.frame_set(f); h = man.matrix_world @ hb.head
    up.matrix_world = __import__('mathutils').Matrix.Translation((h.x, h.y, h.z + 4.0)); up.keyframe_insert('location', frame=f)
c = hb.constraints.new('LOCKED_TRACK'); c.target = up; c.lock_axis = 'LOCK_Z'; c.track_axis = 'TRACK_Y'; c.name = 'level'
c.influence = 0.85
# 3. smooth his arm/hand curves after the tap (Gaussian, sigma 1.6 frames) - fingers untouched
act = man.animation_data.action; n = 0
t = np.arange(-5, 6); w = np.exp(-t ** 2 / (2 * 1.6 ** 2)); w /= w.sum()
for fc in act.fcurves:
    dp = fc.data_path
    if not dp.startswith('pose.bones') or any(k in dp for k in ('Thumb', 'Index', 'Middle', 'Ring', 'Pinky')): continue
    if not any(k in dp for k in ('Hand', 'Forearm', 'Upperarm', 'Clavicle', 'ForeArm', 'Arm')): continue
    kp = fc.keyframe_points
    if len(kp) < 11: continue
    v = np.empty(len(kp) * 2); kp.foreach_get('co', v); v = v.reshape(-1, 2)
    sm = np.convolve(np.pad(v[:, 1], 5, mode='edge'), w, mode='valid')
    late = v[:, 0] >= S.T(S.TAP + 0.9)                 # only after the tap: the grip and tap before stay exact
    v[late, 1] = sm[late]; kp.foreach_set('co', v.ravel()); fc.update(); n += 1
print('MAN smoothed curves', n, flush=True)
bpy.ops.wm.save_as_mainfile(filepath=a[1], compress=True)
print('PATCHED', a[1], flush=True)
os._exit(0)
