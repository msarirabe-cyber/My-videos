"""hazel_eyes_short patch 2 (on the saved scene): the Subscribe tap.
The index tip bone sits ~28 mm short of the real fingertip, so the fingertip went through the phone at its left edge
during the tap; and after the tap the mocap right hand came back through the phone (frames ~290-294).
Also the left fingers on the back of the phone sat up to 4 mm inside it: the phone moves 4.5 mm off them along its
own normal (the button target is its child, so the tap follows).
Fix: aim the IK so the real fingertip lands on the button, and keep the hand hovering just over the screen after the
tap to the end (the mocap right hand would otherwise come back through the phone).
usage: python hz_patch2.py IN.blend OUT.blend [CHECK_ONLY]"""
import bpy, os, sys
import numpy as np
a = sys.argv[sys.argv.index('--') + 1:]
src, dst = a[0], a[1]
bpy.context.preferences.filepaths.use_relative_paths = False
bpy.ops.wm.open_mainfile(filepath=src)
sc = bpy.context.scene
R_ = '/home/user/My-videos/'
sys.path[:0] = [R_ + 'hazel_eyes_short/scripts', R_ + 'six_million_short/scripts', R_ + 'blue_eyes_short/scripts',
                R_ + 'one_in_a_million_short/scripts', R_ + 'mocap']
import hz_scene as S
TAPF = S.T(S.TAP)                                        # 264 in v1; frames below were written for it
arm = [o for o in bpy.data.objects if o.type == 'ARMATURE' and 'LeftHandIndex3' in o.pose.bones and 'CC_Base_Head' in o.pose.bones][0]
phone = bpy.data.objects['hazel_phone']; tgt = bpy.data.objects['phone_button']; body = bpy.data.objects['CC_Base_Body']
ik = arm.pose.bones['RightHandIndex3'].constraints['index_tap']
DX, DY, DZ = float(os.environ.get('DX', 0.0195)), float(os.environ.get('DY', 0.005)), float(os.environ.get('DZ', 0.022))
if len(a) < 3:
    from mathutils import Matrix
    assert not (phone.animation_data and phone.animation_data.action and
                any(f.data_path == 'location' for f in phone.animation_data.action.fcurves))
    phone.matrix_basis = phone.matrix_basis @ Matrix.Translation((0, 0, float(os.environ.get('PZ', 0.0045))))
    act = tgt.animation_data.action
    fx, fy, fz = [next(f for f in act.fcurves if f.data_path == 'location' and f.array_index == i) for i in range(3)]
    for f, d in ((fx, DX), (fy, DY), (fz, DZ)):
        for k in f.keyframe_points: k.co[1] += d; k.handle_left[1] += d; k.handle_right[1] += d
    last = max(k.co[0] for k in fz.keyframe_points)
    x0, y0, z0 = fx.evaluate(last), fy.evaluate(last), fz.evaluate(last)
    tgt.location = (x0 + 0.004, y0 - 0.006, z0 + 0.006); tgt.keyframe_insert('location', frame=TAPF + 36)
    ia = arm.animation_data.action
    fi = next(f for f in ia.fcurves if 'index_tap' in f.data_path and f.data_path.endswith('influence'))
    for k in list(fi.keyframe_points):
        if k.co[0] > last: fi.keyframe_points.remove(k)
    ik.influence = 1.0; ik.keyframe_insert('influence', frame=TAPF + 41)   # and it stays on: the mocap hand would go back
                                                                    # through the phone (frames ~290 and ~321-330)
    for f in (fi, fx, fy, fz):
        for k in f.keyframe_points: k.interpolation = 'BEZIER'
        f.update()
# check: hand vertices inside the phone mesh (nearest-face normal test), every frame 240..330; right fingertip height
from mathutils.bvhtree import BVHTree
groups = [g for g in body.vertex_groups if g.name.startswith(('RightHand', 'LeftHand', 'CC_Base_R_', 'CC_Base_L_')) and 'Toe' not in g.name]
gi = {g.index for g in groups}; names = {g.index: g.name for g in body.vertex_groups}
ids = [v.index for v in body.data.vertices if any(g.group in gi and g.weight > 0.3 for g in v.groups)]
isr = {i: ('Right' in names[max(body.data.vertices[i].groups, key=lambda g: g.weight).group] or
           '_R_' in names[max(body.data.vertices[i].groups, key=lambda g: g.weight).group]) for i in ids}
worst = 0
FR = range(TAPF - 24, S.LAST + 1, int(os.environ.get('EVERY', 1))) if not os.environ.get('FR') else [int(x) for x in os.environ['FR'].split(',')]
for fr in FR:
    sc.frame_set(fr); dg = bpy.context.evaluated_depsgraph_get()
    bvh = BVHTree.FromObject(phone.evaluated_get(dg), dg)
    e = body.evaluated_get(dg); me = e.to_mesh(); M = phone.matrix_world.inverted() @ e.matrix_world
    dr = dl = 0.0; tipz = 9; tipq = None
    for i in ids:
        q = M @ me.vertices[i].co
        if isr[i] and abs(q.x) < 0.033 and abs(q.y) < 0.075 and q.z < tipz: tipz = q.z; tipq = q.copy()
        loc, nor, idx, d = bvh.find_nearest(q, 0.02)
        if loc is not None and (q - loc).dot(nor) < 0:
            if isr[i]: dr = max(dr, d)
            else: dl = max(dl, d)
    e.to_mesh_clear()
    if dr > 0.0005 or dl > 0.0005: print(fr, 'INSIDE right mm', round(dr * 1000, 1), 'left mm', round(dl * 1000, 1), flush=True)
    worst = max(worst, dr if dr > 0.0005 else 0, dl if dl > 0.0005 else 0)
    if TAPF - 8 <= fr <= TAPF + 8 or fr in (TAPF + 26, TAPF + 36, TAPF + 46): print(fr, 'right hand lowest over screen, mm above surface', round((tipz - phone.dimensions[2] / 2) * 1000, 1), 'ik', round(ik.influence, 2), 'at mm', [round(x * 1000, 1) for x in tipq] if tipz < 9 else '', flush=True)
print('WORST', worst, flush=True)
# frames where his right hand is in view and near enough to see (for re-rendering)
from bpy_extras.object_utils import world_to_camera_view
cam = sc.camera; near = []
for fr in range(TAPF - 24, S.LAST + 1):
    sc.frame_set(fr)
    for b in ('RightHand', 'RightHandIndex3', 'CC_Base_R_Forearm'):
        w = arm.matrix_world @ arm.pose.bones[b].head; v = world_to_camera_view(sc, cam, w)
        if -0.05 < v.x < 1.05 and -0.05 < v.y < 1.05 and 0 < v.z < 8: near.append(fr); break
print('HAND_VISIBLE', near, flush=True)
if len(a) < 3 and dst != '-':
    bpy.ops.wm.save_as_mainfile(filepath=dst, compress=True, relative_remap=False); print('saved', dst)
os._exit(0)
