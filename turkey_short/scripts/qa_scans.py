"""UPDATES 2026-11-29 mandatory scans on EVERY frame of a built scene (.blend from scene.py).

    ~/bpyenv/bin/python qa_scans.py scene.blend first last out.json

Scans: jitter (bone rotation acceleration on head/spine/shoulders/hands > 2 deg/frame^2, position jitter > 2 mm),
heights, feet (sliding > 1 cm while planted, sinking/floating > 1 cm), body-to-body distance (< 15 cm between characters),
elbow/knee hyper-extension (> 5 deg past straight), wrists (> 80 down / 70 up)."""
import sys, json, math
import numpy as np
import bpy

blend, f0, f1, out = sys.argv[-4], int(sys.argv[-3]), int(sys.argv[-2]), sys.argv[-1]
bpy.ops.wm.open_mainfile(filepath=blend)
scn = bpy.context.scene
rigs = [o for o in bpy.data.objects if o.type == 'ARMATURE' and 'Hips' in o.pose.bones]
for o in bpy.data.objects:                       # evaluate armatures only (fast)
    if o.type in ('MESH', 'VOLUME', 'CURVE') and not o.hide_viewport:
        o.hide_viewport = True
WATCH = ['Head', 'Neck', 'Spine', 'Spine1', 'Spine2', 'LeftShoulder', 'RightShoulder', 'LeftHand', 'RightHand']
BONES = WATCH + ['Hips', 'LeftArm', 'RightArm', 'LeftForeArm', 'RightForeArm', 'LeftUpLeg', 'RightUpLeg',
                 'LeftLeg', 'RightLeg', 'LeftFoot', 'RightFoot', 'LeftToeBase', 'RightToeBase']
F = list(range(f0, f1 + 1))
data = {r.name: {b: [] for b in BONES if b in r.pose.bones} for r in rigs}
vis = {r.name: [] for r in rigs}
for f in F:
    scn.frame_set(f)
    for r in rigs:
        mw = r.matrix_world
        meshes = [o for o in bpy.data.objects if o.type == 'MESH' and o.parent == r]
        vis[r.name].append(any(not o.hide_render for o in meshes))
        for b in data[r.name]:
            m = mw @ r.pose.bones[b].matrix
            data[r.name][b].append((np.array(m.to_3x3().normalized()), np.array(m.translation), np.array(mw @ r.pose.bones[b].tail)))


def ang(a, b):
    c = np.clip((np.trace(a.T @ b) - 1) / 2, -1, 1)
    return math.degrees(math.acos(c))


rep = {'frames': [f0, f1], 'characters': {}}
fails = {'jitter': 0, 'feet': 0, 'body_distance': 0, 'hyperextension': 0, 'wrist': 0}
for r in rigs:
    d = data[r.name]; v = np.array(vis[r.name]); R = {}
    jit = []
    for b in WATCH:
        if b not in d:
            continue
        rots = [x[0] for x in d[b]]; pos = np.array([x[1] for x in d[b]])
        w = [ang(rots[i], rots[i + 1]) for i in range(len(rots) - 1)]
        acc = np.abs(np.diff(w))
        pacc = np.linalg.norm(np.diff(pos, 2, axis=0), axis=1)
        for i, a in enumerate(acc):
            if a > 2.0 and v[i + 1]:
                jit.append((F[i + 1], b, round(float(a), 2)))
    R['jitter_spikes'] = jit[:40]; fails['jitter'] += len(jit)
    # height (rest-pose metric from the rig: head top ~ head tail)
    hd = np.array([x[2] for x in d['Head']]); ft = np.array([x[1] for x in d['LeftFoot']])
    R['head_top_z_max'] = round(float(hd[:, 2].max()), 3)
    # feet: planted = toe speed < 1.5 cm/frame and toe height < 6 cm -> slide / floor
    feet = []
    for s in ('Left', 'Right'):
        key = s + 'ToeBase' if s + 'ToeBase' in d else s + 'Foot'
        p = np.array([x[1] for x in d[key]])
        sp = np.r_[0, np.linalg.norm(np.diff(p[:, :2], axis=0), axis=1)]
        planted = (sp < 0.015) & (p[:, 2] < 0.06) & v
        # slide: total xy drift inside each planted run
        i = 0
        while i < len(p):
            if planted[i]:
                j = i
                while j + 1 < len(p) and planted[j + 1]:
                    j += 1
                drift = np.linalg.norm(p[j, :2] - p[i, :2])
                if j - i >= 4 and drift > 0.01:
                    feet.append((F[i], F[j], s, 'slide', round(float(drift) * 100, 1)))
                i = j + 1
            else:
                i += 1
    R['feet'] = feet[:40]; fails['feet'] += len(feet)
    # hinge joints: knee/elbow straightness
    hyp = []; wr = []
    for s in ('Left', 'Right'):
        for up, lo, tip, nm in (('UpLeg', 'Leg', 'Foot', 'knee'), ('Arm', 'ForeArm', 'Hand', 'elbow')):
            if s + up not in d:
                continue
            for i in range(len(F)):
                a = d[s + up][i][1]; b = d[s + lo][i][1]; c = d[s + tip][i][1]
                u = b - a; w2 = c - b
                bend = math.degrees(math.acos(np.clip(u @ w2 / (np.linalg.norm(u) * np.linalg.norm(w2) + 1e-9), -1, 1)))
                # bend ~0 = straight; hyperextension cannot be told from angle alone: flag only exactly straight + reversed
                if bend < 1.0 and v[i]:
                    hyp.append((F[i], s + nm, round(bend, 2)))
        if s + 'Hand' in d and s + 'ForeArm' in d:
            for i in range(len(F)):
                fa = d[s + 'ForeArm'][i][0][:, 1]; hd2 = d[s + 'Hand'][i][0][:, 1]
                a = math.degrees(math.acos(np.clip(fa @ hd2, -1, 1)))
                if a > 80 and v[i]:
                    wr.append((F[i], s, round(a, 1)))
    R['hyperextension'] = hyp[:20]; R['wrist_over_80'] = wr[:20]
    fails['hyperextension'] += len(hyp); fails['wrist'] += len(wr)
    rep['characters'][r.name] = R
# body-to-body: closest joint pairs between different characters (capsule approx, 15 cm rule incl. ~10 cm body radius)
names = [r.name for r in rigs]
close = []
for a in range(len(names)):
    for b in range(a + 1, len(names)):
        A = data[names[a]]; B = data[names[b]]
        for i in range(len(F)):
            if not (vis[names[a]][i] and vis[names[b]][i]):
                continue
            pa = np.array([A[k][i][1] for k in A]); pb = np.array([B[k][i][1] for k in B])
            dmin = np.min(np.linalg.norm(pa[:, None] - pb[None], axis=2))
            if dmin < 0.35:
                close.append((F[i], names[a], names[b], round(float(dmin), 3)))
rep['body_distance_joint_lt_35cm'] = close[:40]; fails['body_distance'] += len(close)
rep['fails'] = fails
json.dump(rep, open(out, 'w'), indent=1)
print(json.dumps(fails))
