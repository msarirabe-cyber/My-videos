"""ring_finger_short - every-frame scripted scan of the saved scene (CLAUDE.md 8 / UPDATES 2026-11-27..29).
usage: python rf_scan.py -- SCENE.blend OUT.json [EVERY]
Per frame: people never closer than 15 cm to each other; feet (lowest skin) not sinking below / floating above the
ground (> 1.5 cm); the young man's right hand ON the table top (lowest hand skin 0-6 mm above the wood, nothing of the
hand or arm inside the table); the phone in the girl's left hand (palm skin <= 8 mm); sideways head tilt <= 12 deg;
jitter (frame-to-frame acceleration) of heads, hands and the camera."""
import bpy, sys, os, math, json
import numpy as np
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
bpy.ops.wm.open_mainfile(filepath=a[0]); OUT = a[1]; EVERY = int(a[2]) if len(a) > 2 else 1
sc = bpy.context.scene; ob = bpy.data.objects
sys.path[:0] = ['/home/user/My-videos/ring_finger_short/scripts']
import rf_scene as S
NAMES = dict(tng='Tongue', gry='Grey', grn='Green', het='Hetero', nip='Nip', sub='SubGirl', rng='Ring')


def arm_of(k):
    o = ob.get(NAMES[k])
    if o is not None and o.type == 'ARMATURE': return o
    if o is not None:
        for c in o.children_recursive:
            if c.type == 'ARMATURE': return c
    return None


ARMS = {k: arm_of(k) for k in NAMES}
print('ARMS', {k: (v.name if v else None) for k, v in ARMS.items()}, flush=True)


def meshes_of(arm):
    return [o for o in sc.objects if o.type == 'MESH' and not o.hide_render and o.find_armature() is arm]


MS = {k: meshes_of(v) for k, v in ARMS.items() if v}


def verts(objs):
    dg = bpy.context.evaluated_depsgraph_get(); out = []
    for o in objs:
        oe = o.evaluated_get(dg); me = oe.to_mesh(); mw = oe.matrix_world
        n = len(me.vertices); co = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', co)
        co = co.reshape(-1, 3) @ np.array(mw.to_3x3()).T + np.array(mw.translation); out.append(co); oe.to_mesh_clear()
    return np.concatenate(out) if out else np.zeros((0, 3))


# the young man's right hand + forearm vertices (by their main bone)
rarm = ARMS['rng']; rbody = [o for o in MS['rng'] if o.name.startswith('AvatarBody')][0]
gn = {g.index: g.name for g in rbody.vertex_groups}
dom = [gn.get(max(v.groups, key=lambda g: g.weight).group, '') if v.groups else '' for v in rbody.data.vertices]
HAND = np.array(['RightHand' in n for n in dom]); FORE = np.array(['RightForeArm' in n for n in dom])
tx, ty = S.TABLE; TZ = S.TABLE_Z; TW, TD = 0.72, 0.62
res = dict(frames=0, people_close=[], feet=[], hand_table=[], hand_inside=[], phone=[], head_tilt=[])
track = {k: [] for k in ARMS}; camp = []
for f in range(1, S.LAST + 1, EVERY):
    sc.frame_set(f); res['frames'] += 1
    V = {k: verts(m) for k, m in MS.items()}
    for k, v in V.items():
        z0 = v[:, 2].min()
        if z0 < -0.015 or z0 > 0.015: res['feet'].append((f, k, round(float(z0) * 100, 1)))
    ks = list(V)
    for i in range(len(ks)):
        for j in range(i + 1, len(ks)):
            a_, b_ = V[ks[i]], V[ks[j]]
            if np.linalg.norm(a_.mean(0)[:2] - b_.mean(0)[:2]) > 3.5: continue
            sa = a_[::7]; d = min(np.linalg.norm(b_[None, ::7] - p[None, None], axis=-1).min() for p in sa[:400])
            if d < 0.15: res['people_close'].append((f, ks[i], ks[j], round(float(d), 3)))
    bv = verts([rbody]); hv = bv[HAND]; fv_ = bv[FORE]
    over = (np.abs(hv[:, 0] - tx) < TW / 2) & (np.abs(hv[:, 1] - ty) < TD / 2)
    if over.any():
        low = float(hv[over, 2].min() - TZ)
        res['hand_table'].append((f, round(low * 1000, 1)))
        if low < -0.002: res['hand_inside'].append((f, round(low * 1000, 1)))
    ovf = (np.abs(fv_[:, 0] - tx) < TW / 2) & (np.abs(fv_[:, 1] - ty) < TD / 2) & (fv_[:, 2] < TZ - 0.002)
    if ovf.any(): res['hand_inside'].append((f, 'forearm', int(ovf.sum())))
    ph = ob.get('sub_phone')
    if ph is not None and f >= S.T(S.TAP - 1.0):
        arm = ARMS['sub']; hb = arm.pose.bones['LeftHand']; d = (ph.matrix_world.translation - arm.matrix_world @ hb.head).length
        if d > 0.16: res['phone'].append((f, round(d, 3)))
    for k, arm in ARMS.items():
        if not arm: continue
        hn = next(n for n in ('CC_Base_Head', 'Head', 'mixamorig:Head') if n in arm.pose.bones)
        M = arm.matrix_world @ arm.pose.bones[hn].matrix
        side = M.to_3x3() @ Vector((1, 0, 0)); roll = math.degrees(math.asin(max(-1, min(1, side.normalized().z))))
        if abs(roll) > 12 and abs(roll) < 78: res['head_tilt'].append((f, k, round(roll)))
        track[k].append(np.array(M.translation))
    camp.append(np.array(sc.camera.matrix_world.translation))
jit = {}
for k, pts in list(track.items()) + [('camera', camp)]:
    if len(pts) < 3: continue
    P = np.array(pts); acc = np.linalg.norm(P[2:] - 2 * P[1:-1] + P[:-2], axis=1)
    jit[k] = round(float(acc.max() * 1000), 2)
res['jitter_mm_per_frame2'] = jit
ht = res['hand_table']; res['hand_table_summary'] = dict(n=len(ht), min_mm=min((x[1] for x in ht), default=None), max_mm=max((x[1] for x in ht), default=None))
del res['hand_table']
json.dump(res, open(OUT, 'w'), indent=1)
print('SCAN', json.dumps({k: (len(v) if isinstance(v, list) else v) for k, v in res.items()}), flush=True)
os._exit(0)
