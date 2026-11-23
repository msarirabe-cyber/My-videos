"""small helpers on top of mocap (head layers allowed by CLAUDE.md 11: nods / small head turns)"""
import math, numpy as np, sys, os, bpy
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'mocap'))
import mocap
from mocap import rot_axis, target_fk, write_action

def _interp(keys, n, f0):
    """keys: [(scene_frame, value)] -> eased per-frame array"""
    fr = np.array([k[0] - f0 for k in keys], float); vals = np.array([k[1] for k in keys], float)
    t = np.arange(n, dtype=float); out = np.empty(n)
    for i in range(n):
        if t[i] <= fr[0]: out[i] = vals[0]
        elif t[i] >= fr[-1]: out[i] = vals[-1]
        else:
            j = np.searchsorted(fr, t[i]) - 1; u = (t[i] - fr[j]) / (fr[j + 1] - fr[j])
            u = u * u * (3 - 2 * u); out[i] = vals[j] * (1 - u) + vals[j + 1] * u
    return out

def head_layer(arm, res, pitch=None, yaw=None, roll=None):
    """pitch/yaw: lists of (scene_frame, degrees). pitch + = chin down; yaw + = turn left.
    Spread over neck (40%) and head (60%), eased between keys."""
    T = res.T; M = res.M.copy(); P = target_fk(T, M, res.hips); n = len(M); f0 = res.frames[0]
    side = P[:, T.map['LeftUpLeg']] - P[:, T.map['RightUpLeg']]
    up = np.tile(np.array([0, 0, 1.0]), (n, 1))
    fwd = np.cross(side, up); fwd /= np.linalg.norm(fwd, axis=1, keepdims=True) + 1e-9
    for keys, axis in ((pitch, side), (yaw, up), (roll, fwd)):
        if not keys: continue
        a = np.radians(_interp(keys, n, f0))
        for bone, share in (('Neck', 0.4), ('Head', 0.6)):
            ib = T.j(bone)
            if ib is None: continue
            R = rot_axis(axis, a * share)
            desc = {ib}
            for i in T.order:
                if T.parent[i] in desc: desc.add(i)
            for i in desc: M[:, i] = R @ M[:, i]
    res.M = M
    write_action(T, M, res.hips, res.frames[0], res.action.name)
    return res

def lift(arm, res, dz):
    """raise the whole motion by dz (mocap.apply's floor_z doesn't move lying/sitting clips)"""
    res.hips = res.hips.copy(); res.hips[:, 2] += dz
    write_action(res.T, res.M, res.hips, res.frames[0], res.action.name)
    res.floor_z = dz
    return res

# ------------------------------------------------------------------ hands holding a phone
import re as _re
from mathutils import Matrix as _Mx, Quaternion as _Q, Vector as _V

PHONE_CURL = {   # degrees about the finger hinge (bone X), + = toward the palm
    'Index': (55, 90, 10), 'Middle': (55, 90, 10), 'Ring': (55, 90, 10), 'Pinky': (55, 90, 10),
    'Thumb': (5, 10, 10)}

def _bone(arm, pat):
    return [b for b in arm.pose.bones if _re.fullmatch(pat, b.name)][0]

def grip_phone(arm, side, phone, f0, f1, blend=4):
    """phone resting across the fingers/palm (portrait), fingers wrapped round its far long edge,
    thumb on the near edge; finger curl keyed onto the mocap action between f0 and f1 (eased in/out)."""
    hb = _bone(arm, rf'(mixamorig:)?{side}Hand(_\d+)?')
    phone.parent = arm; phone.parent_type = 'BONE'; phone.parent_bone = hb.name
    # bone-parented children sit at the bone TAIL; express placement from the bone head
    L = hb.bone.length
    # phone axes (X width, Y thickness with screen on -Y, Z length) -> bone axes
    R = _Mx(((0, 0, 1), (1, 0, 0), (0, -1, 0))).to_4x4()      # rows: phone X->bone Y, Y-> -Z, Z-> X
    R = _Mx((( 0, 0, 1, 0), (1, 0, 0, 0), (0, -1, 0, 0), (0, 0, 0, 1)))
    phone.matrix_parent_inverse = _Mx.Identity(4)
    off = _V((0.0, 0.06 - L, 0.05))   # solved so every finger joint rests on the phone (no penetration)
    phone.matrix_basis = _Mx.Translation(off) @ R
    act = arm.animation_data.action
    for fname, angs in PHONE_CURL.items():
        for j, a in enumerate(angs, start=1):
            try:
                pb = _bone(arm, rf'(mixamorig:)?{side}Hand{fname}{j}(_\d+)?')
            except IndexError:
                continue
            q = _Q((1, 0, 0), math.radians(a))
            path = f'pose.bones["{pb.name}"].rotation_quaternion'
            fcs = [act.fcurves.find(path, index=k) for k in range(4)]
            pb.rotation_mode = 'QUATERNION'
            if fcs[0] is None:
                fcs = [act.fcurves.new(path, index=k, action_group=pb.name) for k in range(4)]
            for k, fc in enumerate(fcs):
                idx = {int(round(fc.keyframe_points[i].co[0])): i for i in range(len(fc.keyframe_points))}
                new = []
                for f in range(f0 - blend, f1 + blend + 1):
                    w = 1.0 if f0 <= f <= f1 else max(0.0, 1 - min(abs(f - f0), abs(f - f1)) / blend)
                    w = w * w * (3 - 2 * w)
                    base = fc.keyframe_points[idx[f]].co[1] if f in idx else (1.0 if k == 0 else 0.0)
                    v = base * (1 - w) + q[k] * w
                    if f in idx: fc.keyframe_points[idx[f]].co[1] = v
                    else: new.append((f, v))
                for f, v in new:
                    fc.keyframe_points.insert(f, v)
                fc.update()
    return phone

# ------------------------------------------------------------------ arm collision fix for lying / curled poses
def fix_arm_overlap(arm, res, segs=('torso', 'head'), tol=0.025, max_deg=45, step_deg=2.0):
    """rotate each upper arm about its shoulder, away from the body part it sinks into
    (separation direction per frame, smoothed over time), until the capsules only touch."""
    from mocap import seg_ends, _seg_dist, capsule_radii, smooth, SEGMENTS
    T = res.T; M = res.M.copy(); hips = res.hips; rad = res.rad if res.rad is not None else capsule_radii(T)
    F = len(M)
    def closest(a0, a1, b0, b1):
        # closest points between segments (per frame arrays), sampled
        best = None
        for u in np.linspace(0, 1, 9):
            pa = a0 + (a1 - a0) * u[None] if np.ndim(u) else a0 + (a1 - a0) * u
            d = b1 - b0; t = np.clip(((pa - b0) * d).sum(-1) / ((d * d).sum(-1) + 1e-12), 0, 1)
            pb = b0 + d * t[:, None]; dist = np.linalg.norm(pa - pb, axis=-1)
            if best is None: best = [dist, pa, pb]
            else:
                m = dist < best[0]; best[0] = np.where(m, dist, best[0]); best[1][m] = pa[m]; best[2][m] = pb[m]
        return best
    for side, sg in (('Left', 'l'), ('Right', 'r')):
        ia = T.map[side + 'Arm']
        desc = {ia}
        for i in T.order:
            if T.parent[i] in desc: desc.add(i)
        rotvec = np.zeros((F, 3))
        for it in range(int(max_deg / step_deg)):
            Mt = M.copy()
            ang = np.linalg.norm(rotvec, axis=1); ax = rotvec / (ang[:, None] + 1e-12)
            R = rot_axis(ax, ang)
            for i in desc: Mt[:, i] = R @ Mt[:, i]
            P = target_fk(T, Mt, hips)
            push = np.zeros((F, 3)); anybad = False
            sh = P[:, ia]
            for s1 in (f'{sg}_forearm', f'{sg}_hand'):
                if s1 not in rad: continue
                a0, a1 = seg_ends(T, s1, P)
                for s2 in segs:
                    if s2 not in rad: continue
                    b0, b1 = seg_ends(T, s2, P)
                    dist, pa, pb = closest(a0, a1, b0, b1)
                    pen = rad[s1] + rad[s2] - dist - tol
                    bad = pen > 0
                    if bad.any():
                        anybad = True
                        n = (pa - pb); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
                        lever = pa - sh
                        axis = np.cross(lever, n); axis /= np.linalg.norm(axis, axis=1, keepdims=True) + 1e-9
                        push[bad] += axis[bad]
            if not anybad: break
            nrm = np.linalg.norm(push, axis=1)
            stepv = np.where(nrm[:, None] > 0, push / (nrm[:, None] + 1e-9) * math.radians(step_deg), 0)
            rotvec = rotvec + stepv
        if np.abs(rotvec).sum() > 0:
            # widen + smooth so the correction eases in/out
            mag = np.linalg.norm(rotvec, axis=1)
            k = 4; padm = np.concatenate([np.zeros(k), mag, np.zeros(k)])
            mag2 = np.max([padm[i:i + F] for i in range(2 * k + 1)], axis=0)
            dirs = smooth(rotvec, 3.0); dirs /= np.linalg.norm(dirs, axis=1, keepdims=True) + 1e-9
            mag2 = smooth(mag2, 2.0)
            R = rot_axis(dirs, mag2)
            for i in desc: M[:, i] = R @ M[:, i]
    res.M = M
    write_action(T, M, hips, res.frames[0], res.action.name)
    return res

def settle(arm, res, floor_z=0.0):
    """stand on a floor at floor_z: shift the motion up to it, then raise the hips on any frame where
    a boot would still sink below it (mocap.fix_floor)"""
    if abs(floor_z) > 1e-4:
        lift(arm, res, floor_z)
    res.floor_z = floor_z
    return mocap.fix_floor(arm, res)

def fit_inside_x(arm, res, x_min, x_max, step=2):
    """shift the whole motion along X so every body point stays between x_min and x_max (bed head/foot rails)"""
    from mocap import body_meshes, _eval_points
    scn = bpy.context.scene; ms = body_meshes(arm); lo, hi = 9e9, -9e9
    for f in range(res.frames[0], res.frames[1] + 1, step):
        scn.frame_set(f); P = _eval_points(ms, bpy.context.evaluated_depsgraph_get(), step=3)
        lo = min(lo, P[:, 0].min()); hi = max(hi, P[:, 0].max())
    span = hi - lo; room = x_max - x_min
    dx = (x_min + x_max) / 2 - (lo + hi) / 2
    res.hips = res.hips.copy(); res.hips[:, 0] += dx
    write_action(res.T, res.M, res.hips, res.frames[0], res.action.name)
    return dx, span, room

def fix_hands_off(arm, res, hand_mesh, solids, step_deg=2.5, max_deg=40, pad=3):
    """mesh-exact: on frames where the hand mesh cuts into any of `solids` (head skin, hair, hood),
    swing that arm about its shoulder away from the head centre until the triangles no longer intersect
    (hand ends up resting on the surface). Smoothed in time."""
    from mathutils.bvhtree import BVHTree
    from mocap import smooth
    T = res.T; f0 = res.frames[0]; F = len(res.M); scn = bpy.context.scene
    def overlaps(f):
        scn.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
        def bt(o):
            e = o.evaluated_get(dg); me = e.to_mesh(); vs = [e.matrix_world @ v.co for v in me.vertices]
            t = BVHTree.FromPolygons(vs, [tuple(p.vertices) for p in me.polygons]); e.to_mesh_clear(); return t, vs
        th, hv = bt(hand_mesh); out = []
        for o in solids:
            if o.hide_render or o.hide_get(): continue
            t, _ = bt(o); out += th.overlap(t)
        return out
    ang = {s: np.zeros(F) for s in ('Left', 'Right')}
    axes = {s: np.zeros((F, 3)) for s in ('Left', 'Right')}
    base_M = res.M.copy()
    def apply_angles():
        M = base_M.copy(); P0 = target_fk(T, M, res.hips)
        for s in ('Left', 'Right'):
            ia = T.map[s + 'Arm']; desc = {ia}
            for i in T.order:
                if T.parent[i] in desc: desc.add(i)
            a = smooth(ang[s], 1.5); ax = smooth(axes[s], 1.5); ax /= np.linalg.norm(ax, axis=1, keepdims=True) + 1e-9
            R = rot_axis(ax, a)
            for i in desc: M[:, i] = R @ M[:, i]
        res.M = M; write_action(T, M, res.hips, f0, res.action.name)
    cand = list(range(f0, f0 + F))
    for it in range(int(max_deg / step_deg)):
        bad = [f for f in cand if overlaps(f)]
        if not bad: break
        cand = sorted({g for f in bad for g in range(f - pad - 2, f + pad + 3) if f0 <= g < f0 + F})
        P = target_fk(T, res.M, res.hips)
        for f in bad:
            i = f - f0; head = P[i, T.map['Head']]
            for s in ('Left', 'Right'):
                hnd = P[i, T.map[s + 'Hand']]; sh = P[i, T.map[s + 'Arm']]
                if np.linalg.norm(hnd - head) > 0.25: continue
                ax = np.cross(hnd - sh, hnd - head); n = np.linalg.norm(ax)
                if n < 1e-6: continue
                for k in range(max(0, i - pad), min(F, i + pad + 1)):
                    axes[s][k] = ax / n; ang[s][k] = max(ang[s][k], ang[s][i] + math.radians(step_deg) * (1 if k == i else 0))
                ang[s][i] += 0  # already raised above
        apply_angles()
    final = [f for f in range(f0, f0 + F) if overlaps(f)]
    print('fix_hands_off: frames still touching inside', len(final))
    return res

def steady_arm_fix(arm, res, side, hand_mesh, solids, sample=6, max_deg=30):
    """for near-still poses: find ONE small constant rotation of the upper arm (about the shoulder,
    around the body's own axes) that keeps the hand out of the head/hair AND the forearm out of the
    torso/head on every frame. Tries the smallest angles first."""
    from mathutils.bvhtree import BVHTree
    from mocap import capsule_radii, seg_ends, _seg_dist
    T = res.T; f0 = res.frames[0]; F = len(res.M); scn = bpy.context.scene
    base = res.M.copy(); rad = res.rad if res.rad is not None else capsule_radii(T)
    ia = T.map[side + 'Arm']; desc = {ia}
    for i in T.order:
        if T.parent[i] in desc: desc.add(i)
    sg = side[0].lower()
    def body_axes(P):
        up = P[:, T.map['Neck']] - P[:, T.map['Hips']]; up /= np.linalg.norm(up, axis=1, keepdims=True)
        lr = P[:, T.map['LeftUpLeg']] - P[:, T.map['RightUpLeg']]; lr /= np.linalg.norm(lr, axis=1, keepdims=True)
        fw = np.cross(up, lr); return up, lr, fw
    P0 = target_fk(T, base, res.hips); up, lr, fw = body_axes(P0)
    def mesh_bad(frames):
        n = 0
        for f in frames:
            scn.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
            def bt(o):
                e = o.evaluated_get(dg); me = e.to_mesh(); vs = [e.matrix_world @ v.co for v in me.vertices]
                t = BVHTree.FromPolygons(vs, [tuple(p.vertices) for p in me.polygons]); e.to_mesh_clear(); return t
            th = bt(hand_mesh)
            n += sum(len(th.overlap(bt(o))) for o in solids)
        return n
    def caps_bad(M):
        P = target_fk(T, M, res.hips); worst = 0
        for s1 in (f'{sg}_forearm', f'{sg}_hand'):
            for s2 in ('torso', 'head'):
                if s1 in rad and s2 in rad:
                    d = _seg_dist(*seg_ends(T, s1, P), *seg_ends(T, s2, P))
                    worst = max(worst, float((rad[s1] + rad[s2] - d).max()))
        return worst
    frames = list(range(f0, f0 + F, sample))
    tried = []
    for deg in range(4, max_deg + 1, 4):
        for name, axis in (('fw+', fw), ('fw-', -fw), ('lr+', lr), ('lr-', -lr), ('up+', up), ('up-', -up)):
            M = base.copy(); R = rot_axis(axis, np.full(F, math.radians(deg)))
            for i in desc: M[:, i] = R @ M[:, i]
            cb = caps_bad(M)
            if cb > 0.035: continue
            res.M = M; write_action(T, M, res.hips, f0, res.action.name)
            mb = mesh_bad(frames)
            tried.append((deg, name, round(cb, 3), mb))
            if mb == 0:
                full = mesh_bad(range(f0, f0 + F))
                if full == 0:
                    print('steady_arm_fix', side, deg, name, 'capsule', round(cb, 3)); return res
    res.M = base; write_action(T, base, res.hips, f0, res.action.name)
    print('steady_arm_fix: no clean solution', tried[:12]); return res

def level_head(arm, res, target_deg=5.0, max_fix=35.0):
    """keep the head pitched about target_deg forward (calm, upright) by countering the clip's own droop, smoothed"""
    from mocap import smooth
    T = res.T; P = target_fk(T, res.M, res.hips)
    hv = P[:, T.map['Head']] - P[:, T.map['Neck']]
    side = P[:, T.map['LeftUpLeg']] - P[:, T.map['RightUpLeg']]; side /= np.linalg.norm(side, axis=1, keepdims=True)
    fwd = np.cross(side, np.array([0, 0, 1.0])); fwd /= np.linalg.norm(fwd, axis=1, keepdims=True)
    pitch = np.degrees(np.arctan2((hv * fwd).sum(1), hv[:, 2]))      # + = chin forward/down
    fix = np.clip(smooth(target_deg - pitch, 6.0), -max_fix, max_fix)
    tilt = np.degrees(np.arctan2((hv * side).sum(1), hv[:, 2]))      # sideways lean of the head toward his left
    rfix = np.clip(smooth(-tilt * 0.85, 6.0), -max_fix, max_fix)
    head_layer(arm, res, pitch=[(res.frames[0] + i, fix[i]) for i in range(len(fix))])
    # measure the roll sign once: apply a test roll and keep the direction that reduces the tilt
    P2 = target_fk(T, res.M, res.hips); hv2 = P2[:, T.map['Head']] - P2[:, T.map['Neck']]
    base_t = np.degrees(np.arctan2((hv2 * side).sum(1), hv2[:, 2]))
    M0 = res.M.copy()
    head_layer(arm, res, roll=[(res.frames[0], 10.0)])
    P3 = target_fk(T, res.M, res.hips); hv3 = P3[:, T.map['Head']] - P3[:, T.map['Neck']]
    sgn = 1.0 if (np.degrees(np.arctan2((hv3 * side).sum(1), hv3[:, 2])) - base_t).mean() > 0 else -1.0
    res.M = M0
    rf = np.clip(smooth(-base_t * 0.85, 6.0), -max_fix, max_fix) * sgn
    return head_layer(arm, res, roll=[(res.frames[0] + i, rf[i]) for i in range(len(rf))])
