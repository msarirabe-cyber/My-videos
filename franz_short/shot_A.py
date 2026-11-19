"""Shots A + B1: dive, orbit, leap, DIED; swoop over Paris, 1912.
Timings from Whisper (words.json): 'idiot' 0.40 s, 'died!' 2.96 s, '1912' 4.74 s."""
import bpy, addon_utils, math, sys, os, json, time
sys.path.insert(0, "/home/user/franz_work"); addon_utils.enable("cycles")
import lib_char as C, lib_people as P, lib_set as L
from mathutils import Vector, Matrix, Quaternion, Euler

import lib_shot as S
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
QUALITY = args[0] if args else "check"
FRAMES = [int(x) for x in args[1].split(",")] if len(args) > 1 and args[1] != "all" else None
FPS = 30; NF = S.SHOTS["B1"][1]

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.fps = FPS; sc.frame_start = 0; sc.frame_end = NF - 1
d = L.build_all(sc)
coll = bpy.data.collections.new("People"); sc.collection.children.link(coll)
FZ = L.FLOOR_Z; RAIL = L.RAIL_TOP; RY = L.RAIL_Y

def face(frm, to):
    v = Vector(to[:2]) - Vector(frm[:2]); return math.atan2(v.x, -v.y)

# ---------------------------------------------------------------- bystanders on the platform (static)
fs_xy = (0.4, RY)
PO = P.make_mrman(coll, "Police", (0.012, 0.016, 0.04), (0.012, 0.016, 0.04), 1.78, "kepi", (0.008, 0.011, 0.03), solid=True)
P.add_buttons_and_belt(PO, coll, P.find_mesh(PO, "Topmat")); P.make_collar(PO, coll, (0.012, 0.016, 0.04), P.find_mesh(PO, "Topmat"))
F1 = P.make_mrman(coll, "Friend1", (0.035, 0.035, 0.038), (0.03, 0.03, 0.032), 1.82, "bowler", (0.01, 0.01, 0.01), beard=False, solid=True)
F2 = P.make_mrman(coll, "Friend2", (0.06, 0.04, 0.025), (0.035, 0.03, 0.025), 1.70, "bowler", (0.015, 0.012, 0.01), solid=True)
for ch, xy in ((PO, (-1.9, -38.3)), (F1, (2.3, -38.4)), (F2, (3.1, -38.9))):
    C.place_on(ch, *xy, FZ, face(xy, fs_xy))
# friends reach out, worried (arms forward toward Franz)
for ch in (F1, F2):
    arm = ch["arm"]
    for side, s in (("Left", 1), ("Right", -1)):
        tgt = P.wpos(arm, C.pb(arm, f"{side}Arm")) + (Vector((fs_xy[0], fs_xy[1], 0)) - ch["root"].matrix_world.translation).normalized() * 0.5 + Vector((0, 0, -0.15))
        P.two_bone_ik(arm, C.pb(arm, f"{side}Arm"), C.pb(arm, f"{side}ForeArm"), C.pb(arm, f"{side}Hand"), tgt,
                      P.wpos(arm, C.pb(arm, f"{side}Arm")) + Vector((0, 0, -0.6)) + (ch["root"].matrix_world.to_3x3() @ Vector((s * 0.4, 0, 0))))
P.fist(PO["arm"], "Right", 0.95, sign=-1)
bat = P.make_baton(coll); arm = PO["arm"]
gc = P.grip_center(arm, "Right"); ax = P.knuckle_axis(arm, "Right")
if ax.z > 0: ax = -ax
xx = ax.orthogonal().normalized(); yy = ax.cross(xx)
bat.matrix_world = Matrix.Translation(gc + ax * 0.17) @ Matrix((xx, yy, ax)).transposed().to_4x4()
P.parent_to_bone(bat, arm, C.pb(arm, "RightHand").name)

# ---------------------------------------------------------------- Franz on the railing
FS = P.make_franz(coll, "suit", "FranzSuit")
arm = FS["arm"]; root = FS["root"]
C.place_on(FS, fs_xy[0], fs_xy[1], RAIL, 0.0, clearance=0.002)      # soles on the top rail (58.10 m)
# centre the feet (ankle-to-toe midpoint) over the 12 cm wide top rail
def foot_mid():
    pts = []
    for side in ("Left", "Right"):
        pts.append(P.wpos(arm, C.pb(arm, f"{side}Foot"))); pts.append(P.wpos(arm, C.pb(arm, f"{side}ToeBase"), True))
    return sum(pts, Vector()) / len(pts)
fm = foot_mid(); root.location.y += RY - fm.y; root.location.x += fs_xy[0] - fm.x
bpy.context.view_layer.update()
root.rotation_mode = 'XYZ'
M_STAND = root.matrix_world.copy()
FEET = {s: (P.wpos(arm, C.pb(arm, f"{s}Foot")), (P.wpos(arm, C.pb(arm, f"{s}Foot"), True) - P.wpos(arm, C.pb(arm, f"{s}Foot"))).normalized(),
            (P.wpos(arm, C.pb(arm, f"{s}ToeBase"), True) - P.wpos(arm, C.pb(arm, f"{s}ToeBase"))).normalized()) for s in ("Left", "Right")}
HIP0 = P.wpos(arm, C.pb(arm, "Hips"))

def reset_pose():
    for pbn in arm.pose.bones:
        pbn.rotation_mode = 'QUATERNION'; pbn.rotation_quaternion = (1, 0, 0, 0); pbn.location = (0, 0, 0)
    bpy.context.view_layer.update()

def set_root(M):
    root.matrix_world = M; bpy.context.view_layer.update()

def pivot(M, piv, R):
    return Matrix.Translation(piv) @ R.to_4x4() @ Matrix.Translation(-piv) @ M

def legs_to_feet(pole_fwd=-1, lift=0.0):
    for s in ("Left", "Right"):
        ank, fdir, tdir = FEET[s]; ank = ank + Vector((0, 0, lift))
        up = C.pb(arm, f"{s}UpLeg"); lo = C.pb(arm, f"{s}Leg"); ft = C.pb(arm, f"{s}Foot")
        P.two_bone_ik(arm, up, lo, ft, ank, ank + Vector((0, pole_fwd * 0.6, 0.45)))
        P.aim(arm, ft, fdir); P.aim(arm, C.pb(arm, f"{s}ToeBase"), tdir)

def arms(dirs_up, dirs_lo, fingers=(18, 22, 12)):
    for side, s in (("Left", 1), ("Right", -1)):
        u = Vector(dirs_up); l = Vector(dirs_lo)
        P.aim(arm, C.pb(arm, f"{side}Arm"), Vector((s * u.x, u.y, u.z)))
        P.aim(arm, C.pb(arm, f"{side}ForeArm"), Vector((s * l.x, l.y, l.z)))
        P.aim(arm, C.pb(arm, f"{side}Hand"), Vector((s * l.x, l.y, l.z)))
        P.reset_fingers(arm, side)
        sg = 1 if side == "Left" else -1
        for f in ("Index", "Middle", "Ring", "Pinky"):
            P.curl_finger(arm, side, f, [sg * a for a in fingers])

def soles_on_rail():
    """Re-solve the leg IK if a pose pushes the soles into the rail (scripted feet check)."""
    import lib_shot as S_
    meshes = [o for o in bpy.data.objects if o.name.startswith("FranzSuit") and o.type == 'MESH']
    for _ in range(3):
        lz = S_.lowest(meshes, bpy.context.evaluated_depsgraph_get())
        if lz is None or lz >= RAIL + 0.002: return
        legs_to_feet(lift=(RAIL + 0.004 - lz) + 0.0)

def pose(kind):
    reset_pose()
    if kind in ("stand", "stand2"):
        set_root(M_STAND)
        a = 0.0 if kind == "stand" else 0.12
        arms((0.82, -0.05, -0.50 + a), (0.88, -0.12, -0.30 + a))          # arms out, balancing
        legs_to_feet()
    elif kind == "crouch":
        M = pivot(M_STAND, Vector((fs_xy[0], RY, RAIL)), Matrix.Rotation(math.radians(14), 3, 'X'))
        set_root(Matrix.Translation((0, 0.06, -0.26)) @ M)
        arms((0.25, 0.55, -0.75), (0.2, 0.75, -0.55))                      # arms swing back
        legs_to_feet(); soles_on_rail()
    elif kind == "takeoff":
        M = pivot(M_STAND, Vector((fs_xy[0], RY, RAIL)), Matrix.Rotation(math.radians(24), 3, 'X'))
        set_root(Matrix.Translation((0, -0.05, 0.06)) @ M)
        arms((0.55, -0.55, 0.55), (0.6, -0.55, 0.65))                      # arms throw forward and up
        legs_to_feet(); soles_on_rail()
    elif kind in ("air", "air2"):
        w = 0.0 if kind == "air" else 0.3
        arms((1.0, -0.1, 0.18 + w), (1.0, -0.05, 0.3 + w), fingers=(8, 10, 5))   # arms spread wide, showing the suit
        for s, sx in (("Left", 1), ("Right", -1)):
            P.aim(arm, C.pb(arm, f"{s}UpLeg"), Vector((sx * 0.12, -0.2 - w * 0.3, -1)))
            P.aim(arm, C.pb(arm, f"{s}Leg"), Vector((sx * 0.1, 0.3 + w * 0.3, -1)))     # knees bend the natural way
            P.aim(arm, C.pb(arm, f"{s}Foot"), Vector((0, -0.6, -0.8)))

def key_pose(frame):
    for pbn in arm.pose.bones:
        pbn.keyframe_insert("rotation_quaternion", frame=frame)
        if pbn.name.split(":")[-1].startswith("Hips"): pbn.keyframe_insert("location", frame=frame)
    root.keyframe_insert("location", frame=frame); root.keyframe_insert("rotation_euler", frame=frame)

def key_root(M, frame):
    set_root(M); root.keyframe_insert("location", frame=frame); root.keyframe_insert("rotation_euler", frame=frame)

# timeline (frames at 30 fps). Balancing: sparse keys (legs unchanged). Crouch + takeoff: baked every frame
# from blended body parameters with the leg IK and the soles-on-rail check solved per frame.
for f, k in ((0, "stand"), (26, "stand2"), (52, "stand"), (62, "stand")):
    pose(k); key_pose(f)
PARAMS = {
    "stand":   dict(pitch=0.0,   dy=0.0,  dz=0.0,   up=(0.82, -0.05, -0.50), lo=(0.88, -0.12, -0.30)),
    "crouch":  dict(pitch=14.0, dy=0.06, dz=-0.26, up=(0.25, 0.55, -0.75),  lo=(0.20, 0.75, -0.55)),
    "takeoff": dict(pitch=24.0, dy=-0.02, dz=-0.10, up=(0.55, -0.55, 0.55),  lo=(0.60, -0.55, 0.65)),
}
def blend(a, b, u):
    u = u * u * (3 - 2 * u)
    return {k: (a[k] + (b[k] - a[k]) * u) if not isinstance(a[k], tuple) else tuple(x + (y - x) * u for x, y in zip(a[k], b[k])) for k in a}
def pose_params(pp):
    reset_pose()
    M = pivot(M_STAND, Vector((fs_xy[0], RY, RAIL)), Matrix.Rotation(math.radians(pp["pitch"]), 3, 'X'))
    set_root(Matrix.Translation((0, pp["dy"], pp["dz"])) @ M)
    arms(pp["up"], pp["lo"])
    legs_to_feet(); soles_on_rail()
for f in range(63, 76):
    if f <= 69: pp = blend(PARAMS["stand"], PARAMS["crouch"], (f - 62) / 7)
    else: pp = blend(PARAMS["crouch"], PARAMS["takeoff"], min(1, (f - 69) / 5))
    pose_params(pp); key_pose(f)
# ballistic flight from frame 76: v = 3.2 m/s out (-Y), 1.9 m/s up, g = 9.81
pose("takeoff"); M_T = root.matrix_world.copy()
pose("air"); key_pose(80)
pose("air2"); key_pose(92)
pose("air"); key_pose(104)
pose("air2"); key_pose(116)
hipT = P.wpos(arm, C.pb(arm, "Hips"))
for f in range(76, 118, 2):
    t = (f - 74) / FPS
    off = Vector((0, -3.2 * t, 1.9 * t - 0.5 * 9.81 * t * t))
    extra = math.radians(30 * min(1, t / 1.2))           # keeps tipping forward (head first) as he falls
    M = Matrix.Translation(off) @ pivot(M_T, hipT, Matrix.Rotation(extra, 3, 'X'))
    key_root(M, f)
# make quaternion keys take the short way
for fc in (arm.animation_data.action.fcurves if hasattr(arm.animation_data.action, "fcurves") else []):
    pass
for pbn in arm.pose.bones:
    pass

# ---------------------------------------------------------------- camera
camo = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); sc.collection.objects.link(camo); sc.camera = camo
camo.data.clip_end = 8000; camo.data.sensor_width = 36
tgt = bpy.data.objects.new("CamTarget", None); sc.collection.objects.link(tgt)
tc = camo.constraints.new('TRACK_TO'); tc.target = tgt; tc.track_axis = 'TRACK_NEGATIVE_Z'; tc.up_axis = 'UP_Y'

def franz_center(f):
    sc.frame_set(f); return P.wpos(arm, C.pb(arm, "Spine2"))

def kcam(f, loc, look, lens):
    camo.location = loc; camo.keyframe_insert("location", frame=f)
    tgt.location = look; tgt.keyframe_insert("location", frame=f)
    camo.data.lens = lens; camo.data.keyframe_insert("lens", frame=f)

FC = Vector((fs_xy[0], RY, RAIL + 0.95))
# 0-0.4 s: fast dive down the tower's side from the sky
kcam(0, Vector((22, -78, 285)), Vector((0, -10, 200)), 24)
kcam(6, Vector((12, -58, 150)), Vector((0, -30, 90)), 22)
kcam(11, Vector((2, -47, 72)), FC + Vector((0, 0, -4)), 22)
# whip onto Franz, then a fast orbit (front-left -> front -> right) while he balances on the rail
r = 3.1
for i, th in enumerate(range(-200, 1, 20)):
    f = 14 + i * 5
    a = math.radians(th); h = 59.5 + 0.9 * math.sin(i / 3)
    kcam(f, Vector((FC.x + r * math.cos(a), FC.y + r * math.sin(a), h)), FC + Vector((0, 0, 0.1)), 26)
# 2.2-3.65 s: he crouches and leaps; the camera pulls back fast and outward to show the height
kcam(70, Vector((FC.x + 3.4, FC.y - 1.2, 59.6)), FC, 26)
# camera rises up and out above him looking DOWN past him, so the ground 57 m below fills the frame
DOWN = {80: 1.2, 92: 2.6, 109: 4.0}
for f, loc in ((80, (2.4, -44.6, 61.6)), (92, (3.0, -46.0, 63.5)), (109, (4.2, -48.6, 66.0))):
    kcam(f, Vector(loc), franz_center(f) + Vector((0, -0.5, -DOWN[f])), 26)
# 3.65 s: cut -> whip-pan -> fast swoop low over the rooftops toward Les Invalides
kcam(110, Vector((250, -430, 72)), Vector((-200, -500, 60)), 22)
kcam(115, Vector((262, -446, 70)), Vector((700, -1050, 40)), 22)
kcam(150, Vector((470, -730, 52)), Vector((780, -1420, 70)), 22)
kcam(179, Vector((600, -905, 58)), Vector((780, -1420, 85)), 24)
# tight follow targets for the fall, so Franz stays centred
for f in range(80, 110, 3):
    k = (f - 80) / 29
    tgt.location = franz_center(f) + Vector((0, -0.5, -(1.2 + 2.8 * k))); tgt.keyframe_insert("location", frame=f)
sc.frame_set(0)

# no smoothing across the hard cut at 110
def fcurves_of(obj):
    ad = obj.animation_data
    if not ad or not ad.action: return []
    try:
        return list(ad.action.fcurves)
    except AttributeError:
        out = []
        for layer in ad.action.layers:
            for strip in layer.strips:
                for cb in strip.channelbags: out += list(cb.fcurves)
        return out
for o in (camo, tgt):
    for fc in fcurves_of(o):
        for kp in fc.keyframe_points:
            if kp.co.x in (109, 110): kp.interpolation = 'CONSTANT' if kp.co.x == 109 else 'BEZIER'


# ---------------------------------------------------------------- checks + render
S.setup_render(sc, QUALITY)
ck = S.Checker("A")
TAKEOFF = 76
fs_objs = [o for o in bpy.data.objects if o.name.startswith("FranzSuit")]
ck.feet.append(("Franz", fs_objs, lambda f: RAIL if f < TAKEOFF else None))
for ch in (PO, F1, F2):
    objs = [o for o in bpy.data.objects if o.name.startswith(ch["name"])]
    ck.feet.append((ch["name"], objs, lambda f: FZ))
rail_objs = [o for o in d["rail"] if o.name != "PlatformFloor"]
body = [o for o in fs_objs if o.type == 'MESH' and o.visible_get() and "Footwear" not in (o.material_slots[0].material.name if o.material_slots and o.material_slots[0].material else "")]
ck.pairs.append(("FranzBody-Railing", body, rail_objs))
ck.rigs += [("Franz", arm), ("Friend1", F1["arm"]), ("Friend2", F2["arm"]), ("Police", PO["arm"])]

def per_frame(f):
    if f < S.SHOTS["A"][1] and (f % 2 == 0 or f in (75, 76, 77)):
        ck.run(f)
    head = P.wpos(arm, C.pb(arm, "Head"), True)
    return dict(head=S.screen(sc, camo, head))
for shot in ("A", "B1"):
    fr = None if FRAMES is None else [f for f in FRAMES if S.SHOTS[shot][0] <= f < S.SHOTS[shot][1]]
    if fr == []: continue
    S.render_range(sc, shot, QUALITY, per_frame, fr)
ck.save(QUALITY)
