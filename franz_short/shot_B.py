"""Shots B2 + B3: the tailor shop. 'a tailor in Paris named Franz Reichelt invented a parachute suit.'
B2: Franz sews at the treadle machine (name tag on 'Franz'). B3a: he proudly holds up the parachute suit.
B3b: whip-pan -> he wears it, arms spread (PARACHUTE SUIT on 'parachute')."""
import bpy, math, sys, os, json
sys.path.insert(0, "/home/user/franz_work")
import lib_char as C, lib_people as P, lib_shop as SH, lib_shot as S, lib_anim as A
from mathutils import Vector, Matrix

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
QUALITY = args[0] if args else "check"
FRAMES = [int(x) for x in args[1].split(",")] if len(args) > 1 and args[1] != "all" else None
B2 = S.SHOTS["B2"]; B3 = S.SHOTS["B3"]
B3_SPLIT = S.F(S.tw("parachute")) - 4           # whip into 'wearing it' just before 'parachute'

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
shop = SH.build_shop(sc); mach = shop["machine"]; coll = shop["coll"]
people = bpy.data.collections.new("People"); sc.collection.children.link(people)

def face(frm, to):
    v = Vector(to[:2]) - Vector(frm[:2]); return math.atan2(v.x, -v.y)

# ------------------------------------------------------------------ characters
FN = P.make_franz(people, "normal", "FranzN")
FS = P.make_franz(people, "suit", "FranzS")
# the parachute suit as a prop (coat + folded silk frozen from the suited Franz; built by make_suit_prop.py)
with bpy.data.libraries.load("/home/user/franz_work/assets/suit_prop.blend", link=False) as (src, dst):
    dst.objects = [n for n in src.objects]
suit_parts = []
for o in dst.objects:
    people.objects.link(o); suit_parts.append(o)
suit_root = bpy.data.objects.new("SuitHeld", None); people.objects.link(suit_root)
top_v = [v.co for v in suit_parts[0].data.vertices] if suit_parts else []
coat = [o for o in suit_parts if "_silk" not in o.name and "silkroll" not in o.name][0]
cv = [v.co.copy() for v in coat.data.vertices]
ztop = max(v.z for v in cv)
SHOULDERS = {}
for s, sg in (("Left", 1), ("Right", -1)):
    pts = [v for v in cv if v.z > ztop - 0.08 and 0.12 < sg * v.x < 0.24]
    SHOULDERS[s] = sum(pts, Vector()) / len(pts)
for o in suit_parts:
    o.parent = suit_root

# ------------------------------------------------------------------ B2: seated sewing pose
armN = FN["arm"]; rootN = FN["root"]
ROT_N = face((0, 0), (-1, 0))                  # facing the machine / window (-X)
C.place_on(FN, SH.SEAT_X, 0.0, 0.0, ROT_N)
A.reset(armN)
_shoe = [o for o in A.objs_of("FranzN") if o.type == 'MESH' and o.material_slots and "Footwear" in o.material_slots[0].material.name]
_dg = bpy.context.evaluated_depsgraph_get()
ANKLE_H = P.wpos(armN, C.pb(armN, "LeftFoot")).z - S.lowest(_shoe, _dg)
FOOT_DIR = (P.wpos(armN, C.pb(armN, "LeftFoot"), True) - P.wpos(armN, C.pb(armN, "LeftFoot"))).normalized()
TOE_DIR = (P.wpos(armN, C.pb(armN, "LeftToeBase"), True) - P.wpos(armN, C.pb(armN, "LeftToeBase"))).normalized()
FWD = Vector((-1, 0, 0))
def seated_body(nod=0.0):
    A.reset(armN)
    for b, lean in (("Spine", 0.18), ("Spine1", 0.22), ("Spine2", 0.22), ("Neck", 0.35)):
        P.aim(armN, C.pb(armN, b), FWD * lean + Vector((0, 0, 1)))
    P.aim(armN, C.pb(armN, "Head"), FWD * (0.55 + nod) + Vector((0, 0, 1)))          # looking down at the needle
    for s, sx in (("Left", -1), ("Right", 1)):                                         # facing -X: left is -Y
        P.aim(armN, C.pb(armN, f"{s}UpLeg"), FWD + Vector((0, sx * 0.12, -0.08)))
        P.aim(armN, C.pb(armN, f"{s}Leg"), Vector((-0.08, 0, -1)))
seated_body()
hips = P.wpos(armN, C.pb(armN, "Hips"))
rootN.location.z -= hips.z - 0.56; bpy.context.view_layer.update()
# chair: seat top = lowest point of the trousers under the hips (3 mm below, so it touches without intersecting)
hips = P.wpos(armN, C.pb(armN, "Hips"))
STOOL = (hips.x + 0.03, hips.y)
pw = []
for key in ("Outfit_Bottom", "Outfit_Top"):
    pw += [w for w in C.eval_verts(P.find_mesh(FN, key)) if (w.x - STOOL[0]) ** 2 + (w.y - STOOL[1]) ** 2 < 0.17 ** 2 and w.z < hips.z]
SEAT = min(w.z for w in pw) - 0.003
chair = SH.build_chair(coll, STOOL[0], STOOL[1], SEAT, mach["chair_mat"])
M_SEATED = rootN.matrix_world.copy()
TP = mach["treadle"]; TP_PIV = Vector((0.06, 0.0, 0.12))

def treadle_angle(f):
    return math.radians(7) * math.sin(2 * math.pi * 1.6 * (f / 30.0))

def treadle_top_at(xy, ang):
    # plate rotates about the Y axis through TP_PIV; top surface = 0.01 above the pivot plane
    dx = xy[0] - TP_PIV.x
    return TP_PIV.z + 0.01 + math.tan(ang) * (-dx)

ROLL = {}
def sew_pose(f):
    rootN.matrix_world = M_SEATED; bpy.context.view_layer.update()
    seated_body(nod=0.05 * math.sin(f * 0.21))
    ang = treadle_angle(f)
    for s, sy in (("Left", -0.11), ("Right", 0.11)):
        ax_ = 0.13; az = treadle_top_at((ax_, sy), ang) + ANKLE_H + 0.012
        P.two_bone_ik(armN, C.pb(armN, f"{s}UpLeg"), C.pb(armN, f"{s}Leg"), C.pb(armN, f"{s}Foot"),
                      Vector((ax_, sy, az)), Vector((ax_ - 0.4, sy, az + 0.5)))
        R = Matrix.Rotation(ang, 3, 'Y')                     # tilt the foot with the treadle plate (same rotation)
        P.aim(armN, C.pb(armN, f"{s}Foot"), R @ FOOT_DIR); P.aim(armN, C.pb(armN, f"{s}ToeBase"), R @ TOE_DIR)
    feed = 0.012 * math.sin(f * 0.6)
    for s, sg, x, y, z in (("Left", 1, SH.NEEDLE.x + 0.13, -0.30, SH.TABLE_TOP + 0.046), ("Right", -1, 0.02, 0.02, SH.BED_Z + 0.024)):
        tgt = Vector((x + feed, y, z))
        pole = P.wpos(armN, C.pb(armN, f"{s}Arm")) + Vector((0.2, (-0.35 if s == "Left" else 0.35), -0.4))
        out = {}
        P.flat_hand_on(armN, s, tgt, Vector((-1, 0.12 * (1 if s == "Left" else -1), 0)), pole, sg, lift=0.02,
                       fixed_roll=ROLL.get(s), iters=6 if s in ROLL else 8, out=out)
        ROLL.setdefault(s, out.get("roll"))
    TP.rotation_euler = (0, ang, 0); TP.location = TP_PIV + Matrix.Rotation(ang, 3, 'Y') @ (Vector((0.06, 0, 0.12)) - TP_PIV)
    A.key_obj(TP, f)
    mach["needlebar"].location.z = SH.BED_Z + 0.075 + 0.012 * math.sin(2 * math.pi * 4 * f / 30.0); A.key_obj(mach["needlebar"], f, rot=False)
    mach["handwheel"].rotation_euler = (math.radians(90), 2 * math.pi * 1.6 * f / 30.0, 0); A.key_obj(mach["handwheel"], f)
    mach["beltwheel"].rotation_euler = (2 * math.pi * 1.6 * f / 30.0, math.radians(90), 0); A.key_obj(mach["beltwheel"], f)
    A.key_all(armN, rootN, f)

for f in list(range(B2[0], B2[1], 3)) + [B2[1] - 1]:
    sew_pose(f)
fmap = mach["fabric_mat"].node_tree.nodes["FabricMap"]
for f in (B2[0], B2[1]):
    fmap.inputs["Location"].default_value = (0.002 * (f - B2[0]), 0, 0); fmap.inputs["Location"].keyframe_insert("default_value", frame=f)

# ------------------------------------------------------------------ B3a: holds the suit up proudly on a hanger
POS3 = Vector((0.9, 0.9, 0.0))
ROT3 = face(POS3, (0.9, -3.0))                  # facing the camera side (-Y), fabric shelves behind him
# wooden hanger across the coat's shoulders + wire hook (part of the prop)
oakm = bpy.data.materials.get("Oak"); wirem = bpy.data.materials.get("Steel")
sL, sR = SHOULDERS["Left"], SHOULDERS["Right"]
def curve_obj(name, pts, r, m):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 3
    sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for p_, q in zip(sp.points, pts): p_.co = (q.x, q.y, q.z, 1)
    o = bpy.data.objects.new(name, cu); people.objects.link(o); o.data.materials.append(m); o.parent = suit_root; return o
mid = (sL + sR) / 2
bar_pts = [sL + (sR - sL) * t + Vector((0, 0, 0.025 + 0.03 * math.sin(math.pi * t))) for t in [i / 10 for i in range(11)]]
hanger = curve_obj("HangerBar", bar_pts, 0.012, oakm)
HOOK_TOP = mid + Vector((0, 0, 0.32))          # long hook: the coat hangs well below his outstretched arm
hook_pts = [mid + Vector((0, 0, 0.055))] + [HOOK_TOP + Vector((0, 0.035 * math.sin(a_), 0.035 * (math.cos(a_) - 1))) for a_ in [math.radians(x) for x in range(-90, 181, 30)]]
hook = curve_obj("HangerHook", hook_pts, 0.0035, wirem)
HOOK_GRIP = HOOK_TOP - Vector((0, 0, 0.09))      # he holds the vertical stem of the hook
suit_parts += [hanger, hook]

def stand_hold(f):
    u = min(1.0, max(0.0, (f - B3[0]) / 14.0)); u = u * u * (3 - 2 * u)
    rootN.matrix_world = M_SEATED; bpy.context.view_layer.update()
    A.reset(armN)
    C.place_on(FN, POS3.x, POS3.y, 0.0, ROT3 + math.radians(5) * math.sin(f * 0.15))
    P.aim(armN, C.pb(armN, "Head"), Vector((0.25, -0.12, 1)))                     # chin up, glancing at the suit
    R3 = Matrix.Rotation(ROT3, 3, 'Z'); fwd = R3 @ Vector((0, -1, 0)); lft = R3 @ Vector((1, 0, 0))
    sh = P.wpos(armN, C.pb(armN, "RightArm"))
    hook_t = sh - lft * 0.58 + fwd * 0.10 + Vector((0, 0, 0.04 + 0.10 * u + 0.010 * math.sin(f * 0.5)))   # arm out at shoulder height
    out = {}
    P.grip_bar(armN, "Right", hook_t, Vector((0, 0, 1)), fwd, -lft,
               sh - lft * 0.5 + Vector((0, 0, -0.3)) - fwd * 0.1, -1, amount=0.95, fixed_roll=ROLL.get("hR"), iters=8, out=out)
    ROLL.setdefault("hR", out.get("roll"))
    # left hand presents the suit: open, palm up, reaching toward it
    shL = P.wpos(armN, C.pb(armN, "LeftArm"))
    lt = shL - lft * 0.20 + fwd * 0.38 + Vector((0, 0, -0.22 + 0.04 * u))
    P.two_bone_ik(armN, C.pb(armN, "LeftArm"), C.pb(armN, "LeftForeArm"), C.pb(armN, "LeftHand"), lt, shL + lft * 0.4 + Vector((0, 0, -0.5)))
    P.orient_hand(armN, "Left", (fwd - lft * 0.6).normalized(), Vector((0, 0, 1)), 1, fixed_roll=ROLL.get("hL"))
    ROLL.setdefault("hL", None)
    for fg in ("Index", "Middle", "Ring", "Pinky"): P.curl_finger(armN, "Left", fg, [10, 14, 8])
    # the suit hangs from the hook in the right fist, silk side to the camera
    gR = P.grip_center(armN, "Right")
    yaw = ROT3 + math.pi
    R = Matrix.Rotation(yaw, 4, 'Z')
    suit_root.matrix_world = Matrix.Translation(gR - (R.to_3x3() @ HOOK_GRIP)) @ R
    A.key_obj(suit_root, f)
    A.key_all(armN, rootN, f)

for f in list(range(B3[0], B3_SPLIT, 3)) + [B3_SPLIT - 1]:
    stand_hold(f)
fn_vis = [o for o in A.objs_of("FranzN") if o.type in ('MESH', 'CURVE') and not o.hide_render]
A.key_hide(fn_vis, B3_SPLIT, True)
A.key_hide(fn_vis, B3_SPLIT - 1, False)
A.key_hide(suit_parts, B3_SPLIT, True); A.key_hide(suit_parts, B3_SPLIT - 1, False)   # (hanger + hook included)
A.key_hide(suit_parts, B2[0], True); A.key_hide(suit_parts, B3[0], False)
A.key_hide(suit_parts, B3[0] - 1, True)

# ------------------------------------------------------------------ B3b: wearing it, arms spread proudly
armS = FS["arm"]; rootS = FS["root"]
fs_vis = [o for o in A.objs_of("FranzS") if o.type in ('MESH', 'CURVE') and not o.hide_render]
A.key_hide(fs_vis, B3_SPLIT - 1, True); A.key_hide(fs_vis, B3_SPLIT, False)
for f in list(range(B3_SPLIT, B3[1], 3)) + [B3[1] - 1]:
    u = min(1.0, (f - B3_SPLIT) / 10.0); u = u * u * (3 - 2 * u)
    A.reset(armS)
    C.place_on(FS, POS3.x, POS3.y, 0.0, ROT3)
    for side, sg in (("Left", 1), ("Right", -1)):
        up_ = Vector((sg * (0.25 + 0.75 * u), -0.1, -0.9 + 1.15 * u))
        P.aim(armS, C.pb(armS, f"{side}Arm"), Matrix.Rotation(ROT3, 3, 'Z') @ up_)
        P.aim(armS, C.pb(armS, f"{side}ForeArm"), Matrix.Rotation(ROT3, 3, 'Z') @ Vector((sg * (0.3 + 0.7 * u), -0.15, -0.8 + 1.2 * u)))
        P.aim(armS, C.pb(armS, f"{side}Hand"), Matrix.Rotation(ROT3, 3, 'Z') @ Vector((sg * (0.3 + 0.7 * u), -0.15, -0.8 + 1.25 * u)))
    P.relax_fingers(armS)
    P.aim(armS, C.pb(armS, "Head"), Vector((0, -0.18, 1)))
    C.place_on(FS, POS3.x, POS3.y, 0.0, ROT3)
    A.key_all(armS, rootS, f)
# before B3b the suited Franz is hidden
A.key_hide(fs_vis, B2[0], True)

# ------------------------------------------------------------------ camera
cam = A.Cam(sc)
head0 = Vector((SH.SEAT_X, 0.0, 1.15))
cam.key(B2[0], (-2.3, -1.7, 1.95), (-1.6, 2.0, 1.5), 26)               # whip-pan start (shelves)
cam.key(B2[0] + 5, (-2.25, -1.65, 1.92), head0 + Vector((-0.2, 0, -0.1)), 26)
cam.key(B2[0] + 30, (-1.0, -0.85, 1.42), Vector((0.15, -0.1, 0.95)), 28)  # fast push-in on hands + face
cam.key(B2[1] - 1, (0.05, -1.05, 1.3), Vector((0.1, -0.1, 0.98)), 36)    # arc round to the side
cam.cut(B2[1] - 1)
hero3 = Vector((POS3.x - 0.3, POS3.y - 0.05, 1.2))      # between Franz and the suit he holds up
hero = Vector((POS3.x, POS3.y, 1.45))
cam.key(B3[0], (0.55, -1.35, 0.6), hero3, 22)                            # low-angle hero push-in
cam.key(B3_SPLIT - 5, (0.55, -0.5, 0.9), hero3 + Vector((0, 0, 0.1)), 22)
cam.key(B3_SPLIT - 1, (0.8, -0.9, 0.82), hero + Vector((1.8, 0, 0.2)), 24)   # whip-pan
cam.key(B3_SPLIT, (2.5, -0.6, 1.35), hero + Vector((-1.6, 0, 0)), 26)
cam.key(B3_SPLIT + 4, (2.45, -0.55, 1.35), hero + Vector((0, 0, -0.15)), 26)
for k, ang in enumerate((-40, -65, -95, -120)):                          # fast orbit + pull back
    a = math.radians(ang); r = 1.7 + 0.12 * k
    cam.key(B3_SPLIT + 4 + (k + 1) * (B3[1] - B3_SPLIT - 5) // 4, (POS3.x + r * math.cos(a) * 0.9, POS3.y + r * math.sin(a), 1.3 + 0.12 * k),
            hero + Vector((0, 0, -0.2)), 26)
cam.finish()

# ------------------------------------------------------------------ checks + render
S.setup_render(sc, QUALITY)
sc.view_settings.exposure = 0.9                  # interior
ck = S.Checker("B")
fn_objs = A.objs_of("FranzN"); fs_objs = A.objs_of("FranzS")
ck.feet.append(("FranzN", fn_objs, lambda f: 0.0 if f >= B3[0] and f < B3_SPLIT else None))
ck.feet.append(("FranzS", fs_objs, lambda f: 0.0 if f >= B3_SPLIT else None))
machine_parts = [o for o in bpy.data.objects if o.name.startswith(("Mach", "Treadle", "BeltWheel", "HandWheel", "Spool", "NeedleBar", "PresserFoot"))]
bodyN = A.meshes_of("FranzN", exclude=("Footwear", "Wolf3D_Body"))   # hands (Wolf3D_Body) may touch the cloth
ck.pairs.append(("FranzN-machine", bodyN, machine_parts))
ck.pairs.append(("FranzN-chair", bodyN, chair))
ck.pairs.append(("FranzN-heldSuit", bodyN, [o for o in suit_parts if o.name != "HangerHook"]))   # the hook is gripped (passes through the fist)
ck.pairs.append(("FranzS-shop", A.meshes_of("FranzS"), [o for o in bpy.data.objects if o.name.startswith(("DressForm", "CuttingTable", "Mach"))]))
ck.rigs += [("FranzN", armN), ("FranzS", armS)]

def soles(f):
    if not (B2[0] <= f < B2[1]): return {}, []
    dg = bpy.context.evaluated_depsgraph_get(); fl = []
    lz = S.lowest(fn_objs, dg); top = treadle_top_at((0.13, 0), treadle_angle(f))
    h = (lz - top) * 100
    if not (-0.6 <= h <= 2.5): fl.append(f"FranzN soles vs treadle {h:.1f} cm")
    return {"soles_treadle_cm": round(h, 1)}, fl
ck.extras.append(soles)

def per_frame(f):
    if f % 2 == 0 or f in (B3[0], B3_SPLIT): ck.run(f)
    out = {}
    for nm, arm in (("FranzN", armN), ("FranzS", armS)):
        out[nm] = S.screen(sc, cam.cam, P.wpos(arm, C.pb(arm, "Head"), True))
    return out

bpy.ops.wm.save_as_mainfile(filepath=f"{S.out_dir(QUALITY)}/shot_B.blend")
for shot in ("B2", "B3"):
    fr = None if FRAMES is None else [f for f in FRAMES if S.SHOTS[shot][0] <= f < S.SHOTS[shot][1]]
    if fr == []: continue
    S.render_range(sc, shot, QUALITY, per_frame, fr)
ck.save(QUALITY)
