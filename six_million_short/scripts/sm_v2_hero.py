"""six_million v2 (Solo, Dec 18): Jake (short cartoon arms) is replaced by the Teen boy (realistic, normal arms) at the
same cafe table, right hand truly flat: palm and fingers on the top, the middle finger folded under at its middle joint,
the ring finger lifts on "like this". Works on the saved scene (no full rebuild); the camera keys stay as they were.
Also writes the red X positions (over him from "not" to the end) and the frames that show him (to re-render).
usage: SRC=scene_fix.blend DST=scene_v2.blend OUT=dir python sm_v2_hero.py      env TEST=1 renders 4 beat frames into OUT"""
import bpy, sys, os, math, json
import numpy as np
from mathutils import Vector, Matrix
SRC = os.environ.get('SRC', '/root/sm/scene_fix.blend'); DST = os.environ.get('DST', '/root/sm/scene_v2.blend')
OUT = os.environ.get('OUT', '/home/claude/work/v2'); os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=SRC)
sys.path.insert(0, '/home/user/My-videos/six_million_short/scripts')
import sm_scene as S
import om_crowd as CR, om_fix, mocap, chars
from bpy_extras.object_utils import world_to_camera_view as w2c
sc = bpy.context.scene; vl = bpy.context.view_layer; LAST = 405; T = S.T
def upd(): vl.update()

# ---- Jake out
jk = bpy.data.objects['Jake']; gone = [jk] + list(jk.children_recursive)
root = jk.parent
for o in gone: bpy.data.objects.remove(o, do_unlink=True)
if root and not root.children: bpy.data.objects.remove(root, do_unlink=True)
for n in ('jake_look', 'jake_up'):
    if n in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects[n], do_unlink=True)
print('JAKE removed', len(gone), flush=True)

# ---- the hero: Teen boy, adult height, plain white shirt, dark trousers
root, arm, ms = CR.load_teen(1.76); arm.name = 'Hero'
for o in ms:
    mn = o.data.materials[0].name.split('.')[0] if o.data.materials else ''
    if mn == 'crowd_top': o.data.materials[0] = chars._fabric('hero_top', (0.80, 0.80, 0.78), 0.82)
    elif mn == 'crowd_pants': o.data.materials[0] = chars._fabric('hero_pants', (0.05, 0.055, 0.075), 0.85)
body = [o for o in ms if o.name.startswith('AvatarBody')][0]
for o in ms:
    for md in o.modifiers:
        if md.type == 'ARMATURE': md.use_deform_preserve_volume = True
seq = S.BS._idle_pieces('idle_still', S.END, offset=1.0)
res = mocap.apply(arm, seq, start_frame=1, at=S.JAKE, heading=0.0)
om_fix.dejitter(res, 1.2); mocap.fix_floor(arm, res, tol=0.008)
# he stands right at the table edge and leans in a little, so a real-length arm reaches the same hand spot as Jake's
Tg = res.T; DY = float(os.environ.get('DY', '0.04')); DX = float(os.environ.get('DX', '0.12')); LEAN = float(os.environ.get('LEAN', '18'))
res.hips = res.hips.copy(); res.hips[:, 1] -= DY; res.hips[:, 0] += DX
def _subtree(i):
    out = [i]; k = 0
    while k < len(out):
        out += [j for j in range(len(Tg.parent)) if Tg.parent[j] == out[k]]; k += 1
    return out
_R = np.array(Matrix.Rotation(math.radians(LEAN / 3), 3, 'X'))
for nm in ('Spine', 'Spine1', 'Spine2'):
    for i in _subtree(Tg.map[nm]): res.M[:, i] = _R @ res.M[:, i]
mocap.write_action(Tg, res.M, res.hips, res.frames[0], res.action.name); res.action = arm.animation_data.action
S.BS.level_head(arm, 'mixamorig:Head', (S.JAKE[0], S.JAKE[1] - 5.0), 'hero')
Tg = res.T; M0 = res.M.copy(); PB = arm.pose.bones; W = arm.matrix_world
R_ = 'mixamorig:RightHand'
# the table goes up to bar height (0.92 -> 1.02 m top) so he can put the palm heel down with a relaxed, bent arm;
# the camera moves by the same amount while it is close to the hand, easing in and out while it is far away
TDROP = float(os.environ.get('TDROP', '-0.10'))
for n in ('table_top', 'table_collar'): bpy.data.objects[n].location.z -= TDROP
_col = bpy.data.objects['table_column']; _cb = [_col.matrix_world @ Vector(v) for v in _col.bound_box]
_z0, _z1 = min(v.z for v in _cb), max(v.z for v in _cb); _k = (_z1 - TDROP - _z0) / (_z1 - _z0)
_col.matrix_world = Matrix.Translation((0, 0, _z0)) @ Matrix.Diagonal((1, 1, _k, 1)) @ Matrix.Translation((0, 0, -_z0)) @ _col.matrix_world
_cam = sc.camera; _cam.delta_location = (0, 0, 0)
sc.frame_set(300); _d = -(sc.camera.matrix_world.to_3x3().col[2]).normalized(); BACK = float(os.environ.get('BACK', '0.30'))
for fr, k in ((268, 0.0), (292, 1.0), (326, 1.0), (346, 0.0)):
    _cam.delta_location = (-_d * BACK + Vector((0, 0, -TDROP + 0.06 * BACK))) * k
    _cam.keyframe_insert('delta_location', frame=fr)
upd()
top = bpy.data.objects['table_top']; tb = [top.matrix_world @ Vector(v) for v in top.bound_box]
TT = max(v.z for v in tb); TX = sum(v.x for v in tb) / 8; TY = sum(v.y for v in tb) / 8
WRX, WRY = TX - 0.08, TY + 0.21          # same wrist spot Jake had

def wpos(b, tail=False): return W @ (PB[b].tail if tail else PB[b].head)
def wmat(b): return W @ PB[b].matrix
def rot_about(b, axis, deg):
    PB[b].rotation_mode = 'QUATERNION'; bm = wmat(b); h = bm.translation
    PB[b].matrix = W.inverted() @ (Matrix.Translation(h) @ Matrix.Rotation(math.radians(deg), 4, axis) @ Matrix.Translation(-h) @ bm); upd()

def place(tz, wz):
    fwd_d = Vector((float(os.environ.get('FX', '-0.15')), -1.0, tz)).normalized()   # fingers point forward, away from him
    acr = Vector((float(os.environ.get('ACR', '1')), 0.0, 0.0))   # palm down: index side toward his left (+X); acr = (acr - fwd_d * acr.dot(fwd_d)).normalized()
    Fd = np.array([list(fwd_d), list(acr), list(fwd_d.cross(acr))]).T
    WR = np.array([WRX, WRY, wz]); tgt = np.repeat(WR[None], len(M0), 0); h = Tg.map['RightHand']
    for k in range(int(os.environ.get('IKIT', '8'))):
        Mm = S._arm_ik_pole(Tg, M0, res.hips, 'Right', tgt, np.array([0.85, 0.30, -0.15]))
        P = mocap.target_fk(Tg, Mm, res.hips); err = WR[None] - P[:, h]; tgt = tgt + err
    m1, i1, p1 = Tg.bi[R_ + 'Middle1'], Tg.bi[R_ + 'Index1'], Tg.bi[R_ + 'Pinky1']
    for f in range(len(Mm)):
        fw = P[f, m1] - P[f, h]; fw /= np.linalg.norm(fw)
        ac = P[f, i1] - P[f, p1]; ac -= fw * ac.dot(fw); ac /= np.linalg.norm(ac)
        Fc = np.stack([fw, ac, np.cross(fw, ac)], 1); Mm[f, h] = Fd @ Fc.T @ Mm[f, h]
    res.M = Mm; mocap.write_action(Tg, Mm, res.hips, res.frames[0], res.action.name); res.action = arm.animation_data.action
    return float(np.abs(err).max())

def body_pts(objs=(body,)):
    dg = bpy.context.evaluated_depsgraph_get(); out = []
    for ob in objs:
        ev = ob.evaluated_get(dg); me = ev.to_mesh()
        P = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', P); P = P.reshape(-1, 3)
        Mw = np.array(ev.matrix_world); out.append(P @ Mw[:3, :3].T + Mw[:3, 3]); ev.to_mesh_clear()
    return np.concatenate(out)
def seg_d(P, a, b):
    a = np.array(a); b = np.array(b); ab = b - a; t = np.clip(((P - a) @ ab) / max(ab @ ab, 1e-9), 0, 1)
    return np.linalg.norm(P - (a + t[:, None] * ab), axis=1)
def chain(f):
    return [np.array(wpos(f'{R_}{f}{j}')) for j in (1, 2, 3, 4)] + [np.array(wpos(f'{R_}{f}4', True))]
def finger_low(P, f, r=0.013):
    ch = chain(f); d = np.min([seg_d(P, ch[i], ch[i + 1]) for i in range(len(ch) - 1)], 0)
    n = P[d < r]; return float(n[:, 2].min()) if len(n) else 9.0
def palm_low(P):
    h = np.array(wpos(R_)); d = np.min([seg_d(P, h, np.array(wpos(f'{R_}{k}1'))) for k in ('Index', 'Middle', 'Ring', 'Pinky')], 0)
    n = P[d < 0.018]; return float(n[:, 2].min()) if len(n) else 9.0
FING = [f'{R_}{f}{j}' for f in ('Thumb', 'Index', 'Middle', 'Ring', 'Pinky') for j in (1, 2, 3)]
def strip_finger_keys():
    act = arm.animation_data.action
    for fc in list(act.fcurves):
        if any(f'"{n}"' in fc.data_path for n in FING): act.fcurves.remove(fc)
def reset_fingers():
    for n in FING: PB[n].rotation_mode = 'QUATERNION'; PB[n].rotation_quaternion = (1, 0, 0, 0)
    upd()
def eul(n, x=0.0, y=0.0, z=0.0):
    PB[n].rotation_mode = 'XYZ'; PB[n].rotation_euler = (math.radians(x), math.radians(y), math.radians(z))
MID = [float(x) for x in os.environ.get('MID', '25,120,60').split(',')]
KN = {}
def fingers():
    """local X bends a Mixamo finger toward the palm (checked on a close-up of this rig). Index, ring and pinky stay
    almost straight with the base joint set so the pad just touches; the middle finger folds under; the thumb rests."""
    for n in FING: eul(n)
    for j, d in zip((1, 2, 3), MID): eul(f'{R_}Middle{j}', d)
    upd()
    for f in ('Index', 'Ring', 'Pinky'):
        eul(f'{R_}{f}2', 2); eul(f'{R_}{f}3', 0)
        lo, hi = -25.0, 60.0
        for _ in range(12):
            m = (lo + hi) / 2; eul(f'{R_}{f}1', m); upd()
            if finger_low(body_pts(), f) < TT + 0.0015: hi = m
            else: lo = m
        eul(f'{R_}{f}1', lo); upd(); KN[f] = lo
    best = None
    for ax in (0, 2):
        for sg in (1, -1):
            r = [0.0, 0.0, 0.0]; r[ax] = 12 * sg; eul(f'{R_}Thumb1', *r); upd(); v = finger_low(body_pts(), 'Thumb')
            if best is None or v < best[0]: best = (v, ax, sg)
    _, ax, sg = best; lo, hi = -70.0, 50.0
    for _ in range(11):
        m = (lo + hi) / 2; r = [0.0, 0.0, 0.0]; r[ax] = m * sg; eul(f'{R_}Thumb1', *r); upd()
        if finger_low(body_pts(), 'Thumb') < TT + 0.0045: hi = m
        else: lo = m
    r = [0.0, 0.0, 0.0]; r[ax] = lo * sg; eul(f'{R_}Thumb1', *r); upd()

FR = 300
strip_finger_keys()
def solve(tz):
    wz = TT + 0.06
    for _ in range(3):
        e = place(tz, wz); sc.frame_set(FR); upd(); fingers(); P = body_pts()
        lo = min(palm_low(P), finger_low(P, 'Middle')); wz -= lo - (TT + 0.0025)
    e = place(tz, wz); sc.frame_set(FR); upd(); fingers(); P = body_pts()
    rep = {f: round(1000 * (finger_low(P, f) - TT), 1) for f in ('Thumb', 'Index', 'Middle', 'Ring', 'Pinky')}; rep['knuckles'] = {k: round(v) for k, v in KN.items()}
    return wz, palm_low(P) - TT, finger_low(P, 'Middle') - TT, rep, e
best = None
for tz in [float(x) for x in os.environ.get('TZS', '0.0,0.12,0.24').split(',')]:
    wz, pg, mg, rep, e = solve(tz)
    print(f'TZ {tz:+.2f} wrist z {wz:.3f} palm {1000*pg:+.1f} mm middle {1000*mg:+.1f} mm fingers {rep} wrist err {1000*e:.0f} mm', flush=True)
    sc_ = 1000 * abs(pg - mg) + sum(abs(v) for v in KN.values()) / 3
    if best is None or sc_ < best[0]: best = (sc_, tz, wz)
_, tz, wz = best
place(tz, wz); sc.frame_set(FR); upd(); fingers()
P = body_pts(); print('PICK tz', tz, 'wrist z', round(wz, 4), 'palm', round(1000 * (palm_low(P) - TT), 1), 'middle',
                      round(1000 * (finger_low(P, 'Middle') - TT), 1), flush=True)
pose = {n: PB[n].rotation_euler.copy() for n in FING}
h_ = wpos(R_); print('THUMB side +X ok', wpos(R_ + 'Thumb3').x > wpos(R_ + 'Pinky1').x, flush=True)
for n in FING:
    PB[n].rotation_euler = pose[n]
    for fr in (1, LAST): PB[n].keyframe_insert('rotation_euler', frame=fr)
L0, L1 = T(S.LIFT[0]), T(S.LIFT[1]); sc.frame_set(L0)
for n in FING: PB[n].rotation_euler = pose[n]
upd()
RING = [f'{R_}Ring{j}' for j in (1, 2, 3)]
for n in RING: PB[n].keyframe_insert('rotation_euler', frame=L0)
for n, d in zip(RING, (-35.0, -4.0, -2.0)): PB[n].rotation_euler.x += math.radians(d)
for n in RING:
    for fr in (L1, LAST): PB[n].keyframe_insert('rotation_euler', frame=fr)
for fc in arm.animation_data.action.fcurves:
    if 'Ring' in fc.data_path:
        for kp in fc.keyframe_points: kp.interpolation = 'BEZIER'
sc.frame_set(L1 + 2); upd(); print('RING lowest skin up mm', round(1000 * (finger_low(body_pts(), 'Ring') - TT)), flush=True)

# ---- face: smooth blinks, mouth closed, brows up a touch when everyone stares
def shape(name, pts):
    for o in ms:
        sk = o.data.shape_keys
        if not sk or name not in sk.key_blocks: continue
        kb = sk.key_blocks[name]
        for t, v in pts: kb.value = v; kb.keyframe_insert('value', frame=T(t))
bl = S.BS.blinks([2.0, 5.4, 9.0, 11.6, 14.35])
for n in ('eyeBlinkLeft', 'eyeBlinkRight'): shape(n, bl)
shape('browInnerUp', [(S.STARE + 0.2, 0.0), (S.STARE + 0.7, 0.35)])
for o in ms:
    sk = o.data.shape_keys
    if sk and sk.animation_data and sk.animation_data.action:
        for fc in sk.animation_data.action.fcurves:
            for kp in fc.keyframe_points: kp.interpolation = 'BEZIER'

# ---- the people round him stare at his head
sc.frame_set(T(S.STARE)); upd(); hz = wpos('mixamorig:Head').z + 0.08
if 'jake_head_look' in bpy.data.objects: bpy.data.objects['jake_head_look'].location.z = hz
print('HEAD look z', round(hz, 3), flush=True)

# ---- checks (every 3rd frame from 240): hand skin vs top, body inside the table, camera near him
cam = sc.camera; hero_meshes = [o for o in ms if o.type == 'MESH']
worst_hand, inside, cam_near, vis = 9, 0, 9, []
for fr in range(1, LAST + 1):
    sc.frame_set(fr)
    bb = [arm.matrix_world @ PB['mixamorig:Head'].head, arm.matrix_world @ PB['mixamorig:Hips'].head,
          arm.matrix_world @ PB['mixamorig:RightFoot'].head, arm.matrix_world @ PB[R_].head]
    bb += [Vector((TX, TY, TT)), Vector((TX + 0.28, TY, TT)), Vector((TX - 0.28, TY, TT)), Vector((TX, TY, 0.02))]
    if any(-0.05 <= q.x <= 1.05 and -0.05 <= q.y <= 1.05 and q.z > 0 for q in (w2c(sc, cam, p) for p in bb)): vis.append(fr)
    if fr >= 240 and fr % 3 == 0:
        upd(); P = body_pts(hero_meshes)
        hp = body_pts()
        worst_hand = min(worst_hand, min([palm_low(hp)] + [finger_low(hp, f) for f in ('Thumb', 'Index', 'Middle', 'Ring', 'Pinky')]) - TT)
        r = np.hypot(P[:, 0] - TX, P[:, 1] - TY)
        bad = ((r < 0.28) & (P[:, 2] < TT - 0.002) & (P[:, 2] > TT - 0.032)) | ((r < 0.035) & (P[:, 2] < TT))
        if bad.sum(): print('INSIDE fr', fr, int(bad.sum()), np.round(P[bad].mean(0), 3), flush=True)
        inside += int(bad.sum())
        cam_near = min(cam_near, float(np.linalg.norm(P - np.array(cam.matrix_world.translation), axis=1).min()))
print('CHECK hand skin lowest vs top mm', round(1000 * worst_hand, 1), '| hero verts inside table', inside,
      '| camera closest to him m', round(cam_near, 3), flush=True)
print('VIS', vis[0] if vis else None, vis[-1] if vis else None, len(vis), flush=True)
json.dump(vis, open(f'{OUT}/vis.json', 'w'))

# ---- red X positions: centre between chest and head top, size from them
X0 = T(S.AN['not_'][0]); xp = {}
for fr in range(X0, LAST + 1):
    sc.frame_set(fr)
    a = w2c(sc, cam, arm.matrix_world @ PB['mixamorig:HeadTop_End'].head if 'mixamorig:HeadTop_End' in PB else wpos('mixamorig:Head', True))
    b = w2c(sc, cam, arm.matrix_world @ PB['mixamorig:Spine1'].head)
    xp[fr] = [[a.x, a.y], [b.x, b.y]]
json.dump({'X0': X0, 'pos': xp}, open(f'{OUT}/xpos.json', 'w')); print('XPOS', X0, LAST, flush=True)

bpy.ops.wm.save_as_mainfile(filepath=DST, compress=True); print('SAVEDV2', DST, flush=True)
if os.environ.get('TEST'):
    for fr in [int(x) for x in os.environ.get('TFR', '298,320,344,405').split(',')]:
        sc.frame_set(fr); sc.render.filepath = f'{OUT}/t_{fr:04d}.png'; bpy.ops.render.render(write_still=True)
    print('TESTDONE', flush=True)
os._exit(0)
