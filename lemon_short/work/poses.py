# exec'd inside film.py: staging + poses for every character in every shot.
# convention: rz = 0 -> character faces -y ; rz = pi -> faces +y ; rz = pi/2 -> faces +x ; rz = -pi/2 -> faces -x
PI = math.pi
PARK = Vector((0, -900, 0))
GR = {}   # grip finger sets

# ---------- wheeler placements ----------
W_A = (BOOK + Vector((0, 2.45, 0)), 0.0)
W_B = (APT + Vector((0.2, 1.15, 0)), 0.0)
W_C3 = (APT + Vector((-0.95, 0.27, 0)), 0.0)
W_D = (APT + Vector((-1.3, 0.3, 0)), 0.0)
W_E = (APT + Vector((0.6, 0.6, 0)), 0.0)
W_F = (BATH + Vector((0, 0.6, 0)), PI)
W_H2 = (BANK2 + Vector((0.6, 1.1, 0)), PI)
W_H3 = (BANK1 + Vector((0.0, -1.7, 0)), 0.0)
W_I2a = (DOOR + Vector((-0.78, 0.42, 0)), -0.25)
W_I2b = (DOOR + Vector((-0.28, 0.5, 0)), 0.0)
W_I3 = (DOOR + Vector((0.0, -0.55, 0)), PI)
W_J2 = (JAIL + Vector((0.1, 0.0, 0)), 0.0)
PAPER_C3 = APT + Vector((-0.95, -0.18, 0.762))
LAMP = APT + Vector((-1.3, -0.25, 0.76))
PAPER_D = APT + Vector((-1.3, -0.18, 1.42))       # held paper center (vertical, text faces +y)

def w_place(pl): place(W, pl[0], pl[1])

# ================= A: mugshot =================
w_place(W_A)
def p_mug(a, tilt=12):
    turn_head(W, 0, -4, tilt)
    chest = bone_world(W, "Spine2")
    c = chest + a["fwd"] * 0.30 - a["up"] * 0.2
    for side, sg in (("Left", 1), ("Right", -1)):
        e = c + a["left"] * sg * 0.2
        place_hand(W, side, e + a["left"] * sg * 0.01, a["fwd"] * 0.55 - a["left"] * sg * 0.55 + a["up"] * 0.15, -a["left"] * sg, a["left"] * sg - a["up"] * 0.8, 0)
        curl(W, side, 62, 25)
MUG_A = from_base(W, W_STAND, lambda a: p_mug(a, 12))
MUG_B = from_base(W, W_STAND, lambda a: p_mug(a, 20))
apply_pose(W, MUG_A)
MUG_W = (palm_center(W, "Left") - palm_center(W, "Right")).length   # board fits between the palms

# ================= B: squeeze a lemon over his face, then rub it in =================
w_place(W_B)
def p_squeeze(a, sq):
    turn_head(W, 0, -38, 0, neck=0.5)
    hp = head_pt(W)
    bpy.context.view_layer.update()
    ec = (W["eyes"][0].matrix_world.translation + W["eyes"][1].matrix_world.translation) / 2
    face_dir = (ec - hp); face_dir.normalize()
    GR["face_up"] = face_dir
    lem = ec + face_dir * 0.17 + a["up"] * 0.05 - a["left"] * 0.01
    GR["lemon_B"] = lem
    place_hand(W, "Right", lem + a["up"] * 0.035, a["fwd"] * 0.9 + a["left"] * 0.3, -a["up"], -a["left"] - a["up"] * 0.5, 0)
    curl(W, "Right", 50 + 25 * sq, 30 + 15 * sq)
    # left hand relaxed on the counter edge behind? keep it on his belly
    place_hand(W, "Left", bone_world(W, "Spine") + a["fwd"] * 0.24 + a["left"] * 0.08, -a["left"] * 0.6 - a["up"] * 0.4, -a["fwd"], a["left"] - a["up"], 25)
SQ0 = from_base(W, W_STAND, lambda a: p_squeeze(a, 0)); LEMON_B = GR["lemon_B"].copy()
SQ1 = from_base(W, W_STAND, lambda a: p_squeeze(a, 1))
def p_rub(a, ph, tilt=0.0):
    turn_head(W, 0, -6 + tilt, 0)
    bpy.context.view_layer.update()
    hp = head_pt(W)
    for side, sg in (("Left", 1), ("Right", -1)):
        o = ph + (0 if sg > 0 else math.pi)
        probe = hp + a["left"] * sg * 0.3 + a["fwd"] * (0.035 + 0.012 * math.sin(o)) + a["up"] * (-0.06 + 0.014 * math.cos(o))
        p, n = surface_point(W["head"], probe, -a["left"] * sg)
        if p is None: p, n = hp + a["left"] * sg * 0.08, a["left"] * sg
        place_hand(W, side, p + n * 0.02, a["up"] * 0.85 + a["fwd"] * 0.35, -n, a["left"] * sg - a["up"] * 0.6 + a["fwd"] * 0.2, 12, 8)
def rub_pose(t, place_fn):
    place_fn(); return from_base(W, W_STAND, lambda a: p_rub(a, t * 2 * math.pi * 2.2))

# ================= C2: walk down the street =================
C2_PATH = (STREET + Vector((-4.2, 0.6, 0.12)), Vector((1, 0, 0)))
W_SPEED = W_STRIDE / W_N          # m per frame

# ================= C3: writing with a lemon-juice brush =================
w_place(W_C3)
C3_LETTERS = "SECRET"
def letter_pos(i, n=6, x0=None):
    # letters run toward his right (-x), up-the-page = -y
    return PAPER_C3 + Vector((0.075 - i * 0.03, -0.03, 0.0008))
def brush_tip(t):
    """tip path over the paper: sweeps letter by letter with a small up/down wiggle"""
    u = seg(t, 7.75, 9.15) * 6.0
    i = min(5, int(u)); fr = u - int(u)
    p = letter_pos(i) + Vector((-0.03 * fr + 0.012, 0.012 * math.sin(fr * 2 * math.pi * 1.5), 0))
    lift = 0.012 * max(0.0, 1.0 - min(1.0, (t - 7.6) / 0.15)) + (0.015 * seg(t, 9.15, 9.4))
    return p + Vector((0, 0, lift)), i, fr
def p_write(a, tip):
    bend(W, 26); turn_head(W, -6, 22, 0)
    bdir = (a["up"] * 0.75 - a["left"] * 0.2 - a["fwd"] * 0.6).normalized()     # brush axis tip -> handle (toward him)
    grip = tip + bdir * 0.1
    place_hand(W, "Right", grip + a["up"] * 0.01, a["fwd"] * 0.6 - a["left"] * 0.35 - a["up"] * 0.55, -a["left"] * 0.6 - a["up"] * 0.4 + a["fwd"] * 0.2, -a["left"] - a["up"] * 0.4, 0)
    curl(W, "Right", 48, 35)
    place_hand(W, "Left", PAPER_C3 + Vector((0.1, 0.02, 0.025)) + a["left"] * 0.1, a["fwd"] * 0.8 + a["left"] * 0.2, -a["up"], a["left"] - a["up"] * 0.3, 14)
    GR["brush"] = (tip, bdir)
def write_pose(t):
    w_place(W_C3); tip, i, fr = brush_tip(t)
    p = from_base(W, W_STAND, lambda a: p_write(a, tip)); return p, GR["brush"]

# ================= D: paper over the lamp =================
w_place(W_D)
def p_hold_paper(a, lift):
    bend(W, 8); turn_head(W, 0, 20, 0)
    c = PAPER_D + Vector((0, 0, -0.06 * (1 - lift)))
    for side, sg in (("Left", 1), ("Right", -1)):
        e = c + Vector((sg * 0.108, 0, 0.0))
        # palm on the paper's side edge, fingers wrap to the front
        place_hand(W, side, e + Vector((sg * 0.018, 0.012, 0.0)), a["fwd"] * 0.7 - a["left"] * sg * 0.25 + a["up"] * 0.3, -a["left"] * sg + a["fwd"] * 0.2, a["left"] * sg - a["up"] * 0.7, 0)
        curl(W, side, 45, 30)
HOLDP0 = from_base(W, W_STAND, lambda a: p_hold_paper(a, 0))
HOLDP1 = from_base(W, W_STAND, lambda a: p_hold_paper(a, 1))

# ================= E: thinking / excited =================
w_place(W_E)
def p_think(a):
    turn_head(W, 10, -22, -8)
    chin = head_pt(W) + a["fwd"] * 0.09 - a["up"] * 0.13
    place_hand(W, "Right", chin + a["fwd"] * 0.02 - a["up"] * 0.06 - a["left"] * 0.01, a["up"] * 0.9 + a["fwd"] * 0.2, a["fwd"] * -0.2 + a["left"] * 0.8, -a["left"] - a["up"] * 0.6, 0)
    point_finger(W, "Right", 75)
    place_hand(W, "Left", bone_world(W, "RightForeArm") * 0.5 + bone_world(W, "RightArm") * 0.5 + a["fwd"] * 0.09 - a["up"] * 0.05, -a["left"] * 0.9, -a["up"], a["left"] - a["up"], 30)
THINK = from_base(W, W_STAND, p_think)
def p_excited(a, k):
    turn_head(W, 0, -10 - 6 * k, 0)
    for side, sg in (("Left", 1), ("Right", -1)):
        c = bone_world(W, "Spine2") + a["fwd"] * 0.32 + a["left"] * sg * 0.17 + a["up"] * (0.05 + 0.07 * k)
        place_hand(W, side, c, a["up"] * 0.9 - a["left"] * sg * 0.2, -a["left"] * sg * 0.3 + a["fwd"] * 0.0 - a["fwd"] * 0.7, a["left"] * sg - a["up"], 0)
        curl(W, side, 85, 50)
EXC0 = from_base(W, W_STAND, lambda a: p_excited(a, 0)); EXC1 = from_base(W, W_STAND, lambda a: p_excited(a, 1))

# ================= F/G: bathroom (faces +y toward the mirror) =================
w_place(W_F)
def p_selfie(a):
    turn_head(W, 0, -12, 0)
    c = head_pt(W) + a["fwd"] * 0.34 + a["up"] * 0.16          # camera body center, lens pointing UP
    GR["cam_F"] = c
    for side, sg in (("Left", 1), ("Right", -1)):
        e = c + a["left"] * sg * 0.075
        place_hand(W, side, e + a["left"] * sg * 0.018, a["fwd"] * 0.75 + a["up"] * 0.4 - a["left"] * sg * 0.25, -a["left"] * sg, a["left"] * sg - a["up"] * 0.9, 0)
        curl(W, side, 55, 30)
SELFIE = from_base(W, W_STAND, p_selfie); CAM_F = GR["cam_F"].copy()
def p_lower_cam(a):
    turn_head(W, 0, 10, 0)
    c = bone_world(W, "Spine2") + a["fwd"] * 0.34 - a["up"] * 0.08
    GR["cam_low"] = c
    place_hand(W, "Left", c + a["left"] * 0.093, a["fwd"] * 0.8 - a["left"] * 0.3, -a["left"], a["left"] - a["up"] * 0.9, 0); curl(W, "Left", 55, 30)
    place_hand(W, "Right", c - a["left"] * 0.05 - a["up"] * 0.09 + a["fwd"] * 0.02, a["fwd"] * 0.6 + a["left"] * 0.2 - a["up"] * 0.6, a["up"] * 0.8 - a["fwd"] * 0.2, -a["left"] - a["up"] * 0.6, 0)
    curl(W, "Right", 18, 12)
LOWCAM = from_base(W, W_STAND, p_lower_cam); CAM_LOW = GR["cam_low"].copy()
def p_look_photo(a, k=0.0):
    turn_head(W, 8, 26, 0)
    c = bone_world(W, "Spine2") + a["fwd"] * 0.36 - a["left"] * 0.04 + a["up"] * (0.02 + 0.05 * k)
    GR["photo_hand"] = c
    place_hand(W, "Right", c, a["up"] * 0.95 + a["fwd"] * 0.1, a["fwd"] * 0.9 + a["left"] * 0.3, -a["left"] - a["up"] * 0.8, 0)
    # pinch: index + thumb hold the bottom edge, other fingers curled
    curl(W, "Right", 35, 40)
    # left hand drops to his side (camera put on the vanity)
LOOKPHOTO = from_base(W, W_STAND, p_look_photo); PH_HAND = GR["photo_hand"].copy()
def p_eyes_huge(a, pump):
    turn_head(W, 0, -8, 0)
    c = bone_world(W, "Spine2") + a["fwd"] * 0.36 - a["left"] * 0.04
    place_hand(W, "Right", c, a["up"] * 0.95 + a["fwd"] * 0.1, a["fwd"] * 0.9 + a["left"] * 0.3, -a["left"] - a["up"] * 0.8, 0); curl(W, "Right", 35, 40)
    sh = bone_world(W, "LeftArm")
    fist = sh + a["left"] * 0.2 + a["up"] * (0.05 + 0.32 * pump) + a["fwd"] * 0.12
    place_hand(W, "Left", fist, a["up"] * 0.9 + a["fwd"] * 0.1, -a["fwd"] * 0.6 - a["left"] * 0.4, a["left"] - a["up"] * 0.5 - a["fwd"] * 0.3, 0)
    curl(W, "Left", 90, 60)
PUMP0 = from_base(W, W_STAND, lambda a: p_eyes_huge(a, 0.0)); PUMP1 = from_base(W, W_STAND, lambda a: p_eyes_huge(a, 1.0))

# ================= gun hand (H) =================
def gun_arm(a, swing=0.0):
    aim_bone(W, "RightArm", -a["up"] - a["left"] * 0.18 + a["fwd"] * (0.06 + swing))
    aim_bone(W, "RightForeArm", -a["up"] - a["left"] * 0.05 + a["fwd"] * (0.35 + swing))
    aim_bone(W, "RightHand", -a["up"] + a["fwd"] * 0.25); set_palm(W, "Right", a["left"] * 0.9 + a["fwd"] * 0.2)
    curl(W, "Right", 78, 45)
def gun_stand(a):
    gun_arm(a)
H_STAND = from_base(W, W_STAND, gun_stand)
def p_wave(a, ph):
    turn_head(W, 0, -26, 6)
    sh = bone_world(W, "LeftArm")
    h = sh + a["left"] * 0.3 + a["up"] * 0.32 + a["fwd"] * 0.1 + a["left"] * 0.06 * math.sin(ph)
    place_hand(W, "Left", h, a["up"] + a["left"] * 0.25 * math.sin(ph), a["fwd"], a["left"] - a["up"] * 0.7, 6, 0)
    gun_arm(a)
w_place(W_H3)
WAVE = [from_base(W, W_STAND, lambda a, k=k: p_wave(a, k * 2 * math.pi / 8)) for k in range(8)]
W_H1_PATH = (BANK1 + Vector((0.0, -6.3, 0)), Vector((0, 1, 0)))
H2_BAG_COUNTER = BANK2 + Vector((0.6, 1.98, CTOP + 0.025))
def p_receive(a, reach):
    turn_head(W, 0, 18, 0)
    gun_arm(a)
    tgt = H2_BAG_COUNTER + Vector((0, -0.12 * (1 - reach) - 0.05, 0.27 + 0.04 * (1 - reach)))
    place_hand(W, "Left", tgt, a["fwd"] * 0.9 - a["up"] * 0.3, -a["left"] * 0.95 + a["fwd"] * 0.1, a["left"] - a["up"], 0)
    curl(W, "Left", 72, 40)
w_place(W_H2)
RECV0 = from_base(W, W_STAND, lambda a: p_receive(a, 0)); RECV1 = from_base(W, W_STAND, lambda a: p_receive(a, 1))
def p_carry_bag(a):
    turn_head(W, 0, 5, 0); gun_arm(a)
    place_hand(W, "Left", bone_world(W, "Spine2") + a["fwd"] * 0.32 + a["left"] * 0.18 + a["up"] * 0.05, a["fwd"] * 0.8 - a["left"] * 0.3, -a["left"] * 0.95, a["left"] - a["up"], 0)
    curl(W, "Left", 72, 40)
CARRY = from_base(W, W_STAND, p_carry_bag)

# ================= I2: door =================
HINGE = SETOBJ["door_hinge"]
def door_angle(t):
    if t < 28.62: return 0.0
    return -100.0 * smooth((t - 28.62) / 0.3)
def knob_world(ang):
    r = Matrix.Rotation(math.radians(ang), 3, "Z")
    return HINGE.location + r @ Vector((-0.81, 0.045, 1.0))
def p_open_door(a, ang):
    turn_head(W, 0, 6, 0)
    k = knob_world(ang)
    place_hand(W, "Left", k + Vector((0, 0.035, 0)), (k - bone_world(W, "LeftArm")).normalized(), -a["fwd"], a["left"] - a["up"] * 0.7, 0)
    curl(W, "Left", 80, 50)
def p_stunned(a, k):
    turn_head(W, 0, -4, 0)
    for side, sg in (("Left", 1), ("Right", -1)):
        aim_bone(W, side + "Arm", -a["up"] + a["left"] * sg * 0.45 + a["fwd"] * 0.25)
        aim_bone(W, side + "ForeArm", a["fwd"] * 0.6 + a["up"] * 0.4 * k + a["left"] * sg * 0.3)
        aim_bone(W, side + "Hand", a["fwd"] * 0.6 + a["up"] * 0.6 + a["left"] * sg * 0.2); set_palm(W, side, a["fwd"]); curl(W, side, 8, 0)
w_place(W_I2b); STUN = from_base(W, W_STAND, lambda a: p_stunned(a, 1))

# ================= I3: cuffed =================
w_place(W_I3)
def p_cuffed(a, k):
    turn_head(W, -25 * k, -5, 0)
    hips = bone_world(W, "Hips")
    for side, sg in (("Left", 1), ("Right", -1)):
        tgt = hips - a["fwd"] * 0.26 + a["left"] * sg * 0.045 + Vector((0, 0, 0.02))
        place_hand(W, side, tgt, -a["up"] * 0.6 - a["left"] * sg * 0.5 - a["fwd"] * 0.3, -a["fwd"] * 0.6 + a["left"] * sg * 0.6, a["left"] * sg * 0.8 - a["fwd"] * 0.6, 20, 10)
CUFF0 = from_base(W, W_STAND, lambda a: p_cuffed(a, 0)); CUFF1 = from_base(W, W_STAND, lambda a: p_cuffed(a, 1))
apply_pose(W, CUFF0)
WRISTS_I3 = {s: bone_world(W, s + "Hand") for s in ("Left", "Right")}
FOREARM_I3 = {s: bone_dir(W, s + "ForeArm") for s in ("Left", "Right")}

# ================= J2: jail, proud head tap =================
w_place(W_J2)
def p_tap(a, k):
    turn_head(W, -8, -12, 6)
    bend(W, -5)
    hp = head_pt(W)
    temple, n = surface_point(W["head"], hp + a["left"] * -0.3 + a["fwd"] * 0.03 + a["up"] * 0.02, a["left"])
    if temple is None: temple, n = hp - a["left"] * 0.08, -a["left"]
    GR["temple"] = (temple, n)
    tip_tgt = temple + n * (0.004 + 0.03 * k)
    # iterate so the index fingertip touches the temple
    tgt = tip_tgt - a["up"] * 0.08 + n * 0.03
    for i in range(4):
        place_hand(W, "Right", tgt, a["up"] * 0.75 + a["fwd"] * 0.4 - n * 0.2, n * 0.6 - a["fwd"] * 0.5, -a["left"] - a["up"] * 0.2 + a["fwd"] * 0.4, 0)
        point_finger(W, "Right", 85)
        err = tip_tgt - finger_tip(W, "Right"); tgt = tgt + err
        if err.length < 0.003: break
        apply_pose(W, GR["tap_base"]); turn_head(W, -8, -12, 6); bend(W, -5)
    place_hand(W, "Left", bone_world(W, "Hips") + a["left"] * 0.2 + a["fwd"] * 0.08 + a["up"] * 0.02, -a["up"] * 0.8 - a["fwd"] * 0.3, -a["left"] + a["up"] * 0.2, a["left"] - a["fwd"] * 0.3, 30)
GR["tap_base"] = W_STAND
TAP0 = from_base(W, W_STAND, lambda a: p_tap(a, 0)); TAP1 = from_base(W, W_STAND, lambda a: p_tap(a, 1))

# ================= other people =================
def p_place(ch, loc, rz): place(ch, loc, rz)
# tellers
TL1_POS = (BANK1 + Vector((-0.6, 2.75, 0)), 0.0)
TL2_POS = (BANK2 + Vector((0.6, 2.72, 0)), 0.0)
def teller_hands_on_counter(ch, base, x_off=0.0):
    def fn(a):
        top = Vector((ch["root"].location.x, 2.0 + ch["root"].location.y - 2.72, CTOP + 0.03))
        for side, sg in (("Left", 1), ("Right", -1)):
            p = Vector((bone_world(ch, "Spine2").x, ch["root"].location.y - 0.42, CTOP + 0.045)) + a["left"] * sg * 0.18
            place_hand(ch, side, p, a["fwd"] * 0.9 - a["left"] * sg * 0.2, -a["up"], a["left"] * sg - a["up"] * 0.6, 15)
    return fn
p_place(TL1, *TL1_POS); TL1_IDLE = from_base(TL1, P_STAND["teller1"], teller_hands_on_counter(TL1, None))
def p_tl1_scared(a):
    turn_head(TL1, 0, -6, 0)
    for side, sg in (("Left", 1), ("Right", -1)):
        aim_bone(TL1, side + "Arm", -a["up"] * 0.2 + a["left"] * sg * 0.6 + a["fwd"] * 0.2)
        aim_bone(TL1, side + "ForeArm", a["up"] + a["left"] * sg * 0.1); aim_bone(TL1, side + "Hand", a["up"]); set_palm(TL1, side, a["fwd"]); curl(TL1, side, 8, 0)
TL1_UP = from_base(TL1, P_STAND["teller1"], p_tl1_scared)
# teller 2 fills the bag and pushes it across the counter
BAG_FILL = BANK2 + Vector((0.6, 2.3, CTOP + 0.025))
def bag_pos(t):
    """bag bottom-center on the counter: teller side -> customer side, then lifted by Wheeler"""
    if t < 25.15: return BAG_FILL.copy(), False
    if t < 25.5: return BAG_FILL.lerp(H2_BAG_COUNTER, smooth((t - 25.15) / 0.35)), False
    return H2_BAG_COUNTER.copy(), True
def p_teller2(a, t):
    turn_head(TL2, 0, 22, 0); bend(TL2, 10)
    bp, _ = bag_pos(t)
    neck = bp + Vector((0, 0, 0.26))
    if t < 25.2:
        # left hand holds the bag neck open, right hand drops a cash stack in
        place_hand(TL2, "Left", neck + Vector((0.05, 0.03, 0.0)), -a["left"] * 0.6 + a["fwd"] * 0.6, -a["left"] * 0.4 - a["fwd"] * 0.5, a["left"] - a["up"] * 0.6, 0)
        curl(TL2, "Left", 70, 40)
        drop = seg(t, 24.8, 25.05)
        cp = neck + Vector((-0.06, 0.02, 0.12 - 0.12 * drop))
        GR["cash_tl2"] = cp
        place_hand(TL2, "Right", cp + Vector((0, 0, 0.03)), a["fwd"] * 0.8 + a["left"] * 0.2 - a["up"] * 0.3, -a["up"], -a["left"] - a["up"] * 0.6, 0)
        curl(TL2, "Right", 40 if t < 25.0 else 10, 30)
    else:
        for side, sg in (("Left", 1), ("Right", -1)):
            p = bp + Vector((sg * -0.1, 0.0, 0.14)) + Vector((0, 0.05, 0))
            place_hand(TL2, side, p + Vector((sg * -0.03, 0, 0)), a["fwd"] * 0.8 - a["up"] * 0.4, a["left"] * sg * 0.9 - a["fwd"] * 0.2, a["left"] * sg - a["up"] * 0.5, 0)
            curl(TL2, side, 60 if t < 25.55 else 15, 30)
# cops
CP1_KNOCK = (DOOR + Vector((-0.12, -0.62, 0)), PI)
CP2_I2 = (DOOR + Vector((0.6, -1.0, 0)), PI + 0.35)
CP1_I3 = (DOOR + Vector((0.0, -1.12, 0)), PI)
CP2_I3 = (DOOR + Vector((0.6, -0.6, 0)), -PI / 2)
def p_knock(a, k):
    turn_head(CP1, 0, 0, 0)
    door_pt = Vector((CP1["root"].location.x - 0.12, DOOR.y - 0.03, 1.38))
    tgt = door_pt + Vector((0, -0.045 - 0.11 * k, 0))
    place_hand(CP1, "Right", tgt - Vector((0, 0.04, 0.0)), a["fwd"] * 0.6 + a["up"] * 0.6, a["fwd"] * 0.15 + a["left"] * 0.95, -a["left"] - a["up"] * 0.7, 0)
    curl(CP1, "Right", 92, 60)
p_place(CP1, *CP1_KNOCK); KNOCK0 = from_base(CP1, P_STAND["cop1"], lambda a: p_knock(a, 0)); KNOCK1 = from_base(CP1, P_STAND["cop1"], lambda a: p_knock(a, 1))
def p_belt(ch):
    def fn(a):
        hips = bone_world(ch, "Hips")
        for side, sg in (("Left", 1), ("Right", -1)):
            place_hand(ch, side, hips + a["left"] * sg * 0.2 + a["fwd"] * 0.07 + a["up"] * 0.04, -a["up"] * 0.7 + a["fwd"] * 0.3, -a["left"] * sg, a["left"] * sg - a["fwd"] * 0.5, 40, 30)
    return fn
p_place(CP2, *CP2_I2); CP2_BELT = from_base(CP2, P_STAND["cop2"], p_belt(CP2))
def p_cuffing(a, k):
    turn_head(CP1, 0, 30, 0); bend(CP1, 12)
    for side, sg in (("Left", 1), ("Right", -1)):
        w = WRISTS_I3["Right" if side == "Left" else "Left"]   # his left hand takes Wheeler's right wrist (they face the same way)
        w = WRISTS_I3[side]
        p = w - FOREARM_I3[side] * 0.06 + Vector((0, 0, -0.035)) - Vector((0, 0.04, 0))
        place_hand(CP1, side, p, a["fwd"] * 0.7 - a["up"] * 0.2 - a["left"] * sg * 0.3, a["up"] * 0.9, a["left"] * sg - a["up"] * 0.8, 0)
        curl(CP1, side, 55 + 15 * k, 35)
p_place(CP1, *CP1_I3); CUFFING0 = from_base(CP1, P_STAND["cop1"], lambda a: p_cuffing(a, 0)); CUFFING1 = from_base(CP1, P_STAND["cop1"], lambda a: p_cuffing(a, 1))
def p_hold_arm(a):
    turn_head(CP2, 0, 10, 0)
    apply_pose(W, CUFF0); w_place(W_I3)
    up_arm = bone_world(W, "RightArm") * 0.45 + bone_world(W, "RightForeArm") * 0.55
    sp = bone_world(W, "Spine1")
    out = (up_arm - Vector((sp.x, sp.y, up_arm.z))); out.z = 0; out.normalize()
    place_hand(CP2, "Left", up_arm + out * 0.075, a["fwd"] * 0.6 - a["left"] * 0.4, -out, a["left"] - a["up"] * 0.6, 0)
    curl(CP2, "Left", 60, 40)
    hips = bone_world(CP2, "Hips")
    place_hand(CP2, "Right", hips - a["left"] * 0.2 + a["fwd"] * 0.07 + a["up"] * 0.04, -a["up"] * 0.7 + a["fwd"] * 0.3, a["left"], -a["left"] - a["fwd"] * 0.5, 40, 30)
p_place(CP2, *CP2_I3); HOLDARM = from_base(CP2, P_STAND["cop2"], p_hold_arm)
# scientists
SC1_I4 = (LAB + Vector((-0.35, 0.85, 0)), 0.0)
SC2_I4 = (LAB + Vector((0.3, 1.0, 0)), 0.45)
SC2_J1 = (LAB + Vector((0.55, 2.42, 0)), PI)
SC1_J1 = (LAB + Vector((-1.05, 1.95, 0)), PI - 0.55)
NEWS_W, NEWS_H = 0.5, 0.36
def p_read(a, k):
    turn_head(SC1, 0, 14, 0)
    c = bone_world(SC1, "Spine2") + a["fwd"] * 0.36 + a["up"] * 0.06
    GR["news"] = c
    for side, sg in (("Left", 1), ("Right", -1)):
        e = c + a["left"] * sg * (NEWS_W / 2) + a["up"] * 0.05
        place_hand(SC1, side, e + a["left"] * sg * 0.015 + a["fwd"] * 0.012, a["up"] * 0.7 + a["fwd"] * 0.3 - a["left"] * sg * 0.3, -a["left"] * sg, a["left"] * sg - a["up"] * 0.8, 0)
        curl(SC1, side, 50 + 6 * k, 30)
p_place(SC1, *SC1_I4); READ0 = from_base(SC1, P_STAND["sci1"], lambda a: p_read(a, 0)); NEWS_C = GR["news"].copy(); READ1 = from_base(SC1, P_STAND["sci1"], lambda a: p_read(a, 1))
def p_lean_look(a):
    bend(SC2, 8); turn_head(SC2, 28, 18, 0)
    hips = bone_world(SC2, "Hips")
    for side, sg in (("Left", 1), ("Right", -1)):
        place_hand(SC2, side, hips - a["fwd"] * 0.2 + a["left"] * sg * 0.06, -a["up"] * 0.5 - a["fwd"] * 0.5, -a["fwd"], a["left"] * sg - a["fwd"] * 0.6, 30, 20)
p_place(SC2, *SC2_I4); LEANLOOK = from_base(SC2, P_STAND["sci2"], p_lean_look)
# J1: graph on the whiteboard (board front face y = LAB.y + 2.885)
BOARD_Y = LAB.y + 2.885 - 0.002
GRAPH_O = LAB + Vector((-0.35, 0, 1.12)); GRAPH_W, GRAPH_H = 1.05, 0.75
def dk_curve(u):
    """Dunning-Kruger: quick peak, deep valley, slow rise. u in 0..1 -> (x, y) in graph units 0..1"""
    x = u
    y = 0.92 * math.exp(-((x - 0.13) / 0.075) ** 2) + 0.12 + 0.7 * smooth((x - 0.35) / 0.65) - 0.1 * math.exp(-((x - 0.33) / 0.08) ** 2)
    return x, min(y, 1.0)
def board_pt(x, y): return Vector((GRAPH_O.x + x * GRAPH_W, BOARD_Y, GRAPH_O.z + y * GRAPH_H))
def draw_point(t):
    """marker tip position on the board at time t (axes first, then the curve, then the labels)"""
    if t < 33.15: return board_pt(0, 1.0) + Vector((0, 0, 0.0)), 0
    if t < 33.45:
        u = (t - 33.15) / 0.3
        return (board_pt(0, 1.0 - 2 * u) if u < 0.5 else board_pt((u - 0.5) * 2, 0)), 0
    if t < 34.3:
        u = (t - 33.45) / 0.85; x, y = dk_curve(u); return board_pt(x, y), 1
    if t < 34.65:
        u = (t - 34.3) / 0.35; return board_pt(0.22 + 0.3 * u, 1.04 + 0.01 * math.sin(u * 20)), 2
    u = min(1.0, (t - 34.65) / 0.35); return board_pt(0.02 + 0.2 * u, -0.1 + 0.01 * math.sin(u * 20)), 3
def p_write_board(a, tip):
    turn_head(SC2, 0, 0, 0)
    pen_dir = (-Vector((0, 1, 0)) * 0.85 + a["up"] * -0.3 + Vector((0.2, 0, 0))).normalized()   # marker axis tip -> back (toward him)
    grip = tip + pen_dir * 0.085
    place_hand(SC2, "Right", grip, Vector((0, 1, 0)) * 0.7 + a["up"] * 0.5 - Vector((0.3, 0, 0)), Vector((-0.8, 0, -0.3)), Vector((0.8, 0, -0.6)), 0)
    curl(SC2, "Right", 55, 40)
    hips = bone_world(SC2, "Hips")
    place_hand(SC2, "Left", hips + a["left"] * 0.21 + a["fwd"] * 0.05, -a["up"] * 0.8 + a["fwd"] * 0.2, -a["left"], a["left"] - a["fwd"] * 0.4, 25, 15)
    GR["marker"] = (tip, pen_dir)
def board_pose(t):
    p_place(SC2, *SC2_J1); tip, stage = draw_point(t)
    return from_base(SC2, P_STAND["sci2"], lambda a: p_write_board(a, tip)), GR["marker"]
def p_point_board(a):
    turn_head(SC1, -10, -4, 0)
    sh = bone_world(SC1, "RightArm")
    tgt = board_pt(0.15, 1.0)
    d = (tgt - sh).normalized()
    aim_bone(SC1, "RightArm", d + Vector((0, 0, -0.25))); aim_bone(SC1, "RightForeArm", d); aim_bone(SC1, "RightHand", d)
    set_palm(SC1, "Right", -a["up"]); point_finger(SC1, "Right", 85)
    hips = bone_world(SC1, "Hips")
    place_hand(SC1, "Left", hips + a["left"] * 0.21 + a["fwd"] * 0.05, -a["up"] * 0.8 + a["fwd"] * 0.2, -a["left"], a["left"] - a["fwd"] * 0.4, 25, 15)
p_place(SC1, *SC1_J1); POINTB = from_base(SC1, P_STAND["sci1"], p_point_board)

# viewer on the couch
VW_POS = (COUCH + Vector((0.0, 1.24, -0.41)), 0.0)
def p_sit(ch, a):
    bend(ch, -9)
    hips = bone_world(ch, "Hips")
    for side, sg in (("Left", 1), ("Right", -1)):
        hj = bone_world(ch, side + "UpLeg")
        knee = hj + a["fwd"] * 0.44 + a["left"] * sg * 0.05 + Vector((0, 0, 0.03))
        foot = Vector((knee.x, knee.y, 0.085)) + a["fwd"] * 0.08
        ik_leg(ch, side, foot, a["fwd"] + a["left"] * sg * 0.1)
        aim_bone(ch, side + "Foot", a["fwd"] * 0.55 - a["up"] * 0.8)
p_place(VW, *VW_POS)
def phone_pt(a, ch):
    return bone_world(ch, "Spine2") + a["fwd"] * 0.34 - a["up"] * 0.14 - a["left"] * 0.04
def p_viewer(a, scroll=0.0, tap=0.0, lean=0.0):
    p_sit(VW, a)
    bend(VW, 6 * lean)
    turn_head(VW, 0, 26 - 10 * lean, 0)
    ph = phone_pt(a, VW) + a["fwd"] * 0.05 * lean
    hd = head_pt(VW); sn = (hd - ph).normalized()          # screen normal toward his face
    GR["phone"] = (ph, sn)
    # right hand cradles the phone from behind: palm on the back, fingers up its side
    pr = ph - sn * 0.022 - a["left"] * 0.01
    place_hand(VW, "Right", pr, a["up"] * 0.8 + a["left"] * 0.35, sn, -a["left"] - a["up"] * 0.7, 0)
    curl(VW, "Right", 42, 25 + 25 * scroll)
    if tap > 0:
        scr = ph + sn * 0.006 + Vector((0, 0, 0.025))
        tip_tgt = scr + sn * 0.07 * (1 - tap)
        tgt = tip_tgt + sn * 0.05 - a["up"] * 0.07 + a["left"] * 0.05
        for i in range(4):
            place_hand(VW, "Left", tgt, a["up"] * 0.5 - sn * 0.6 - a["left"] * 0.3, -a["up"] * 0.3 - a["left"] * 0.4 - sn * 0.4, a["left"] - a["up"] * 0.6, 0)
            point_finger(VW, "Left", 85)
            err = tip_tgt - finger_tip(VW, "Left"); tgt = tgt + err
            if err.length < 0.003: break
    else:
        knee = bone_world(VW, "LeftLeg")
        place_hand(VW, "Left", knee - a["fwd"] * 0.12 + Vector((0, 0, 0.07)), a["fwd"] * 0.8 - a["up"] * 0.2, -a["up"], a["left"] - a["up"] * 0.4, 22, 15)
SIT_SCROLL0 = from_base(VW, P_STAND["viewer"], lambda a: p_viewer(a, 0)); PHONE_K = GR["phone"]
SIT_SCROLL1 = from_base(VW, P_STAND["viewer"], lambda a: p_viewer(a, 1))
SIT_LEAN = from_base(VW, P_STAND["viewer"], lambda a: p_viewer(a, 0, 0, 1)); PHONE_LEAN = GR["phone"]
TAP_POSES = [from_base(VW, P_STAND["viewer"], lambda a, k=k: p_viewer(a, 0, k / 4, 1)) for k in range(1, 5)]
PHONE_TAP = GR["phone"]

# ================= per-frame state functions =================
def blendlist(poses, x):
    x = max(0.0, min(len(poses) - 1 - 1e-6, x)); i = int(x); return blend(poses[i], poses[i + 1], x - i)

def W_state(f):
    """returns pose, loc, rz, visible, extras"""
    n, a, b = shot_at(f); t = T(f)
    ex = dict(juice=1.0, goofy=False, cross=0.0, eye=1.0, headless=False, face={}, props={})
    if n == "A":
        k = 0.5 + 0.5 * math.sin(t * 2 * math.pi * 1.6)
        p = breath(W, blend(MUG_A, MUG_B, k), t, 1.5)
        ex.update(goofy=True, cross=1.0, face=dict(smirk=0.4))
        return p, *W_A, True, ex
    if n == "B":
        ex["juice"] = seg(t, 2.6, 3.4)
        if t < 3.2:
            sq = 0.5 + 0.5 * math.sin((t - 2.2) * 2 * math.pi * 3.0)
            p = blend(SQ0, SQ1, sq)
            ex["face"] = dict(jaw=0.25, smile=0.3)
            if t > 3.05: p = blend(p, rub_pose(t, lambda: w_place(W_B)), seg(t, 3.05, 3.25))
        else:
            p = rub_pose(t, lambda: w_place(W_B)); ex["face"] = dict(smile=0.7)
        return p, *W_B, True, ex
    if n == "C2":
        d = (t - 5.8) * FPS * W_SPEED + 0.6
        p = walk_pose(W_CYC, W_N, d, W_STRIDE)
        loc = C2_PATH[0] + C2_PATH[1] * d; loc.z = 0.12
        ex["juice"] = 0.0; ex["face"] = dict(smile=0.4)
        return p, loc, PI / 2, True, ex
    if n == "C3":
        p, br = write_pose(t); ex["juice"] = 0.0; ex["props"]["brush"] = br; ex["face"] = dict(smirk=0.5)
        return p, *W_C3, True, ex
    if n == "D":
        w_place(W_D)
        p = blend(HOLDP0, HOLDP1, seg(t, 9.75, 10.1))
        ex["juice"] = 0.0; ex["face"] = dict(smile=0.3 + 0.5 * seg(t, 10.2, 10.5), oh=0.0)
        return breath(W, p, t, 0.6), *W_D, True, ex
    if n in ("E1", "E3"):
        w_place(W_E); ex["juice"] = 0.0
        if n == "E1":
            p = breath(W, THINK, t, 1.0); ex["face"] = dict(smirk=0.6 + 0.4 * seg(t, 12.4, 12.8))
        else:
            k = 0.5 + 0.5 * math.sin((t - 14.0) * 2 * math.pi * 3.0)
            p = blend(EXC0, EXC1, k); ex["face"] = dict(smile=1.0, jaw=0.35)
        return p, *W_E, True, ex
    if n == "E2":
        d = (t - 12.95) * FPS * W_SPEED
        p = walk_pose(W_CYC, W_N, d, W_STRIDE)
        loc = DREAM + Vector((-1.6 + d, 0.0, 0.0))
        ex.update(juice=0.0, headless=True)
        return p, loc, PI / 2, True, ex
    if n in ("F1", "F2", "F3", "G1", "G2"):
        w_place(W_F); ex["juice"] = 1.0
        if n == "F1":
            ex["juice"] = seg(t, 14.9, 15.8)
            p = rub_pose(t, lambda: w_place(W_F)); ex["face"] = dict(smile=0.5)
            if t > 16.45: p = blend(p, SELFIE, seg(t, 16.45, 16.75))
        elif n == "F2":
            p = blend(rub_pose(t, lambda: w_place(W_F)), SELFIE, seg(t, 16.55, 16.85)) if t < 16.85 else breath(W, SELFIE, t, 0.6)
            ex["face"] = dict(smile=0.9)
        elif n == "F3":
            if t < 18.9: p = breath(W, SELFIE, t, 0.6); ex["face"] = dict(smile=1.0)
            elif t < 19.25: p = blend(SELFIE, LOWCAM, seg(t, 18.9, 19.25)); ex["face"] = dict(smile=0.6)
            elif t < 19.6: p = blend(LOWCAM, LOOKPHOTO, seg(t, 19.3, 19.6)); ex["face"] = dict(smile=0.4)
            else: p = breath(W, LOOKPHOTO, t, 0.6); ex["face"] = dict(oh=0.4)
        elif n == "G1":
            p = breath(W, LOOKPHOTO, t, 0.6); ex["face"] = dict(oh=0.5 + 0.4 * seg(t, 21.2, 21.8))
        else:
            if t < 22.6: p = blend(LOOKPHOTO, PUMP0, seg(t, 21.95, 22.25)); ex["face"] = dict(oh=0.9, jaw=0.4)
            else:
                k = 0.5 + 0.5 * math.sin((t - 22.6) * 2 * math.pi * 2.2 - math.pi / 2)
                p = blend(PUMP0, PUMP1, k); ex["face"] = dict(smile=1.0, jaw=0.5)
            ex["eye"] = 1.0 + 0.35 * seg(t, 21.95, 22.2)
        return p, *W_F, True, ex
    if n == "H1":
        d = (t - 23.55) * FPS * W_SPEED
        apply_pose(W, walk_pose(W_CYC, W_N, d, W_STRIDE)); w_place((W_H1_PATH[0] + W_H1_PATH[1] * d, PI))
        a_ = char_axes(W); gun_arm(a_, 0.03 * math.sin(d / W_STRIDE * 2 * math.pi)); p = capture(W)
        ex["face"] = dict(smile=0.8)
        return p, W_H1_PATH[0] + W_H1_PATH[1] * d, PI, True, ex
    if n == "H2":
        w_place(W_H2)
        if t < 25.3: p = breath(W, RECV0, t, 0.6)
        elif t < 25.55: p = blend(RECV0, RECV1, seg(t, 25.3, 25.5))
        else: p = blend(RECV1, CARRY, seg(t, 25.55, 25.85))
        ex["face"] = dict(smile=0.9)
        return p, *W_H2, True, ex
    if n == "H3":
        w_place(W_H3)
        ph = (t - 25.85) * 8 * 2.5
        p = blendlist(WAVE + [WAVE[0]], ph % 8) if t > 26.05 else blend(H_STAND, WAVE[0], seg(t, 25.85, 26.05))
        ex["face"] = dict(smile=1.0, jaw=0.15)
        return p, *W_H3, True, ex
    if n == "I2":
        ang = door_angle(t)
        if t < 28.62:
            w_place(W_I2a); p = from_base(W, W_STAND, lambda a_: p_open_door(a_, 0.0))
            return p, *W_I2a, True, ex
        if t < 28.85:
            w_place(W_I2a); p = from_base(W, W_STAND, lambda a_: p_open_door(a_, max(ang, -42.0)))
            return p, *W_I2a, True, ex
        u = seg(t, 28.85, 29.15)
        loc = W_I2a[0].lerp(W_I2b[0], u); rz = lerp(W_I2a[1], W_I2b[1], u)
        place(W, loc, rz)
        base = blend(from_base(W, W_STAND, lambda a_: p_open_door(a_, -42.0)), STUN, u)
        if 0.02 < u < 0.98:
            wp = walk_pose(W_CYC, W_N, u * 0.45 + W_STRIDE * 0.25, W_STRIDE)
            base = blend(base, wp, 0.55 * math.sin(u * math.pi))
        ex["face"] = dict(jaw=0.8 * u, oh=0.3 * u); ex["eye"] = 1.0 + 0.25 * u
        return base, loc, rz, True, ex
    if n == "I3":
        w_place(W_I3); p = blend(CUFF0, CUFF1, seg(t, 29.9, 30.3)); ex["face"] = dict(jaw=0.5, oh=0.4); ex["eye"] = 1.15
        return p, *W_I3, True, ex
    if n == "J2":
        w_place(W_J2)
        k = 0.5 + 0.5 * math.cos((t - 35.6) * 2 * math.pi * 2.5) if t > 35.6 else 1.0
        p = blend(blend(W_STAND, TAP1, seg(t, 35.1, 35.45)), blend(TAP0, TAP1, k), seg(t, 35.45, 35.6))
        ex["face"] = dict(smirk=1.0, smile=0.5)
        return p, *W_J2, True, ex
    return W_STAND, PARK, 0.0, False, ex

def simple_state(ch, f):
    """everyone else"""
    n, a, b = shot_at(f); t = T(f); nm = ch["name"]; ex = dict(face={}, props={})
    if nm == "teller1" and n in ("H1", "H3"):
        p_place(TL1, *TL1_POS)
        p = TL1_IDLE if n == "H1" and t < 24.3 else blend(TL1_IDLE, TL1_UP, seg(t, 24.3, 24.55)) if n == "H1" else TL1_UP
        return breath(TL1, p, t, 0.8, 1.3), *TL1_POS, True, ex
    if nm == "teller2" and n == "H2":
        p_place(TL2, *TL2_POS); p = from_base(TL2, P_STAND["teller2"], lambda a_: p_teller2(a_, t))
        return p, *TL2_POS, True, ex
    if nm == "cop1" and n == "I2":
        p_place(CP1, *CP1_KNOCK)
        if t < 28.58:
            k = 0.5 + 0.5 * math.cos((t - 28.2) * 2 * math.pi * 4.0); p = blend(KNOCK0, KNOCK1, 1 - k if t > 28.22 else 1.0)
        else: p = blend(KNOCK1, P_STAND["cop1"], seg(t, 28.6, 28.9))
        return breath(CP1, p, t, 0.6), *CP1_KNOCK, True, ex
    if nm == "cop2" and n == "I2":
        p_place(CP2, *CP2_I2); return breath(CP2, CP2_BELT, t, 0.8, 0.7), *CP2_I2, True, ex
    if nm == "cop1" and n == "I3":
        p_place(CP1, *CP1_I3); return blend(CUFFING0, CUFFING1, seg(t, 29.5, 29.62)), *CP1_I3, True, ex
    if nm == "cop2" and n == "I3":
        p_place(CP2, *CP2_I3); return breath(CP2, HOLDARM, t, 0.5), *CP2_I3, True, ex
    if nm == "sci1" and n == "I4":
        p_place(SC1, *SC1_I4); return blend(READ0, READ1, 0.5 + 0.5 * math.sin(t * 3)), *SC1_I4, True, ex
    if nm == "sci2" and n == "I4":
        p_place(SC2, *SC2_I4); return breath(SC2, LEANLOOK, t, 0.8), *SC2_I4, True, ex
    if nm == "sci2" and n == "J1":
        p, mk = board_pose(t); ex["props"]["marker"] = mk; return p, *SC2_J1, True, ex
    if nm == "sci1" and n == "J1":
        p_place(SC1, *SC1_J1); return breath(SC1, POINTB, t, 0.8), *SC1_J1, True, ex
    if nm == "viewer" and n in ("K1", "K2", "K3"):
        p_place(VW, *VW_POS)
        if n == "K1":
            sc_ = 0.5 + 0.5 * math.sin(t * 2 * math.pi * 1.4); p = blend(SIT_SCROLL0, SIT_SCROLL1, sc_); ex["face"] = dict(smirk=1.0)
        elif n == "K2":
            p = blend(SIT_SCROLL0, SIT_LEAN, seg(t, 40.5, 40.9)); ex["face"] = dict(smirk=1.0 - seg(t, 40.4, 40.7), jaw=0.7 * seg(t, 40.45, 40.75), oh=0.3 * seg(t, 40.45, 40.75))
        else:
            k = seg(t, 42.05, 42.4) * 4 if t < 42.6 else 4 - 4 * seg(t, 42.6, 42.95)
            p = blendlist([SIT_LEAN] + TAP_POSES, k)
            ex["face"] = dict(smile=0.6 * seg(t, 42.5, 42.9), jaw=0.4 * (1 - seg(t, 42.4, 42.8)))
        return breath(VW, p, t, 0.7), *VW_POS, True, ex
    return P_STAND[nm], PARK + Vector((len(nm), 0, 0)), 0.0, False, ex
