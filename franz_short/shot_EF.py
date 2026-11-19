"""Shots E1, E2, F at the Eiffel Tower.
E1 'So he got permission to test it from the Eiffel Tower,' : fast push up the tower from the ground (APPROVED permit pop-up).
E2 'promising the police he'd use a dummy.' : Franz (normal clothes) shakes hands with the policeman (built-in 'shakehand'
    action), his other hand on the dummy beside him, then points at it (DUMMY tick).
F  'But he showed up wearing it himself!' : morning, Franz walks up in the suit (built-in 'walking' cycle), no dummy;
    the policeman does a double-take (WAIT...); camera whips from the policeman to Franz."""
import bpy, math, sys
sys.path.insert(0, "/home/user/franz_work")
import lib_char as C, lib_people as P, lib_set as L, lib_shot as S, lib_anim as A
from mathutils import Vector, Matrix, Quaternion

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
QUALITY = args[0] if args else "check"
FRAMES = [int(x) for x in args[1].split(",")] if len(args) > 1 and args[1] != "all" else None
E1 = S.SHOTS["E1"]; E2 = S.SHOTS["E2"]; FS_ = S.SHOTS["F"]
T_DUMMY = S.F(S.tw("dummy")) - 2

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.fps = 30
d = L.build_all(sc)
people = bpy.data.collections.new("People"); sc.collection.children.link(people)

def face(frm, to):
    v = Vector(to[:2]) - Vector(frm[:2]); return math.atan2(v.x, -v.y)

SPOT = Vector((-16.0, -68.0, 0.0))          # Champ de Mars, just outside the south-east legs
PO_XY = SPOT + Vector((-0.95, 0.0, 0))          # Franz faces -X: his left (the dummy) toward the camera, tower behind
FN_XY = SPOT
GROUND = 0.0

# ------------------------------------------------------------------ characters
FN = P.make_franz(people, "normal", "FranzN"); armN = FN["arm"]; rootN = FN["root"]
FSu = P.make_franz(people, "suit", "FranzS"); armS = FSu["arm"]; rootS = FSu["root"]
PO = P.make_mrman(people, "Police", (0.012, 0.016, 0.04), (0.012, 0.016, 0.04), 1.78, "kepi", (0.008, 0.011, 0.03), solid=True)
P.add_buttons_and_belt(PO, people, P.find_mesh(PO, "Topmat")); P.make_collar(PO, people, (0.012, 0.016, 0.04), P.find_mesh(PO, "Topmat"))
armP = PO["arm"]; rootP = PO["root"]
DR, DP = P.make_dummy(people, "DummyE", pose="stand"); DR.scale = (0.72,) * 3

def capture(arm, action, frame):
    """Pose of `arm` from a built-in action at an action frame -> {bone: (loc, quat)}."""
    C.set_action(arm, action, int(frame)); sc.frame_set(int(frame), subframe=frame - int(frame)); bpy.context.view_layer.update()
    pose = {p.name: (p.location.copy(), p.rotation_quaternion.copy() if p.rotation_mode == 'QUATERNION' else p.matrix_basis.to_quaternion()) for p in arm.pose.bones}
    arm.animation_data.action = None
    return pose

def apply(arm, pose):
    for p in arm.pose.bones:
        p.rotation_mode = 'QUATERNION'
        if p.name in pose: p.location, p.rotation_quaternion = pose[p.name]
    bpy.context.view_layer.update()

# ------------------------------------------------------------------ E2: handshake + dummy
ROT_FN = face(FN_XY, PO_XY); ROT_PO = face(PO_XY, FN_XY)
A.reset(armP); C.place_on(PO, PO_XY.x, PO_XY.y, GROUND, ROT_PO); M_PO = rootP.matrix_world.copy()
P.arms_down(armP); P.relax_fingers(armP)
POLICE_REST = {p.name: (p.location.copy(), p.rotation_quaternion.copy()) for p in armP.pose.bones}
A.reset(armN); C.place_on(FN, FN_XY.x, FN_XY.y, GROUND, ROT_FN); M_FN = rootN.matrix_world.copy()
LF, FW = P.body_frame(armN)
# dummy stands at Franz's left, facing the same way, feet on the ground
dummy_pos = FN_XY + LF * 0.50 + FW * 0.05
DR.rotation_euler = (0, 0, ROT_FN); DR.location = dummy_pos; bpy.context.view_layer.update()
dl = min((o.matrix_world @ v.co).z for o in DP for v in o.data.vertices); DR.location.z += GROUND + 0.002 - dl
bpy.context.view_layer.update()
D_SHOULDER = DR.matrix_world @ Vector((-0.17, 0.02, 1.45))      # the dummy's near shoulder top (Franz's side)
ROLL = {}

E2_KEYS = list(range(E2[0], E2[1], 2)) + [E2[1] - 1]
SHAKE = {f: capture(armN, "shakehand", 20 + (f - E2[0]) * 0.95) for f in E2_KEYS}   # sample first, bake later
def franz_e2(f):
    pose = SHAKE[f]                                    # built-in 'shakehand' (steps in, offers his hand, shakes)
    rootN.matrix_world = M_FN; apply(armN, pose)
    # left hand rests on the dummy's shoulder (palm down)
    out = {}
    P.flat_hand_on(armN, "Left", D_SHOULDER, (FW + LF * 0.3).normalized(), P.wpos(armN, C.pb(armN, "LeftArm")) + LF * 0.5 + Vector((0, 0, -0.4)),
                   1, lift=0.02, fixed_roll=ROLL.get("L"), iters=6, out=out)
    ROLL.setdefault("L", out.get("roll"))
    if f >= T_DUMMY - 6:                               # then points at the dummy with the right index finger
        u = min(1.0, (f - T_DUMMY + 6) / 6)
        tip = D_SHOULDER + Vector((0, 0, 0.12)) + FW * 0.15
        sh = P.wpos(armN, C.pb(armN, "RightArm"))
        tgt = sh.lerp(tip, 0.82) if u >= 1 else P.wpos(armN, C.pb(armN, "RightHand")).lerp(sh.lerp(tip, 0.82), u)
        P.two_bone_ik(armN, C.pb(armN, "RightArm"), C.pb(armN, "RightForeArm"), C.pb(armN, "RightHand"), tgt, sh + FW * 0.2 + Vector((0, 0, -0.6)) - LF * 0.4)
        P.aim(armN, C.pb(armN, "RightHand"), (tip - tgt).normalized())
        P.reset_fingers(armN, "Right")
        for fg in ("Middle", "Ring", "Pinky"): P.curl_finger(armN, "Right", fg, [-80, -90, -60])
        P.curl_finger(armN, "Right", "Thumb", [-25, -30, -20], axis='X')
        P.aim(armN, C.pb(armN, "Head"), (tip - P.wpos(armN, C.pb(armN, "Head"))).normalized() * 0.6 + Vector((0, 0, 1)))

def police_e2(f):
    rootP.matrix_world = M_PO
    for p in armP.pose.bones: p.location, p.rotation_quaternion = POLICE_REST[p.name]
    bpy.context.view_layer.update()
    # right hand meets Franz's right hand: palms facing, fingers wrapped (handshake)
    fh = P.palm_center(armN, "Right")[0]
    if (fh - P.wpos(armP, C.pb(armP, "RightArm"))).length < 0.75 and f < T_DUMMY - 4:
        LP_, FP_ = P.body_frame(armP)
        tgt = fh + FP_ * -0.02 + LP_ * 0.035
        out = {}
        P.grip_bar(armP, "Right", tgt, Vector((0, 0, 1)), FP_, LP_, P.wpos(armP, C.pb(armP, "RightArm")) + Vector((0, 0, -0.6)) - LP_ * 0.3,
                   -1, amount=0.55, fixed_roll=ROLL.get("P"), iters=6, out=out)
        ROLL.setdefault("P", out.get("roll"))
    P.aim(armP, C.pb(armP, "Head"), (P.wpos(armN, C.pb(armN, "Head")) - P.wpos(armP, C.pb(armP, "Head"))).normalized() * 0.3 + Vector((0, 0, 1)))

for f in E2_KEYS:
    franz_e2(f); A.key_all(armN, rootN, f)
    police_e2(f); A.key_all(armP, rootP, f)

# ------------------------------------------------------------------ F: walks up in the suit; police double-take
WALK0 = FS_[0]; STOP = FS_[0] + 50
start = SPOT + Vector((4.4, -1.6, 0)); end = FN_XY + Vector((0.15, -0.1, 0))
HEAD_F = face(start, end)
pose0 = capture(armS, "walking", 1); pose1 = capture(armS, "walking", 28)
apply(armS, pose0); hip0 = C.pb(armS, "Hips").location.copy()
apply(armS, pose1); hip1 = C.pb(armS, "Hips").location.copy()
A.reset(armS); C.place_on(FSu, 0, 0, GROUND, 0.0); Z0 = rootS.location.z
apply(armS, pose0); h0w = P.wpos(armS, C.pb(armS, "Hips")); apply(armS, pose1); h1w = P.wpos(armS, C.pb(armS, "Hips"))
STRIDE = (h1w - h0w); STRIDE.z = 0; STRIDE_LEN = STRIDE.length          # metres per 27-frame cycle, along -Y
CYCLE = 27.0
dist = (end - start).length; n_cycles = dist / STRIDE_LEN
walk_frames = n_cycles * CYCLE
print("WALK stride", round(STRIDE_LEN, 2), "dist", round(dist, 2), "frames", round(walk_frames, 1))
dirv = (end - start).normalized()
F_KEYS = [f for f in range(WALK0, FS_[1] + 1) if f % 2 == 0 or f == FS_[1]]
def walk_af(f):
    t = min(f - WALK0, walk_frames); k = int(t // CYCLE); return k, 1 + (t - k * CYCLE)
WALKP = {f: capture(armS, "walking", walk_af(f)[1]) for f in F_KEYS}                  # sample first, bake later
for f in F_KEYS:
    k, af = walk_af(f)
    pose = WALKP[f]
    # root: start + whole cycles walked so far (the action itself carries the hips within each cycle)
    C.place_on(FSu, start.x, start.y, GROUND, HEAD_F) if False else None
    A.reset(armS)
    rootS.matrix_world = Matrix.Translation(start + dirv * (k * STRIDE_LEN) + Vector((0, 0, Z0))) @ Matrix.Rotation(HEAD_F, 4, 'Z') @ FSu["basis0"]
    apply(armS, pose)
    if f - WALK0 >= walk_frames:   # arrived: settle into a standing pose, chest out
        A.reset(armS); C.place_on(FSu, end.x, end.y, GROUND, HEAD_F)
        P.arms_down(armS); P.relax_fingers(armS)
        P.aim(armS, C.pb(armS, "Head"), Vector((0, 0, 1)) + (Matrix.Rotation(HEAD_F, 3, 'Z') @ Vector((0, -0.1, 0))))
    A.key_all(armS, rootS, f)
# feet on the ground during the walk: lift/lower the root so the lowest sole is 2 mm above the ground (per key)
for fc in []:
    pass

# police double-take: glance, look away, snap back and lean back
look_front = None
def police_f(f):
    rootP.matrix_world = M_PO
    for p in armP.pose.bones: p.location, p.rotation_quaternion = POLICE_REST[p.name]
    bpy.context.view_layer.update()
    LP_, FP_ = P.body_frame(armP)
    franz_head = P.wpos(armS, C.pb(armS, "Head"))
    me = P.wpos(armP, C.pb(armP, "Head"))
    to_f = (franz_head - me); to_f.z = 0; to_f.normalize()
    ahead = FP_
    t = f - FS_[0]
    if t < 8: look = ahead                              # looking ahead
    elif t < 13: look = ahead.lerp(to_f, (t - 8) / 5)   # glance
    elif t < 20: look = to_f.lerp(ahead, (t - 13) / 7)  # looks away again...
    elif t < 24: look = ahead.lerp(to_f, (t - 20) / 4)  # ...SNAP back (double-take)
    else: look = to_f
    lean = 0.0 if t < 20 else min(1.0, (t - 20) / 5) * (1.0 if t < 40 else max(0.4, 1 - (t - 40) / 20))
    for b, k_ in (("Spine1", 0.08), ("Spine2", 0.12)):
        P.aim(armP, C.pb(armP, b), Vector((0, 0, 1)) - FP_ * (k_ * 2.2 * lean))   # leans back in surprise
    P.aim(armP, C.pb(armP, "Neck"), Vector((0, 0, 1)), up=(FP_ + look).normalized())           # turn: half in the neck...
    P.aim(armP, C.pb(armP, "Head"), Vector((0, 0, 1)) - FP_ * 0.15 * lean, up=look)            # ...the face follows (head Z = face)
    if lean > 0.3:   # hands come up a little in surprise
        for side, s in (("Left", 1), ("Right", -1)):
            P.aim(armP, C.pb(armP, f"{side}ForeArm"), FP_ * 0.6 * lean + LP_ * (s * 0.2) + Vector((0, 0, -1 + 0.5 * lean)))
for f in list(range(FS_[0], FS_[1], 2)) + [FS_[1] - 1]:
    sc.frame_set(f); police_f(f); A.key_all(armP, rootP, f)

# visibility: Franz in normal clothes + dummy only in E2, Franz in the suit only in F
fn_vis = [o for o in A.objs_of("FranzN") if o.type in ('MESH', 'CURVE') and not o.hide_render]
fs_vis = [o for o in A.objs_of("FranzS") if o.type in ('MESH', 'CURVE') and not o.hide_render]
A.key_hide(fn_vis + DP, E1[0], True); A.key_hide(fn_vis + DP, E2[0], False); A.key_hide(fn_vis + DP, FS_[0], True)
A.key_hide(fs_vis, E1[0], True); A.key_hide(fs_vis, FS_[0], False)
po_vis = [o for o in A.objs_of("Police") if o.type in ('MESH', 'CURVE') and not o.hide_render]

# ------------------------------------------------------------------ camera
cam = A.Cam(sc)
cam.key(E1[0], (6.0, -96.0, 1.8), Vector((0, -46, 30)), 20)                     # ground level, looking up the tower
cam.key(E1[0] + 22, (4.0, -84.0, 50.0), Vector((0, -30, 110)), 20)              # fast rise up the tower
cam.key(E1[0] + 50, (2.0, -70.0, 170.0), Vector((0, -10, 240)), 22)
cam.key(E1[1] - 1, (1.0, -58.0, 335.0), Vector((0, 0, 300)), 24)                # over the top
cam.cut(E1[1] - 1)
mid = (FN_XY + PO_XY) / 2 + Vector((0, 0, 1.25))
# on Franz's LEFT side (the dummy's side), so the dummy stays in view
cam.key(E2[0], mid + Vector((1.6, -2.6, -0.6)), mid + Vector((0, 0, 0.2)), 24)   # low, fast arc round the handshake
cam.key(E2[0] + 22, mid + Vector((-0.6, -2.8, -0.4)), mid + Vector((0, 0, 0.15)), 26)
cam.key(T_DUMMY - 6, mid + Vector((0.4, -2.3, -0.2)), mid + Vector((0.35, -0.2, -0.1)), 28)
cam.key(E2[1] - 1, mid + Vector((0.9, -1.9, -0.35)), dummy_pos + Vector((0, 0, 0.75)), 30)   # push in on the dummy
cam.cut(E2[1] - 1)
ph = PO_XY + Vector((0, 0, 1.65))
cam.key(FS_[0], ph + Vector((1.7, -1.5, -0.1)), ph, 40)                           # in front of the policeman (tower behind him)
cam.key(FS_[0] + 20, ph + Vector((1.4, -1.3, -0.1)), ph, 44)
cam.key(FS_[0] + 24, ph + Vector((1.4, -1.3, -0.1)), start.lerp(end, 0.55) + Vector((0, 0, 1.2)), 34)   # whip to Franz
for i, f in enumerate(range(FS_[0] + 28, FS_[1], 8)):
    t_ = min(1.0, (f - WALK0) / max(walk_frames, 1)); fp = start.lerp(end, t_)
    cam.key(f, fp + Vector((-0.6 + 0.15 * i, -2.8 + 0.15 * i, 0.4)), fp + Vector((0, 0, 1.0)), 30)   # tracking him as he walks up (tower behind)
cam.finish()

# ------------------------------------------------------------------ checks + render
S.setup_render(sc, QUALITY)
ck = S.Checker("EF")
ck.feet.append(("FranzN", A.objs_of("FranzN"), lambda f: GROUND if E2[0] <= f < E2[1] else None))
ck.feet.append(("FranzS", A.objs_of("FranzS"), lambda f: GROUND if FS_[0] <= f < FS_[1] else None))
ck.feet.append(("Police", A.objs_of("Police"), lambda f: GROUND if f >= E2[0] else None))
bodyN = A.meshes_of("FranzN", exclude=("Footwear", "Wolf3D_Body")); bodyS = A.meshes_of("FranzS", exclude=("Footwear", "Wolf3D_Body"))
bodyP = A.meshes_of("Police", exclude=("Shoesmat",))
ck.pairs.append(("FranzN-Police", bodyN, bodyP, armN))
ck.pairs.append(("FranzN-Dummy", bodyN, DP, armN))
ck.pairs.append(("FranzS-Police", bodyS, bodyP))
ck.rigs += [("FranzN", armN), ("FranzS", armS), ("Police", armP)]

def per_frame(f):
    if f >= E2[0] and (f % 2 == 0): ck.run(f)
    out = {}
    for nm, arm in (("FranzN", armN), ("FranzS", armS), ("Police", armP)):
        out[nm] = S.screen(sc, cam.cam, P.wpos(arm, C.pb(arm, "Head"), True))
    out["dummy"] = S.screen(sc, cam.cam, D_SHOULDER)
    return out

bpy.ops.wm.save_as_mainfile(filepath=f"{S.out_dir(QUALITY)}/shot_EF.blend")
for shot in ("E1", "E2", "F"):
    fr = None if FRAMES is None else [f for f in FRAMES if S.SHOTS[shot][0] <= f < S.SHOTS[shot][1]]
    if fr == []: continue
    S.render_range(sc, shot, QUALITY, per_frame, fr)
ck.save(QUALITY)
