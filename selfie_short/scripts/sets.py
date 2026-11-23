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

def layered(ch, low_seq, up_seq, at=(0, 0), heading=0.0, start_frame=1, up_shift=0):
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
