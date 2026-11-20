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
    res = mocap.apply(arm, seq, start_frame=start_frame, at=(0.0, 0.0), heading=0.0, floor_z=floor_z)
    top = top_of(arm)
    X = Matrix.Translation((at[0], at[1], 0.0)) @ Matrix.Rotation(math.radians(heading), 4, 'Z')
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
    elif quality == "preview": sc.cycles.samples = 24; sc.render.resolution_x, sc.render.resolution_y = 540, 960
    elif quality == "check": sc.cycles.samples = 8; sc.render.resolution_x, sc.render.resolution_y = 360, 640
    elif quality == "final": sc.cycles.samples = 14; sc.render.resolution_x, sc.render.resolution_y = 720, 1280
    sc.cycles.max_bounces = 6; sc.cycles.transparent_max_bounces = 8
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
