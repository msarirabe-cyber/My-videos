"""Ledge hang for skyscraper_short: real CMU hang (hang_pullup) on the arms/torso, legs masked
with the straight standing legs of idle_still (both mocap), wrists IK'd to the parapet edge,
hands turned palm-down over the edge, fingers curled over the top, then the whole body moved so
the hand skin touches the top (0-3 mm) and nothing goes inside the parapet.

    res = grip.hang(arm, meshes, ledge, t_clip=3.1, frames=(1, 20))
"""
import math
import numpy as np
import bpy
from mathutils import Vector
import mocap

LEGS = ['LeftUpLeg', 'LeftLeg', 'LeftFoot', 'LeftToeBase', 'RightUpLeg', 'RightLeg', 'RightFoot', 'RightToeBase']
FINGERS = ('Index', 'Middle', 'Ring', 'Pinky')
CURL = (12.0, 88.0, 22.0)          # crimp: MCP slight, PIP bent over the corner, DIP pads on the top
THUMB = (8.0, 10.0, 8.0)
HAND_UP = 84.0                     # wrist ~straight: hand points up along the forearm, palm against the face
HALF_GRIP = 0.23                   # wrists 46 cm apart (a bit wider than the shoulders)


def _ortho(a, b):
    a = a / np.linalg.norm(a)
    b = b - a * a.dot(b); b = b / np.linalg.norm(b)
    return np.stack([a, b, np.cross(a, b)], 1)


def _palm_rest(T, side):
    sgn = 1 if side == 'Left' else -1
    h, i1, p1 = T.j(side + 'Hand'), T.j(side + 'HandIndex1'), T.j(side + 'HandPinky1')
    n = sgn * np.cross(T.H[i1] - T.H[h], T.H[p1] - T.H[h])
    return -n / np.linalg.norm(n)          # palm side (mocap._finger_curl curls toward -n)


def pose_hand(T, M, side, fdir, palm, curl=CURL, thumb=THUMB):
    """set the hand's world rotation (fingers along fdir, palm toward `palm`) and curl the fingers"""
    M = M.copy()
    ih = T.j(side + 'Hand')
    R = T.R[ih]
    yl = np.array([0, 1.0, 0])
    nl = R.T @ _palm_rest(T, side)
    A = _ortho(yl, nl)
    B = _ortho(np.asarray(fdir, float), np.asarray(palm, float))
    W = B @ A.T
    Mh = W @ R.T
    M[:, ih] = Mh
    n_rest = -_palm_rest(T, side)
    for f in FINGERS + ('Thumb',):
        angs = thumb if f == 'Thumb' else curl
        acc = 0.0
        for k in (1, 2, 3):
            b = T.j(f'{side}Hand{f}{k}'); c = T.j(f'{side}Hand{f}{k + 1}')
            if b is None:
                continue
            d = (T.H[c] - T.H[b]) if c is not None else (T.H[b] - T.H[T.parent[b]])
            ax = np.cross(n_rest, d); ax = ax / (np.linalg.norm(ax) + 1e-12)
            if f == 'Thumb':
                ax = ax * 0.6 + n_rest * 0.4; ax /= np.linalg.norm(ax)
            acc += math.radians(angs[k - 1])
            Rk = mocap.rot_axis(ax, acc)                   # rest-world rotation about the curl axis
            M[:, b] = Mh @ Rk
    return M


def _pb(arm, T, c):
    return arm.pose.bones[T.bnames[T.j(c)]]


def _w(arm, pb):
    return arm.matrix_world @ pb.matrix


def _rotate_world(arm, pb, R3):
    """rotate a pose bone by world rotation R3 (3x3 Matrix) about its own head"""
    from mathutils import Matrix
    Mw = _w(arm, pb)
    h = Mw.translation.copy()
    Mn = Matrix.Translation(h) @ R3.to_4x4() @ Matrix.Translation(-h) @ Mw
    loc0 = pb.location.copy()
    pb.matrix = arm.matrix_world.inverted() @ Mn
    pb.location = loc0                     # rotation only: never leave an unkeyed location offset on the bone
    bpy.context.view_layer.update()


def _hand_frame(arm, T, side):
    """current world finger direction and palm normal measured on the posed rig"""
    sgn = 1 if side == 'Left' else -1
    h = np.array(_w(arm, _pb(arm, T, side + 'Hand')).translation)
    i1 = np.array(_w(arm, _pb(arm, T, side + 'HandIndex1')).translation)
    p1 = np.array(_w(arm, _pb(arm, T, side + 'HandPinky1')).translation)
    m1 = np.array(_w(arm, _pb(arm, T, side + 'HandMiddle1')).translation)
    n = sgn * np.cross(i1 - h, p1 - h)
    return (m1 - h) / np.linalg.norm(m1 - h), -n / np.linalg.norm(n)


def orient_hands(arm, T, frames, fdir, palm, curl=CURL, thumb=THUMB, fit_palm=True, sides=('Left', 'Right')):
    """per frame: turn each hand so its fingers point along fdir with the palm toward `palm`, then
    curl the finger joints toward the palm (joint by joint, about each joint's own head). Keys it."""
    from mathutils import Matrix
    sc = bpy.context.scene
    for f in frames:
        sc.frame_set(f)
        for sd in sides:
            hb = _pb(arm, T, sd + 'Hand')
            cf, cp = _hand_frame(arm, T, sd)
            A = _ortho(cf, cp); B = _ortho(np.asarray(fdir, float), np.asarray(palm, float))
            _rotate_world(arm, hb, Matrix((B @ A.T).tolist()))
            hb.keyframe_insert('rotation_quaternion', frame=f)
            for fg in FINGERS + ('Thumb',):
                angs = thumb if fg == 'Thumb' else curl
                for k in (1, 2, 3):
                    if T.j(f'{sd}Hand{fg}{k}') is None:
                        continue
                    pb = _pb(arm, T, f'{sd}Hand{fg}{k}')
                    nxt = T.j(f'{sd}Hand{fg}{k + 1}')
                    a = np.array(_w(arm, pb).translation)
                    b = np.array(_w(arm, arm.pose.bones[T.bnames[nxt]]).translation) if nxt is not None else a + np.array(_w(arm, pb).to_3x3().col[1])
                    d = (b - a) / np.linalg.norm(b - a)
                    _, cp = _hand_frame(arm, T, sd)
                    ax = np.cross(-cp, d)
                    if fg == 'Thumb':
                        ax = ax * 0.6 - cp * 0.4
                    ax /= np.linalg.norm(ax)
                    _rotate_world(arm, pb, Matrix.Rotation(math.radians(angs[k - 1]), 3, Vector(ax.tolist())))
                    pb.keyframe_insert('rotation_quaternion', frame=f)


def _hand_verts(meshes, arm, side):
    """world coords of the body-mesh vertices driven mostly by this hand / its fingers"""
    dg = bpy.context.evaluated_depsgraph_get()
    out = []
    for o in meshes:
        if not o.data.materials or not o.data.materials[0].name.startswith('AvatarBody'):
            continue
        names = {g.index: g.name for g in o.vertex_groups}
        idx = []
        for v in o.data.vertices:
            best, bw = '', 0
            for g in v.groups:
                if g.weight > bw:
                    best, bw = names.get(g.group, ''), g.weight
            if (side + 'Hand') in best:
                idx.append(v.index)
        e = o.evaluated_get(dg); me = e.to_mesh()
        co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co)
        co = co.reshape(-1, 3)[idx]
        mw = np.array(e.matrix_world); e.to_mesh_clear()
        out.append(co @ mw[:3, :3].T + mw[:3, 3])
    return np.concatenate(out)


def _body_verts(meshes, step=3):
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    for o in meshes:
        e = o.evaluated_get(dg); me = e.to_mesh()
        co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co)
        mw = np.array(e.matrix_world); e.to_mesh_clear()
        pts.append((co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3])[::step])
    return np.concatenate(pts)


def hang(arm, meshes, ledge, t_clip=3.1, hold=1.0, heading=180.0, start_frame=1):
    """static ledge hang held for `hold` s. ledge = world Vector of the top front edge at the
    middle of his grip; the building is on the +Y side, top surface at ledge.z."""
    root = arm
    while root.parent is not None:
        root = root.parent
    L = np.array(ledge)
    # 1) straight legs from the standing idle clip (mask source)
    root.location = (L[0], L[1] - 0.3, L[2] - 2.0); bpy.context.view_layer.update()
    s_idle = mocap.Sequence(); s_idle.add('idle_still', start=1.0, end=1.2, hold=hold)
    r_idle = mocap.apply(arm, s_idle, start_frame=start_frame, at=(L[0], L[1] - 0.3), heading=heading,
                         floor_z=L[2] - 2.0)
    legs_M = {c: r_idle.M[:, r_idle.T.j(c)].copy() for c in LEGS}
    # 2) the real hang (arms over the head, body hanging)
    s = mocap.Sequence(); s.add('hang_pullup', start=t_clip, end=t_clip + 0.2, hold=hold)
    res = mocap.apply(arm, s, start_frame=start_frame, at=(L[0], L[1] - 0.3), heading=heading,
                      floor_z=L[2] - 2.0, plant_feet=False)
    T, M, hips = res.T, res.M.copy(), res.hips.copy()
    n = min(len(M), len(next(iter(legs_M.values()))))
    M, hips = M[:n], hips[:n]
    for c in LEGS:
        M[:, T.j(c)] = legs_M[c][:n]
    # 3) wrists to the edge (just in front of the face, a little below the top), hands over the top,
    #    then fit on the real skin: body clear of the parapet face, hand skin touching the top
    side_x = {'Left': -HALF_GRIP, 'Right': +HALF_GRIP}      # facing +Y: his left hand is at -X
    M0, hips0 = M, hips
    a = math.radians(HAND_UP)
    fdir = np.array([0.0, math.cos(a), math.sin(a)])
    palm = np.array([0.0, math.sin(a), -math.cos(a)])        # palm toward the wall face
    body_dy, wr_dz, wr_dy = 0.0, -0.05, 0.0
    for it in range(14):
        wr_tgt = {sd: np.array([L[0] + side_x[sd], L[1] - 0.035 + wr_dy, L[2] - 0.03 + wr_dz]) for sd in side_x}
        P = mocap.target_fk(T, M0, hips0)
        mid_now = (P[:, T.j('LeftHand')] + P[:, T.j('RightHand')]) / 2
        mid_tgt = (wr_tgt['Left'] + wr_tgt['Right']) / 2
        hips = hips0 + (mid_tgt - mid_now) + np.array([0, body_dy, 0])
        M = M0
        for sd in ('Left', 'Right'):
            M = mocap.arm_ik(T, M, hips, sd, np.tile(wr_tgt[sd], (n, 1)))
        mocap.write_action(T, M, hips, start_frame, 'hang_ledge')
        orient_hands(arm, T, range(start_frame, start_frame + n), fdir, palm)
        bpy.context.scene.frame_set(start_frame + 2)
        hv = np.concatenate([_hand_verts(meshes, arm, 'Left'), _hand_verts(meshes, arm, 'Right')])
        on_top = hv[hv[:, 1] > L[1] + 0.003]
        dz = ((L[2] + 0.0015) - on_top[:, 2].min()) if len(on_top) else 0.03
        bv = _body_verts(meshes, 2)
        hand_zone = bv[:, 2] > L[2] - 0.45            # hands + forearms are allowed up at the edge
        low = bv[~hand_zone]
        over = low[:, 1].max() - (L[1] - 0.02)         # 2 cm clearance from the parapet face
        face_v = hv[hv[:, 2] < L[2] - 0.004]
        dyh = ((L[1] - 0.0015) - face_v[:, 1].max()) if len(face_v) else 0.0
        print(f'fit {it}: top gap {-dz * 1000:.1f} mm, face gap {dyh * 1000:.1f} mm, body over face {over * 1000:.0f} mm')
        if abs(dz) < 0.001 and abs(dyh) < 0.001 and over <= 0.0:
            break
        wr_dz += 0.6 * dz
        wr_dy += 0.6 * dyh
        if over > 0:
            body_dy -= over + 0.01
    res.M, res.hips = M, hips
    res.action = arm.animation_data.action
    res.frames = (start_frame, start_frame + n - 1)
    report(arm, meshes, L, start_frame + 2)
    return res


def report(arm, meshes, L, frame):
    bpy.context.scene.frame_set(frame)
    for sd in ('Left', 'Right'):
        hv = _hand_verts(meshes, arm, sd)
        top = hv[hv[:, 1] > L[1] + 0.003]
        inside = hv[(hv[:, 1] > L[1]) & (hv[:, 2] < L[2])]
        print(f'GRIP {sd}: verts over top {len(top)}, min gap {1000 * (top[:, 2].min() - L[2]) if len(top) else -1:.1f} mm, '
              f'inside parapet {len(inside)}, deepest {1000 * (L[2] - inside[:, 2].min()) if len(inside) else 0:.1f} mm')
    bv = _body_verts(meshes)
    below = bv[bv[:, 2] < L[2] - 0.05]
    print(f'BODY: max y of skin below the top {below[:, 1].max() - L[1]:+.3f} m vs parapet face (must be < 0)')
