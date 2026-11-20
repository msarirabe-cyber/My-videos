"""Animation helpers on top of mocap.py: seating on a given seat, measuring contacts, render setup."""
import sys
sys.path.insert(0, "/home/user/My-videos/mocap")
import bpy, math
import numpy as np
from mathutils import Vector, Matrix
import mocap


def top_of(arm):
    t = arm
    while t.parent is not None: t = t.parent
    return t


def part_points(arm, groups, frame):
    """World points of the skinned body whose dominant bone is in `groups` (e.g. {'hips','thigh'})."""
    bpy.context.scene.frame_set(frame)
    meshes = mocap.body_meshes(arm)
    labels = mocap.vertex_parts(meshes, step=1)
    pts = mocap._eval_points(meshes, bpy.context.evaluated_depsgraph_get(), step=1)
    sel = np.array([mocap._part_group(l) in groups for l in labels])
    return pts[sel]


def apply_at(ch, seq, at=(0.0, 0.0), heading=0.0, floor_z=0.0, start_frame=1):
    """mocap.apply at the origin facing -Y, then move/turn the whole character (root object) to
    `at` / `heading` (degrees, 0 = facing -Y, 90 = facing +X). Works around a placement bug in
    mocap.apply for heading != 0. res.xform = the applied world transform; res.hips_w = world hips."""
    arm = ch["arm"]
    # foot planting grounds to the rig's own rest floor (z = 0) whatever floor_z says, so retarget on
    # z = 0 and lift the whole character onto the real floor afterwards
    res = mocap.apply(arm, seq, start_frame=start_frame, at=(0.0, 0.0), heading=0.0, floor_z=0.0)
    limit_joints(arm)
    top = top_of(arm)
    X = Matrix.Translation((at[0], at[1], floor_z)) @ Matrix.Rotation(math.radians(heading), 4, 'Z')
    top.matrix_world = X @ top.matrix_world
    bpy.context.view_layer.update()
    res.xform = X
    R = np.array(X.to_3x3()); t = np.array(X.translation)
    res.hips_w = res.hips @ R.T + t
    return res


def seat_on(arm, res, frame, seat_top, seat_xy, back_y=None, facing=Vector((0, -1, 0)), back_gap=0.01, back_pts=None):
    """Move the whole character so that at `frame` the buttocks/thighs rest on a seat of height
    seat_top (lowest seat-part point = seat_top + 3 mm), centred over seat_xy; if back_y is
    given, the back is moved to touch the backrest plane (y = back_y, character facing -Y)."""
    pts = part_points(arm, {'hips', 'thigh'}, frame)
    hip = Vector((getattr(res, "hips_w", res.hips))[frame - res.frames[0]])
    near = pts[np.linalg.norm(pts[:, :2] - np.array(hip[:2]), axis=1) < 0.25]
    dz = seat_top + 0.003 - near[:, 2].min()
    d = Vector((seat_xy[0] - hip.x, seat_xy[1] - hip.y, dz))
    if back_y is not None:
        tp = part_points(arm, {'torso', 'hips'}, frame)
        back = tp[:, 1].max()             # facing -Y: the back is the max-y side
        d.y = back_y - back_gap - back
    top = top_of(arm)
    top.location += d
    bpy.context.view_layer.update()
    return d


def render_setup(sc, quality="still"):
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.render.use_motion_blur = False
    sc.cycles.use_denoising = True
    if quality == "still": sc.cycles.samples = 48; sc.render.resolution_x, sc.render.resolution_y = 720, 1280
    elif quality == "preview": sc.cycles.samples = 16; sc.render.resolution_x, sc.render.resolution_y = 540, 960
    elif quality == "check": sc.cycles.samples = 8; sc.render.resolution_x, sc.render.resolution_y = 360, 640
    elif quality == "final": sc.cycles.samples = 12; sc.render.resolution_x, sc.render.resolution_y = 720, 1280
    sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2
    sc.cycles.transmission_bounces = 4; sc.cycles.transparent_max_bounces = 6; sc.cycles.volume_bounces = 0
    sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.04
    sc.cycles.caustics_reflective = False; sc.cycles.caustics_refractive = False
    sc.cycles.use_fast_gi = True; sc.cycles.fast_gi_method = 'REPLACE'; sc.cycles.ao_bounces_render = 1
    sc.render.fps = 30


def replant(arm, res, floor_world, shift_z, frame=None, iters=3):
    """After moving the character by shift_z (e.g. seat_on), re-run foot planting so the soles
    land on floor_world (+2 mm) at `frame` (leg IK; hips stay unless a leg can't reach)."""
    frame = frame or res.frames[0] + 10
    M0, H0 = res.M.copy(), res.hips.copy()
    target = floor_world - shift_z
    for _ in range(iters):
        M, hips, info = mocap.foot_plant(res.T, M0, H0, 30, target)
        res.M, res.hips = M, hips
        mocap.write_action(res.T, M, hips, res.frames[0], res.action.name)
        fz = part_points(arm, {'foot'}, frame)[:, 2].min()
        err = fz - (floor_world + 0.002)
        if abs(err) < 0.003: break
        target -= err
    return err


def footstool(arm, coll, frame, floor_z, material, pad=0.12):
    """Royal foot cushion filling the gap between a seated character's soles and the floor."""
    import bmesh
    import lib_people as P
    pts = part_points(arm, {'foot'}, frame)
    gap = pts[:, 2].min() - floor_z
    if gap < 0.006: return None, gap
    lo = pts.min(0); hi = pts.max(0)
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    o = P.new_obj("FootCushion", bm, material, coll, smooth=True)
    o.scale = (hi[0] - lo[0] + pad, hi[1] - lo[1] + pad, gap - 0.002)
    o.location = ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, floor_z + (gap - 0.002) / 2)
    b = o.modifiers.new("b", 'BEVEL'); b.width = min(0.012, (gap - 0.002) / 2.2); b.segments = 3
    return o, gap


# ---------------------------------------------------------------- hand / pose overlays on top of mocap
import lib_char as C
import lib_people as P


def overlay(arm, frames, weight, pose_fn, bone_keys):
    """For each frame: evaluate the mocap pose, run pose_fn(f) (IK / finger poses), blend the result
    with the mocap pose by weight(f) and key the listed bones (rotation_quaternion)."""
    sc = bpy.context.scene
    pbs = []
    for k in bone_keys:
        try: pbs.append(C.pb(arm, k))
        except KeyError: pass
    for f in frames:
        w = weight(f)
        if w <= 0: continue
        sc.frame_set(f)
        base = {pb.name: pb.rotation_quaternion.copy() for pb in pbs}
        base_s = {pb.name: pb.scale.copy() for pb in pbs}
        pose_fn(f)
        bpy.context.view_layer.update()
        for pb in pbs:
            pb.scale = base_s[pb.name]                      # matrix-based posing can leave a stray scale: bones never stretch
            pb.rotation_quaternion = base[pb.name].slerp(pb.rotation_quaternion, min(1.0, w))
            pb.keyframe_insert("rotation_quaternion", frame=f)
    sc.frame_set(frames[0])


def ease_window(a, b, ramp):
    """weight 0 -> 1 over [a-ramp, a], 1 on [a, b], 1 -> 0 over [b, b+ramp] (smoothstep)."""
    def w(f):
        if f < a - ramp or f > b + ramp: return 0.0
        if f < a: t = (f - (a - ramp)) / ramp
        elif f > b: t = 1 - (f - b) / ramp
        else: return 1.0
        return t * t * (3 - 2 * t)
    return w


ARM_BONES = [f"{s}{b}" for s in ("Left", "Right") for b in ("Shoulder", "Arm", "ForeArm", "Hand")]
FINGERS = [f"{s}Hand{f}{i}" for s in ("Left", "Right") for f in ("Thumb", "Index", "Middle", "Ring", "Pinky") for i in (1, 2, 3)]


def finger_tip(arm, side, finger):
    """tip of the finger: head of the last phalanx + up to 2.2 cm along it (some rigs have very long end bones)"""
    b = C.pb(arm, f"{side}Hand{finger}3")
    h = P.wpos(arm, b); t = P.wpos(arm, b, tail=True)
    d = t - h
    return h + d.normalized() * min(d.length, 0.022) if d.length > 1e-6 else h


def pinch_pose(arm, side, sign, amount=1.0):
    """Index and thumb tips meet (pinch), the other fingers curled out of the way."""
    P.reset_fingers(arm, side)
    P.curl_finger(arm, side, "Index", [sign * amount * x for x in (35, 40, 25)])
    for f, a in (("Middle", (60, 70, 45)), ("Ring", (70, 80, 50)), ("Pinky", (75, 85, 55))):
        P.curl_finger(arm, side, f, [sign * amount * x for x in a])
    P.curl_finger(arm, side, "Thumb", [sign * amount * x for x in (25, 30, 25)], axis='X')
    if amount >= 0.99:
        close_pinch(arm, side)


def close_pinch(arm, side, tol=0.005):
    """Turn the thumb base (and curl the index a bit more) until the thumb tip touches the index tip."""
    from mathutils import Quaternion
    th = C.pb(arm, f"{side}HandThumb1"); ix = [C.pb(arm, f"{side}HandIndex{i}") for i in (2, 3)]
    def err():
        return (finger_tip(arm, side, "Thumb") - finger_tip(arm, side, "Index")).length
    base = th.rotation_quaternion.copy(); e = err()
    for stepd in (10, 5, 2.5):
        improved = True
        while improved and e > tol:
            improved = False
            for b, axis in ((th, (1, 0, 0)), (th, (0, 0, 1)), (th, (0, 1, 0)), (ix[0], (1, 0, 0))):
                for sg in (1, -1):
                    old = b.rotation_quaternion.copy()
                    b.rotation_quaternion = old @ Quaternion(Vector(axis), math.radians(stepd * sg))
                    if b is th and b.rotation_quaternion.rotation_difference(base).angle > math.radians(55):
                        b.rotation_quaternion = old; continue
                    if b is not th and abs(b.rotation_quaternion.angle) > math.radians(95):
                        b.rotation_quaternion = old; continue
                    bpy.context.view_layer.update(); e2 = err()
                    if e2 < e - 1e-4:
                        e = e2; improved = True; break
                    b.rotation_quaternion = old
                if improved: break
    bpy.context.view_layer.update()
    return e


def point_up_pose(arm, side, sign):
    """Index straight, other fingers curled into the palm, thumb resting on the middle finger."""
    P.reset_fingers(arm, side)
    for f, a in (("Middle", (85, 95, 60)), ("Ring", (85, 95, 60)), ("Pinky", (85, 95, 60))):
        P.curl_finger(arm, side, f, [sign * x for x in a])
    P.curl_finger(arm, side, "Index", [sign * x for x in (2, 2, 0)])
    P.curl_finger(arm, side, "Thumb", [sign * x for x in (40, 45, 30)], axis='X')


def body_LF(arm):
    return P.body_frame(arm)


def level_head(arm, side_max=6.0, pitch_min=-12.0, pitch_max=15.0, pitch=None):
    """Remove an unnatural sideways head tilt and keep the head pitch in a natural range
    (mocap clips sometimes leave the head cocked to one side). Works on the Head bone only."""
    hdb = C.pb(arm, 'Head')
    for _ in range(2):
        L, Fw = P.body_frame(arm)
        u = (arm.matrix_world @ hdb.matrix).to_3x3().col[1].normalized()
        s = math.degrees(math.asin(max(-1, min(1, u.dot(L))))); fw = math.degrees(math.asin(max(-1, min(1, u.dot(Fw)))))
        st = max(-side_max, min(side_max, s)); ft = pitch if pitch is not None else max(pitch_min, min(pitch_max, fw))
        if abs(s - st) > 0.2: P._roll(arm, hdb, hdb.matrix.copy(), Fw, math.radians(s - st))
        if abs(fw - ft) > 0.2: P._roll(arm, hdb, hdb.matrix.copy(), L, math.radians(ft - fw))



def limit_joints(arm):
    """Blender 'Limit Rotation' constraints from the human joint limits (CLAUDE.md 10.2) on the hinge joints:
    knees bend 0-140 deg one way only (max 3 deg past straight). On both rigs the knee hinge is the Leg bone's
    local X axis, normal bending is negative."""
    for side in ('Left', 'Right'):
        try:
            pb = C.pb(arm, f'{side}Leg')
        except KeyError:
            continue
        if any(c.type == 'LIMIT_ROTATION' for c in pb.constraints):
            continue
        c = pb.constraints.new('LIMIT_ROTATION'); c.name = 'KneeLimit'; c.owner_space = 'LOCAL'
        c.use_limit_x = True; c.min_x = math.radians(-145); c.max_x = math.radians(3)
        c.use_limit_z = True; c.min_z = math.radians(-25); c.max_z = math.radians(25)
