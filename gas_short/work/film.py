"""Builds the whole short in Blender. usage: python3 film.py <mode> [args]
modes: build (save .blend + overlay data)"""
import bpy, sys, math, json, os, time
sys.path.insert(0, "/home/user/My-videos/gas_short/work")
from lib import *; from chars import *; from set_build import *
from mathutils import Vector, Quaternion, Matrix

FPS = 24
def F(s): return int(round(s * FPS)) + 1          # seconds -> frame (1-based)
END = F(34.0) - 1                                    # 816
ROOT = "/home/user/My-videos/gas_short/"
# ---------------- shot list (seconds, verified with Whisper: work/words.json) ----------------
SHOTS = [  # name, start, end
    ("A1", 0.00, 1.60), ("A2", 1.60, 3.40), ("B1", 3.40, 5.50), ("B2", 5.50, 7.45),
    ("C", 7.45, 9.35), ("D", 9.35, 12.00), ("E1", 12.00, 14.55), ("E2", 14.55, 15.95), ("E3", 15.95, 17.55),
    ("F", 17.55, 20.35), ("G", 20.35, 21.75), ("H1", 21.75, 23.40), ("H2", 23.40, 25.20), ("I", 25.20, 26.55),
    ("J", 26.55, 27.60), ("K1", 27.60, 30.60), ("K2", 30.60, 34.00)]
def shot_at(f):
    s = (f - 1) / FPS
    for n, a, b in SHOTS:
        if a <= s < b: return n, a, b
    return SHOTS[-1]

reset()
sc = bpy.context.scene
sc.render.fps = FPS; sc.frame_start = 1; sc.frame_end = END
P = build_all(); W = night_world()
C = dict(clerk=clerk("clerk", 1), clerk2=clerk("clerk2", 2), rob1=robber("rob1", 1), rob2=robber("rob2", 2), manager=manager("manager"))
add_eyelids(C["clerk"])
CL = C["clerk"]
def A(ch, prefix): return [v for k, v in ch["acts"].items() if k.startswith(prefix)][0]
SIT = Sampler(CL, A(CL, "sit"))
def sit_pose(f): a, b = SIT.range; return SIT(a + ((f - 1) % (b - a - 1)))

# ---------------- place the clerk on the stool, facing -x (toward the door) ----------------
CL["root"].rotation_euler = (0, 0, -math.pi / 2)
apply_pose(CL, sit_pose(30))
bpy.context.view_layer.update()
def lowest(ch, key, near=None, rad=0.2):
    m = mesh_by_mat(ch, key); dg = bpy.context.evaluated_depsgraph_get(); me = m.evaluated_get(dg).to_mesh()
    pts = [m.matrix_world @ v.co for v in me.vertices]
    if near is not None: pts = [p for p in pts if (Vector((p.x, p.y)) - Vector((near.x, near.y))).length < rad]
    return min(pts, key=lambda p: p.z)
hip = bone_world(CL, "Hips")
seat = lowest(CL, "Outfit_Bottom", hip, 0.16)
CL["root"].location += Vector((21.45 - hip.x, -2.9 - hip.y, 0.73 - seat.z))
bpy.context.view_layer.update()
# foot rail where his feet rest (bar-style rail along the counter)
fl = lowest(CL, "Footwear")
rail_z = fl.z - 0.022
ft = (bone_world(CL, "LeftToeBase") + bone_world(CL, "RightToeBase")) / 2
rail_x = (bone_world(CL, "LeftFoot").x + ft.x) / 2
PROPS = bpy.data.collections["PROPS"]
rail = add_prim("cyl", "foot_rail", loc=(rail_x, -2.9, rail_z), rot=(math.pi / 2, 0, 0), scale=(0.022, 0.022, 1.2), m=M["metal"], col=PROPS, vertices=16)
for yy in (-3.9, -1.9):
    box("rail_bracket", 20.7, rail_x, yy - 0.015, yy + 0.015, rail_z - 0.01, rail_z + 0.01, M["metal"], PROPS)
    box("rail_post", rail_x - 0.012, rail_x + 0.012, yy - 0.012, yy + 0.012, 0, rail_z, M["metal"], PROPS)
print("RAIL", rail_x, rail_z, "seat", seat.z)

# ---------------- clerk key poses ----------------
TOP = 1.0  # counter top height; clerk-side edge at x = 20.95
def build_sleep(breath=0.0):
    apply_pose(CL, sit_pose(30)); ax = char_axes(CL)
    for b, d in (("Spine", 14), ("Spine1", 14), ("Spine2", 12 + breath)):
        rot_bone(CL, b, ax["left"], d)
    chest = bone_world(CL, "Spine2"); Cn = Vector((20.62, chest.y, TOP))
    # forearms lie flat on the counter, parallel, hands meeting in the middle (no crossing)
    lh = Cn + ax["left"] * 0.06 + ax["fwd"] * 0.05 + Vector((0, 0, 0.045))
    rh = Cn - ax["left"] * 0.06 - ax["fwd"] * 0.04 + Vector((0, 0, 0.045))
    for side, tgt, sg in (("Left", lh, 1), ("Right", rh, -1)):
        ik_arm(CL, side, tgt, ax["left"] * sg * 1.0 - ax["up"] * 0.6)
        aim_bone(CL, side + "Hand", -ax["left"] * sg * 0.9 + ax["fwd"] * 0.3)
        set_palm(CL, side, -ax["up"])
        curl(CL, side, 18)
    # head turned to its right, cheek resting on the forearms
    rot_bone(CL, "Neck", ax["left"], 18); rot_bone(CL, "Head", ax["left"], 20 - breath * 0.6)
    rot_bone(CL, "Head", ax["fwd"], -55); rot_bone(CL, "Neck", ax["fwd"], -10)
    return capture(CL)

def head_clearance():
    """lowest head-skin point minus top of forearms under it (should be ~0..1cm)"""
    m = mesh_by_mat(CL, "Wolf3D_Skin"); dg = bpy.context.evaluated_depsgraph_get(); me = m.evaluated_get(dg).to_mesh()
    z = min((m.matrix_world @ v.co).z for v in me.vertices)
    return z

SLEEP_A = build_sleep(0.0)
hz = head_clearance()
print("HEAD lowest z", hz)
SLEEP_B = build_sleep(2.0)

def clerk_pose(f):
    n, a, b = shot_at(f); t = (f - 1) / FPS
    if n in ("A1", "A2", "D_end"):
        w = 0.5 + 0.5 * math.sin(t * 2 * math.pi / 2.2)
        return blend(SLEEP_A, SLEEP_B, w), dict(lid=85)
    return sit_pose(f), dict(lid=-35)

# ---------------- bake ----------------
def bake(ch, posefn, frames):
    arm = ch["arm"]; ad = arm.animation_data_create()
    act = bpy.data.actions.new(ch["name"] + "_bake"); ad.action = act
    names = [pb.name for pb in arm.pose.bones]
    data = {n: ([], []) for n in names}; lid = []
    for f in frames:
        p, extra = posefn(f)
        for n in names:
            q, l = p.get(n, (Quaternion(), Vector()))
            data[n][0].append((f, q)); data[n][1].append((f, l))
        lid.append((f, extra.get("lid", -35)))
    for pb in arm.pose.bones: pb.rotation_mode = "QUATERNION"
    for n in names:
        rots, locs = data[n]
        # keep quaternion sign continuity
        prev = None; fixed = []
        for f, q in rots:
            if prev is not None and prev.dot(q) < 0: q = -q
            fixed.append((f, q)); prev = q
        for i in range(4):
            fc = act.fcurve_ensure_for_datablock(arm, f'pose.bones["{n}"].rotation_quaternion', index=i)
            fc.keyframe_points.add(len(fixed)); co = []
            for f, q in fixed: co += [f, q[i]]
            fc.keyframe_points.foreach_set("co", co); fc.keyframe_points.foreach_set("interpolation", [1] * len(fixed))  # LINEAR
        if any(l.length > 1e-6 for _, l in locs):
            for i in range(3):
                fc = act.fcurve_ensure_for_datablock(arm, f'pose.bones["{n}"].location', index=i)
                fc.keyframe_points.add(len(locs)); co = []
                for f, l in locs: co += [f, l[i]]
                fc.keyframe_points.foreach_set("co", co); fc.keyframe_points.foreach_set("interpolation", [1] * len(locs))
    for li, piv in enumerate(ch.get("lids", [])):
        r0 = ch["lid_rest"][li]
        for f, a in lid:
            piv.rotation_euler = (r0.x + math.radians(a), r0.y, r0.z); piv.keyframe_insert("rotation_euler", index=0, frame=f)

# ---------------- clock: 11:59 -> 12:00 at "midnight" (6.46s) ----------------
def set_clock(f, h, m):
    P["hands"]["hour"].rotation_euler = (-math.radians((h % 12 + m / 60) * 30), 0, 0)
    P["hands"]["minute"].rotation_euler = (-math.radians(m * 6), 0, 0)
    for o in P["hands"].values():
        o.keyframe_insert("rotation_euler", frame=f)
        for fc in (o.animation_data.action.layers[0].strips[0].channelbag(o.animation_data.action.slots[0]).fcurves):
            for k in fc.keyframe_points: k.interpolation = "CONSTANT"
set_clock(1, 3, 10)                 # A: deep in the night
set_clock(F(3.40), 11, 58); set_clock(F(6.3), 11, 59); set_clock(F(6.46), 12, 0)

# ---------------- cameras ----------------
def catmull(pts, t):
    """pts: list of (time, Vector); returns position at t (centripetal-ish uniform CR)"""
    if t <= pts[0][0]: return Vector(pts[0][1])
    if t >= pts[-1][0]: return Vector(pts[-1][1])
    for i in range(len(pts) - 1):
        if pts[i][0] <= t <= pts[i + 1][0]: break
    t0, t1 = pts[i][0], pts[i + 1][0]; u = (t - t0) / (t1 - t0)
    p0 = Vector(pts[max(i - 1, 0)][1]); p1 = Vector(pts[i][1]); p2 = Vector(pts[i + 1][1]); p3 = Vector(pts[min(i + 2, len(pts) - 1)][1])
    return 0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u * u * u)

def ease(u): return u * u * (3 - 2 * u)

apply_pose(CL, SLEEP_A); bpy.context.view_layer.update()
HEAD_SLEEP = (bone_world(CL, "Head") + bone_world(CL, "HeadTop_End")) / 2
FACE_DIR_SLEEP = (CL["arm"].matrix_world.to_3x3() @ CL["arm"].pose.bones[CL["bmap"]["Head"]].matrix.to_3x3() @ Vector((0, 0, 1))).normalized()
apply_pose(CL, sit_pose(140)); bpy.context.view_layer.update()
HEAD_SIT = (bone_world(CL, "Head") + bone_world(CL, "HeadTop_End")) / 2
print("FACE", FACE_DIR_SLEEP, HEAD_SLEEP, HEAD_SIT)

def cam_A1(t):
    pts = [(0.0, (0.5, -75, 4.5)), (0.45, (1.5, -38, 3.0)), (0.85, (6.5, -9, 3.3)), (1.12, (12.0, -0.6, 2.2)), (1.30, (15.6, 0.0, 1.75)),
           (1.47, (18.3, -1.9, 1.8)), (1.60, (19.45, -3.75, 1.78))]
    look = [(0.0, (3, 0, 3.5)), (0.45, (9, 0, 3.0)), (0.85, (16, 0, 1.8)), (1.12, (18, 0, 1.6)), (1.30, (20, -1.5, 1.4)),
            (1.47, tuple(HEAD_SLEEP)), (1.60, tuple(HEAD_SLEEP))]
    return catmull(pts, t), catmull(look, t), 0.0, 20 if t < 1.1 else 24

def orbit(center, r, ang_deg, h):
    a = math.radians(ang_deg); return Vector((center.x + r * math.cos(a), center.y + r * math.sin(a), center.z + h))

FACE_ANG = math.degrees(math.atan2(FACE_DIR_SLEEP.y, FACE_DIR_SLEEP.x))
def cam_A2(t):
    u = (t - 1.6) / 1.8
    if u < 0.55:   # fast orbit 230 degrees ending on the face side
        k = ease(u / 0.55); ang = FACE_ANG - 230 + 230 * k; r = 1.5 - 0.3 * k; h = 0.55 - 0.25 * k
        return orbit(HEAD_SLEEP, r, ang, h), HEAD_SLEEP, 0, 26
    k = ease((u - 0.55) / 0.45)          # fast push-in to the snoring face
    r = 1.2 - 0.6 * k; h = 0.3 - 0.2 * k
    return orbit(HEAD_SLEEP, r, FACE_ANG, h), HEAD_SLEEP - Vector((0, 0, 0.02)), 0, 26 + 8 * k

def cam_B1(t):
    u = ease((t - 3.4) / 2.1)
    loc = Vector((-22, -42, 30)).lerp(Vector((2, 16, 11)), u)
    tgt = Vector((10, -8, 0)).lerp(Vector((19, 0, 1.5)), u)
    return loc, tgt, 0, 24

def cam_B2(t):
    u = ease((t - 5.5) / 1.95)
    loc = Vector((19.45, -4.7, 1.42)).lerp(Vector((19.75, -3.25, 1.55)), u)
    tgt = HEAD_SIT.lerp(HEAD_SIT + Vector((0, 0, 0.25)), u)   # ends with clock above his head in frame
    return loc, tgt, 0, 28 - 3 * u

CAMS = dict(A1=cam_A1, A2=cam_A2, B1=cam_B1, B2=cam_B2)
WHIP = 3  # frames each side of a cut
def cam_at(f):
    n, a, b = shot_at(f); t = (f - 1) / FPS
    loc, tgt, roll, lens = CAMS.get(n, cam_B2)(t)
    d = (tgt - loc).normalized()
    yaw = 0.0
    fa, fb = F(a), F(b)
    if n != "A1" and f - fa < WHIP: yaw = -28 * (1 - (f - fa) / WHIP) ** 2       # arrive from a whip
    if fb - f <= WHIP and n not in ("A1",): yaw = 28 * (1 - (fb - f) / WHIP) ** 2  # leave with a whip
    if yaw:
        d = Matrix.Rotation(math.radians(yaw), 3, "Z") @ d
    q = d.to_track_quat("-Z", "Y")
    return loc, q.to_euler(), lens

cam = bpy.data.objects.new("CAM", bpy.data.cameras.new("CAM")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.sensor_width = 36; cam.data.clip_start = 0.05; cam.data.clip_end = 600

def bake_camera(frames):
    prev = None
    for f in frames:
        loc, rot, lens = cam_at(f)
        cam.location = loc
        if prev is not None: rot.make_compatible(prev)
        cam.rotation_euler = rot; prev = rot.copy(); cam.data.lens = lens
        cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_euler", frame=f); cam.data.keyframe_insert("lens", frame=f)
    # constant interpolation across cuts so motion blur never smears between shots
    for idb in (cam, cam.data):
        act = idb.animation_data.action
        for fc in act.layers[0].strips[0].channelbag(act.slots[0]).fcurves:
            for k in fc.keyframe_points: k.interpolation = "LINEAR"

exec(open(ROOT + "work/shots_rest.py").read())
exec(open(ROOT + "work/bake_all.py").read())

def export_overlay(frames, path):
    from bpy_extras.object_utils import world_to_camera_view
    out = {}
    for f in frames:
        sc.frame_set(f)
        hd = (bone_world(CL, "Head") + bone_world(CL, "HeadTop_End")) / 2
        v = world_to_camera_view(sc, cam, hd)
        out[f] = dict(shot=shot_at(f)[0], clerk_head=[v.x, v.y, v.z])
        cj = bpy.data.objects.get("CAM_J2")
        if cj and out[f]["shot"] == "J":
            v2 = world_to_camera_view(sc, cj, hd); out[f]["clerk_head_j2"] = [v2.x, v2.y, v2.z]
    json.dump(out, open(path, "w"))

def render_setup(scale_div, samples):
    sc.render.engine = "CYCLES"; sc.cycles.samples = samples; sc.cycles.use_denoising = True; sc.cycles.use_adaptive_sampling = True
    sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2; sc.cycles.transmission_bounces = 4
    sc.render.resolution_x, sc.render.resolution_y = 1080 // scale_div if scale_div > 1 else 1080, 1920 // scale_div if scale_div > 1 else 1920
    sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = -0.3
    sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.5
    sc.render.use_persistent_data = True
    sc.render.image_settings.file_format = "PNG"

if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "build"
    last = int(sys.argv[2]) if len(sys.argv) > 2 else END
    frames = list(range(1, last + 1))
    t0 = time.time()
    setup_station2_props()
    bake_everything(frames)
    bake_camera(frames); bake_cam2(frames)
    print("BAKED", round(time.time() - t0, 1))
    export_overlay(frames, ROOT + "work/overlay_data.json")
    bpy.ops.wm.save_as_mainfile(filepath=ROOT + "work/film.blend")
    print("SAVED")
