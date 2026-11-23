"""scene assembly used by stills + shots"""
import sys; sys.path.insert(0,'/home/user/My-videos/selfie_short/scripts')
from lib import *

def seat_of(ch, res, frames=None):
    """lowest point of the buttocks/thighs under the hips (= where the seat top must be),
    and the mean hips xy, over the clip"""
    T = res.T; arm = ch['arm']
    meshes = mocap.body_meshes(arm)
    labels = mocap.vertex_parts(meshes, step=1)
    sel_part = np.array([mocap._part_group(l) in ('hips', 'thigh') for l in labels])
    P = mocap.target_fk(T, res.M, res.hips)
    hz = P[:, T.map['Hips'], 2]
    frames = frames or [f for f in range(0, len(P), 5) if hz[f] < hz.min() + 0.04]
    low = np.inf; hx = []
    for f in frames:
        bpy.context.scene.frame_set(res.frames[0] + f)
        pts = mocap._eval_points(meshes, bpy.context.evaluated_depsgraph_get(), step=1)[sel_part]
        h = P[f, T.map['Hips']]; hx.append(h[:2])
        d = np.linalg.norm(pts[:, :2] - h[:2], axis=1)
        low = min(low, pts[d < 0.15, 2].min())
    return np.mean(hx, 0), low - 0.003


def sit_on(ch, seq, hips_xy, heading=0.0, start_frame=1):
    """apply a seated mocap with the hips over hips_xy. returns res, seat_top"""
    res = mocap.apply(ch['arm'], seq, start_frame=start_frame, at=(0, 0), heading=heading)
    h, top = seat_of(ch, res)
    at = (hips_xy[0] - h[0], hips_xy[1] - h[1])
    res = mocap.apply(ch['arm'], seq, start_frame=start_frame, at=at, heading=heading)
    return res, top


def living_set(seat_top):
    """living room scaled so the sofa seat (0.62 m above its floor) = seat_top"""
    objs = living_room()
    s = seat_top / 0.62
    root = group(objs, 'LivingRoom', (0, 0, -0.02 * s), 0, s)
    sofa = [o for o in objs if o.name in ('Object_7', 'Object_30')]
    # ceiling (the model is open at the top): plaster plane at the wall tops, lit from below
    bpy.context.view_layer.update()
    b = bounds(objs)
    c = ground_plane('Ceiling', 1, pbr_mat('ceil', PH + 'painted_plaster_wall', scale=0.5), ((b[0][0] + b[1][0]) / 2, (b[0][1] + b[1][1]) / 2, b[1][2] - 0.005),
                     sx=b[1][0] - b[0][0], sy=b[1][1] - b[0][1])
    c.rotation_euler = (math.pi, 0, 0)
    for x in (-0.5, 0.35):
        for y in (0.25, 0.7):
            L = area_light('ceilL', (b[0][0] + (b[1][0] - b[0][0]) * (0.5 + x), b[0][1] + (b[1][1] - b[0][1]) * y, b[1][2] - 0.08),
                           (b[0][0] + (b[1][0] - b[0][0]) * (0.5 + x), b[0][1] + (b[1][1] - b[0][1]) * y, 0), 140, 1.2, (1, 0.96, 0.9))
    return root, objs, sofa, s

def hand_frame(ch, side, frame):
    bpy.context.scene.frame_set(frame)
    arm = ch['arm']; pb = [p for p in arm.pose.bones if p.name.startswith(f'mixamorig:{side}Hand_')][0]
    M = arm.matrix_world @ pb.matrix
    mid = [p for p in arm.pose.bones if p.name.startswith(f'mixamorig:{side}HandMiddle1')][0]
    knuck = arm.matrix_world @ mid.head
    return pb, M, np.array(M.translation), np.array(knuck)

def attach(obj, ch, bone_prefix):
    arm = ch['arm']; pb = [p for p in arm.pose.bones if p.name.startswith(bone_prefix)][0]
    mw = obj.matrix_world.copy()
    obj.parent = arm; obj.parent_type = 'BONE'; obj.parent_bone = pb.name
    obj.matrix_parent_inverse = Matrix.Identity(4)
    bpy.context.view_layer.update()
    obj.matrix_world = mw

def phone_in_hand(ch, ph, side, frame, look_target):
    """place the phone in the palm at `frame`: screen facing look_target, long axis along the hand,
    resting on the fingers; then parent to the hand bone"""
    pb, M, wrist, knuck = hand_frame(ch, side, frame)
    along = knuck - wrist; along /= np.linalg.norm(along)
    to_eye = np.array(look_target) - (wrist + knuck) / 2; to_eye /= np.linalg.norm(to_eye)
    z = to_eye - along * (to_eye @ along); z /= np.linalg.norm(z)     # screen normal
    y = along                                                           # phone top toward fingertips
    x = np.cross(y, z)
    R = Matrix(np.stack([x, y, z], 1).tolist())
    c = wrist + along * 0.085 + z * 0.022
    ph.matrix_world = Matrix.LocRotScale(Vector(c), R.to_quaternion(), Vector((1, 1, 1)))
    attach(ph, ch, f'mixamorig:{side}Hand_')


UPPER = ('Spine1', 'Spine2', 'Neck', 'Head', 'LeftShoulder', 'RightShoulder', 'LeftArm', 'RightArm',
         'LeftForeArm', 'RightForeArm', 'LeftHand', 'RightHand')

def _basis(T, M):
    B = np.empty_like(M)
    for i in range(M.shape[1]):
        p = T.parent[i]
        B[:, i] = T.R[i].T @ M[:, i] if p < 0 else T.R[i].T @ T.R[p] @ np.swapaxes(M[:, p], -1, -2) @ M[:, i]
    return B

def _fk_rot(T, B):
    M = np.empty_like(B)
    for i in T.order:
        p = T.parent[i]
        M[:, i] = T.R[i] @ B[:, i] if p < 0 else M[:, p] @ T.R[p].T @ T.R[i] @ B[:, i]
    return M

def layered(ch, low_seq, up_seq, at=(0, 0), heading=0.0, start_frame=1, up_shift=0, right_seq=None, arms_seq=None):
    """real mocap on both halves: hips + legs + lower spine from low_seq,
    upper spine / neck / head / arms / hands (+fingers) from up_seq"""
    arm = ch['arm']
    ru = mocap.apply(arm, up_seq, start_frame=start_frame, at=at, heading=heading, plant_feet=False, fix_arm_collisions=False)
    rl = mocap.apply(arm, low_seq, start_frame=start_frame, at=at, heading=heading)
    T = rl.T
    Bl = _basis(T, rl.M); Bu = _basis(T, ru.M)
    F = len(Bl)
    idx = np.clip(np.arange(F) + up_shift, 0, len(Bu) - 1)
    up = set()
    for c in UPPER:
        i = T.j(c)
        if i is not None: up.add(i)
    for i in T.order:                      # fingers etc: children of the hands
        if T.parent[i] in up and canonical_is_hand_child(T, i): up.add(i)
    for i in up:
        Bl[:, i] = Bu[idx, i]
    if arms_seq is not None:           # both arms (+hands, fingers) from another real clip
        ra = mocap.apply(arm, arms_seq, start_frame=start_frame, at=at, heading=heading, plant_feet=False, fix_arm_collisions=False)
        Ba = _basis(T, ra.M); ia = np.clip(np.arange(F), 0, len(Ba) - 1)
        aset = {T.j(c) for c in ('LeftShoulder', 'LeftArm', 'LeftForeArm', 'LeftHand', 'RightShoulder', 'RightArm', 'RightForeArm', 'RightHand') if T.j(c) is not None}
        for i in T.order:
            if T.parent[i] in aset and canonical_is_hand_child(T, i): aset.add(i)
        for i in aset:
            Bl[:, i] = Ba[ia, i]
    if right_seq is not None:          # right arm (+hand, fingers) from a third real clip
        rr = mocap.apply(arm, right_seq, start_frame=start_frame, at=at, heading=heading, plant_feet=False, fix_arm_collisions=False)
        Br = _basis(T, rr.M); ir = np.clip(np.arange(F), 0, len(Br) - 1)
        rset = {T.j(c) for c in ('RightShoulder', 'RightArm', 'RightForeArm', 'RightHand') if T.j(c) is not None}
        for i in T.order:
            if T.parent[i] in rset and canonical_is_hand_child(T, i): rset.add(i)
        for i in rset:
            Bl[:, i] = Br[ir, i]
    M = _fk_rot(T, Bl)
    M = mocap.fix_arms(T, M, rl.hips, rl.rad or mocap.capsule_radii(T))
    rl.M = M
    rl.action = mocap.write_action(T, M, rl.hips, start_frame, 'layered_' + ch['name'])
    return rl

def canonical_is_hand_child(T, i):
    n = mocap.canonical(T.bnames[i])
    return 'Hand' in n or n.endswith('_End')


def mapply(arm, seq, at=(0, 0), heading=0.0, **kw):
    """mocap.apply with the 'at' position fixed (the library rotates 'at' by the heading)"""
    r = math.radians(-heading)
    at2 = (at[0] * math.cos(r) - at[1] * math.sin(r), at[0] * math.sin(r) + at[1] * math.cos(r))
    return mocap.apply(arm, seq, at=at2, heading=heading, **kw)


def hand_verts_idx(body, arm, side, thr=0.4):
    """indices of body vertices skinned mostly to one hand (palm + fingers)"""
    names = {g.index for g in body.vertex_groups if g.name.startswith(f'mixamorig:{side}Hand')}
    idx = []
    for v in body.data.vertices:
        w = sum(g.weight for g in v.groups if g.group in names)
        if w > thr: idx.append(v.index)
    return np.array(idx)


def rest_phone_on_hand(ph, body, arm, frames, sides=('Left',), half=(0.037, 0.078, 0.0045), margin=0.0015, smooth=2.0):
    """per frame: hand skin vertices that are inside the phone (footprint) on the palm side push the
    phone out along its screen normal so it rests ON the hand. Returns per-frame (shift, remaining hits)."""
    hx, hy, hz = half
    idx = {s: hand_verts_idx(body, arm, s) for s in sides}
    shifts = []; F = list(frames)
    dg = bpy.context.evaluated_depsgraph_get()
    for f in F:
        bpy.context.scene.frame_set(f)
        e = body.evaluated_get(dg); me = e.to_mesh()
        co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
        mw = np.array(e.matrix_world); e.to_mesh_clear()
        Pi = np.array(ph.matrix_world.inverted())
        best = -1.0
        for s in sides:
            v = co[idx[s]] @ mw[:3, :3].T + mw[:3, 3]
            q = v @ Pi[:3, :3].T + Pi[:3, 3]
            fp = (np.abs(q[:, 0]) < hx + margin) & (np.abs(q[:, 1]) < hy + margin) & (q[:, 2] < hz) & (q[:, 2] > -0.06)
            if fp.any():
                best = max(best, (q[fp, 2] + hz + margin).max())
        shifts.append(best if best > -1.0 else 0.0)
    sh = np.array(shifts)
    # smooth (never below the needed value): running max then gaussian
    from scipy.ndimage import gaussian_filter1d, maximum_filter1d
    sh = gaussian_filter1d(maximum_filter1d(sh, 3), smooth)
    hits = []
    for f, d in zip(F, sh):
        fc = [c for c in ph.animation_data.action.fcurves if c.data_path == 'location']
        bpy.context.scene.frame_set(f)
        n = ph.matrix_world.to_3x3() @ Vector((0, 0, 1))
        loc = ph.matrix_world.translation + n * float(d)
        ph.location = loc; ph.keyframe_insert('location', frame=f)
    return sh


def phone_clear_offset(ph, body, arm, frames, half=(0.037, 0.078, 0.0042), sides=('Left', 'Right'), margin=0.0012):
    """find the smallest constant local offset (dx, dy, dz) of the phone so that no hand vertex is inside it
    on the sampled frames, then apply it to every key. Returns (offset, worst remaining hits)."""
    hx, hy, hz = half
    idx = {sd: hand_verts_idx(body, arm, sd, 0.2) for sd in sides}
    dg = bpy.context.evaluated_depsgraph_get()
    samples = []
    for f in frames:
        bpy.context.scene.frame_set(f)
        e = body.evaluated_get(dg); me = e.to_mesh()
        co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
        mw = np.array(e.matrix_world); e.to_mesh_clear()
        Pi = np.array(ph.matrix_world.inverted())
        q = np.concatenate([(co[ix] @ mw[:3, :3].T + mw[:3, 3]) @ Pi[:3, :3].T + Pi[:3, 3] for ix in idx.values()])
        samples.append(q[(np.abs(q[:, 0]) < hx + 0.03) & (np.abs(q[:, 1]) < hy + 0.03) & (np.abs(q[:, 2]) < 0.05)])
    best = None
    for dz in np.arange(0, 0.026, 0.001):
        for dx in np.arange(-0.02, 0.021, 0.002):
            for dy in (0.0, -0.01, 0.01, -0.02, 0.02):
                hits = 0
                for q in samples:
                    r = q - [dx, dy, dz]
                    hits += int(((np.abs(r[:, 0]) < hx + margin) & (np.abs(r[:, 1]) < hy + margin) & (np.abs(r[:, 2]) < hz + margin)).sum())
                    if hits: break
                if hits == 0:
                    cost = dz * 2 + abs(dx) + abs(dy)
                    if best is None or cost < best[0]:
                        best = (cost, dx, dy, dz)
        if best is not None and dz > best[3] + 0.004:
            break
    if best is None:
        print('NO CLEAR OFFSET FOUND'); return None
    _, dx, dy, dz = best
    from mathutils import Vector
    for f in range(min(frames), max(frames) + 1):
        bpy.context.scene.frame_set(f)
        M = ph.matrix_world
        ph.location = M @ Vector((dx, dy, dz)); ph.keyframe_insert('location', frame=f)
    return (dx, dy, dz)


def phone_fix_frames(ph, body, arm, frames, half=(0.0375, 0.0785, 0.0044), sides=('Left', 'Right')):
    """per frame: smallest move along the phone normal (up or down, <=3 cm) that leaves no hand vertex
    inside it; moves are smoothed over neighbouring frames"""
    hx, hy, hz = half
    idx = {sd: hand_verts_idx(body, arm, sd, 0.2) for sd in sides}
    dg = bpy.context.evaluated_depsgraph_get()
    F = list(frames); need = np.zeros(len(F))
    for k, f in enumerate(F):
        bpy.context.scene.frame_set(f)
        e = body.evaluated_get(dg); me = e.to_mesh()
        co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
        mw = np.array(e.matrix_world); e.to_mesh_clear()
        Pi = np.array(ph.matrix_world.inverted())
        q = np.concatenate([(co[ix] @ mw[:3, :3].T + mw[:3, 3]) @ Pi[:3, :3].T + Pi[:3, 3] for ix in idx.values()])
        q = q[(np.abs(q[:, 0]) < hx) & (np.abs(q[:, 1]) < hy)]
        if not ((np.abs(q[:, 2]) < hz).any()):
            continue
        for d in sorted(np.arange(-0.05, 0.0501, 0.001), key=abs):
            if not (np.abs(q[:, 2] - d) < hz).any():
                need[k] = d; break
    from scipy.ndimage import gaussian_filter1d
    sm = gaussian_filter1d(need, 1.5)
    sm = np.where(np.abs(need) > np.abs(sm), need, sm)
    from mathutils import Vector
    moved = 0
    for k, f in enumerate(F):
        if abs(sm[k]) < 1e-5: continue
        bpy.context.scene.frame_set(f)
        ph.location = ph.matrix_world @ Vector((0, 0, float(sm[k]))); ph.keyframe_insert('location', frame=f); moved += 1
    print('phone_fix_frames: moved', moved, 'frames, max', round(float(np.abs(sm).max()) * 100, 2), 'cm')


def hand_off_prop(ch, res, prop, side='Right', margin=0.004, passes=3):
    """lift one hand out of a (moving) prop with arm IK along the prop's surface normal, eased"""
    from mathutils.bvhtree import BVHTree
    T = res.T; arm = ch['arm']
    meshes = mocap.body_meshes(arm); labels = mocap.vertex_parts(meshes, step=1)
    msk = np.array([l.startswith(side + 'Hand') for l in labels])
    parts = [prop] + [c for c in prop.children if c.type == 'MESH']
    worst = 0
    for _ in range(passes):
        F = len(res.M); push = np.zeros((F, 3))
        for f in range(F):
            bpy.context.scene.frame_set(res.frames[0] + f)
            dg = bpy.context.evaluated_depsgraph_get()
            hp = mocap._eval_points(meshes, dg, step=1)[msk]
            for ob in parts:
                mw = np.array(ob.matrix_world); mwi = np.linalg.inv(mw)
                lp = hp @ mwi[:3, :3].T + mwi[:3, 3]
                lo, hi = np.array(ob.bound_box).min(0), np.array(ob.bound_box).max(0)
                sel = lp[np.all((lp > lo - 0.004) & (lp < hi + 0.004), axis=1)]
                if not len(sel): continue
                tree = BVHTree.FromObject(ob, dg)
                for p in sel:
                    loc, nrm, _, dd = tree.find_nearest(Vector(p))
                    if loc is None or (Vector(p) - loc).dot(nrm) >= 0: continue
                    n = mw[:3, :3] @ np.array(nrm); n /= np.linalg.norm(n)
                    dd = dd * np.linalg.norm(mw[:3, 0]) + margin
                    cur = push[f] @ n
                    if dd > cur: push[f] += n * (dd - cur)
        mag = np.linalg.norm(push, axis=1)
        if mag.max() < 1e-4: break
        worst = max(worst, float(mag.max()))
        from scipy.ndimage import maximum_filter1d, gaussian_filter1d
        wide = np.stack([gaussian_filter1d(maximum_filter1d(push[:, k], 5, mode='nearest') if push[:, k].max() > -push[:, k].min()
                                           else -maximum_filter1d(-push[:, k], 5, mode='nearest'), 1.5) for k in range(3)], 1)
        P = mocap.target_fk(T, res.M, res.hips)
        res.M = mocap.arm_ik(T, res.M, res.hips, side, P[:, T.map[side + 'Hand']] + wide, P)
        mocap.write_action(T, res.M, res.hips, res.frames[0], res.action.name)
    print('hand_off_prop', side, 'max push cm', round(worst * 100, 2))
    return worst


def fit_phone_in_left_hand(ch, ph, frames, ref_frame):
    """same fit as the home scene: phone resting on the left palm/fingers, screen toward the eyes,
    found by search (no skin inside), keyed for every frame relative to the hand bone"""
    from mathutils import Euler
    d = ch; arm = d['arm']
    eyes_obj = [o for o in d['meshes'] if len(o.data.vertices) == 804][0]
    LH = hand_verts_idx(d['body'], arm, 'Left', 0.2)
    def hand_M(f):
        bpy.context.scene.frame_set(f)
        pb = [p for p in arm.pose.bones if p.name.startswith('mixamorig:LeftHand_')][0]
        return arm.matrix_world @ pb.matrix
    f = ref_frame
    bpy.context.scene.frame_set(f)
    bn = lambda n: [p for p in arm.pose.bones if p.name.startswith('mixamorig:Left' + n + '_')][0]
    W = arm.matrix_world
    h = np.array(W @ bn('Hand').head); m1 = np.array(W @ bn('HandMiddle1').head)
    E = mesh_points(eyes_obj).mean(0)
    y = m1 - h; y /= np.linalg.norm(y)
    nrm = E - (h + m1) / 2; nrm -= y * (nrm @ y); nrm /= np.linalg.norm(nrm)
    x = np.cross(y, nrm)
    dg = bpy.context.evaluated_depsgraph_get(); e = d['body'].evaluated_get(dg); me = e.to_mesh()
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    mw = np.array(e.matrix_world); e.to_mesh_clear()
    c0 = (h + m1) / 2
    V = co[LH] @ mw[:3, :3].T + mw[:3, 3] - c0
    B0 = np.stack([x, y, nrm], 1); best = None
    for rx in range(-30, 31, 6):
        for ry in range(-30, 31, 6):
            B = B0 @ np.array(Euler((math.radians(rx), math.radians(ry), 0)).to_matrix())
            L = V @ B
            for dx in np.arange(-0.03, 0.031, 0.01):
                for dy in np.arange(-0.02, 0.061, 0.01):
                    fp = (np.abs(L[:, 0] - dx) < 0.0385) & (np.abs(L[:, 1] - dy) < 0.0795)
                    if fp.sum() < 20: continue
                    lz = L[fp, 2]; dz = lz.max() + 0.0054
                    sup = int((lz > lz.max() - 0.004).sum())
                    cost = -sup + 400 * (abs(dx) + abs(dy - 0.02)) + 0.3 * (abs(rx) + abs(ry)) + 2000 * max(0, dz - 0.03)
                    if best is None or cost < best[0]: best = (cost, B, dx, dy, dz)
    _, B, dx, dy, dz = best
    P = Matrix.LocRotScale(Vector(c0 + B @ np.array([dx, dy, dz])), Matrix(B.tolist()).to_quaternion(), Vector((1, 1, 1)))
    O = hand_M(f).inverted() @ P
    ph.rotation_mode = 'QUATERNION'
    for f in frames:
        ph.matrix_world = hand_M(f) @ O
        ph.keyframe_insert('location', frame=f); ph.keyframe_insert('rotation_quaternion', frame=f)


def head_turn(ch, res, deg, f_in, f_out=None, ramp=10):
    """small head + neck turn (allowed on top of mocap), eased in at f_in and out at f_out (scene frames)"""
    T = res.T; M = res.M.copy()
    F = len(M); t = np.arange(F) + res.frames[0]
    w = np.clip((t - f_in) / ramp, 0, 1)
    if f_out is not None: w = np.minimum(w, np.clip((f_out - t) / ramp, 0, 1))
    w = w * w * (3 - 2 * w)
    for bone, share in (('Neck', 0.4), ('Head', 0.6)):
        ib = T.j(bone)
        R = mocap.rot_axis(np.array([0, 0, 1.0]), np.radians(deg * share) * w)
        desc = {ib}
        for i in T.order:
            if T.parent[i] in desc: desc.add(i)
        # rotate about the bone's own pivot: rotations in world are applied to the chain
        for i in desc:
            M[:, i] = R @ M[:, i]
    res.M = M
    mocap.write_action(T, M, res.hips, res.frames[0], res.action.name)
    return res
