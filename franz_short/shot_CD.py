"""Shots C + D: the courtyard. 'He tested it on dummies, but it crashed every time. Yet he claimed it was because
they weren't high enough.'  C: two dummies thrown from the 5th-floor window, CRASH! CRASH!.  D: dismissive wave,
points up high (NOT HIGH ENOUGH), camera tilts up fast to the sky."""
import bpy, math, sys, random
sys.path.insert(0, "/home/user/franz_work")
import lib_char as C, lib_people as P, lib_court as CT, lib_shot as S, lib_anim as A
from mathutils import Vector, Matrix, Euler, Quaternion

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
QUALITY = args[0] if args else "check"
FRAMES = [int(x) for x in args[1].split(",")] if len(args) > 1 and args[1] != "all" else None
C0, C1 = S.SHOTS["C"]; D0, D1 = S.SHOTS["D"]
FPS = 30.0; G = 9.81
REL1 = C0 + 14                       # first dummy leaves his hands
REL2 = C0 + 44                       # second (off-screen, while the camera follows the first)
WIN_SHOT = C0 + 72                   # cut to the window view

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.fps = 30
court = CT.build_court(sc)
people = bpy.data.collections.new("People"); sc.collection.children.link(people)
rng = random.Random(4)

FN = P.make_franz(people, "normal", "FranzN"); arm = FN["arm"]; root = FN["root"]
DSC = 0.72                           # dummy scale (about 1.15 m tall)
dummies = []
for k in range(2):
    r_, parts = P.make_dummy(people, f"Dummy{k + 1}", pose="stand")
    r_.scale = (DSC,) * 3; r_.rotation_mode = 'QUATERNION'
    dummies.append((r_, parts))
GRIP_LOCAL = {"Left": Vector((0.18, 0.02, 1.45)), "Right": Vector((-0.18, 0.02, 1.45))}   # tops of the shoulders (unscaled)
GRIP_H = 1.45

FR_POS = Vector((0.0, 6.55, CT.FLOOR5))
FWD = Vector((0, -1, 0))

def dummy_matrix(pos, quat):
    return Matrix.Translation(pos) @ quat.to_matrix().to_4x4() @ Matrix.Diagonal((DSC, DSC, DSC, 1))

def dummy_lowest(rt, parts, M):
    z = 1e9
    for o in parts:
        lm = (o.matrix_parent_inverse @ o.matrix_basis) if o.parent == rt else Matrix.Identity(4)   # always current (matrix_local can be stale)
        for v in o.data.vertices:
            z = min(z, (M @ lm @ v.co).z)
    return z

# ------------------------------------------------------------------ hand path while holding a dummy
def hold_hands(f, rel):
    """Hand centre (between the two grips) for a throw that releases at frame rel."""
    t0 = rel - 14
    hold = Vector((0, FR_POS.y - 0.45, CT.FLOOR5 + 1.25))
    lift = Vector((0, FR_POS.y - 0.45, CT.FLOOR5 + 1.97))          # straight up first, then out over the rail
    push = Vector((0, FR_POS.y - 0.66, CT.FLOOR5 + 2.02))
    def sm(u): u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)
    if f <= t0 + 3: return hold
    if f <= t0 + 10: return hold.lerp(lift, sm((f - t0 - 3) / 7))
    return lift.lerp(push, sm((f - t0 - 10) / 4))

V_REL = {1: Vector((0.0, -2.2, 0.6)), 2: Vector((0.35, -2.6, 0.5))}
OMEGA = {1: math.radians(155), 2: math.radians(160)}       # ~270 deg by impact: both land lying flat (crash), never on their feet
IMPACT = {}

def dummy_state(k, f, rel):
    """Root position + orientation of dummy k (1/2) at frame f: held, flying, or broken on the ground."""
    hc = hold_hands(min(f, rel), rel)
    p0 = hc - Vector((0, 0, GRIP_H * DSC))
    if f <= rel: return p0, Quaternion()
    t = (f - rel) / FPS; v = V_REL[k]
    pos = p0 + v * t + Vector((0, 0, -0.5 * G * t * t))
    q = Quaternion(Vector((1, 0, 0)), OMEGA[k] * t)
    return pos, q

def keyed_flight(k, rt, parts, rel, fstart, fend):
    """Key the dummy until it hits the cobbles; returns the impact frame and its root matrix there."""
    for f in range(fstart, fend):
        pos, q = dummy_state(k, f, rel)
        M = dummy_matrix(pos, q)
        if f > rel and dummy_lowest(rt, parts, M) <= 0.0:
            # land exactly on the ground at this frame
            lz = dummy_lowest(rt, parts, M); pos = pos + Vector((0, 0, -lz + 0.005)); M = dummy_matrix(pos, q)
            rt.matrix_world = M; rt.keyframe_insert("location", frame=f); rt.keyframe_insert("rotation_quaternion", frame=f)
            return f, M
        rt.matrix_world = M; rt.keyframe_insert("location", frame=f); rt.keyframe_insert("rotation_quaternion", frame=f)
    return None, None

def key_part(o, f):
    if o.rotation_mode == 'QUATERNION': o.keyframe_insert("rotation_quaternion", frame=f)
    else: o.keyframe_insert("rotation_euler", frame=f)
    o.keyframe_insert("location", frame=f)

def shatter(rt, parts, f_imp, M_imp, seed):
    """At impact the dummy breaks apart: head and limbs fly off, everything ends up resting on the cobbles."""
    r = random.Random(seed)
    rt.matrix_world = M_imp; bpy.context.view_layer.update()
    for o in parts:
        key_part(o, f_imp)                                        # intact at the impact frame
    base = {o.name: o.matrix_world.copy() for o in parts}
    centre = M_imp.translation
    for o in parts:
        W0 = base[o.name]; p = W0.translation.copy(); rot = W0.to_quaternion(); sc_ = W0.to_scale()
        d = (p - centre); d.z = 0
        d = d.normalized() if d.length > 1e-4 else Vector((r.uniform(-1, 1), r.uniform(-1, 1), 0)).normalized()
        is_small = any(k in o.name for k in ("head", "hand", "foot", "farm", "shin", "neck"))
        sp = r.uniform(1.2, 2.6) if is_small else r.uniform(0.2, 0.7)
        v = d * sp + Vector((0, 0, r.uniform(0.8, 1.8) if is_small else r.uniform(0.1, 0.4)))
        ax = Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-1, 1))).normalized(); w = r.uniform(4, 12) if is_small else r.uniform(1, 3)
        pi, qi = p, rot; vel = v.copy(); restf = None; q_flat = None
        dims = [max(v_.co[k] for v_ in o.data.vertices) - min(v_.co[k] for v_ in o.data.vertices) for k in range(3)]
        la = Vector([1 if k == dims.index(max(dims)) else 0 for k in range(3)])     # longest local axis
        for i in range(1, 46):
            f = f_imp + i
            if restf is None:
                vel = vel + Vector((0, 0, -G / FPS)); pi = pi + vel / FPS
                qi = Quaternion(ax, w / FPS) @ qi
            elif q_flat is not None:                     # tip over so the longest axis lies flat
                qi = qi.slerp(q_flat, 0.45)
            Wm = Matrix.Translation(pi) @ qi.to_matrix().to_4x4() @ Matrix.Diagonal((*sc_, 1))
            lz = min((Wm @ vv.co).z for vv in o.data.vertices)
            if restf is not None and lz > 0.004:         # at rest: always seated exactly on the cobbles
                pi = pi + Vector((0, 0, 0.004 - lz)); Wm = Matrix.Translation(pi) @ qi.to_matrix().to_4x4() @ Matrix.Diagonal((*sc_, 1))
            if lz < 0.004:                               # touching the cobbles: sit on them; bounce once, then rest
                pi = pi + Vector((0, 0, 0.004 - lz)); Wm = Matrix.Translation(pi) @ qi.to_matrix().to_4x4() @ Matrix.Diagonal((*sc_, 1))
                if vel.z < -1.2 and restf is None: vel = Vector((vel.x * 0.4, vel.y * 0.4, -vel.z * 0.25)); w *= 0.4
                elif restf is None:
                    restf = f
                    wd = qi @ la; hz = Vector((wd.x, wd.y, 0))
                    hz = hz.normalized() if hz.length > 0.15 else Vector((1, 0, 0))
                    q_flat = wd.normalized().rotation_difference(hz) @ qi
            o.matrix_world = Wm; bpy.context.view_layer.update(); key_part(o, f)
            if restf is not None and f > restf + 6: break
        for fr in (D1 + 1,):
            key_part(o, fr)

# ------------------------------------------------------------------ Franz at the window
FR_ROT = 0.0
C.place_on(FN, FR_POS.x, FR_POS.y, CT.FLOOR5, FR_ROT)
M_WIN = root.matrix_world.copy()
ROLL = {}

def pose_hold(f, rk):
    """Hands on the dummy torso sides (palms inward), dummy root rk follows the hand path."""
    A.reset(arm); root.matrix_world = M_WIN; bpy.context.view_layer.update()
    P.aim(arm, C.pb(arm, "Head"), Vector((0, -0.25, 1)))
    Md = rk.matrix_world
    for side, sg in (("Left", 1), ("Right", -1)):
        g = Md @ GRIP_LOCAL[side]
        palm = Vector((0, 0, -1))                     # palms down on the dummy's shoulders, from behind
        out = {}
        P.flat_hand_on(arm, side, g, Vector((0, -1, 0)), P.wpos(arm, C.pb(arm, f"{side}Arm")) + Vector((sg * 0.45, 0.2, -0.5)),
                       sg, palm_dir=palm, lift=0.018, fixed_roll=ROLL.get(side), iters=6, out=out)
        ROLL.setdefault(side, out.get("roll"))

def pose_follow(f, u=1.0):
    """Arms thrown forward after the release."""
    A.reset(arm); root.matrix_world = M_WIN; bpy.context.view_layer.update()
    P.aim(arm, C.pb(arm, "Head"), Vector((0, -0.45, 1)))
    for side, sg in (("Left", 1), ("Right", -1)):
        P.aim(arm, C.pb(arm, f"{side}Arm"), Vector((sg * 0.18, -0.8, -0.55)))      # arms follow through, below the dummy's path
        P.aim(arm, C.pb(arm, f"{side}ForeArm"), Vector((sg * 0.06, -0.8, -0.5)))
        P.aim(arm, C.pb(arm, f"{side}Hand"), Vector((sg * 0.05, -0.8, -0.55)))
    P.relax_fingers(arm)

def pose_lean(f):
    """Leaning over the balcony rail, hands gripping its top bar, looking down at the courtyard."""
    A.reset(arm); root.matrix_world = M_WIN; bpy.context.view_layer.update()
    for b, lean in (("Spine", 0.25), ("Spine1", 0.3), ("Spine2", 0.3)):
        P.aim(arm, C.pb(arm, b), Vector((0, -lean, 1)))
    P.aim(arm, C.pb(arm, "Neck"), Vector((0, -0.8, 1))); P.aim(arm, C.pb(arm, "Head"), Vector((0, -1.3, 0.6)))
    for side, sg in (("Left", 1), ("Right", -1)):
        tgt = Vector((sg * 0.28, CT.RAIL_Y, CT.RAIL_TOP + 0.005))
        out = {}
        P.grip_bar(arm, side, tgt, Vector((1, 0, 0)), Vector((0, -1, -0.2)), Vector((0, 0, -1)),
                   P.wpos(arm, C.pb(arm, f"{side}Arm")) + Vector((sg * 0.5, 0.1, -0.4)), sg, amount=0.9,
                   fixed_roll=ROLL.get("r" + side), iters=8, out=out)
        ROLL.setdefault("r" + side, out.get("roll"))

(D1r, D1p), (D2r, D2p) = dummies
# dummy 1: held -> thrown at REL1
for f in range(C0, REL1 + 1):
    pos, q = dummy_state(1, f, REL1); D1r.matrix_world = dummy_matrix(pos, q); bpy.context.view_layer.update()
    D1r.keyframe_insert("location", frame=f); D1r.keyframe_insert("rotation_quaternion", frame=f)
    if (f - C0) % 2 == 0 or f == REL1:
        pose_hold(f, D1r); A.key_all(arm, root, f)
imp1, M1 = keyed_flight(1, D1r, D1p, REL1, REL1 + 1, C1 + 40)
shatter(D1r, D1p, imp1, M1, 11)
for f in (imp1 + 1, D1 + 1):
    D1r.keyframe_insert("location", frame=f); D1r.keyframe_insert("rotation_quaternion", frame=f)
# Franz: follow-through, then picks up the second dummy (off-screen) and throws it at REL2
for f in range(REL1 + 2, REL1 + 12, 3):
    pose_follow(f); A.key_all(arm, root, f)
A.key_hide(D2p, C0, True); A.key_hide(D2p, REL2 - 15, False)
for f in range(REL2 - 15, REL2 + 1):
    pos, q = dummy_state(2, f, REL2); D2r.matrix_world = dummy_matrix(pos, q); bpy.context.view_layer.update()
    D2r.keyframe_insert("location", frame=f); D2r.keyframe_insert("rotation_quaternion", frame=f)
    if (f - REL2) % 2 == 0:
        pose_hold(f, D2r); A.key_all(arm, root, f)
imp2, M2 = keyed_flight(2, D2r, D2p, REL2, REL2 + 1, D1)
shatter(D2r, D2p, imp2, M2, 23)
for f in (imp2 + 1, D1 + 1):
    D2r.keyframe_insert("location", frame=f); D2r.keyframe_insert("rotation_quaternion", frame=f)
for f in range(REL2 + 2, REL2 + 10, 3):
    pose_follow(f); A.key_all(arm, root, f)
for f in range(REL2 + 14, D0, 6):
    pose_lean(f); A.key_all(arm, root, f)
pose_lean(D0 - 1); A.key_all(arm, root, D0 - 1)
print("IMPACTS", imp1, imp2, tuple(round(x, 2) for x in M1.translation), tuple(round(x, 2) for x in M2.translation))

# ------------------------------------------------------------------ D: Franz in the courtyard over the wreckage
wreck = (M1.translation + M2.translation) / 2
GP = Vector((wreck.x + 1.3, wreck.y - 1.1, 0.0))
GROT = math.atan2((wreck - GP).x, -(wreck - GP).y)
def ground_pose(f, kind, u=1.0):
    A.reset(arm)
    C.place_on(FN, GP.x, GP.y, 0.0, GROT)
    Rg = Matrix.Rotation(GROT, 3, 'Z'); fw = Rg @ Vector((0, -1, 0)); lf = Rg @ Vector((1, 0, 0))
    if kind == "look":
        P.aim(arm, C.pb(arm, "Neck"), fw * 0.4 + Vector((0, 0, 1))); P.aim(arm, C.pb(arm, "Head"), fw * 1.1 + Vector((0, 0, 0.6)))
        P.arms_down(arm, out=0.12, fwd=0.02, bend=0.25)
        P.relax_fingers(arm)
    elif kind == "wave":     # dismissive flick of the right hand, palm out
        P.aim(arm, C.pb(arm, "Head"), fw * 0.3 + Vector((0, 0, 1)))
        P.arms_down(arm, out=0.12, fwd=0.02, bend=0.25)
        a = u
        P.aim(arm, C.pb(arm, "RightArm"), -lf * 0.55 + fw * 0.25 + Vector((0, 0, -0.75)))
        P.aim(arm, C.pb(arm, "RightForeArm"), -lf * (0.2 + 0.9 * a) + fw * (0.6 - 0.4 * a) + Vector((0, 0, 0.35 - 0.2 * a)))
        P.aim(arm, C.pb(arm, "RightHand"), -lf * (0.4 + 0.9 * a) + fw * (0.3 - 0.5 * a) + Vector((0, 0, 0.2)))
        P.relax_fingers(arm)
    elif kind == "point":    # points up high, looking up
        P.aim(arm, C.pb(arm, "Neck"), fw * -0.1 + Vector((0, 0, 1))); P.aim(arm, C.pb(arm, "Head"), fw * -0.5 + Vector((0, 0, 1)))
        P.arms_down(arm, out=0.12, fwd=0.02, bend=0.25)
        up = (fw * 0.25 - lf * 0.15 + Vector((0, 0, 1)) * (0.4 + 0.6 * u)).normalized()
        P.aim(arm, C.pb(arm, "RightArm"), up); P.aim(arm, C.pb(arm, "RightForeArm"), up); P.aim(arm, C.pb(arm, "RightHand"), up)
        P.reset_fingers(arm, "Right")
        for fg in ("Middle", "Ring", "Pinky"): P.curl_finger(arm, "Right", fg, [-80, -90, -60])
        P.curl_finger(arm, "Right", "Thumb", [-30, -35, -25], axis='X')
        P.relax_fingers(arm) if False else None
    C.place_on(FN, GP.x, GP.y, 0.0, GROT)

PT = S.F(S.tw("high")) - 6                    # arm goes up just before 'high'
WV0 = D0 + 14
for f in range(D0, WV0, 4): ground_pose(f, "look"); A.key_all(arm, root, f)
for i, f in enumerate(range(WV0, PT - 4, 3)):
    ground_pose(f, "wave", u=0.5 + 0.5 * math.sin(i * 1.6)); A.key_all(arm, root, f)
for f in range(PT - 4, D1 + 1, 3):
    ground_pose(f, "point", u=min(1.0, (f - PT + 4) / 8)); A.key_all(arm, root, f)
A.set_interp(root, {D0 - 1}, 'CONSTANT')     # jump from the window to the courtyard at the cut

# ------------------------------------------------------------------ camera
cam = A.Cam(sc)
win = Vector((0, CT.WALL_Y, CT.FLOOR5 + 1.4))
cam.key(C0, (2.8, -1.2, 8.0), Vector((-6, 6, 9)), 40)                     # whip in to the window (from the 3rd floor across)
cam.key(C0 + 4, (2.7, -1.1, 8.1), win, 42)
cam.key(REL1, (1.9, 0.6, 9.3), win + Vector((0, 0, 0.1)), 46)             # push in, looking up at him
# fall alongside dummy 1
for f in range(REL1 + 2, imp1 + 1, 4):
    pos, q = dummy_state(1, f, REL1)
    cpos = pos + Vector((3.0, -2.6, 0.9)); cpos.z = max(cpos.z, 1.1)
    cam.key(f, cpos, pos + Vector((0, 0, 0.4)), 30)
cam.key(imp1, M1.translation + Vector((2.6, -2.2, 1.1)), M1.translation + Vector((0, 0, 0.2)), 30)
cam.key(WIN_SHOT - 5, M1.translation + Vector((2.2, -1.8, 0.9)), M1.translation, 30)
cam.key(WIN_SHOT - 1, M1.translation + Vector((2.1, -1.7, 0.95)), win, 30)        # whip up to the window
cam.cut(WIN_SHOT - 1)
cam.key(WIN_SHOT, (-0.5, CT.WALL_Y + 0.15, CT.FLOOR5 + 2.35), Vector((0.45, 1.6, 0.0)), 22)   # in the window opening beside his head, looking straight down
cam.key(C1 - 1, (-0.45, CT.WALL_Y + 0.1, CT.FLOOR5 + 2.3), Vector((0.6, 1.4, 0.0)), 24)
cam.cut(C1 - 1)
hd = GP + Vector((0, 0, 1.55))
away = (wreck - GP); away.z = 0; away.normalize()                                          # beyond the wreckage, facing Franz
mid_d = wreck.lerp(hd, 0.55)
cam.key(D0, wreck + away * 1.9 + Vector((0, 0, 0.45)), mid_d, 24)                          # broken dummy in the foreground, Franz behind
cam.key(PT - 4, wreck + away * 1.6 + Vector((0, 0, 0.55)), mid_d + Vector((0, 0, 0.1)), 24)
cam.key(PT + 6, wreck + away * 1.5 + Vector((0, 0, 0.6)), hd + Vector((0, 0, 0.2)), 24)
cam.key(D1 - 1, wreck + away * 1.4 + Vector((0, 0, 0.7)), hd + Vector((-0.5, 2.5, 30.0)), 22)   # fast tilt up to the sky
cam.finish()

# ------------------------------------------------------------------ checks + render
S.setup_render(sc, QUALITY)
sc.view_settings.exposure = 1.15                   # enclosed courtyard: brighter exposure
_fill = bpy.data.lights.new("CourtFill", 'AREA'); _fill.energy = 2600; _fill.size = 12; _fill.color = (0.9, 0.94, 1.0)
_fo = bpy.data.objects.new("CourtFill", _fill); _fo.location = (0, 0, 17.5); sc.collection.objects.link(_fo)   # skylight bouncing into the yard
ck = S.Checker("CD")
fn = A.objs_of("FranzN")
ck.feet.append(("FranzN", fn, lambda f: CT.FLOOR5 if f < D0 else 0.0))
bodyN = A.meshes_of("FranzN", exclude=("Footwear", "Wolf3D_Body"))
set_objs = [o for o in bpy.data.objects if o.name.startswith(("Jamb", "Lintel", "Sill", "Balcony", "Casement", "RoomFloor", "CourtFacades"))]
ck.pairs.append(("FranzN-set", bodyN, set_objs, arm))      # hands gripping the balcony rail are contact
for (rt, parts), nm in ((dummies[0], "Dummy1"), (dummies[1], "Dummy2")):
    ck.pairs.append((f"{nm}-set", parts, set_objs))
    ck.pairs.append((f"FranzN-{nm}", bodyN, parts, arm))     # hands on the dummy's shoulders are contact
ck.rigs.append(("FranzN", arm))
def rest_check(f):
    """Dummy pieces after the crash must rest on the cobbles (lowest point 0-2 cm)."""
    vals, fl = {}, []
    for (rt, parts), imp, nm in ((dummies[0], imp1, "D1"), (dummies[1], imp2, "D2")):
        if f < imp + 17: continue
        lows = [min((o.matrix_world @ v.co).z for v in o.data.vertices) for o in parts]
        bad = [round(z * 100, 1) for z in lows if not (-0.5 <= z * 100 <= 2.0)]
        vals[f"{nm}_pieces_cm_max"] = round(max(lows) * 100, 1)
        if bad: fl.append(f"{nm} pieces not on ground {bad[:4]}")
    return vals, fl
ck.extras.append(rest_check)

def per_frame(f):
    if f % 2 == 0 or f in (imp1, imp2): ck.run(f)
    return dict(head=S.screen(sc, cam.cam, P.wpos(arm, C.pb(arm, "Head"), True)),
                d1=S.screen(sc, cam.cam, D1r.matrix_world.translation), d2=S.screen(sc, cam.cam, D2r.matrix_world.translation),
                imp=[imp1, imp2])

bpy.ops.wm.save_as_mainfile(filepath=f"{S.out_dir(QUALITY)}/shot_CD.blend")
for shot in ("C", "D"):
    fr = None if FRAMES is None else [f for f in FRAMES if S.SHOTS[shot][0] <= f < S.SHOTS[shot][1]]
    if fr == []: continue
    S.render_range(sc, shot, QUALITY, per_frame, fr)
ck.save(QUALITY)
