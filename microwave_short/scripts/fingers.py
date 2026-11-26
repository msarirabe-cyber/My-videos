"""Add finger bones to The Fool (his rig has only one bone per hand).

For each hand: surface (edge-graph) distance from the wrist finds the 5 fingertips;
each finger = the vertices within its length of its tip; 3 bones are laid along the
finger's centre line and the finger vertices are weighted to them (blending into the
hand bone at the knuckle). Then fingers can curl toward the palm (grip, relaxed hand,
pointing index finger) with real joint limits."""
import bpy, heapq, math
import numpy as np
from mathutils import Vector, Matrix, Quaternion

FINGER_NAMES = ['thumb', 'index', 'middle', 'ring', 'pinky']


def _graph(me, idx):
    s = set(idx)
    adj = {i: [] for i in idx}
    for e in me.edges:
        a, b = e.vertices
        if a in s and b in s:
            adj[a].append(b); adj[b].append(a)
    return adj


def _dijkstra(adj, P, src):
    dist = {i: math.inf for i in adj}
    h = []
    for i in src:
        dist[i] = 0.0; heapq.heappush(h, (0.0, i))
    while h:
        d, i = heapq.heappop(h)
        if d > dist[i]:
            continue
        for j in adj[i]:
            nd = d + np.linalg.norm(P[i] - P[j])
            if nd < dist[j]:
                dist[j] = nd; heapq.heappush(h, (nd, j))
    return dist


def rig_hand(arm, body, side):
    """side 'L' or 'R'. Returns finger info dict."""
    me = body.data
    mw = body.matrix_world
    hb = arm.data.bones[f'hand.{side}']
    H = np.array(arm.matrix_world @ hb.head_local)
    Tl = np.array(arm.matrix_world @ hb.tail_local)
    ax = (Tl - H) / np.linalg.norm(Tl - H)
    gi = body.vertex_groups[f'hand.{side}'].index
    W = {}
    for v in me.vertices:
        for g in v.groups:
            if g.group == gi and g.weight > 0.2:
                W[v.index] = g.weight
    idx = list(W)
    P = {i: np.array(mw @ me.vertices[i].co) for i in idx}
    adj = _graph(me, idx)
    # wrist = hand vertices closest to the hand bone head along the axis
    t = {i: (P[i] - H) @ ax for i in idx}
    tmin = min(t.values())
    wrist = [i for i in idx if t[i] < tmin + 0.03]
    dw = _dijkstra(adj, P, wrist)
    reach = {i: d for i, d in dw.items() if d < math.inf}
    # fingertips: local maxima of wrist distance, far apart from each other
    rmx = max(reach.values())
    tmx = max(t.values())
    cand = [i for i in sorted(reach, key=lambda i: -reach[i]) if reach[i] > 0.45 * rmx and t[i] > 0.45 * tmx]
    tips = []
    for i in cand:
        if all(not np.linalg.norm(P[i] - P[j]) < 0.014 for j in tips):
            # local maximum among graph neighbours (2 rings)
            ring = set(adj[i]) | {k for j in adj[i] for k in adj[j]}
            if all(reach.get(k, 0) <= reach[i] + 1e-9 for k in ring):
                tips.append(i)
        if len(tips) == 5:
            break
    # print('TIPS', side, [(i, round(reach[i], 3), round(float(t[i]), 3)) for i in tips], 'rmx', round(rmx, 3), 'wrist n', len(wrist))
    if len(tips) < 5:
        raise RuntimeError(f'hand.{side}: found only {len(tips)} fingertips')
    # palm frame: width axis = PCA of the 4 non-thumb tips; thumb = the tip farthest from the others' line
    TP = np.array([P[i] for i in tips])
    # thumb: smallest wrist distance among tips (shortest finger, branches off near the wrist)
    def off_line(k):
        o = TP[[j for j in range(5) if j != k]]
        c0 = o.mean(0); uu, ss, vv = np.linalg.svd(o - c0)
        d = TP[k] - c0
        return np.linalg.norm(d - (d @ vv[0]) * vv[0])
    thumb = max(range(5), key=off_line)
    others = [k for k in range(5) if k != thumb]
    o_pts = TP[others]
    c = o_pts.mean(0)
    wd = o_pts[np.argmax((o_pts - c) @ (o_pts[0] - c))] - c
    u, s, vt = np.linalg.svd(o_pts - c)
    wd = vt[0] - (vt[0] @ ax) * ax; wd /= np.linalg.norm(wd)
    # index finger = the non-thumb tip nearest the thumb
    tth = TP[thumb]
    others.sort(key=lambda k: np.linalg.norm(TP[k] - tth))
    fingers = {'thumb': tips[thumb]}
    for nm, k in zip(['index', 'middle', 'ring', 'pinky'], others):
        fingers[nm] = tips[k]
    lengths = {'thumb': 0.052, 'index': 0.085, 'middle': 0.092, 'ring': 0.086, 'pinky': 0.068}
    scale = (Tl - H) @ ax  # bone length ~ hand length reference
    info = {}
    dist_tip = {nm: _dijkstra(adj, P, [tip]) for nm, tip in fingers.items()}
    # each vertex to its nearest tip (if within that finger's length)
    member = {}
    for i in idx:
        best = min(fingers, key=lambda nm: dist_tip[nm][i])
        L = lengths[best] * scale / 0.16
        if dist_tip[best][i] < L:
            member[i] = (best, dist_tip[best][i] / L)
    # bones along each finger: centre line from vertex rings at fractions of its length
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode='EDIT')
    eb = arm.data.edit_bones
    inv = np.array(arm.matrix_world.inverted())
    def to_arm(p):
        return Vector((inv[:3, :3] @ p) + inv[:3, 3])
    hand_eb = eb[f'hand.{side}']
    pn = np.cross(ax, wd); pn /= np.linalg.norm(pn)
    pn_arm = Vector(inv[:3, :3] @ pn)
    for nm, tip in fingers.items():
        vs = [i for i, (f, r) in member.items() if f == nm]
        if not vs:
            raise RuntimeError(f'{nm}.{side}: no vertices')
        rs = np.array([member[i][1] for i in vs])
        rmax = rs.max()

        def ctr(rt, k=4):
            near = np.argsort(np.abs(rs - rt))[:k]
            return np.mean([P[vs[j]] for j in near], 0)
        pts = [ctr(rmax * 0.97), ctr(rmax * 0.62), ctr(rmax * 0.33), P[tip]]
        names = []
        parent = hand_eb
        for k in range(3):
            b = eb.new(f'{nm}{k + 1}.{side}')
            b.head = to_arm(pts[k]); b.tail = to_arm(pts[k + 1])
            b.parent = parent; b.use_connect = (k > 0)
            b.align_roll(pn_arm)        # bone Z = palm normal -> bone X is the hinge axis
            parent = b; names.append(b.name)
        info[nm] = dict(bones=names, verts=vs)
    bpy.ops.object.mode_set(mode='OBJECT')
    # weights: along the finger r = dist_from_tip / L (1 at the knuckle, 0 at the tip)
    hand_g = body.vertex_groups[f'hand.{side}']
    for nm, d in info.items():
        gs = [body.vertex_groups.new(name=b) for b in d['bones']]
        for i in d['vs'] if 'vs' in d else d['verts']:
            r = member[i][1] / max(1e-6, max(member[j][1] for j in d['verts']))
            s = 1 - r                        # 0 at knuckle, 1 at tip
            # bone spans in s: [0, .35] [.35, .65] [.65, 1]; soft 0.08 blends
            def bump(a, b2, x, e=0.08):
                lo = np.clip((x - (a - e)) / (2 * e), 0, 1) if a > 0 else 1.0
                hi = 1 - np.clip((x - (b2 - e)) / (2 * e), 0, 1) if b2 < 1 else 1.0
                return lo * hi
            w = [bump(0.0, 0.35, s), bump(0.35, 0.65, s), bump(0.65, 1.0, s)]
            # near the knuckle blend back into the hand bone
            k = np.clip(s / 0.12, 0, 1)
            w = [x * k for x in w]
            tot = sum(w)
            base = W[i]
            for g, x in zip(gs, w):
                if x > 1e-4:
                    g.add([i], float(base * x), 'REPLACE')
            hand_g.add([i], float(base * (1 - tot)), 'REPLACE') if tot < 1 else hand_g.remove([i])
    # palm normal (points out of the palm): from the hand axis and the width axis, sign by the thumb side
    return dict(fingers=info, wd=wd, ax=ax, pn=pn)


def rig_fingers(arm, body):
    out = {}
    for s in ('L', 'R'):
        out[s] = rig_hand(arm, body, s)
    return out


def curl(arm, side, finger, angles, axis_sign=1.0):
    """bend one finger's 3 joints by `angles` degrees (toward the palm when axis_sign is right).
    Bends about each bone's local X axis (the hinge axis Blender gives a bone)."""
    for k, a in enumerate(angles):
        pb = arm.pose.bones.get(f'{finger}{k + 1}.{side}')
        if pb is None:
            continue
        pb.rotation_mode = 'XYZ'
        pb.rotation_euler = (math.radians(a) * axis_sign, 0, 0)


# hand poses (degrees per joint, toward the palm). Thumb bends less and mostly at the base.
POSES = {
    'relaxed': {'thumb': (10, 10, 5), 'index': (12, 15, 8), 'middle': (16, 20, 10), 'ring': (20, 24, 12), 'pinky': (24, 28, 14)},
    'point':   {'thumb': (25, 30, 15), 'index': (2, 2, 0), 'middle': (80, 95, 60), 'ring': (85, 95, 60), 'pinky': (85, 95, 60)},
    'grip_phone': {'thumb': (20, 25, 15), 'index': (40, 55, 30), 'middle': (45, 60, 30), 'ring': (50, 60, 30), 'pinky': (55, 60, 30)},
    'cradle':  {'thumb': (25, 20, 10), 'index': (8, 10, 6), 'middle': (8, 10, 6), 'ring': (10, 12, 6), 'pinky': (12, 14, 8)},
    'flat':    {'thumb': (5, 5, 0), 'index': (3, 3, 2), 'middle': (3, 3, 2), 'ring': (4, 4, 2), 'pinky': (5, 5, 2)},
}


def set_pose(arm, side, pose, frame=None, mix=1.0):
    for f, ang in POSES[pose].items():
        for k, a in enumerate(ang):
            pb = arm.pose.bones.get(f'{f}{k + 1}.{side}')
            if pb is None:
                continue
            # quaternions: mocap.write_action switches every bone to QUATERNION mode
            pb.rotation_mode = 'QUATERNION'
            pb.rotation_quaternion = Quaternion((1, 0, 0), math.radians(a) * mix)
            if frame is not None:
                pb.keyframe_insert('rotation_quaternion', frame=frame)


def clear_keys(arm):
    """mocap.write_action keys every bone each frame (fingers ~straight): drop the finger curves
    so the hand poses set with set_pose() drive the fingers. Call after the last write_action."""
    act = arm.animation_data.action if arm.animation_data else None
    if not act:
        return
    names = set(f'{f}{k}.{s}' for f in FINGER_NAMES for k in (1, 2, 3) for s in 'LR')
    for fc in list(act.fcurves):
        if fc.data_path.startswith('pose.bones["') and fc.data_path.split('"')[1] in names:
            act.fcurves.remove(fc)
