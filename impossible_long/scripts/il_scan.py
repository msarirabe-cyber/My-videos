"""impossible_long - every-frame scripted scan of the saved scene (CLAUDE.md 8 / UPDATES 2026-11-27..29).
usage: python il_scan.py -- SCENE.blend OUT.json [EVERY]
Per frame, for each of the 11 people: feet (lowest skin) not sinking below / floating above the floor or rug (> 1.5 cm,
the seated man's feet included); people never closer than 12 cm to each other; no one inside the furniture they stand
by (lowest skin of hands/arms not inside the ring man's table; the seated man's hips on his chair seat, not in it);
sideways head tilt <= 12 deg; the camera never inside a mesh (ray test both ways); jitter (frame-to-frame
acceleration) of heads, hands and the camera."""
import bpy, sys, os, math, json
import numpy as np
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0]); OUT = a[1]; EVERY = int(a[2]) if len(a) > 2 else 1
sc = bpy.context.scene; ob = bpy.data.objects
sys.path[:0] = ['/home/user/My-videos/impossible_long/scripts', '/home/user/My-videos/one_in_a_million_short/scripts',
                '/home/user/My-videos/blue_eyes_short/scripts']
import il_scene as S
CAST = json.loads(sc['cast'])
ARMS = {k: ob[v['arm']] for k, v in CAST.items()}


def meshes_of(arm):
    out = []
    for o in sc.objects:
        if o.type != 'MESH' or o.hide_render: continue
        if o.find_armature() is arm: out.append(o)
    return out


MS = {k: meshes_of(v) for k, v in ARMS.items()}
print('MESHES', {k: len(v) for k, v in MS.items()}, flush=True)


def verts(objs, step=1):
    dg = bpy.context.evaluated_depsgraph_get(); out = []
    for o in objs:
        oe = o.evaluated_get(dg); me = oe.to_mesh(); mw = oe.matrix_world
        n = len(me.vertices); co = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', co)
        co = co.reshape(-1, 3)[::step] @ np.array(mw.to_3x3()).T + np.array(mw.translation); out.append(co); oe.to_mesh_clear()
    return np.concatenate(out) if out else np.zeros((0, 3))


tbl = [o for o in sc.objects if o.name.startswith('rf_tbl_top')]
TB = None
if tbl:
    bb = [tbl[0].matrix_world @ Vector(c) for c in tbl[0].bound_box]
    TB = (min(v.x for v in bb), max(v.x for v in bb), min(v.y for v in bb), max(v.y for v in bb), min(v.z for v in bb))
seat = [o for o in sc.objects if o.name.startswith('il_chair_seat')]
SB = None
if seat:
    bb = [seat[0].matrix_world @ Vector(c) for c in seat[0].bound_box]
    SB = (min(v.x for v in bb), max(v.x for v in bb), min(v.y for v in bb), max(v.y for v in bb), max(v.z for v in bb))
res = dict(frames=0, people_close=[], feet=[], in_table=[], in_seat=[], head_tilt=[], cam_inside=[])
track = {k: [] for k in ARMS}; camp = []
for f in range(1, S.LAST + 1, EVERY):
    sc.frame_set(f); res['frames'] += 1
    V = {k: verts(m, 3) for k, m in MS.items()}
    for k, v in V.items():
        if not len(v): continue
        lo = v[np.argmin(v[:, 2])]; fz = S.floor_at(float(lo[0]), float(lo[1])); z0 = float(lo[2]) - fz
        if z0 < -0.015 or z0 > 0.015: res['feet'].append((f, k, round(z0 * 100, 1)))
    ks = list(V)
    for i in range(len(ks)):
        for j in range(i + 1, len(ks)):
            a_, b_ = V[ks[i]], V[ks[j]]
            if not len(a_) or not len(b_) or np.linalg.norm(a_.mean(0)[:2] - b_.mean(0)[:2]) > 2.0: continue
            d = min(np.linalg.norm(b_[None, ::5] - p[None, None], axis=-1).min() for p in a_[::9][:500])
            if d < 0.12: res['people_close'].append((f, ks[i], ks[j], round(float(d), 3)))
    if TB and 'ring' in V:
        v = V['ring']; inn = (v[:, 0] > TB[0]) & (v[:, 0] < TB[1]) & (v[:, 1] > TB[2]) & (v[:, 1] < TB[3]) & (v[:, 2] < TB[4] + 0.03) & (v[:, 2] > TB[4] - 0.03)
        if inn.sum() > 3: res['in_table'].append((f, int(inn.sum())))
    if SB and 'coat' in V:
        v = V['coat']; inn = (v[:, 0] > SB[0] + 0.02) & (v[:, 0] < SB[1] - 0.02) & (v[:, 1] > SB[2] + 0.02) & (v[:, 1] < SB[3] - 0.02) & (v[:, 2] < SB[4] - 0.012) & (v[:, 2] > SB[4] - 0.04)
        if inn.sum() > 3: res['in_seat'].append((f, int(inn.sum())))
    for k, arm in ARMS.items():
        hn = CAST[k]['head']
        M = arm.matrix_world @ arm.pose.bones[hn].matrix
        side = M.to_3x3() @ Vector((1, 0, 0)); roll = math.degrees(math.asin(max(-1, min(1, side.normalized().z))))
        if 12 < abs(roll) < 78: res['head_tilt'].append((f, k, round(roll)))
        track[k].append(np.array(M.translation))
    cp = sc.camera.matrix_world.translation.copy(); camp.append(np.array(cp))
    dg = bpy.context.evaluated_depsgraph_get(); hits = 0
    for d in (Vector((1, 0, 0)), Vector((-1, 0, 0)), Vector((0, 1, 0)), Vector((0, -1, 0)), Vector((0, 0, 1)), Vector((0, 0, -1))):
        h, loc, nrm, i_, o_, _ = sc.ray_cast(dg, cp, d, distance=0.02)
        if h and nrm.dot(d) > 0: hits += 1
    if hits >= 2: res['cam_inside'].append(f)
jit = {}
for k, pts in list(track.items()) + [('camera', camp)]:
    if len(pts) < 3: continue
    P = np.array(pts); acc = np.linalg.norm(P[2:] - 2 * P[1:-1] + P[:-2], axis=1)
    jit[k] = round(float(acc.max() * 1000), 2)
res['jitter_mm_per_frame2'] = jit
json.dump(res, open(OUT, 'w'), indent=1)
print('SCAN', json.dumps({k: (len(v) if isinstance(v, list) else v) for k, v in res.items()}), flush=True)
os._exit(0)
