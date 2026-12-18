# six_million v2: swing the camera round to the side of his hand (frames 258-355) so the flat fingers read side-on, pulled back 30 cm; checks nobody is near the lens. Needs the original camera from scene_fix.blend.
import bpy, os, math, json
import numpy as np
from mathutils import Vector, Matrix
bpy.ops.wm.open_mainfile(filepath='/root/sm/scene_fix.blend')
sc = bpy.context.scene; c = sc.camera; root = c
while root.parent: root = root.parent
M0 = {}
for f in range(258, 356): sc.frame_set(f); M0[f] = [list(r) for r in root.matrix_world]
bpy.ops.wm.open_mainfile(filepath='/root/sm/scene_v2.blend')
sc = bpy.context.scene; c = sc.camera; root = c
while root.parent: root = root.parent
A0, A1, B0, B1 = [int(x) for x in os.environ.get('RAMP', '262,290,322,338').split(',')]
TH = math.radians(float(os.environ.get('ORBIT', '55'))); H = Vector((16.13, 101.70, 1.04))
def ss(x): x = min(1, max(0, x)); return x * x * (3 - 2 * x)
def k(f): return ss((f - A0) / (A1 - A0)) if f < (A1 + B0) / 2 else ss((B1 - f) / (B1 - B0))
act = root.animation_data.action
for fc in act.fcurves:
    if fc.data_path in ('location', 'rotation_euler'):
        kps = fc.keyframe_points
        for i in reversed(range(len(kps))):
            if 258 <= kps[i].co[0] <= 355: kps.remove(kps[i])
    if 'influence' in fc.data_path:
        kps = fc.keyframe_points
        for i in reversed(range(len(kps))): kps.remove(kps[i])
prev = None
for f in range(258, 356):
    m0 = Matrix(M0[f]); kk = k(f); Rz = Matrix.Translation(H) @ Matrix.Rotation(TH * kk, 4, 'Z') @ Matrix.Translation(-H)
    M1 = Rz @ m0; d = -(M1.to_3x3().col[2]).normalized(); M1 = Matrix.Translation((-d * 0.30 + Vector((0, 0, 0.10))) * kk) @ M1
    loc, rot, _ = M1.decompose(); root.location = loc; e = rot.to_euler('XYZ', prev) if prev else rot.to_euler('XYZ'); prev = e
    root.rotation_euler = e; root.keyframe_insert('location', frame=f); root.keyframe_insert('rotation_euler', frame=f)
for cn in root.constraints:
    for fr, v in ((257, 1.0), (258, 0.0), (355, 0.0), (356, 1.0)): cn.influence = v; cn.keyframe_insert('influence', frame=fr)
for fc in act.fcurves:
    if 'influence' in fc.data_path:
        for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'
    fc.update()
# how close does the lens come to anyone (people within 5 m of the hand)
dg = bpy.context.evaluated_depsgraph_get()
peo = [o for o in bpy.data.objects if o.type == 'MESH' and o.visible_get() and o.find_armature() and (o.matrix_world.translation.xy - H.xy).length < 6]
worst = []
for f in range(258, 356, 2):
    sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); cp = np.array(c.matrix_world.translation); best = (9, '')
    for o in peo:
        arm = o.find_armature()
        if (np.array(arm.matrix_world.translation) - cp)[:2].__abs__().max() > 2.5 and np.linalg.norm(np.array(arm.matrix_world.translation) - cp) > 3: continue
        ev = o.evaluated_get(dg); me = ev.to_mesh(); P = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', P)
        Mw = np.array(ev.matrix_world); P = P.reshape(-1, 3) @ Mw[:3, :3].T + Mw[:3, 3]; ev.to_mesh_clear()
        dd = float(np.linalg.norm(P - cp, axis=1).min())
        if dd < best[0]: best = (dd, o.name)
    worst.append((f, round(best[0], 3), best[1]))
ha = bpy.data.objects['Hero']; sc.frame_set(320)
th = ha.matrix_world @ ha.pose.bones['mixamorig:RightHandThumb1'].head
print('ORDER from thumb', sorted([(round((ha.matrix_world @ ha.pose.bones[f'mixamorig:RightHand{n}1'].head - th).length, 3), n) for n in ('Index', 'Middle', 'Ring', 'Pinky')]),
      'lifted tip z', {n: round((ha.matrix_world @ ha.pose.bones[f'mixamorig:RightHand{n}3'].tail).z, 3) for n in ('Index', 'Middle', 'Ring', 'Pinky')}, flush=True)
print('NEAR', [w for w in worst if w[1] < 0.35], flush=True)
bpy.ops.wm.save_as_mainfile(filepath='/root/sm/scene_v2.blend', compress=True); print('SAVEDV2d', flush=True)
for f in [int(x) for x in os.environ.get('TFR', '286,320,330,338').split(',')]:
    sc.frame_set(f); sc.render.filepath = f'/home/claude/work/v2/t_{f:04d}.png'; bpy.ops.render.render(write_still=True)
print('TESTDONE', flush=True)
os._exit(0)
