# exec'd inside film.py's namespace: everything after the opening (shots C..K), other characters, lighting, props.
from mathutils import Euler
R1, R2, MG, C2 = C["rob1"], C["rob2"], C["manager"], C["clerk2"]
def T(f): return (f - 1) / FPS
def seg(t, a, b): return smooth((t - a) / (b - a)) if b > a else float(t >= a)

# ================= grip (finger) poses: local finger quats, reusable on any pose =================
FINGER_BONES = lambda ch, side: [ch["bmap"][n] for n in ch["bmap"] if n.startswith(side + "Hand") and n != side + "Hand"]
def grip_quats(ch, base, side, amount, thumb=None):
    apply_pose(ch, base); curl(ch, side, amount, thumb); p = capture(ch)
    return {n: p[n] for n in FINGER_BONES(ch, side)}
def with_grip(p, g):
    p = dict(p); p.update(g); return p

# ================= clerk poses for C, D, E, G, K =================
apply_pose(CL, sit_pose(30)); ax = char_axes(CL)
def head_pt(ch): return (bone_world(ch, "Head") + bone_world(ch, "HeadTop_End")) / 2
def face_pt(ch, fwd_off=0.11, dz=-0.03):
    a = char_axes(ch); return head_pt(ch) + a["fwd"] * fwd_off + Vector((0, 0, dz))

def clerk_from_sit(fn):
    apply_pose(CL, sit_pose(30)); fn(char_axes(CL)); return capture(CL)

def p_yawn(a):
    rot_bone(CL, "Spine2", a["left"], -8); rot_bone(CL, "Neck", a["left"], -12); rot_bone(CL, "Head", a["left"], -14)
    m = face_pt(CL, 0.16, -0.05); ik_arm(CL, "Right", m + a["fwd"] * 0.03 - a["up"] * 0.03, -a["left"] * 0.6 - a["up"])
    aim_bone(CL, "RightHand", a["left"] * 0.8 + a["up"] * 0.4); set_palm(CL, "Right", -a["fwd"]); curl(CL, "Right", 25)
    # left arm stretches up and out
    aim_bone(CL, "LeftArm", a["left"] * 0.6 + a["up"] * 0.8); aim_bone(CL, "LeftForeArm", a["left"] * 0.2 + a["up"] * 1.0); curl(CL, "Left", 30)
YAWN = clerk_from_sit(p_yawn)
def p_rub(a):
    rot_bone(CL, "Head", a["left"], 10)
    e = face_pt(CL, 0.13, 0.03)
    ik_arm(CL, "Right", e - a["left"] * 0.035 + a["fwd"] * 0.04 - a["up"] * 0.05, -a["left"] - a["up"])
    aim_bone(CL, "RightHand", a["up"] * 0.8 + a["left"] * 0.3); set_palm(CL, "Right", -a["fwd"]); curl(CL, "Right", 70)
    ik_arm(CL, "Left", e + a["left"] * 0.035 + a["fwd"] * 0.04 - a["up"] * 0.05, a["left"] - a["up"])
    aim_bone(CL, "LeftHand", a["up"] * 0.8 - a["left"] * 0.3); set_palm(CL, "Left", -a["fwd"]); curl(CL, "Left", 70)
RUB = clerk_from_sit(p_rub)
CUP_HOME = Vector((20.72, -3.32, TOP))
def p_cup_reach(a):
    ik_arm(CL, "Left", CUP_HOME + Vector((0, 0, 0.06)) - a["left"] * 0.045, a["left"] - a["up"])
    aim_bone(CL, "LeftHand", a["fwd"]); set_palm(CL, "Left", -a["left"]); curl(CL, "Left", 55, 30)
CUPREACH = clerk_from_sit(p_cup_reach)
def p_sip(a):
    rot_bone(CL, "Head", a["left"], -10)
    m = face_pt(CL, 0.14, -0.08)
    ik_arm(CL, "Left", m + a["left"] * 0.06 + a["fwd"] * 0.06 - a["up"] * 0.03, a["left"] - a["up"])
    aim_bone(CL, "LeftHand", -a["left"] * 0.7 + a["up"] * 0.6); set_palm(CL, "Left", -a["left"] + a["fwd"] * 0.3); curl(CL, "Left", 55, 30)
SIP = clerk_from_sit(p_sip)
def p_droop(a):
    for b, d in (("Spine1", 6), ("Spine2", 6), ("Neck", 12), ("Head", 10)): rot_bone(CL, b, a["left"], d)
DROOP = clerk_from_sit(p_droop)
def p_lift(a):
    for b, d in (("Spine", 5), ("Spine1", 5)): rot_bone(CL, b, a["left"], d)
    chest = bone_world(CL, "Spine2"); Cn = Vector((20.72, chest.y, TOP + 0.2))
    for side, sg in (("Left", 1), ("Right", -1)):
        ik_arm(CL, side, Cn + a["left"] * sg * 0.12, a["left"] * sg - a["up"] * 0.6); set_palm(CL, side, -a["up"]); curl(CL, side, 18)
LIFT = clerk_from_sit(p_lift)
def p_pull(a):
    chest = bone_world(CL, "Spine2")
    for side, sg in (("Left", 1), ("Right", -1)):
        tgt = Vector((21.12, chest.y, 1.08)) + a["left"] * sg * 0.16
        ik_arm(CL, side, tgt, a["left"] * sg - a["up"] * 0.8); set_palm(CL, side, -a["left"] * sg); curl(CL, side, 25)
PULL = clerk_from_sit(p_pull)
def p_arms_on_counter(a):
    for b, d in (("Spine", 8), ("Spine1", 8), ("Spine2", 6)): rot_bone(CL, b, a["left"], d)
    chest = bone_world(CL, "Spine2"); Cn = Vector((20.62, chest.y, TOP))
    for side, sg in (("Left", 1), ("Right", -1)):
        tgt = Cn + a["left"] * sg * 0.06 + a["fwd"] * (0.05 if sg > 0 else -0.04) + Vector((0, 0, 0.045))
        ik_arm(CL, side, tgt, a["left"] * sg - a["up"] * 0.6); aim_bone(CL, side + "Hand", -a["left"] * sg * 0.9 + a["fwd"] * 0.3)
        set_palm(CL, side, -a["up"]); curl(CL, side, 18)
    rot_bone(CL, "Head", a["left"], 12)
FOLD = clerk_from_sit(p_arms_on_counter)
def p_jolt(a):
    for b, d in (("Spine", -6), ("Spine1", -6), ("Spine2", -6)): rot_bone(CL, b, a["left"], d)
    rot_bone(CL, "Head", a["left"], -10); rot_bone(CL, "Head", a["up"], 18)
    for side, sg in (("Left", 1), ("Right", -1)):
        aim_bone(CL, side + "Arm", a["left"] * sg * 0.6 - a["up"] * 0.5 + a["fwd"] * 0.3)
        aim_bone(CL, side + "ForeArm", a["fwd"] * 0.7 + a["up"] * 0.6 + a["left"] * sg * 0.2); curl(CL, side, 10)
        set_palm(CL, side, a["fwd"])
JOLT = clerk_from_sit(p_jolt)
def p_confused(a):
    rot_bone(CL, "Head", a["up"], -25); rot_bone(CL, "Head", a["fwd"], 10)
    h = head_pt(CL); ik_arm(CL, "Right", h - a["left"] * 0.12 + a["up"] * 0.06, -a["left"] + a["up"] * 0.3)
    aim_bone(CL, "RightHand", a["up"] * 0.5 + a["left"] * 0.8); curl(CL, "Right", 35)
CONFUSED = clerk_from_sit(p_confused)
def p_chest(a):
    for b, d in (("Spine1", 4), ("Neck", 8)): rot_bone(CL, b, a["left"], d)
    c = bone_world(CL, "Spine2") + a["fwd"] * 0.17 + a["left"] * 0.04 + Vector((0, 0, -0.05))
    ik_arm(CL, "Right", c, -a["left"] - a["up"] * 0.5); aim_bone(CL, "RightHand", a["left"] * 0.9 + a["up"] * 0.2)
    set_palm(CL, "Right", -a["fwd"]); curl(CL, "Right", 12)
CHEST = clerk_from_sit(p_chest)
# K: sleeping, right arm holds the sign up
SIGN_HAND = Vector((20.5, -3.05, 1.52))
def p_sign():
    apply_pose(CL, SLEEP_A); a = char_axes(CL)
    ik_arm(CL, "Right", SIGN_HAND, -a["left"] - a["up"] * 0.3)
    aim_bone(CL, "RightHand", a["up"] * 0.9 + a["fwd"] * 0.2); set_palm(CL, "Right", -a["left"] * 0.2 + a["fwd"] * 0.0 - a["left"]); curl(CL, "Right", 75, 40)
    return capture(CL)
SIGNPOSE = p_sign()

def clerk_pose(f):
    n, a, b = shot_at(f); t = T(f)
    breath = 0.5 + 0.5 * math.sin(t * 2 * math.pi / 2.2)
    sleep = blend(SLEEP_A, SLEEP_B, breath)
    if n in ("A1", "A2", "E2", "F", "J", "K1"): return sleep, dict(lid=85)
    if n in ("B1", "B2"): return sit_pose(f), dict(lid=-35)
    if n == "C":
        s = sit_pose(f)
        if t < 8.15: p = blend(s, YAWN, seg(t, 7.45, 7.75)); lid = 85 if t > 7.6 else -35
        elif t < 8.7: p = blend(YAWN, RUB, seg(t, 8.15, 8.32)); lid = 85
        elif t < 8.95: p = blend(RUB, CUPREACH, seg(t, 8.7, 8.92)); lid = 10
        else: p = blend(CUPREACH, SIP, seg(t, 8.95, 9.2)); lid = 10 + 40 * seg(t, 9.0, 9.35)
        return p, dict(lid=lid)
    if n == "D":
        if t < 9.6: p = blend(DROOP, PULL, seg(t, 9.35, 9.6)); lid = 50
        elif t < 9.8: p = blend(PULL, LIFT, seg(t, 9.6, 9.8)); lid = 50
        elif t < 10.25: p = blend(LIFT, FOLD, seg(t, 9.8, 10.2)); lid = 50
        else: p = blend(FOLD, sleep, seg(t, 10.25, 10.95)); lid = 50 + 35 * seg(t, 10.3, 10.9)
        return p, dict(lid=lid)
    if n == "E1":
        if t < 13.72:
            shake = 0.5 + 0.5 * math.sin(t * 2 * math.pi * 6) if t > 13.25 else breath
            return blend(SLEEP_A, SLEEP_B, shake), dict(lid=85)
        if t < 14.1: return blend(sleep, JOLT, seg(t, 13.72, 13.92)), dict(lid=-50)
        return blend(JOLT, CONFUSED, seg(t, 14.1, 14.45)), dict(lid=-40)
    if n == "E3": return CONFUSED, dict(lid=-40)
    if n == "G": return blend(CONFUSED, CHEST, seg(t, 20.35, 20.6)), dict(lid=-50)
    if n == "K2":
        lids = (85 - 135 * seg(t, 30.75, 30.9), 85)
        return blend(sleep, SIGNPOSE, seg(t, 31.05, 31.4)), dict(lid=lids)
    return sit_pose(f), dict(lid=-35)

# ================= walk cycles =================
WALK_R = Sampler(R1, A(R1, "mixamo"))
def detrended_walk(ch, smp):
    a, b = smp.range; n = int(round(b - a))
    hipb = ch["bmap"]["Hips"]
    l0 = smp(a)[hipb][1]; l1 = smp(b)[hipb][1]
    cyc = []
    for i in range(n):
        p = smp(a + i); q, l = p[hipb]
        p = dict(p); p[hipb] = (q, l - (l1 - l0) * (i / n)); cyc.append(p)
    # stride in world units: apply start/end poses, measure hips travel
    apply_pose(ch, smp(a)); h0 = bone_world(ch, "Hips"); apply_pose(ch, smp(b)); h1 = bone_world(ch, "Hips")
    d = h1 - h0; d.z = 0; dist = d.length
    if dist < 1e-3:   # in-place cycle: distance per cycle = 2 x foot sweep along the walking axis
        ys = []
        for p in cyc:
            apply_pose(ch, p); ys.append((bone_world(ch, "LeftFoot") - ch["root"].matrix_world.translation).dot(char_axes(ch)["fwd"]))
        dist = 2 * (max(ys) - min(ys))
    return cyc, dist / ch["root"].matrix_world.to_scale().x, n
for chx in (R1, R2):
    chx["root"].location = (0, -200, 0); chx["root"].rotation_euler = (0, 0, 0)
R_CYC, R_STRIDE, R_N = detrended_walk(R1, WALK_R)          # stride for scale 1 root
print("WALK stride (unscaled)", R_STRIDE, "frames/cycle", R_N)
# manager walk = robber walk retargeted by bone direction
MG["root"].location = (0, -210, 0); MG["root"].rotation_euler = (0, 0, 0)
apply_pose(MG, {}); bpy.context.view_layer.update()
MG_REST_FOOT = min(bone_world(MG, "LeftFoot").z, bone_world(MG, "RightFoot").z)
M_CYC = []; M_DZ = []
for i in range(R_N):
    apply_pose(R1, R_CYC[i]); dirs = local_dirs(R1)
    p = apply_dirs(MG, dirs); M_CYC.append(p)
    fz = min(bone_world(MG, "LeftFoot").z, bone_world(MG, "RightFoot").z); M_DZ.append(MG_REST_FOOT - fz + 0.03)
MG_LEGLEN = (bone_world(MG, "Hips") - bone_world(MG, "LeftFoot")).length
R1_LEGLEN = None
apply_pose(R1, {}); R1_LEGLEN = (bone_world(R1, "Hips") - bone_world(R1, "LeftFoot")).length / R1["root"].matrix_world.to_scale().x
M_STRIDE = R_STRIDE * MG_LEGLEN / (R1_LEGLEN * MG["root"].matrix_world.to_scale().x) * MG["root"].matrix_world.to_scale().x
print("MANAGER stride", M_STRIDE)

# manager standing poses (arms relaxed), hands on hips, hand on shoulder, pointing
def mg_stand_base():
    apply_pose(MG, {}); a = char_axes(MG)
    for side, sg in (("Left", 1), ("Right", -1)):
        aim_bone(MG, side + "Arm", -a["up"] + a["left"] * sg * 0.26 + a["fwd"] * 0.04)
        aim_bone(MG, side + "ForeArm", -a["up"] + a["left"] * sg * 0.14 + a["fwd"] * 0.3)
        set_palm(MG, side, -a["left"] * sg); curl(MG, side, 15)
    return a
def mg_capture(fn):
    a = mg_stand_base(); fn(a); return capture(MG)
def p_hips(a):
    for side, sg in (("Left", 1), ("Right", -1)):
        hp_ = bone_world(MG, "Hips") + a["left"] * sg * 0.15 + Vector((0, 0, 0.06)) - a["fwd"] * 0.01
        ik_arm(MG, side, hp_, a["left"] * sg - a["fwd"] * 0.6)
        aim_bone(MG, side + "Hand", -a["up"] * 0.5 - a["fwd"] * 0.6 + a["left"] * sg * 0.1); set_palm(MG, side, -a["left"] * sg); curl(MG, side, 20)
    rot_bone(MG, "Head", a["fwd"], 6)
def p_point(a):
    aim_bone(MG, "RightArm", a["fwd"] * 0.8 - a["up"] * 0.2 - a["left"] * 0.2); aim_bone(MG, "RightForeArm", a["fwd"] * 0.9 - a["up"] * 0.25 + a["left"] * 0.1)
    curl(MG, "Right", 70, 40)
    for b in ("RightHandIndex1", "RightHandIndex2", "RightHandIndex3"): pass
def p_frantic(a):
    for side, sg in (("Left", 1), ("Right", -1)):
        aim_bone(MG, side + "Arm", -a["up"] * 0.6 + a["left"] * sg * 0.45 + a["fwd"] * 0.3)
        aim_bone(MG, side + "ForeArm", a["up"] * 0.8 + a["fwd"] * 0.3 + a["left"] * sg * 0.45); set_palm(MG, side, a["fwd"]); curl(MG, side, 8)
MG_STAND = mg_capture(lambda a: None); MG_HIPS = mg_capture(p_hips); MG_FRANTIC = mg_capture(p_frantic)

def walk_path(pts, t, t0, speed):
    """pts: polyline; returns (pos, heading_vec, dist) at time t moving at speed from t0"""
    d = max(0.0, (t - t0) * speed); acc = 0.0
    for i in range(len(pts) - 1):
        a, b = Vector(pts[i]), Vector(pts[i + 1]); L = (b - a).length
        if acc + L >= d: u = (d - acc) / L; return a.lerp(b, u), (b - a).normalized(), d
        acc += L
    a, b = Vector(pts[-2]), Vector(pts[-1]); return b, (b - a).normalized(), acc
def path_len(pts): return sum((Vector(pts[i + 1]) - Vector(pts[i])).length for i in range(len(pts) - 1))
def heading_rot(h): return math.atan2(h.y, h.x) + math.pi / 2   # rest faces -Y

# ================= manager timeline =================
apply_pose(CL, SLEEP_A); _sh = bone_world(CL, "RightArm")
MG_E_END = Vector((_sh.x + 0.26, _sh.y + 0.4, 0))
MG_E_PATH = [(19.5, -0.55, 0), (20.6, -0.6, 0), (21.5, -0.95, 0), (MG_E_END.x + 0.05, -1.65, 0), tuple(MG_E_END)]
MG_E_ROT = heading_rot(Vector((_sh.x - MG_E_END.x, _sh.y - MG_E_END.y, 0)).normalized())
print("MG_E_END", MG_E_END, "shoulder", _sh)
MG_K_PATH = [(16.9, -0.2, 0), (18.4, -1.1, 0), (19.45, -2.35, 0)]
def manager_state(f):
    """-> (pose, root_loc, root_rotz, visible)"""
    n, a, b = shot_at(f); t = T(f)
    if n == "E1":
        L = path_len(MG_E_PATH); spd = L / 1.2
        if t < 13.2:
            pos, hd, d = walk_path(MG_E_PATH, t, 12.0, spd); ph = (d / M_STRIDE) * R_N
            i = int(ph) % R_N; return M_CYC[i], pos + Vector((0, 0, M_DZ[i])), heading_rot(hd), True
        a_ = char_axes(MG)
        return blend(MG_SHAKE, MG_FRANTIC, seg(t, 13.72, 13.95)), Vector(MG_E_PATH[-1]), MG_E_ROT, True
    if n in ("E3", "G"):
        return (MG_POINT if n == "E3" else MG_STAND), Vector(MG_E_PATH[-1]), MG_E_ROT, True
    if n in ("K1", "K2"):
        L = path_len(MG_K_PATH); spd = 1.55
        if t < 27.6 + L / spd:
            pos, hd, d = walk_path(MG_K_PATH, t, 27.6, spd); ph = (d / M_STRIDE) * R_N
            i = int(ph) % R_N; return M_CYC[i], pos + Vector((0, 0, M_DZ[i])), heading_rot(hd), True
        w = seg(t, 27.6 + L / spd, 27.6 + L / spd + 0.35)
        return blend(MG_STAND, MG_HIPS, w), Vector(MG_K_PATH[-1]), math.pi / 2, True   # faces +x (the clerk)
    return MG_STAND, Vector((0, -210, 0)), 0.0, False

# shaking pose: at final spot, right hand on clerk's right shoulder
MG["root"].location = Vector(MG_E_PATH[-1]); MG["root"].rotation_euler = (0, 0, MG_E_ROT)
apply_pose(CL, SLEEP_A); SH = bone_world(CL, "RightArm") + Vector((0, 0, 0.07))
def p_shake(a):
    ik_arm(MG, "Right", SH + a["fwd"] * -0.02 + Vector((0, 0, 0.03)), a["left"] * -1 - a["up"] * 0.4)
    aim_bone(MG, "RightHand", a["fwd"] * 0.6 - a["up"] * 0.6); set_palm(MG, "Right", -a["up"]); curl(MG, "Right", 40, 20)
    rot_bone(MG, "Spine1", a["left"], 10); rot_bone(MG, "Head", a["left"], 12)
MG_SHAKE = mg_capture(p_shake)
MG_POINT = mg_capture(p_point)
apply_pose(CL, sit_pose(30))

# ================= robbers timeline =================
R1_E = Vector((21.1, -1.62, 0)); R2_E = Vector((19.9, -1.55, 0))
BAG_E = Vector((20.32, -1.6, TOP))
def rob_capture(ch, loc, rotz, fn):
    ch["root"].location = loc; ch["root"].rotation_euler = (0, 0, rotz)
    apply_pose(ch, {}); a = char_axes(ch)
    for side, sg in (("Left", 1), ("Right", -1)):  # neutral standing: straight legs, relaxed arms
        aim_bone(ch, side + "Arm", -a["up"] + a["left"] * sg * 0.2 + a["fwd"] * 0.03)
        aim_bone(ch, side + "ForeArm", -a["up"] + a["left"] * sg * 0.08 + a["fwd"] * 0.25); set_palm(ch, side, -a["left"] * sg); curl(ch, side, 25)
    fn(a); return capture(ch)
def r1_grab(hand_tgt, pole_up=-0.5):
    def f(a):
        rot_bone(R1, "Spine1", a["left"], 18); rot_bone(R1, "Spine2", a["left"], 10)
        rot_bone(R1, "Head", a["up"], -10)
        ik_arm(R1, "Right", hand_tgt, -a["left"] + a["up"] * pole_up); aim_bone(R1, "RightHand", -a["up"] * 0.7 + a["fwd"] * 0.3); set_palm(R1, "Right", -a["up"]); curl(R1, "Right", 60, 35)
        ik_arm(R1, "Left", bone_world(R1, "Hips") + a["left"] * 0.25 + a["fwd"] * 0.1 + Vector((0, 0, -0.05)), a["left"] - a["fwd"])
        curl(R1, "Left", 20)
    return f
R1_ROT = heading_rot(Vector((-0.55, -0.7, 0)).normalized())
DRAWER_CASH = Vector((20.7, -2.3, TOP + 0.1)); BAG_MOUTH = BAG_E + Vector((0, 0, 0.28))
R1_AT_DRAWER = rob_capture(R1, R1_E, R1_ROT, r1_grab(DRAWER_CASH + Vector((0, 0, 0.03))))
R1_UP = rob_capture(R1, R1_E, R1_ROT, r1_grab((DRAWER_CASH + BAG_MOUTH) / 2 + Vector((0.12, 0, 0.32)), 0.4))
R1_AT_BAG = rob_capture(R1, R1_E, R1_ROT, r1_grab(BAG_MOUTH + Vector((0.12, 0, 0.21)), 0.4))
def r1_look_shrug(shrug):
    def f(a):
        rot_bone(R1, "Head", a["up"], -45 * (1 - shrug) + 20 * shrug)   # looks at the clerk, then at his partner
        if shrug:
            for b in ("LeftShoulder", "RightShoulder"): rot_bone(R1, b, a["fwd"], 0)
            for side, sg in (("Left", 1), ("Right", -1)):
                rot_bone(R1, side + "Shoulder", a["fwd"], -12 * sg)
                tgt = bone_world(R1, "Hips") + a["left"] * sg * 0.32 + a["fwd"] * 0.14 + Vector((0, 0, 0.2))
                ik_arm(R1, side, tgt, a["left"] * sg - a["up"] * 0.8); aim_bone(R1, side + "Hand", a["left"] * sg * 0.7 + a["fwd"] * 0.5)
                set_palm(R1, side, a["up"]); curl(R1, side, 12)
            rot_bone(R1, "Head", a["fwd"], 12)
        else:
            for side, sg in (("Left", 1), ("Right", -1)):
                aim_bone(R1, side + "Arm", -a["up"] + a["left"] * sg * 0.15); aim_bone(R1, side + "ForeArm", -a["up"] + a["fwd"] * 0.25); curl(R1, side, 25)
    return f
R1_F = Vector((21.5, -1.5, 0)); R1_FROT = heading_rot(Vector((-0.3, -1.0, 0)).normalized())
R1_LOOK = rob_capture(R1, R1_F, R1_FROT, r1_look_shrug(0)); R1_SHRUG = rob_capture(R1, R1_F, R1_FROT, r1_look_shrug(1))
def r2_hold_bag(a):
    ik_arm(R2, "Left", BAG_E + Vector((0, 0, 0.385)), a["left"] - a["up"] * 0.4); aim_bone(R2, "LeftHand", a["fwd"] * 0.6 - a["up"] * 0.6); set_palm(R2, "Left", -a["left"]); curl(R2, "Left", 70, 40)
    rot_bone(R2, "Head", a["up"], 25)
R2_HOLD = rob_capture(R2, R2_E, math.pi / 2, r2_hold_bag)

R2_GRIP = grip_quats(R2, R_CYC[0], "Left", 75, 45)
HANDLE = BAG_E + Vector((0, 0, 0.385))
def r2_grab(lift):
    def f(a):
        tgt = HANDLE + Vector((0, 0, 0.16 * lift)) - a["fwd"] * 0.04 * lift + a["left"] * 0.12 * lift
        ik_arm(R2, "Left", tgt, a["left"] - a["up"] * 0.4); aim_bone(R2, "LeftHand", a["fwd"] * 0.6 - a["up"] * 0.6); set_palm(R2, "Left", -a["left"]); curl(R2, "Left", 70, 40)
        rot_bone(R2, "Head", a["up"], 20)
    return f
R2_GRAB = rob_capture(R2, R2_E, math.pi / 2, r2_grab(0)); R2_LIFT = rob_capture(R2, R2_E, math.pi / 2, r2_grab(1))
def r2_carry(a):
    aim_bone(R2, "LeftArm", -a["up"] + a["left"] * 0.42 + a["fwd"] * 0.05); aim_bone(R2, "LeftForeArm", -a["up"] + a["left"] * 0.22 + a["fwd"] * 0.05)
    aim_bone(R2, "LeftHand", -a["up"] + a["left"] * 0.1); set_palm(R2, "Left", -a["left"]); curl(R2, "Left", 75, 45)
_c = rob_capture(R2, R2_E, math.pi / 2, r2_carry)
R2_CARRY = {R2["bmap"][b]: _c[R2["bmap"][b]] for b in ("LeftShoulder", "LeftArm", "LeftForeArm", "LeftHand")}
R2_CARRY.update(R2_GRIP)
def r2_side(a):
    aim_bone(R2, "LeftArm", -a["up"] * 0.55 + a["left"] * 0.85 + a["fwd"] * 0.1); aim_bone(R2, "LeftForeArm", -a["up"] + a["left"] * 0.35)
    aim_bone(R2, "LeftHand", -a["up"] + a["left"] * 0.1); set_palm(R2, "Left", -a["left"]); curl(R2, "Left", 75, 45)
_c = rob_capture(R2, R2_E, math.pi / 2, r2_side)
R2_SIDE = {R2["bmap"][b]: _c[R2["bmap"][b]] for b in ("LeftShoulder", "LeftArm", "LeftForeArm", "LeftHand")}; R2_SIDE.update(R2_GRIP)
def lerp_ang(a, b, w):
    d = (b - a + math.pi) % (2 * math.pi) - math.pi; return a + d * w
R1_EXIT = [(21.5, -1.5, 0), (21.5, -1.2, 0), (21.3, -0.55, 0), (20.0, -0.3, 0), (16.4, 0.0, 0), (13.0, 0.0, 0)]
R2_EXIT = [(19.9, -1.55, 0), (18.6, -0.6, 0), (16.4, 0.2, 0), (13.0, 0.3, 0)]
R_ROAD = {"rob1": [(2.6, 136.0, 0), (2.6, 160, 0)], "rob2": [(1.6, 135.2, 0), (1.6, 160, 0)]}
WALK_SPEED_F = 2.0
def rob_state(ch, f):
    n, a, b = shot_at(f); t = T(f); r1 = ch is R1
    sc_ = ch["root"].matrix_world.to_scale().x
    stride = R_STRIDE * sc_
    def walking(pts, t0, spd):
        pos, hd, d = walk_path(pts, t, t0, spd); i = int((d / stride) * R_N) % R_N
        return R_CYC[i], pos, heading_rot(hd)
    if n == "E2":
        if r1:
            ph = ((t - 14.55) / 0.62) % 1.0   # drawer -> up and over -> bag -> up -> drawer
            u = ph * 4 % 1.0; k = smooth(u); seq = [(R1_AT_DRAWER, R1_UP), (R1_UP, R1_AT_BAG), (R1_AT_BAG, R1_UP), (R1_UP, R1_AT_DRAWER)][int(ph * 4) % 4]
            return blend(seq[0], seq[1], k), R1_E, R1_ROT, True, dict(cash_in_hand=ph < 0.5)
        return R2_HOLD, R2_E, math.pi / 2, True, {}
    if n == "F":
        if t < 18.45:
            p = R1_LOOK if t < 17.95 else blend(R1_LOOK, R1_SHRUG, seg(t, 17.95, 18.2))
            if r1: return p, R1_F, R1_FROT, True, {}
            if t < 17.95: return R2_HOLD, R2_E, math.pi / 2, True, dict(bag=False)
            if t < 18.2: return blend(R2_HOLD, R2_GRAB, seg(t, 17.95, 18.15)), R2_E, math.pi / 2, True, dict(bag=False)
            return blend(R2_GRAB, R2_LIFT, seg(t, 18.2, 18.45)), R2_E, math.pi / 2, True, dict(bag=True)
        p, pos, rz = walking(R1_EXIT if r1 else R2_EXIT, 18.45, WALK_SPEED_F)
        w = seg(t, 18.45, 18.75)
        rz = lerp_ang(R1_FROT if r1 else math.pi / 2, rz, w)
        if r1: return blend(R1_SHRUG, p, w), pos, rz, True, {}
        if t < 18.7: return blend(R2_LIFT, with_grip(p, R2_SIDE), seg(t, 18.45, 18.68)), pos, rz, True, dict(bag=True)
        return blend(with_grip(p, R2_SIDE), with_grip(p, R2_CARRY), seg(t, 18.7, 19.0)), pos, rz, True, dict(bag=True)
    if n == "H1":
        p, pos, rz = walking(R_ROAD[ch["name"]], 21.75, 1.5)
        return (p if r1 else with_grip(p, R2_CARRY)), pos, rz, True, dict(bag=not r1)
    return R_CYC[0], Vector((0, -200 - (5 if r1 else 0), 0)), 0.0, False, {}

# ================= second clerk (station 2) =================
C2_LOC = Vector((21.35, 190 - 2.7, 0))
C2["root"].location = C2_LOC; C2["root"].rotation_euler = (0, 0, -math.pi / 2)
def c2_capture(look):
    apply_pose(C2, {}); a = char_axes(C2)
    for side, sg in (("Left", 1), ("Right", -1)):
        tgt = Vector((20.88, C2_LOC.y + a["left"].y * sg * 0.26, TOP + 0.035))
        ik_arm(C2, side, tgt, a["left"] * sg - a["fwd"] * 0.5 - a["up"] * 0.3); aim_bone(C2, side + "Hand", a["fwd"]); set_palm(C2, side, -a["up"]); curl(C2, side, 15)
    rot_bone(C2, "Spine1", a["left"], 6); rot_bone(C2, "Head", a["up"], look); rot_bone(C2, "Head", a["left"], -4)
    return capture(C2)
C2_L, C2_C, C2_R = c2_capture(25), c2_capture(0), c2_capture(-20)
apply_pose(C2, C2_C); C2_HEAD = head_pt(C2)
def clerk2_state(f):
    n, a, b = shot_at(f); t = T(f)
    u = 0.5 + 0.5 * math.sin(t * 1.7)
    p = blend(C2_L, C2_R, u) if n != "J" else C2_C
    return p, n in ("H2", "J")

# ================= per-shot visibility =================
def set_visible(objs, f, vis):
    for o in objs:
        o.hide_render = not vis; o.keyframe_insert("hide_render", frame=f)
def char_objs(ch): return [o for o in ch["col"].all_objects if o.type in ("MESH", "CURVE", "FONT")]

# ================= lighting by time of day =================
TOD = dict(A1="night", A2="night", B1="night", B2="night", C="night", D="night", E1="dawn", E2="night", E3="dawn", F="night",
           G="dawn", H1="night", H2="night", I="night", J="night", K1="day", K2="day")
LIGHT = dict(night=dict(c0=(0.006, 0.012, 0.035), c1=(0.02, 0.035, 0.08), s=1.0, sun=0.6, sc=(0.55, 0.65, 1.0), rot=(50, 0, -60)),
             dawn=dict(c0=(0.25, 0.16, 0.14), c1=(0.35, 0.3, 0.45), s=1.0, sun=2.0, sc=(1.0, 0.62, 0.38), rot=(78, 0, -100)),
             day=dict(c0=(0.35, 0.45, 0.6), c1=(0.25, 0.45, 0.9), s=1.4, sun=4.5, sc=(1.0, 0.95, 0.88), rot=(40, 0, -110)))
def key_lighting():
    ramp = W["ramp"]; bg = W["bg"]; moon = W["moon"]
    for name, a_, b_ in SHOTS:
        L = LIGHT[TOD[name]]; f = F(a_)
        ramp.color_ramp.elements[0].color = (*L["c0"], 1); ramp.color_ramp.elements[1].color = (*L["c1"], 1); bg.inputs["Strength"].default_value = L["s"]
        ramp.color_ramp.elements[0].keyframe_insert("color", frame=f); ramp.color_ramp.elements[1].keyframe_insert("color", frame=f)
        bg.inputs["Strength"].keyframe_insert("default_value", frame=f)
        moon.data.energy = L["sun"]; moon.data.color = L["sc"]; moon.rotation_euler = [math.radians(v) for v in L["rot"]]
        moon.data.keyframe_insert("energy", frame=f); moon.data.keyframe_insert("color", frame=f); moon.keyframe_insert("rotation_euler", frame=f)
    for idb in (W["world"].node_tree, moon, moon.data):
        act = idb.animation_data.action
        for fc in act.layers[0].strips[0].channelbag(act.slots[0]).fcurves:
            for k in fc.keyframe_points: k.interpolation = "CONSTANT"
    # street lamps off in daytime
    for o in bpy.data.objects:
        if o.type == "LIGHT" and o.name.startswith("lamp_l"):
            for name, a_, b_ in SHOTS:
                o.data.energy = 0 if TOD[name] == "day" else 2500; o.data.keyframe_insert("energy", frame=F(a_))

# ================= cameras for C..K =================
def look_lerp(t, a, b, p0, p1, t0_, t1_): u = seg(t, a, b); return Vector(p0).lerp(Vector(p1), u), Vector(t0_).lerp(Vector(t1_), u)
HS = HEAD_SIT
def cam_C(t):
    u = seg(t, 7.45, 9.35)
    return Vector((19.55, -2.75, 1.62)).lerp(Vector((20.4, -2.95, 1.62)), u), HS + Vector((0, 0, -0.02)), 0, 30 + 8 * u
def cam_D(t):
    u = seg(t, 9.35, 12.0); ang = 210 - 95 * u; r = 1.35 - 0.2 * u
    tgt = HS.lerp(HEAD_SLEEP, seg(t, 9.6, 10.9))
    return orbit(tgt, r, ang, 0.1 + 0.85 * u), tgt, 0, 28
def cam_E1(t):
    if t < 13.2:  # fast track with the manager rushing in
        u = seg(t, 12.0, 13.2); return Vector((19.0, 0.6, 1.75)).lerp(Vector((19.6, -0.9, 1.7)), u), Vector((20.6, -0.7, 1.3)).lerp(Vector((21.4, -2.2, 1.3)), u), 0, 24
    u = seg(t, 13.2, 14.55)
    return Vector((19.75, -1.35, 1.75)).lerp(Vector((20.15, -2.0, 1.65)), u), Vector((21.45, -2.5, 1.35)), 0, 26 + 6 * u
def cam_E2(t):
    u = seg(t, 14.55, 15.95)
    return Vector((18.55, -3.4, 2.15)).lerp(Vector((18.95, -2.85, 1.95)), u), Vector((20.75, -1.95, 1.2)).lerp(Vector((20.8, -2.1, 1.15)), u), 0, 22 + 6 * u
def cam_E3(t):
    u = seg(t, 15.95, 17.55)
    return Vector((21.35, -1.55, 1.75)).lerp(Vector((21.15, -1.95, 1.5)), u), Vector((20.9, -2.3, 1.05)).lerp(Vector((20.9, -2.32, 1.05)), u), 0, 24 + 10 * u
def cam_F(t):
    if t < 18.45:
        u = seg(t, 17.55, 18.45); return Vector((19.3, -0.3, 1.8)).lerp(Vector((19.6, -0.55, 1.75)), u), Vector((21.1, -1.9, 1.45)), 0, 26
    u = seg(t, 18.45, 20.35)
    return Vector((19.0, 1.0, 1.7)).lerp(Vector((16.9, 1.1, 1.6)), u), Vector((20.4, -0.9, 1.3)).lerp(Vector((16.2, 0.1, 1.3)), u), 0, 22
def cam_G(t):
    u = seg(t, 20.35, 21.75)
    return Vector((19.55, -3.15, 1.5)).lerp(Vector((20.5, -3.0, 1.55)), u), HS + Vector((0, 0, -0.06)), 0, 28 + 8 * u
def cam_H1(t):
    u = seg(t, 21.75, 23.4); c = Vector((2.1, 135.6 + 1.5 * (t - 21.75), 1.1))   # midpoint between the two robbers
    ang = -75 + 40 * u                                                        # swings from behind-right toward their side
    return orbit(c, 4.2, ang, -0.2 + 0.7 * u), c + Vector((0, 0.8, 0.1)), 0, 22
def cam_H2(t):
    pts = [(23.4, (3.0, 140, 3.0)), (24.0, (8.0, 175, 3.2)), (24.5, (14.0, 187.0, 1.8)), (24.85, (16.6, 187.3, 1.7)), (25.2, (19.2, 187.4, 1.75))]
    lk = [(23.4, (12, 190, 1.5)), (24.0, (16, 188.5, 1.6)), (24.5, (21.3, 187.4, 1.55)), (25.2, (21.3, 187.3, 1.6))]
    return catmull(pts, t), catmull(lk, t), 0, 22 if t < 24.4 else 26
def cam_I(t):
    u = seg(t, 25.2, 26.55)
    return Vector((-1.0, 175.0, 1.7)).lerp(Vector((5.2, 183.0, 1.7)), u), Vector((14.5, 190, 1.6)).lerp(Vector((15.75, 190, 1.3)), u), 0, 24 + 14 * u
def cam_J(t):
    h = C2_HEAD; u = seg(t, 26.55, 27.6)
    return h + Vector((-0.75 + 0.2 * u, 0.04, 0.0)), h + Vector((0, 0, 0.0)), 0, 50
def cam_J2(t):
    u = seg(t, 26.55, 27.6)
    return orbit(HEAD_SLEEP, 0.75 - 0.15 * u, FACE_ANG, 0.06), HEAD_SLEEP - Vector((0, 0, 0.02)), 0, 40
def cam_K1(t):
    u = seg(t, 27.6, 30.6)
    tgt = HEAD_SLEEP.lerp(Vector((20.2, -2.6, 1.3)), seg(t, 28.4, 30.2))
    return Vector((19.55, -4.25, 1.55)).lerp(Vector((18.3, -4.4, 1.85)), u), tgt, 0, 30 - 8 * u
def cam_K2(t):
    if t < 31.15:   # push in on his face: one eye opens
        u = seg(t, 30.6, 31.15); return orbit(HEAD_SLEEP, 0.95 - 0.35 * u, FACE_ANG, 0.08), HEAD_SLEEP, 0, 34
    u = seg(t, 31.15, 34.0); mid = Vector((20.15, -2.85, 1.35)); ang = 195 - 70 * u
    return orbit(mid, 1.9 + 0.2 * u, ang, 0.3 + 0.2 * u), mid + Vector((0, 0, 0.05)), 0, 26
CAMS.update(C=cam_C, D=cam_D, E1=cam_E1, E2=cam_E2, E3=cam_E3, F=cam_F, G=cam_G, H1=cam_H1, H2=cam_H2, I=cam_I, J=cam_J, K1=cam_K1, K2=cam_K2)
