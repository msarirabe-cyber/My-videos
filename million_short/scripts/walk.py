"""Walk-cycle retargeting (world-space delta transfer between mixamo rigs) and path-driven walking."""
import bpy, math
from mathutils import Vector, Quaternion, Matrix
from common import *
from rig import upd

def load_source(kind, action_prefix):
    c = load_char(kind, "src_" + kind)
    for m in c.meshes: bpy.data.objects.remove(m, do_unlink=True)
    act = [a for n, a in c.actions.items() if n.startswith(action_prefix)][0]
    c.arm.animation_data_create(); c.arm.animation_data.action = act
    try: c.arm.animation_data.action_slot = act.slots[0]
    except Exception: pass
    c.act = act
    return c

ORDER = ["Hips", "Spine", "Spine1", "Spine2", "Neck", "Head",
         "LeftShoulder", "LeftArm", "LeftForeArm", "LeftHand", "RightShoulder", "RightArm", "RightForeArm", "RightHand",
         "LeftUpLeg", "LeftLeg", "LeftFoot", "LeftToeBase", "RightUpLeg", "RightLeg", "RightFoot", "RightToeBase"]

def world_rot(c, n):
    return (c.arm.matrix_world @ c.bones[n].matrix).to_quaternion().normalized()

def make_table(src, tgt, n=24, root_motion=False):
    """Sample one cycle of src's action and convert to tgt local basis rotations (+ hips offset)."""
    sc = bpy.context.scene
    fr = src.act.frame_range; f0, f1 = fr[0], fr[1]
    # rest data
    sc.frame_set(int(f0)); 
    src_arm_data_rest = {}
    # source rest = pose with action muted
    src.arm.animation_data.action_influence = 1.0
    act = src.act
    src.arm.animation_data.action = None
    for pb in src.arm.pose.bones: pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0)
    upd()
    Rs = {b: world_rot(src, b) for b in ORDER if b in src.bones}
    hip_s0 = src.arm.matrix_world @ src.bones["Hips"].head
    src.arm.animation_data.action = act
    try: src.arm.animation_data.action_slot = act.slots[0]
    except Exception: pass
    for pb in tgt.arm.pose.bones: pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0)
    upd()
    Rt = {b: world_rot(tgt, b) for b in ORDER if b in tgt.bones}
    hip_t0 = tgt.arm.matrix_world @ tgt.bones["Hips"].head
    hscale = (hip_t0.z - tgt.root.location.z) / max(1e-6, (hip_s0.z - src.root.location.z))
    # forward progression of the source (root motion) to remove
    table = []
    span = f1 - f0
    sc.frame_set(int(round(f0))); p_start = src.arm.matrix_world @ src.bones["Hips"].head
    sc.frame_set(int(round(f1))); p_end = src.arm.matrix_world @ src.bones["Hips"].head
    for i in range(n):
        t = f0 + span * i / n
        sc.frame_set(int(math.floor(t)), subframe=t - math.floor(t))
        Wpose = {b: world_rot(src, b) for b in Rs}
        hp = src.arm.matrix_world @ src.bones["Hips"].head
        if root_motion:
            hp = hp - (p_end - p_start) * (i / n) - (p_start - hip_s0) * 1.0
            hp.z = (src.arm.matrix_world @ src.bones["Hips"].head).z
        off = (hp - hip_s0) * hscale
        # apply to target in hierarchy order
        pose = {}
        for pb in tgt.arm.pose.bones: pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0)
        upd()
        for b in ORDER:
            if b not in Rt or b not in Wpose: continue
            delta = Wpose[b] @ Rs[b].inverted()
            want = (delta @ Rt[b]).normalized()
            pb = tgt.bones[b]
            # world -> armature space
            Ma = tgt.arm.matrix_world.to_quaternion().inverted() @ want
            cur = pb.matrix.copy()
            M = Ma.to_matrix().to_4x4()
            if b == "Hips":
                head_w = hip_t0 + off
                M.translation = tgt.arm.matrix_world.inverted() @ head_w
            else:
                M.translation = cur.translation
            sx = cur.to_scale()
            pb.matrix = M @ Matrix.Diagonal((*sx, 1.0))
            pb.scale = (1, 1, 1)
            upd()
            pose[b] = (pb.rotation_quaternion.copy(), pb.location.copy())
        table.append(pose)
    for pb in tgt.arm.pose.bones:
        pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0); pb.scale = (1, 1, 1)
    upd()
    return table

def foot_speed(table_char, table, cycle_seconds):
    """Estimate in-place stance speed from the table (how fast a planted foot slides back)."""
    return None

def sample(table, phase):
    n = len(table); x = (phase % 1.0) * n
    i = int(math.floor(x)) % n; j = (i + 1) % n; t = x - math.floor(x)
    out = {}
    for b in table[i]:
        q0, l0 = table[i][b]; q1, l1 = table[j][b]
        if q0.dot(q1) < 0: q1 = -q1
        out[b] = (q0.slerp(q1, t), l0.lerp(l1, t))
    return out

def key_pose(c, f, pose, bones=None, blend=1.0, base=None):
    for b, (q, l) in pose.items():
        if bones and b not in bones: continue
        pb = c.bones[b]
        if blend < 1.0:
            q = Quaternion((1, 0, 0, 0)).slerp(q, blend) if base is None else base[b][0].slerp(q, blend)
            l = l * blend
        pb.rotation_quaternion = q; pb.keyframe_insert("rotation_quaternion", frame=f)
        if b == "Hips":
            pb.location = l; pb.keyframe_insert("location", frame=f)

def path_point(pts, d):
    """Point and heading along a polyline at distance d."""
    acc = 0.0
    for a, b in zip(pts[:-1], pts[1:]):
        a, b = Vector(a), Vector(b); L = (b - a).length
        if d <= acc + L or (a, b) == (Vector(pts[-2]), Vector(pts[-1])):
            t = 0 if L == 0 else min(1.0, (d - acc) / L)
            dirv = (b - a).normalized()
            return a.lerp(b, t), math.degrees(math.atan2(dirv.y, dirv.x)) + 90
        acc += L
    return Vector(pts[-1]), 0.0

def path_len(pts):
    return sum((Vector(b) - Vector(a)).length for a, b in zip(pts[:-1], pts[1:]))
