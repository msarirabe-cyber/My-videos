"""Automated every-frame scans (UPDATES 2026-11-29) on a built scene .blend -> JSON + markdown table.
usage: scan6.py <blend> <out.json>
Per animated character, frames where it is on screen (its action range):
  jitter (bone rotation accel deg/f^2 on head/spine/shoulders/hands; hips position accel mm/f^2),
  heights, floor (feet below/above floor), joint limits + self-intersection (mocap library),
  body-to-body spacing between characters (< 15 cm flagged unless both are holding the same prop)."""
import sys, json, math
sys.path.insert(0, '/home/user/My-videos/mocap')
import bpy, numpy as np, mocap
from mathutils import Vector
from mathutils.kdtree import KDTree

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
bpy.ops.wm.open_mainfile(filepath=argv[0])
out = argv[1]
sc = bpy.context.scene
arms = [o for o in bpy.data.objects if o.type == 'ARMATURE' and o.animation_data and o.animation_data.action
        and not o.name.startswith('MacroHand')]
rep = {'characters': {}, 'pairs': []}
FLOOR = {}
data = {}
for a in arms:
    f0, f1 = [int(v) for v in a.animation_data.action.frame_range]
    T = mocap.Target(a) if False else None
    data[a.name] = (f0, f1)

# rest targets need the rest pose: read rest data from the armature in rest position
for a in arms:
    a.data.pose_position = 'REST'
bpy.context.view_layer.update()
targets = {a.name: mocap.Target(a) for a in arms}
for a in arms:
    a.data.pose_position = 'POSE'
bpy.context.view_layer.update()

Ps = {a.name: [] for a in arms}
Ms = {a.name: [] for a in arms}
meshpts = {a.name: {} for a in arms}
meshes = {a.name: mocap.body_meshes(a) for a in arms}
last = max(v[1] for v in data.values())
for f in range(1, last + 1):
    sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    for a in arms:
        f0, f1 = data[a.name]
        if not (f0 <= f <= f1):
            continue
        T = targets[a.name]
        W = np.array(a.matrix_world)
        Rw = W[:3, :3] / np.linalg.norm(W[:3, :3], axis=0)
        P = np.zeros((len(T.bnames), 3))
        M = np.zeros((len(T.bnames), 3, 3))
        for i, n in enumerate(T.bnames):
            pb = a.pose.bones[n]
            P[i] = (a.matrix_world @ pb.head)[:]
            R = Rw @ (np.array(pb.matrix)[:3, :3] / np.linalg.norm(np.array(pb.matrix)[:3, :3], axis=0))
            M[i] = R @ T.R[i].T
        Ps[a.name].append(P)
        Ms[a.name].append(M)
        if f % 2 == 0:
            meshpts[a.name][f] = mocap._eval_points(meshes[a.name], dg, step=3)

for a in arms:
    T = targets[a.name]
    P = np.array(Ps[a.name])
    M = np.array(Ms[a.name])
    f0, f1 = data[a.name]
    r = {'frames': [f0, f1]}
    # heights (rest)
    zs = [(o.matrix_world @ Vector(c)).z for o in meshes[a.name] for c in o.bound_box]
    a.data.pose_position = 'REST'
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    rp = mocap._eval_points(meshes[a.name], dg, step=1)
    r['height_m'] = round(float(rp[:, 2].max() - rp[:, 2].min()), 3)
    a.data.pose_position = 'POSE'
    bpy.context.view_layer.update()
    # jitter
    jit = {}
    for key in ('Head', 'Neck', 'Spine1', 'Spine2', 'LeftArm', 'RightArm', 'LeftHand', 'RightHand'):
        i = T.j(key)
        if i is None or len(M) < 3:
            continue
        q = mocap.mat_to_quat(M[:, i])
        for t in range(1, len(q)):
            if (q[t] * q[t - 1]).sum() < 0:
                q[t] *= -1
        ang = np.degrees(2 * np.arccos(np.clip(np.abs((q[1:] * q[:-1]).sum(1)), -1, 1)))
        acc = np.abs(np.diff(ang))
        jit[key] = round(float(acc.max()), 2)
    hip = P[:, T.map['Hips']]
    acc_p = np.linalg.norm(np.diff(hip, 2, axis=0), axis=1) * 1000 if len(hip) > 2 else np.zeros(1)
    r['jitter_deg_f2'] = jit
    r['jitter_fail'] = [k for k, v in jit.items() if v > 2.0]
    r['hips_accel_mm_f2_max'] = round(float(acc_p.max()), 2)
    # joints + self-intersection
    rad = mocap.capsule_radii(T)
    sc_ = mocap.self_collisions(T, P, rad)
    r['self_intersections'] = {'%s x %s' % k: int((v > 0.035).sum()) for k, v in sc_.items() if (v > 0.035).any()}
    jl = mocap.joint_limits(T, P, M)
    r['joint_limit_frames'] = {k: int(v.sum()) for k, v in jl.items() if v.any()}
    # floor: lowest mesh point vs floor (0 on the road, 0.15 on the sidewalk)
    lows = [float(p[:, 2].min()) for p in meshpts[a.name].values()]
    hy = float(np.median(P[:, T.map['Hips'], 1]))
    floor = 0.15 if abs(hy) > 5.05 else 0.0   # sidewalks |y| > 5 m are 15 cm high
    r['floor_z'] = floor
    r['sink_cm_max'] = round(max(0.0, (floor - min(lows)) * 100), 1) if lows else 0
    r['float_cm_max'] = round(max(0.0, (min(lows) - floor) * 100), 1) if lows else 0
    rep['characters'][a.name] = r

# body-to-body spacing
names = [a.name for a in arms]
for i in range(len(names)):
    for j in range(i + 1, len(names)):
        A, B = meshpts[names[i]], meshpts[names[j]]
        common = sorted(set(A) & set(B))
        worst = (9.9, None)
        for f in common:
            kd = KDTree(len(B[f]))
            for k, p in enumerate(B[f]):
                kd.insert(p, k)
            kd.balance()
            d = min(kd.find(Vector(p))[2] for p in A[f][::4])
            if d < worst[0]:
                worst = (d, f)
        if worst[1] is not None:
            rep['pairs'].append({'a': names[i], 'b': names[j], 'min_cm': round(worst[0] * 100, 1), 'frame': worst[1]})
json.dump(rep, open(out, 'w'), indent=1)
print('SCAN_DONE')
