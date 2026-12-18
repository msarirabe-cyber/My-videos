"""in the saved v2 scene: palm heel down on the top (table up to meet it), index/ring/pinky lying flat, the middle finger
curled small and tucked under the palm (nothing into the top), thumb resting; rekey fingers and the ring lift."""
import bpy, sys, os, math, json
import numpy as np
from mathutils import Vector, Matrix
bpy.ops.wm.open_mainfile(filepath='/root/sm/scene_v2.blend')
sys.path.insert(0, '/home/user/My-videos/six_million_short/scripts')
import sm_scene as S
sc = bpy.context.scene
c = sc.camera; ad = c.animation_data
if ad and ad.action:
    for fc in list(ad.action.fcurves):
        if fc.data_path == 'delta_location': ad.action.fcurves.remove(fc)
c.delta_location = (0, 0, 0); root = c
while root.parent: root = root.parent
# the camera swings round to his left side of the hand (about 55 deg) and back 30 cm, so the flat fingers are seen side-on;
# eased in while the camera is still far away and back out as it leaves for his face
import math as _m
from mathutils import Matrix as _M
TH = _m.radians(float(os.environ.get('ORBIT', '55'))); H = Vector((16.13, 101.70, 1.04))
def _k(f):
    def ss(x): x = min(1, max(0, x)); return x * x * (3 - 2 * x)
    return ss((f - 262) / 28) if f < 300 else ss((350 - f) / 24)
M0 = {}
for f in range(262, 351): sc.frame_set(f); M0[f] = root.matrix_world.copy()
sc.frame_set(300); _d = -(M0[300].to_3x3().col[2]).normalized()
rm = root.rotation_mode; prev = None
for f in range(262, 351):
    k = _k(f); Rz = _M.Translation(H) @ _M.Rotation(TH * k, 4, 'Z') @ _M.Translation(-H)
    M1 = Rz @ M0[f]; d = -(M1.to_3x3().col[2]).normalized()
    M1 = _M.Translation((-d * 0.30 + Vector((0, 0, 0.10))) * k) @ M1
    loc, rot, scl = M1.decompose(); root.location = loc
    if rm == 'QUATERNION': root.rotation_quaternion = rot; root.keyframe_insert('rotation_quaternion', frame=f)
    else:
        e = rot.to_euler(rm, prev) if prev else rot.to_euler(rm); prev = e; root.rotation_euler = e; root.keyframe_insert('rotation_euler', frame=f)
    root.keyframe_insert('location', frame=f)
for cn in root.constraints:
    for fr, v in ((261, 1.0), (262, 0.0), (350, 0.0), (351, 1.0)):
        cn.influence = v; cn.keyframe_insert('influence', frame=fr)
    for fc in root.animation_data.action.fcurves:
        if 'influence' in fc.data_path:
            for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'
print('CAM orbit keyed', rm, [cn.type for cn in root.constraints], flush=True)
vl = bpy.context.view_layer; T = S.T; LAST = 405
arm = bpy.data.objects['Hero']; PB = arm.pose.bones; W = arm.matrix_world; R_ = 'mixamorig:RightHand'
body = [o for o in arm.children_recursive if o.type == 'MESH' and o.name.startswith('AvatarBody')][0]
def upd(): vl.update()
def wpos(b, tail=False): return W @ (PB[b].tail if tail else PB[b].head)
def body_pts():
    dg = bpy.context.evaluated_depsgraph_get(); ev = body.evaluated_get(dg); me = ev.to_mesh()
    P = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', P); P = P.reshape(-1, 3)
    Mw = np.array(ev.matrix_world); out = P @ Mw[:3, :3].T + Mw[:3, 3]; ev.to_mesh_clear(); return out
def seg_d(P, a, b):
    a = np.array(a); b = np.array(b); ab = b - a; t = np.clip(((P - a) @ ab) / max(ab @ ab, 1e-9), 0, 1)
    return np.linalg.norm(P - (a + t[:, None] * ab), axis=1)
def chain(f): return [np.array(wpos(f'{R_}{f}{j}')) for j in (1, 2, 3, 4)] + [np.array(wpos(f'{R_}{f}4', True))]
def finger_low(P, f, r=0.013):
    ch = chain(f); d = np.min([seg_d(P, ch[i], ch[i + 1]) for i in range(len(ch) - 1)], 0); n = P[d < r]
    return float(n[:, 2].min()) if len(n) else 9.0
def palm_low(P):
    h = np.array(wpos(R_)); d = np.min([seg_d(P, h, np.array(wpos(f'{R_}{k}1'))) for k in ('Index', 'Middle', 'Ring', 'Pinky')], 0)
    n = P[d < 0.018]; return float(n[:, 2].min()) if len(n) else 9.0
def eul(n, x=0.0, y=0.0, z=0.0): PB[n].rotation_mode = 'XYZ'; PB[n].rotation_euler = (math.radians(x), math.radians(y), math.radians(z))
FING = [f'{R_}{f}{j}' for f in ('Thumb', 'Index', 'Middle', 'Ring', 'Pinky') for j in (1, 2, 3)]
act = arm.animation_data.action
for fc in list(act.fcurves):
    if any(f'"{n}"' in fc.data_path for n in FING) and fc.data_path.endswith(('rotation_euler', 'scale')): act.fcurves.remove(fc)
FR = 300; sc.frame_set(FR)
for n in FING: eul(n); PB[n].scale = (1, 1, 1)
# middle: curled tight and small, under the palm
for j, d in zip((1, 2, 3), (70, 100, 90)): eul(f'{R_}Middle{j}', d)
upd(); P = body_pts()
top = bpy.data.objects['table_top']; col = bpy.data.objects['table_column']
def TT(): return max((top.matrix_world @ Vector(v)).z for v in top.bound_box)
def move_table(dz):
    for n in ('table_top', 'table_collar'): bpy.data.objects[n].location.z += dz
    cb = [col.matrix_world @ Vector(v) for v in col.bound_box]; z0, z1 = min(v.z for v in cb), max(v.z for v in cb)
    k = (z1 + dz - z0) / (z1 - z0); col.matrix_world = Matrix.Translation((0, 0, z0)) @ Matrix.Diagonal((1, 1, k, 1)) @ Matrix.Translation((0, 0, -z0)) @ col.matrix_world
    upd()
# lowest palm skin over the frames he holds the hand still: the table comes up to meet the palm heel
lows = []
for f in range(250, LAST + 1, 5):
    sc.frame_set(f); upd(); lows.append(palm_low(body_pts()))
dz = min(lows) - 0.0015 - TT(); move_table(dz); print('TABLE up mm', round(1000 * dz, 1), 'top', round(TT(), 4), flush=True)
sc.frame_set(FR); upd(); tt = TT()
# middle chain scale: as big as fits under the palm without touching the top
lo, hi = 0.2, 1.0
for _ in range(10):
    m = (lo + hi) / 2; PB[f'{R_}Middle1'].scale = (m, m, m); upd()
    if finger_low(body_pts(), 'Middle') > tt + 0.002: lo = m
    else: hi = m
PB[f'{R_}Middle1'].scale = (lo, lo, lo); upd(); print('MIDDLE scale', round(lo, 2), flush=True)
KN = {}
for f in ('Index', 'Ring', 'Pinky'):
    eul(f'{R_}{f}2', 2); eul(f'{R_}{f}3', 0); lo, hi = -40.0, 60.0
    for _ in range(12):
        m = (lo + hi) / 2; eul(f'{R_}{f}1', m); upd()
        if finger_low(body_pts(), f) < tt + 0.0015: hi = m
        else: lo = m
    eul(f'{R_}{f}1', lo); upd(); KN[f] = round(lo, 1)
best = None
for ax in (0, 2):
    for sg in (1, -1):
        r = [0.0, 0.0, 0.0]; r[ax] = 12 * sg; eul(f'{R_}Thumb1', *r); upd(); v = finger_low(body_pts(), 'Thumb')
        if best is None or v < best[0]: best = (v, ax, sg)
_, ax, sg = best; lo, hi = -70.0, 50.0
for _ in range(11):
    m = (lo + hi) / 2; r = [0.0, 0.0, 0.0]; r[ax] = m * sg; eul(f'{R_}Thumb1', *r); upd()
    if finger_low(body_pts(), 'Thumb') < tt + 0.0035: hi = m
    else: lo = m
r = [0.0, 0.0, 0.0]; r[ax] = lo * sg; eul(f'{R_}Thumb1', *r); upd()
P = body_pts(); print('KNUCKLES', KN, 'palm', round(1000 * (palm_low(P) - tt), 1), {f: round(1000 * (finger_low(P, f) - tt), 1) for f in ('Thumb', 'Index', 'Middle', 'Ring', 'Pinky')}, flush=True)
pose = {n: PB[n].rotation_euler.copy() for n in FING}; msc = PB[f'{R_}Middle1'].scale.copy()
for n in FING:
    for fr in (1, LAST): PB[n].keyframe_insert('rotation_euler', frame=fr)
for fr in (1, LAST): PB[f'{R_}Middle1'].keyframe_insert('scale', frame=fr)
L0, L1 = T(S.LIFT[0]), T(S.LIFT[1]); RING = [f'{R_}Ring{j}' for j in (1, 2, 3)]
for n in RING: PB[n].rotation_euler = pose[n]; PB[n].keyframe_insert('rotation_euler', frame=L0)
for n, d in zip(RING, (-35.0, -4.0, -2.0)): PB[n].rotation_euler.x = pose[n].x + math.radians(d)
for n in RING:
    for fr in (L1, LAST): PB[n].keyframe_insert('rotation_euler', frame=fr)
for fc in act.fcurves:
    for kp in fc.keyframe_points: kp.interpolation = 'BEZIER' if 'Ring' in fc.data_path else kp.interpolation
worst = 9
for f in range(240, LAST + 1, 3):
    sc.frame_set(f); upd(); P = body_pts(); tt = TT()
    worst = min(worst, min([palm_low(P)] + [finger_low(P, k) for k in ('Thumb', 'Index', 'Middle', 'Ring', 'Pinky')]) - tt)
print('CHECK hand lowest vs top mm', round(1000 * worst, 1), flush=True)
sc.frame_set(L1 + 2); upd(); print('RING up mm', round(1000 * (finger_low(body_pts(), 'Ring') - TT())), flush=True)
bpy.ops.wm.save_as_mainfile(filepath='/root/sm/scene_v2.blend', compress=True); print('SAVEDV2c', flush=True)
for f in (290, 298, 320, 335):
    sc.frame_set(f); sc.render.filepath = f'/home/claude/work/v2/t_{f:04d}.png'; bpy.ops.render.render(write_still=True)
print('TESTDONE', flush=True)
os._exit(0)
