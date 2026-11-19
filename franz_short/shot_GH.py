"""Shots G1, G2, H on the first platform.
G1 'Cameras were filming' : the cameraman cranks the old film camera; then the view through its lens (film look in post).
G2 'as he climbed onto the railing.' : Franz grips the railing and climbs onto it (feet on the lower rail, then the top rail);
    his friends reach out, worried; the camera rises behind him to show the drop.
H  'Then he jumped.' : he leaps off; the camera falls with him, the parachute silk streaming and fluttering."""
import bpy, math, sys
sys.path.insert(0, "/home/user/franz_work")
import lib_char as C, lib_people as P, lib_set as L, lib_shot as S, lib_anim as A, lib_platform as PL, lib_fall as FL
from mathutils import Vector, Matrix

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
QUALITY = args[0] if args else "check"
FRAMES = [int(x) for x in args[1].split(",")] if len(args) > 1 and args[1] != "all" else None
G1 = S.SHOTS["G1"]; G2 = S.SHOTS["G2"]; H = S.SHOTS["H"]
POV = G1[0] + 18                                   # cut to the view through the film camera's lens

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.fps = 30
d = L.build_all(sc)
coll = bpy.data.collections.new("People"); sc.collection.children.link(coll)
FZ = L.FLOOR_Z; RAIL = L.RAIL_TOP; RY = L.RAIL_Y; STEP_TOP = FZ + 0.35 + 0.022
pp = PL.build(coll)

# ------------------------------------------------------------------ Franz (suit)
FS = P.make_franz(coll, "suit", "FranzS"); arm = FS["arm"]; root = FS["root"]
FX = 0.0; Y0 = RY + 0.50          # centred between two railing posts (x = -0.6 / +0.6)
A.reset(arm); C.place_on(FS, FX, Y0, FZ, 0.0); root.rotation_mode = 'XYZ'
Z0 = root.location.z - FZ
shoe = [o for o in A.objs_of("FranzS") if o.type == 'MESH' and o.material_slots and "Footwear" in o.material_slots[0].material.name]
dg = bpy.context.evaluated_depsgraph_get()
ANK_H = P.wpos(arm, C.pb(arm, "LeftFoot")).z - S.lowest(shoe, dg)
FOOT_DIR = {s: (P.wpos(arm, C.pb(arm, f"{s}Foot"), True) - P.wpos(arm, C.pb(arm, f"{s}Foot"))).normalized() for s in ("Left", "Right")}
TOE_DIR = {s: (P.wpos(arm, C.pb(arm, f"{s}ToeBase"), True) - P.wpos(arm, C.pb(arm, f"{s}ToeBase"))).normalized() for s in ("Left", "Right")}
ANK0 = {s: P.wpos(arm, C.pb(arm, f"{s}Foot")) for s in ("Left", "Right")}
MID_OFF = {s: ((P.wpos(arm, C.pb(arm, f"{s}Foot")) + P.wpos(arm, C.pb(arm, f"{s}ToeBase"), True)) / 2 - P.wpos(arm, C.pb(arm, f"{s}Foot"))).y for s in ("Left", "Right")}
M0 = root.matrix_world.copy()

def ankle_on(side, level, y_mid):
    """Ankle target so the middle of the foot sits over y_mid with the sole on `level`."""
    a = ANK0[side]; return Vector((a.x, y_mid - MID_OFF[side], level + ANK_H + 0.003))

FLOOR_L = ANK0["Left"] + Vector((0, 0, 0.003)); FLOOR_R = ANK0["Right"] + Vector((0, 0, 0.003))
STEP_R = ankle_on("Right", STEP_TOP + 0.006, RY + 0.06)   # ball of the foot on the bar
TOP_L = ankle_on("Left", RAIL, RY); TOP_R = ankle_on("Right", RAIL, RY)
def air(a, b, h): return (a + b) / 2 + Vector((0, 0.10, h))       # foot lifted along an arc (and back, clear of the rail)

# climb phase table: frame -> (root dy, root dz, pitch deg, left ankle, right ankle, hands on rail, arms-out amount)
# 1) both feet up onto the foot rail (0.45 m), 2) the left knee rises ABOVE the top rail, then that foot steps onto it,
# 3) he pushes up and brings the right foot over the top rail the same way. No leg ever passes through a bar.
STEP_L = ankle_on("Left", STEP_TOP + 0.006, RY + 0.06)
def P_(a, y, z): return Vector((a.x, y, z))
g = G2[0]
CLIMB = [
    (g + 0,  0.00, 0.00,  4, FLOOR_L, FLOOR_R, True, 0),
    (g + 4,  -0.03, -0.03, 5, FLOOR_L, P_(STEP_R, RY + 0.24, STEP_R.z + 0.12), True, 0),
    (g + 8,  -0.05, -0.04, 6, FLOOR_L, STEP_R, True, 0),
    (g + 12, -0.10, 0.04, 8, P_(STEP_L, RY + 0.28, STEP_L.z + 0.06), STEP_R, True, 0),
    (g + 15, -0.15, 0.30, 6, STEP_L, STEP_R, True, 0),
    (g + 17, -0.15, 0.30, 8, P_(STEP_L, RY + 0.28, STEP_L.z + 0.05), STEP_R, True, 0),
    (g + 20, -0.15, 0.365, 10, P_(TOP_L, RY + 0.30, TOP_L.z + 0.08), STEP_R, True, 0),
    (g + 23, -0.16, 0.36, 12, P_(TOP_L, RY + 0.04, TOP_L.z + 0.10), STEP_R, True, 0),
    (g + 25, -0.17, 0.36, 12, TOP_L, STEP_R, True, 0),
    (g + 27, -0.20, 0.50, 14, TOP_L, P_(STEP_R, RY + 0.18, STEP_R.z + 0.04), True, 0),
    (g + 30, -0.28, 0.75, 22, TOP_L, P_(TOP_R, RY + 0.22, TOP_R.z + 0.20), True, 0),
    (g + 33, -0.40, 0.85, 26, TOP_L, TOP_R + Vector((0, 0, 0.08)), True, 0),
    (g + 35, -0.46, 0.95, 24, TOP_L, TOP_R, True, 0),
    (g + 38, -0.48, 1.00, 18, TOP_L, TOP_R, True, 0),
    (g + 43, -0.48, 1.10, 6, TOP_L, TOP_R, False, 0.5),
    (g + 48, -0.48, 1.10, 0, TOP_L, TOP_R, False, 1.0),
]
# keep the rail at the right spot: when standing on it the feet are over RY (root y = Y0 + dy)
def support(side, a):
    """Which surface a foot is standing on (for the scripted check), or None in the air."""
    if (a - (FLOOR_L if side == "Left" else FLOOR_R)).length < 0.02: return FZ
    if (a - STEP_R).length < 0.02 or (a - STEP_L).length < 0.02: return STEP_TOP
    if (a - (TOP_L if side == "Left" else TOP_R)).length < 0.02: return RAIL
    return None

ROLL = {}
def arms_out(u):
    for side, s in (("Left", 1), ("Right", -1)):
        P.aim(arm, C.pb(arm, f"{side}Arm"), Vector((s * (0.25 + 0.57 * u), -0.05, -0.9 + 0.4 * u)))
        P.aim(arm, C.pb(arm, f"{side}ForeArm"), Vector((s * (0.25 + 0.63 * u), -0.12, -0.9 + 0.6 * u)))
        P.aim(arm, C.pb(arm, f"{side}Hand"), Vector((s * (0.25 + 0.63 * u), -0.12, -0.9 + 0.6 * u)))
    P.relax_fingers(arm)

HIP0 = None
def body_at(dy, dz, pitch):
    global HIP0
    A.reset(arm)
    if HIP0 is None:
        root.matrix_world = M0; bpy.context.view_layer.update(); HIP0 = P.wpos(arm, C.pb(arm, "Hips"))
    piv = HIP0                                  # lean the torso about the hips (the hips stay where the table puts them)
    M = Matrix.Translation(piv) @ Matrix.Rotation(math.radians(pitch), 4, 'X') @ Matrix.Translation(-piv) @ M0
    root.matrix_world = Matrix.Translation((0, dy, dz)) @ M; bpy.context.view_layer.update()

def legs(la, ra):
    for side, a in (("Left", la), ("Right", ra)):
        hip = P.wpos(arm, C.pb(arm, f"{side}UpLeg")); sx = 1 if side == "Left" else -1
        high = max(0.0, min(1.0, (a.z - (hip.z - 0.45)) / 0.35))                  # foot lifted toward hip height: knee to the chest
        pole = (hip + a) / 2 + Vector((sx * (0.12 - 0.08 * high), -0.6, 0.25 + 0.6 * high))
        P.two_bone_ik(arm, C.pb(arm, f"{side}UpLeg"), C.pb(arm, f"{side}Leg"), C.pb(arm, f"{side}Foot"), a, pole)
        P.aim(arm, C.pb(arm, f"{side}Foot"), FOOT_DIR[side]); P.aim(arm, C.pb(arm, f"{side}ToeBase"), TOE_DIR[side])

def soles_fix(la, ra):
    """If a planted foot dips into its surface, lift its ankle target and re-solve (scripted feet check)."""
    for _ in range(4):
        dg = bpy.context.evaluated_depsgraph_get(); redo = False
        for side, a in (("Left", la), ("Right", ra)):
            sup = support(side, a)
            if sup is None: continue
            low = foot_low(side, dg)
            if low < sup + 0.001:
                if side == "Left": la = la + Vector((0, 0, sup + 0.006 - low))
                else: ra = ra + Vector((0, 0, sup + 0.006 - low))
                redo = True
        if not redo: return
        legs(la, ra)

def foot_low(side, dg):
    o = shoe[0]; e = o.evaluated_get(dg); me = e.to_mesh(); mw = e.matrix_world
    cx = (P.wpos(arm, C.pb(arm, "LeftFoot")).x + P.wpos(arm, C.pb(arm, "RightFoot")).x) / 2
    zs = [(mw @ v.co) for v in me.vertices]; e.to_mesh_clear()
    zs = [w.z for w in zs if (w.x > cx) == (side == "Left")]
    return min(zs)

def lerp_row(a, b, u):
    u = u * u * (3 - 2 * u)
    out = []
    for x, y in zip(a[1:], b[1:]):
        if isinstance(x, bool): out.append(x if u < 0.5 else y)
        elif isinstance(x, Vector): out.append(x.lerp(y, u))
        else: out.append(x + (y - x) * u)
    return out

def climb_pose(f):
    rows = CLIMB
    if f <= rows[0][0]: r = list(rows[0][1:])
    elif f >= rows[-1][0]: r = list(rows[-1][1:])
    else:
        for a, b in zip(rows[:-1], rows[1:]):
            if a[0] <= f <= b[0]: r = lerp_row(a, b, (f - a[0]) / (b[0] - a[0])); break
    dy, dz, pitch, la, ra, hands, out_u = r
    body_at(dy, dz, pitch)
    if hands:
        for side, s in (("Left", 1), ("Right", -1)):
            tgt = Vector((FX + s * 0.30, RY, RAIL + 0.004))
            o = {}
            P.grip_bar(arm, side, tgt, Vector((1, 0, 0)), Vector((0, -0.4, -1)), Vector((0, 0, -1)),
                       P.wpos(arm, C.pb(arm, f"{side}Arm")) + Vector((s * 0.45, 0.25, -0.3)), s, amount=0.9,
                       fixed_roll=ROLL.get(side), iters=6, out=o)
            ROLL.setdefault(side, o.get("roll"))
    else:
        arms_out(out_u)
    P.aim(arm, C.pb(arm, "Head"), Vector((0, -0.35, 1)))
    legs(la, ra); soles_fix(la, ra)
    return la, ra

FOOT_SUP = {}
for f in list(range(G1[0], G2[0], 4)) + list(range(G2[0], G2[1])):           # every frame while climbing
    la, ra = climb_pose(max(f, G2[0])); A.key_all(arm, root, f)
    FOOT_SUP[f] = (support("Left", la), support("Right", ra))

# ------------------------------------------------------------------ H: balance, crouch, leap, fall
TK = FL.TAKEOFF
M_ST = Matrix.Translation((0, -0.48, 1.10)) @ M0           # standing on the top rail (end of the climb)
def jump_params(f):
    st = dict(pitch=0.0, dy=0.0, dz=0.0, up=(0.82, -0.05, -0.50), lo=(0.88, -0.12, -0.30))
    cr = dict(pitch=14.0, dy=0.06, dz=-0.26, up=(0.25, 0.55, -0.75), lo=(0.20, 0.75, -0.55))
    tk = dict(pitch=24.0, dy=-0.02, dz=-0.10, up=(0.55, -0.55, 0.55), lo=(0.60, -0.55, 0.65))
    def bl(a, b, u):
        u = max(0.0, min(1.0, u)); u = u * u * (3 - 2 * u)
        return {k: (a[k] + (b[k] - a[k]) * u) if not isinstance(a[k], tuple) else tuple(x + (y - x) * u for x, y in zip(a[k], b[k])) for k in a}
    if f <= TK - 12: return st
    if f <= TK - 5: return bl(st, cr, (f - TK + 12) / 7)
    return bl(cr, tk, (f - TK + 5) / 5)

def jump_pose(f):
    p = jump_params(f)
    A.reset(arm)
    piv = Vector((FX, RY, RAIL))
    M = Matrix.Translation(piv) @ Matrix.Rotation(math.radians(p["pitch"]), 4, 'X') @ Matrix.Translation(-piv) @ M_ST
    root.matrix_world = Matrix.Translation((0, p["dy"], p["dz"])) @ M; bpy.context.view_layer.update()
    for side, s in (("Left", 1), ("Right", -1)):
        u = Vector(p["up"]); l = Vector(p["lo"])
        P.aim(arm, C.pb(arm, f"{side}Arm"), Vector((s * u.x, u.y, u.z)))
        P.aim(arm, C.pb(arm, f"{side}ForeArm"), Vector((s * l.x, l.y, l.z))); P.aim(arm, C.pb(arm, f"{side}Hand"), Vector((s * l.x, l.y, l.z)))
    P.relax_fingers(arm)
    P.aim(arm, C.pb(arm, "Head"), Vector((0, -0.3, 1)))
    legs(TOP_L, TOP_R); soles_fix(TOP_L, TOP_R)

for f in range(H[0], TK + 1):                     # every frame (no interpolation dips into the rail)
    jump_pose(f); A.key_all(arm, root, f)
    FOOT_SUP[f] = (RAIL, RAIL)
jump_pose(TK); M_T = root.matrix_world.copy(); HIP_T = P.wpos(arm, C.pb(arm, "Hips"))
Z_HIP0 = HIP_T.z
def flight_pose(f, spread=1.0):
    A.reset(arm)
    off = FL.fall_offset(f, Z_HIP0)
    R = Matrix.Rotation(FL.pitch_of(f) - math.radians(24), 4, 'X')
    root.matrix_world = Matrix.Translation(off) @ Matrix.Translation(HIP_T) @ R @ Matrix.Translation(-HIP_T) @ M_T
    bpy.context.view_layer.update()
    w = 0.15 * math.sin(f * 0.7)
    l = (P.wpos(arm, C.pb(arm, "LeftUpLeg")) - P.wpos(arm, C.pb(arm, "RightUpLeg"))).normalized()      # body frame (he is pitched forward)
    up = (P.wpos(arm, C.pb(arm, "Spine1")) - P.wpos(arm, C.pb(arm, "Hips"))).normalized(); fw = l.cross(up).normalized()
    for side, s in (("Left", 1), ("Right", -1)):
        a_dir = (l * s + up * (0.18 + w) + fw * 0.08).normalized()
        P.aim(arm, C.pb(arm, f"{side}Arm"), a_dir); P.aim(arm, C.pb(arm, f"{side}ForeArm"), (a_dir + up * 0.12).normalized())
        P.aim(arm, C.pb(arm, f"{side}Hand"), (a_dir + up * 0.12).normalized())
        P.aim(arm, C.pb(arm, f"{side}UpLeg"), (-up + l * (s * 0.12) + fw * 0.2).normalized())
        P.aim(arm, C.pb(arm, f"{side}Leg"), (-up + l * (s * 0.1) - fw * (0.3 + 0.1 * math.sin(f * 0.5 + s))).normalized())   # knees bend the natural way
    P.relax_fingers(arm)
for f in list(range(TK + 2, H[1] + 4, 2)):
    flight_pose(f); A.key_all(arm, root, f)

# ------------------------------------------------------------------ people on the platform
PO, F1, F2 = pp["PO"], pp["F1"], pp["F2"]
for f in list(range(G1[0], H[1] + 1, 3)):
    sc.frame_set(f)
    fr = P.wpos(arm, C.pb(arm, "Spine2"))
    worry = 0.0 if f < G2[0] else min(1.0, (f - G2[0]) / 12)
    if f > TK + 6: worry = 1.0
    for ch in (F1, F2):
        PL.friend_reach(ch, fr, worry, f); A.key_all(ch["arm"], ch["root"], f)
    PL.rest(PO); P.aim(PO["arm"], C.pb(PO["arm"], "Head"), (fr - P.wpos(PO["arm"], C.pb(PO["arm"], "Head"))).normalized() * 0.5 + Vector((0, 0, 1)))
    A.key_all(PO["arm"], PO["root"], f)
for f in list(range(G1[0], H[1] + 1, 1)):
    PL.cameraman_pose(pp, f, cranking=True)
    if (f - G1[0]) % 2 == 0 or f == H[1]: A.key_all(pp["CM"]["arm"], pp["CM"]["root"], f)

# ------------------------------------------------------------------ silk streaming during the fall
silk = FL.make_silk_obj(coll, "SilkStream")
A.key_hide([silk], G1[0], True); A.key_hide([silk], TK + 1, False)
pack = [o for o in A.objs_of("FranzS") if "_silk" in o.name and not o.hide_render]     # the folded silk leaves the pack as it streams out
A.key_hide(pack, G1[0], False); A.key_hide(pack, TK + 1, True)
body_meshes = A.meshes_of("FranzS", exclude=("Footwear",))

def silk_update(f):
    if f < TK + 1: return
    sc.frame_set(f)
    shl = P.wpos(arm, C.pb(arm, "LeftArm")); shr = P.wpos(arm, C.pb(arm, "RightArm"))
    chest = P.wpos(arm, C.pb(arm, "Spine2")); ank = (P.wpos(arm, C.pb(arm, "LeftFoot")) + P.wpos(arm, C.pb(arm, "RightFoot"))) / 2
    back = (P.body_frame(arm)[1]) * -1
    FL.update_silk(silk, f, shl + back * 0.20, shr + back * 0.20, chest, ank, FL.fall_velocity(f, Z_HIP0) if f > TK else Vector((0, -0.5, 0.5)), body_meshes)

# ------------------------------------------------------------------ camera
cam = A.Cam(sc)
CM = pp["CM"]; fwd = pp["cam_fwd"]; right = pp["cam_right"]; op = pp["op"]
hands_c = PL.CAM_POS + Vector((0, 0, 1.45)) + right * 0.13
cam.key(G1[0], hands_c + right * 1.4 + fwd * 1.2 + Vector((0, 0, 0.6)), hands_c + fwd * 3.0 - right * 1.5, 30)      # whip in (from the railing / Paris)
cam.key(G1[0] + 4, hands_c + right * 1.3 + fwd * 1.1 + Vector((0, 0, 0.5)), hands_c, 32)
cam.key(POV - 1, hands_c + right * 0.75 + fwd * 0.7 + Vector((0, 0, 0.3)), hands_c, 40)                # push in on the cranking hand
cam.cut(POV - 1)
lens_p = pp["lens"] + fwd * 0.08
cam.key(POV, lens_p, Vector((FX, RY + 0.2, FZ + 1.2)), 55)                                            # through the lens
cam.key(G2[0] - 1, lens_p + fwd * 0.05, Vector((FX, RY + 0.1, FZ + 1.35)), 60)
cam.cut(G2[0] - 1)
fr0 = Vector((FX, RY + 0.25, FZ + 1.0))
cam.key(G2[0], (1.55, -37.0, FZ + 0.55), fr0, 26)                                                     # low behind him as he climbs
cam.key(G2[0] + 24, (1.3, -37.4, FZ + 1.3), fr0 + Vector((0, -0.2, 0.6)), 26)
cam.key(G2[1] - 1, (0.75, -38.2, FZ + 3.9), Vector((FX, -52.0, 30.0)), 24)                            # rises behind him: the drop
cam.cut(G2[1] - 1)
hs = Vector((FX, RY, RAIL + 1.0))
cam.key(H[0], hs + Vector((2.8, -1.6, 0.4)), hs, 30)                                                  # outside the railing, on him
cam.key(TK - 4, hs + Vector((2.0, -1.4, 0.2)), hs + Vector((0, 0, -0.2)), 30)
for f in range(TK, H[1] + 2, 3):                                                                      # falls with him
    sc.frame_set(f); c = P.wpos(arm, C.pb(arm, "Hips"))
    k = (f - TK) / max(1, H[1] - TK)
    cam.key(f, c + Vector((1.7 - 0.4 * k, -1.5 + 0.3 * k, 0.9 + 0.6 * k)), c + Vector((0, 0, 0.5)), 26)
cam.finish()

# ------------------------------------------------------------------ checks + render
S.setup_render(sc, QUALITY)
ck = S.Checker("GH")
for ch, nm in ((PO, "Police"), (F1, "Friend1"), (F2, "Friend2"), (CM, "Cameraman")):
    ck.feet.append((nm, A.objs_of(nm), lambda f: FZ))
    ck.rigs.append((nm, ch["arm"]))
ck.rigs.append(("Franz", arm))
def franz_feet(f):
    ks = [k for k in FOOT_SUP if k <= f]
    if not ks or f > TK: return {}, []
    sup = FOOT_SUP[max(ks)]; vals = {}; fl = []
    dg = bpy.context.evaluated_depsgraph_get()
    for side, s_ in zip(("Left", "Right"), sup):
        if s_ is None: continue
        h = (foot_low(side, dg) - s_) * 100; vals[f"Franz{side}_cm"] = round(h, 1)
        if not (-0.5 <= h <= 2.5): fl.append(f"Franz {side} foot {h:.1f} cm off its support")
    return vals, fl
ck.extras.append(franz_feet)
rail_objs = [o for o in d["rail"] if o.name != "PlatformFloor"]
bodyF = A.meshes_of("FranzS", exclude=("Footwear", "Wolf3D_Body"))
ck.pairs.append(("Franz-railing", bodyF, rail_objs, arm))
ck.pairs.append(("Franz-silk", A.meshes_of("FranzS", exclude=("Footwear", "_silk")), [silk]))
for nm in ("Friend1", "Friend2", "Police"):
    ck.pairs.append((f"{nm}-Franz", A.meshes_of(nm, exclude=("Shoesmat",)), bodyF))
cam_parts = [o for o in bpy.data.objects if o.name.startswith(("CamBody", "CamCrank", "CamLens", "CamMag", "CamPlate", "CamView", "Tripod")) and o.type == 'MESH']
ck.pairs.append(("Cameraman-camera", A.meshes_of("Cameraman", exclude=("Shoesmat",)), cam_parts, (CM["arm"], 0.16)))   # hands rest on / grip the camera

def per_frame(f):
    silk_update(f)
    if f % 2 == 0 or f in (TK,): ck.run(f)
    return dict(head=S.screen(sc, cam.cam, P.wpos(arm, C.pb(arm, "Head"), True)), film=(POV <= f < G2[0]))

import os
if os.environ.get("DEBUG_SILK"):
    for f_ in [int(x) for x in os.environ["DEBUG_SILK"].split(",")]:
        silk_update(f_); bpy.context.view_layer.update()
        for r in S.overlap_detail(A.meshes_of("FranzS", exclude=("Footwear", "_silk")), [silk]): print("SILKOVL", f_, r)
    raise SystemExit
bpy.ops.wm.save_as_mainfile(filepath=f"{S.out_dir(QUALITY)}/shot_GH.blend")
for shot in ("G1", "G2", "H"):
    fr = None if FRAMES is None else [f for f in FRAMES if S.SHOTS[shot][0] <= f < S.SHOTS[shot][1]]
    if fr == []: continue
    S.render_range(sc, shot, QUALITY, per_frame, fr)
ck.save(QUALITY)
