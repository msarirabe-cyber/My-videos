"""Seat the officer in the grey car's driver seat (beat 5) from the CMU 'get_up_from_chair' seated section:
hips lowered/moved so the buttocks rest ON the cushion and the back touches the backrest, feet forward on the
car floor (leg IK), right hand on the thigh, left hand raised to shoulder height in a small wave (arm IK),
head turned toward the open door.
    res = officer_seat.seat(rig, C, start_frame, n_frames)"""
import math, bpy
import numpy as np
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree
import cast, mocap


def _bvh(objs):
    dg = bpy.context.evaluated_depsgraph_get()
    import bmesh
    bm = bmesh.new()
    for o in objs:
        e = o.evaluated_get(dg); me = e.to_mesh()
        b2 = bmesh.new(); b2.from_mesh(me); b2.transform(e.matrix_world)
        tmp = bpy.data.meshes.new("tmp"); b2.to_mesh(tmp); b2.free(); bm.from_mesh(tmp); bpy.data.meshes.remove(tmp)
        e.to_mesh_clear()
    t = BVHTree.FromBMesh(bm); bm.free()
    return t


def _ray(tree, o, d):
    h = tree.ray_cast(Vector(o), Vector(d).normalized())
    return h[0]


def body_points(rig, frame):
    bpy.context.scene.frame_set(frame)
    dg = bpy.context.evaluated_depsgraph_get()
    body = [o for o in bpy.data.objects if o.parent == rig and o.type == 'MESH' and o.name == rig.name[:-4]][0]
    clothes = [o for o in bpy.data.objects if o.parent == rig and o.type == 'MESH' and "suit" in o.name]
    pts = []
    for o in [body] + clothes:
        e = o.evaluated_get(dg); me = e.to_mesh()
        a = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", a)
        a = a.reshape(-1, 3) @ np.array(e.matrix_world)[:3, :3].T + np.array(e.matrix_world)[:3, 3]
        pts.append(a); e.to_mesh_clear()
    return np.concatenate(pts)


def seat(rig, C, start_frame=1, seconds=4.0, wave=True, look_deg=100.0):
    interior = C["interior"]
    tree = _bvh([interior])
    at = C.get("at", Vector((0, 0, 0)))                    # car-local (unrotated) -> world = + at
    seat_c = at + Vector((0.415, -0.25, 1.2))              # driver seat, probe from above
    top = _ray(tree, seat_c, (0, 0, -1))
    back = _ray(tree, at + Vector((0.415, -0.7, 0.8)), (0, 1, 0))
    floor_z = at.z + 0.24
    print("SEAT top", top, "back", back)
    seq = mocap.Sequence(fps=30)
    seq.add("get_up_from_chair", start=0.0, end=0.8, hold=max(0.1, seconds - 0.8))
    res = cast.mocap_apply(rig, seq, start_frame=start_frame, at=(seat_c.x, seat_c.y), heading=0,
                           floor_z=floor_z, plant_feet=False)
    T = res.T
    F = len(res.M)
    # 1) buttocks onto the cushion, back to the backrest (measured on the skinned mesh at the first frame)
    for _ in range(3):
        P = mocap.target_fk(T, res.M, res.hips)
        hp = P[0, T.map['Hips']]
        pts = body_points(rig, start_frame)
        near = pts[(np.abs(pts[:, 0] - hp[0]) < 0.2) & (pts[:, 2] < hp[2] + 0.05) & (pts[:, 1] > hp[1] - 0.12)]
        dz = (top.z + 0.003) - near[:, 2].min()
        behind = pts[(np.abs(pts[:, 0] - hp[0]) < 0.2) & (pts[:, 2] > top.z + 0.1) & (pts[:, 2] < hp[2] + 0.45)]
        dy = (back.y - 0.004) - behind[:, 1].max()
        res.hips = res.hips + np.array([0, dy, dz])
        cast.rewrite(rig, res)
        print("SEAT fit dz", round(dz, 4), "dy", round(dy, 4))
        if abs(dz) < 0.002 and abs(dy) < 0.002:
            break
    # 2) feet forward onto the floor (ankle ~9 cm above the floor)
    P = mocap.target_fk(T, res.M, res.hips)
    for s in ("Left", "Right"):
        hp = P[:, T.map[s + 'UpLeg']]
        tgt = hp.copy(); tgt[:, 1] -= 0.62; tgt[:, 2] = floor_z + 0.09
        res.M = mocap.leg_ik(T, res.M, res.hips, s, tgt, P)
        P = mocap.target_fk(T, res.M, res.hips)
    # 2b) turn toward the door: spine a little, neck + head most (eyes -> head -> shoulders)
    if look_deg:
        res.M = turn_chain(T, res.M, look_deg)
        P = mocap.target_fk(T, res.M, res.hips)
    # 3) right hand rests on the right thigh
    knee = P[:, T.map['RightLeg']]; hipj = P[:, T.map['RightUpLeg']]
    rt = hipj + (knee - hipj) * 0.55; rt[:, 2] += 0.075
    res.M = mocap.arm_ik(T, res.M, res.hips, 'Right', rt, P)
    P = mocap.target_fk(T, res.M, res.hips)
    # 4) left hand up at shoulder height toward the door (+X) for the wave
    if wave:
        sh = P[:, T.map['LeftArm']]
        lt = sh + np.array([0.13, 0.13, 0.12])
        res.M = mocap.arm_ik(T, res.M, res.hips, 'Left', lt, P)
    cast.rewrite(rig, res)
    return res


def turn_chain(T, M, deg, share=None, ramp=None, axis='Z'):
    """rotate spine/neck/head (and everything above each) about a world axis (default Z = turn) inside the
    mocap arrays, so arm IK done afterwards still lands. ramp[F] (0..1) scales the turn over time.
    For a forward lean pass axis = up x forward."""
    share = share or LOOK_SHARE
    F = len(M)
    w = np.ones(F) if ramp is None else np.asarray(ramp)
    M = M.copy()
    for bn, s in share:
        i = T.map.get(bn) if bn in T.map else (T.bnames.index(bn) if bn in T.bnames else None)
        if i is None:
            continue
        R = mocap.rot_axis(axis if isinstance(axis, str) else np.asarray(axis, float), np.radians(deg * s) * w)
        desc = {i}
        for j in T.order:
            if T.parent[j] in desc:
                desc.add(j)
        for j in desc:
            M[:, j] = R @ M[:, j]
    return M


def set_hand_world(rig, bone, fingers, palm, frame=None):
    """orient a MakeHuman hand bone in world space: Y axis = finger direction; the palm faces `palm`.
    Measured on the MPFB rig: the palm faces the hand bone's -X (right hand) / +X (left hand),
    and +X rotation of the finger bones curls them toward the palm."""
    pb = rig.pose.bones[bone]
    pb.rotation_mode = 'QUATERNION'
    y = Vector(fingers).normalized()
    p = Vector(palm); p = (p - p.project(y)).normalized()
    x = -p if bone.startswith("Right") else p
    z = x.cross(y).normalized()
    Mw = Matrix((x, y, z)).transposed().to_4x4()
    Mw.translation = rig.matrix_world @ pb.head
    pb.matrix = rig.matrix_world.inverted() @ Mw
    bpy.context.view_layer.update()
    if frame is not None:
        pb.keyframe_insert("rotation_quaternion", frame=frame, group="hand")


def wave_hand(rig, frames, toward=(1.0, 0.3, 0.0), rock_deg=14.0, period=12):
    """left hand open, fingers up, palm toward `toward`; the wrist rocks side to side (open-hand wave)"""
    for i, f in enumerate(frames):
        bpy.context.scene.frame_set(f)
        palm = Vector(toward).normalized()
        rock = math.radians(rock_deg) * math.sin(2 * math.pi * i / period)
        up = Matrix.Rotation(rock, 3, palm) @ Vector((0.0, 0.0, 1.0))
        set_hand_world(rig, "LeftHand", up, palm, f)


LOOK_SHARE = (("Spine", 0.08), ("Spine1", 0.1), ("Spine2", 0.12), ("Neck", 0.32), ("Head", 0.38))


def look_toward(rig, frames, deg=100.0):
    """turn toward the officer's left (+deg = counter-clockwise from above): eyes/head lead, shoulders follow;
    head+neck carry 70 % (within the 80 deg neck limit), the spine the rest"""
    for f in frames:
        bpy.context.scene.frame_set(f)
        for bn, share in LOOK_SHARE:
            pb = rig.pose.bones[bn]
            R = Matrix.Rotation(math.radians(deg * share), 4, 'Z')
            m = rig.matrix_world @ pb.matrix
            loc = m.translation.copy()
            m2 = Matrix.Translation(loc) @ R @ Matrix.Translation(-loc) @ m
            pb.matrix = rig.matrix_world.inverted() @ m2
            bpy.context.view_layer.update()
            pb.keyframe_insert("rotation_quaternion", frame=f, group="look")
