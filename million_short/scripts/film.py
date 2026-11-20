"""Animation of the whole short. Builds the scene, keys characters/props/camera per scene.
Usage: python3 scripts/film.py -- <tag> <start> <end> <w> <h> <samples> [scenes]"""
import sys, os, math, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import scene as SC, set_build as SB
from rig import upd, anim_curves, obj_matrix_at
from mathutils import Vector, Quaternion, Matrix

FPS = 30
def F(t): return int(round(t * FPS)) + 1          # seconds -> frame (frame 1 = t 0)
def ease(t, k='io'):
    t = max(0.0, min(1.0, t))
    if k == 'in': return t * t * t
    if k == 'out': return 1 - (1 - t) ** 3
    if k == 'lin': return t
    return t * t * (3 - 2 * t)
def lerp(a, b, t): return Vector(a).lerp(Vector(b), t)

# ------------------------------------------------------------------ camera
class Cam:
    def __init__(self):
        self.cam = bpy.context.scene.camera
        self.cam.rotation_mode = 'QUATERNION'
        self.cam.data.sensor_fit = 'VERTICAL'; self.cam.data.sensor_height = 24
        self.cam.data.clip_start = 0.05; self.cam.data.clip_end = 3000
        self.keys = {}
    def put(self, f, loc, tgt, lens, roll=0.0):
        d = Vector(tgt) - Vector(loc)
        q = d.to_track_quat('-Z', 'Y') @ Quaternion((0, 0, 1), roll)
        self.keys[f] = (Vector(loc), q, lens, Vector(tgt))
    def move(self, f0, f1, loc0, loc1, tgt0, tgt1, lens0, lens1, k='io', path=None, roll=(0, 0)):
        for f in range(f0, f1 + 1):
            t = ease((f - f0) / max(1, f1 - f0), k)
            loc = path(t) if path else lerp(loc0, loc1, t)
            self.put(f, loc, lerp(tgt0, tgt1, t), lens0 + (lens1 - lens0) * t, roll[0] + (roll[1] - roll[0]) * t)
    def orbit(self, f0, f1, c, r, h0, h1, a0, a1, tgt, lens, k='io'):
        def path(t):
            a = math.radians(a0 + (a1 - a0) * t)
            return Vector((c[0] + r * math.cos(a), c[1] + r * math.sin(a), h0 + (h1 - h0) * t))
        self.move(f0, f1, None, None, tgt, tgt, lens, lens, k, path)
    def bake(self):
        c = self.cam; prev = None
        for f in sorted(self.keys):
            loc, q, lens, _ = self.keys[f]
            if prev is not None and prev.dot(q) < 0: q = -q
            prev = q
            c.location = loc; c.rotation_quaternion = q; c.data.lens = lens
            c.keyframe_insert("location", frame=f); c.keyframe_insert("rotation_quaternion", frame=f)
            c.data.keyframe_insert("lens", frame=f)
        for fc in anim_curves(c) + anim_curves(c.data):
            for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'

def _unused_anim_curves(idb):
    ad = idb.animation_data
    if not ad or not ad.action: return []
    act = ad.action
    try:
        return list(act.fcurves)
    except AttributeError:
        out = []
        for layer in act.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    out += list(cb.fcurves)
        return out

# ------------------------------------------------------------------ visibility
def char_objects(ch):
    objs = []
    for o in bpy.data.objects:
        p = o
        while p is not None:
            if p == ch.root or p == ch.arm: objs.append(o); break
            p = p.parent
    return objs

def key_visible(objs, f, vis):
    for o in objs:
        o.hide_render = not vis; o.keyframe_insert("hide_render", frame=f)

# ------------------------------------------------------------------ pose helpers
def char_axes(ch):
    R = ch.root.matrix_world.to_quaternion()
    fwd = R @ Vector((0, -1, 0)); left = R @ Vector((1, 0, 0))
    return fwd.normalized(), left.normalized()

def hand_on_hip(ch, s, f, curl=0.35):
    r = ch.rig; fwd, left = char_axes(ch)
    lat = left if s == "Left" else -left
    hip = r.wpos(s + "UpLeg")
    c = Vector((ch.root.location.x, ch.root.location.y, hip.z))
    wrist = c + lat * 0.205 + fwd * 0.015 + Vector((0, 0, 0.115))
    fingers = (fwd * 0.55 - lat * 0.25 + Vector((0, 0, -0.8))).normalized()
    elbow = c + lat * 0.55 - fwd * 0.25 + Vector((0, 0, 0.25))
    r.key_hand(s, f, wrist, fwd=fingers, palm=-lat, elbow=elbow)
    r.key_fingers(s, f, curl=curl, thumb=0.1)

def hands_on_counter(ch, f, edge_x, y, z=0.95, dy=0.16):
    r = ch.rig
    for s, sg in (("Left", -1), ("Right", 1)):
        wrist = Vector((edge_x, y + sg * dy, z))
        r.key_hand(s, f, wrist, fwd=(-1, 0, -0.25), palm=(0, 0, -1), elbow=wrist + Vector((0.4, sg * dy * 1.5, -0.3)))
        r.key_fingers(s, f, curl=0.15)

def lean(ch, f, fwd_deg=0.0, side_deg=0.0, twist_deg=0.0, head=(0, 0, 0)):
    """Spine lean in character-local axes (rest frame: facing -Y, left +X)."""
    r = ch.rig
    for n, w in (("Spine", 0.3), ("Spine1", 0.35), ("Spine2", 0.35)):
        r.key_bone_world_rot(n, f, [((1, 0, 0), math.radians(fwd_deg * w)), ((0, 1, 0), math.radians(side_deg * w)),
                                    ((0, 0, 1), math.radians(twist_deg * w))])
    r.key_bone_world_rot("Head", f, [((1, 0, 0), math.radians(head[0])), ((0, 0, 1), math.radians(head[1])), ((0, 1, 0), math.radians(head[2]))])

def place(ch, x, y, yaw_deg, f=None):
    ch.root.location = (x, y, 0); ch.root.rotation_euler = (0, 0, math.radians(yaw_deg))
    if f is not None:
        ch.root.keyframe_insert("location", frame=f); ch.root.keyframe_insert("rotation_euler", frame=f)

def bake_follow(obj, ch, bone, f0, f1, offset):
    """Key obj each frame f0..f1 so it rides rigidly on a bone (offset in bone space)."""
    pb = ch.bones[bone]
    for f in range(f0, f1 + 1):
        bpy.context.scene.frame_set(f)
        M = ch.arm.matrix_world @ pb.matrix @ offset
        obj.matrix_world = M
        obj.keyframe_insert("location", frame=f); obj.keyframe_insert("rotation_quaternion", frame=f)

# ------------------------------------------------------------------ scenes
def scene_A(S, cam, P):
    a, c, cart, bill = S.alice, S.cashier, S.cart, S.bill
    f0, f1 = 1, F(4.89)
    # layout at the register
    cart.location = (7.05, 2.25, 0); cart.rotation_euler = (0, 0, 0)
    cart.keyframe_insert("location", frame=f0); cart.keyframe_insert("rotation_euler", frame=f0)
    place(a, 7.22, 0.95, 90, f0)
    place(c, 8.85, 0.90, -90, f0)
    upd()
    ra = a.rig; rc = c.rig
    ra.set_influence("arms", 1.0, f0)
    # left hand on hip throughout
    for f in (f0, f1):
        hand_on_hip(a, "Left", f)
    # bill slap with right hand: raised (f1..12) -> down (20) -> hold -> to hip (60)
    slap = F(0.62)
    bill_rest = Vector((7.71, 0.76, 0.9 + 0.0004))
    k = SC.knuckle_len(ra, "Right")
    palm_down = Vector((0, 0, -1)); fingers = Vector((1, 0, 0))
    wrist_slap = bill_rest - fingers * (0.55 * k) + Vector((0, 0, 0.042))
    elbow_d = Vector((7.15, 0.45, 1.0))
    ra.key_hand("Right", f0, Vector((7.50, 0.70, 1.42)), fwd=(0.6, 0, 0.25), palm=(0.15, 0, -1), elbow=Vector((7.25, 0.45, 1.2)))
    ra.key_hand("Right", slap - 9, Vector((7.53, 0.71, 1.50)), fwd=(0.5, 0, 0.45), palm=(0.3, 0, -1), elbow=Vector((7.2, 0.45, 1.25)))
    ra.key_hand("Right", slap - 2, wrist_slap + Vector((0, 0, 0.07)), fwd=fingers, palm=palm_down, elbow=elbow_d)
    ra.key_hand("Right", slap, wrist_slap, fwd=fingers, palm=palm_down, elbow=elbow_d)
    ra.key_hand("Right", slap + 16, wrist_slap, fwd=fingers, palm=palm_down, elbow=elbow_d)
    ra.key_hand("Right", slap + 22, wrist_slap + Vector((-0.06, -0.02, 0.10)), fwd=(1, 0, -0.3), palm=palm_down, elbow=elbow_d)
    for f in (f0, slap - 9):
        ra.key_fingers("Right", f, curl=0.12, thumb=0.35)
    ra.key_fingers("Right", slap, curl=0.0, thumb=0.1)
    ra.key_fingers("Right", slap + 16, curl=0.0, thumb=0.1)
    hand_on_hip(a, "Right", slap + 34)
    hand_on_hip(a, "Right", f1)
    # body: lean in to slap, settle back, slight sassy head tilt
    lean(a, f0, 2, 0, 0, (0, 0, 0))
    lean(a, slap - 9, -3, 0, -6, (-4, 0, 0))
    lean(a, slap, 14, 0, 4, (6, 0, 0))
    lean(a, slap + 16, 12, 0, 3, (4, 0, 0))
    lean(a, slap + 34, 0, -2, 0, (0, 0, 7))
    lean(a, f1, 1, -2, 0, (0, 0, 7))
    # cashier: hands on counter, recoils at the slap
    rc.set_influence("arms", 1.0, f0)
    hands_on_counter(c, f0, 8.37, 0.90)
    hands_on_counter(c, f1, 8.37, 0.90)
    lean(c, f0, 3, 0, 0, (0, 0, 0)); lean(c, slap, 3, 0, 0, (0, 0, 0))
    lean(c, slap + 5, -6, 0, 0, (-8, 0, 0)); lean(c, slap + 30, -2, 0, 0, (4, 0, 0))
    lean(c, f1, 0, 0, 0, (6, 0, 0))
    # bill: rides the palm until the slap, then lies flat on the counter
    bill.rotation_mode = 'QUATERNION'
    bill.location = bill_rest; bill.rotation_quaternion = Quaternion((0, 0, 1), math.radians(2))
    bill.keyframe_insert("location", frame=slap); bill.keyframe_insert("rotation_quaternion", frame=slap)
    bill.keyframe_insert("location", frame=f1); bill.keyframe_insert("rotation_quaternion", frame=f1)
    bpy.context.scene.frame_set(slap); upd()
    H = ch_bone_world(a, "RightHand")
    off = H.inverted() @ bill.matrix_world
    bake_follow(bill, a, "RightHand", f0, slap - 1, off)
    P["slap"] = slap
    # ---------------- cameras
    # A1 0.0-1.2: flying fast down the lane (over the belt) straight at Alice
    e1 = F(1.2) - 1
    cam.move(f0, e1, (8.05, 5.3, 1.62), (7.98, 2.15, 1.30), (7.45, 0.85, 1.05), (7.50, 0.85, 1.02), 26, 30, 'out')
    # A2 1.2-2.6: fast orbit around her and the overloaded cart
    s2, e2 = e1 + 1, F(2.6) - 1
    cam.orbit(s2, e2, (7.15, 1.55), 2.2, 2.0, 1.72, 68, 165, (7.15, 1.50, 1.05), 21, 'io')
    # A3 2.6-4.9: fast push-in to the bill on the counter
    s3, e3 = e2 + 1, F(4.89)
    cam.move(s3, e3, (7.05, 0.05, 1.50), (7.60, 0.64, 1.03), (7.70, 0.78, 0.92), (7.71, 0.76, 0.90), 26, 36, 'out')
    return e3

def ch_bone_world(ch, n):
    return ch.arm.matrix_world @ ch.bones[n].matrix

import walk as WK
SCN = {}     # scene name -> (f0, f1)
def scn(name, t0, t1):
    SCN[name] = (F(t0) if t0 > 0 else 1, F(t1) - 1)
    return SCN[name]

def ground_z(S, x, y, top=0.6):
    sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
    p = Vector((x, y, top))
    skip = getattr(S, "dynamic", set())
    for _ in range(8):
        hit, loc, n, i, ob, m = sc.ray_cast(dg, p, Vector((0, 0, -1)), distance=5)
        if not hit: return 0.0
        if ob.hide_render or ob.name in skip or n.z < 0.7 or ob.name.startswith(("Slide", "DoorMat")):
            p = loc - Vector((0, 0, 0.001)); continue
        return loc.z
    return 0.0

def root_M(pos, yaw_deg):
    return Matrix.Translation(Vector(pos)) @ Matrix.Rotation(math.radians(yaw_deg), 4, 'Z')

def swing_arms(ch, f, M, ph, amp=0.17, curl=0.3):
    """Natural arm swing opposite to the legs (left leg forward at phase ~0.19)."""
    r = ch.rig; rp = r.restp
    k = math.cos(2 * math.pi * (ph - 0.19))
    for s_, sg in (("Left", 1), ("Right", -1)):
        fw = (-amp if s_ == "Left" else amp) * k          # +: forward (char -Y)
        sh = rp[s_ + "Arm"]; La = (rp[s_ + "ForeArm"] - sh).length + (rp[s_ + "Hand"] - rp[s_ + "ForeArm"]).length
        drop = math.sqrt(max(0.01, (La * 0.93) ** 2 - fw ** 2))
        w_local = Vector((sh.x + sg * 0.10, sh.y - fw, sh.z - drop))
        e_local = Vector((sh.x + sg * 0.12, sh.y + 0.35, sh.z - 0.32))
        fingers = (M.to_3x3() @ Vector((0, -0.25 - fw * 1.5, -1))).normalized()
        palm = M.to_3x3() @ Vector((-sg, 0.1, 0))
        r.key_hand(s_, f, M @ w_local, fwd=fingers, palm=palm, elbow=M @ e_local)
    if f % 6 == 0:
        for s_ in ("Left", "Right"): r.key_fingers(s_, f, curl=curl, thumb=0.25)

def abduct_legs(ch, f, deg):
    r = ch.rig
    for s_, sg in (("LeftUpLeg", -1), ("RightUpLeg", 1)):
        pb = ch.bones[s_]; R = r.rest_world[s_].to_quaternion()
        qd = R.inverted() @ Quaternion((0, 1, 0), math.radians(sg * deg)) @ R
        pb.rotation_quaternion = qd @ pb.rotation_quaternion
        pb.keyframe_insert("rotation_quaternion", frame=f)

def walk_path(S, ch, table, f0, f1, pts, speed, phase0=0.0, cadence=None, arms="swing", lift=0.0, end_idle=True, abduct=3.0):
    """Walk along pts from f0 to f1 (distance = speed * time). Keys root + walk bones each frame.
    arms: 'swing' (IK swing), False (leave arms to caller)."""
    L = WK.path_len(pts); stride = ch.stride
    if arms == "swing": ch.rig.set_influence("arms", 1.0, f0)
    for f in range(f0, f1 + 1):
        d = min(L, speed * (f - f0) / FPS)
        pos, yaw = WK.path_point(pts, d)
        pos = Vector((pos.x, pos.y, ground_z(S, pos.x, pos.y)))
        ch.root.location = (pos.x, pos.y, pos.z + lift); ch.root.rotation_euler = (0, 0, math.radians(yaw))
        ch.root.keyframe_insert("location", frame=f); ch.root.keyframe_insert("rotation_euler", frame=f)
        ph = phase0 + d / stride
        pose = WK.sample(table, ph)
        bones = [b for b in pose if "Arm" not in b and "Hand" not in b and "Shoulder" not in b]
        WK.key_pose(ch, f, pose, bones)
        if abduct: abduct_legs(ch, f, abduct)
        if arms == "swing":
            swing_arms(ch, f, root_M((pos.x, pos.y, pos.z + lift), yaw), ph)
    return phase0 + L / stride

def idle(ch, f, legs_only=False):
    for b in WK.ORDER:
        if b not in ch.bones: continue
        if legs_only and not ("Leg" in b or "Foot" in b or "Toe" in b or b == "Hips"): continue
        pb = ch.bones[b]; pb.rotation_quaternion = (1, 0, 0, 0); pb.keyframe_insert("rotation_quaternion", frame=f)
        if b == "Hips": pb.location = (0, 0, 0); pb.keyframe_insert("location", frame=f)

def key_root(ch, f, x, y, yaw, z=0.0):
    ch.root.location = (x, y, z); ch.root.rotation_euler = (0, 0, math.radians(yaw))
    ch.root.keyframe_insert("location", frame=f); ch.root.keyframe_insert("rotation_euler", frame=f)
    bpy.context.scene.frame_set(f)

def arms_down(ch, f, curl=0.3):
    r = ch.rig; fwd, left = char_axes(ch)
    for s in ("Left", "Right"):
        lat = left if s == "Left" else -left
        sh = r.wpos(s + "Arm")
        c = Vector((ch.root.location.x, ch.root.location.y, 0))
        hipz = r.wpos(s + "UpLeg").z
        wrist = c + lat * 0.20 + fwd * 0.03 + Vector((0, 0, hipz - 0.03))
        r.key_hand(s, f, wrist, fwd=(Vector((0, 0, -1)) + fwd * 0.12).normalized(), palm=-lat,
                   elbow=wrist + Vector((0, 0, 0.3)) - fwd * 0.3 + lat * 0.05)
        r.key_fingers(s, f, curl=curl, thumb=0.2)

# ---------- pinch (bill between thumb and index) ----------
def pinch_curl(r, s, f):
    r.key_fingers(s, f, per={"Index": 0.32, "Middle": 0.75, "Ring": 0.85, "Pinky": 0.9, "Thumb": 0.55})

def bill_offset_pinch(ch, s):
    """Bill pose in hand-bone space (built in world space so rig scale is handled):
    one short edge between thumb and index tips, bill extends along the fingers."""
    r = ch.rig; saved = {}
    for f_ in ("Index", "Middle", "Ring", "Pinky", "Thumb"):
        for i in (1, 2, 3):
            n = s + "Hand" + f_ + str(i)
            if n in ch.bones: saved[n] = ch.bones[n].rotation_quaternion.copy()
    cfg = {"Index": 0.32, "Middle": 0.75, "Ring": 0.85, "Pinky": 0.9, "Thumb": 0.55}
    for n in saved:
        f_ = [k for k in cfg if k in n][0]; i = int(n[-1]); ax, sg = r.curl[n]
        ang = cfg[f_] * (math.radians(75) if i == 1 else math.radians(85) if i == 2 else math.radians(60))
        if f_ == "Thumb": ang = cfg[f_] * math.radians(35)
        ch.bones[n].rotation_quaternion = Quaternion(ax, sg * ang)
    upd()
    def tip(f_):
        h3 = r.wpos(s + "Hand" + f_ + "3"); h2 = r.wpos(s + "Hand" + f_ + "2")
        return h3 + (h3 - h2) * 0.85
    tip_i = tip("Index"); tip_t = tip("Thumb")
    H = ch_bone_world(ch, s + "Hand"); Rh = H.to_quaternion()
    xb = (Rh @ Vector((0, 1, 0))).normalized()
    zb = (Rh @ r.palm_local[s]); zb = (zb - xb * zb.dot(xb)).normalized()
    yb = zb.cross(xb)
    B = Matrix((xb, yb, zb)).transposed().to_4x4()
    B.translation = (tip_i + tip_t) / 2 + xb * (SB.BILL_W / 2 - 0.012)
    off = H.inverted() @ B
    for n, q in saved.items(): ch.bones[n].rotation_quaternion = q
    upd()
    return off

def phone_offset(ch, s, along=0.075, out=0.028):
    """Smartphone/handset lying in the palm, long axis along the fingers (world-built, scale safe)."""
    r = ch.rig; H = ch_bone_world(ch, s + "Hand"); Rh = H.to_quaternion()
    xb = (Rh @ Vector((0, 1, 0))).normalized(); zb = (Rh @ r.palm_local[s]); zb = (zb - xb * zb.dot(xb)).normalized()
    yb = zb.cross(xb)
    B = Matrix((yb, xb, -zb)).transposed().to_4x4()
    B.translation = H.translation + xb * along + zb * out
    return H.inverted() @ B

# ------------------------------------------------------------------ scene B
def scene_B(S, cam, P):
    a = S.alice; r = a.rig
    b0, b1 = scn("B1", 4.89, 7.5)
    cam.move(b0, b1, (210, -470, 300), (6, -40, 12), (5, -25, 0), (0, -6, 2.5), 30, 26, 'out')
    c0, c1 = scn("B2", 7.5, 9.2)
    d0, d1 = scn("B3", 9.2, 11.27)
    # Alice walks across the plaza to the doors and inside
    pts = [Vector((0.45, -5.9, 0.0)), Vector((0.0, -3.4, 0.0)), Vector((0.0, 0.6, 0.0)), Vector((0.5, 1.6, 0.0))]
    for p_ in pts: p_.z = ground_z(S, p_.x, p_.y)
    speed = 1.30
    walk_path(S, a, S.walk_alice, c0, d1, pts, speed, lift=0.008, abduct=5.0)
    lean(a, c0, 0, 0, 0, (0, 0, 0))
    # sliding doors open as she approaches
    d_door = (pts[0] - pts[1]).length + (pts[1].y - (-3.0))
    t_open = c0 + int(d_door / speed * FPS) - 12
    doors_anim(S, t_open, d1 + 5)
    P["door_open_t"] = (t_open - 1) / FPS
    # cameras: B2 fast pull-back in front of her (she walks toward camera), low
    def front(f, back, h):
        bpy.context.scene.frame_set(f)
        hp = a.root.location
        return Vector((hp.x - 0.4, hp.y + back, h))
    for f in range(c0, c1 + 1):
        t = ease((f - c0) / (c1 - c0), 'out')
        bpy.context.scene.frame_set(f)
        hp = a.root.location.copy()
        loc = Vector((hp.x - 0.9 + 0.3 * t, min(-2.8, hp.y + 2.1 - 0.5 * t), 1.2 + 0.25 * t))
        cam.put(f, loc, Vector((hp.x, hp.y, 1.25)), 30)
    # B3: follow her through the doors from behind (tracking)
    for f in range(d0, d1 + 1):
        t = ease((f - d0) / (d1 - d0), 'io')
        bpy.context.scene.frame_set(f)
        hp = a.root.location.copy()
        loc = Vector((hp.x + 0.35, hp.y - 2.3 + 0.5 * t, 1.55))
        cam.put(f, loc, Vector((hp.x, hp.y + 2.0, 1.15)), 24)
    key_visible([S.cart] + list(S.cart.children_recursive), d0, True)

def doors_anim(S, f_open, f_close):
    for d in S.set["doors"]:
        x0 = d["closed_x"]; side = 1 if x0 > 0 else -1
        for f, x in ((1, x0), (f_open, x0), (f_open + 12, x0 + side * 1.08), (f_close, x0 + side * 1.08), (f_close + 14, x0)):
            d.location.x = x; d.keyframe_insert("location", index=0, frame=f)

# ------------------------------------------------------------------ scene C (montage)
def carry(S, ch, item, f_pick, f_place, f_rel, pick_M, place_M, grips, curl=0.55, lift_h=0.25, rot_mid=None, ch_frame=False):
    """Two-hand carry. grips: list of (side, local_pos, fwd_local, palm_local) on the item.
    Item transform interpolates pick->place with an arc; with ch_frame the interpolation happens in the
    character's own (turning) frame so the item stays in front of her and never passes through her body."""
    r = ch.rig
    if ch_frame:
        def RM(f):
            M = obj_matrix_at(ch.root, f); return Matrix.Translation(M.translation) @ M.to_quaternion().to_matrix().to_4x4()
        Lp = RM(f_pick).inverted() @ pick_M; Lq = RM(f_place).inverted() @ place_M
    else:
        Lp, Lq = pick_M, place_M
    q0 = Lp.to_quaternion(); q1 = Lq.to_quaternion()
    if q0.dot(q1) < 0: q1 = -q1
    p0 = Lp.translation; p1 = Lq.translation
    item.rotation_mode = 'QUATERNION'
    for f in range(f_pick, f_place + 1):
        t = ease((f - f_pick) / max(1, f_place - f_pick), 'io')
        pos = p0.lerp(p1, t) + Vector((0, 0, lift_h * math.sin(math.pi * t)))
        q = q0.slerp(q1, t)
        M = Matrix.Translation(pos) @ q.to_matrix().to_4x4()
        if ch_frame:
            M = RM(f) @ M
            q = M.to_quaternion()
        set_world(item, M, f)
        for (s, lp, fl, pl) in grips:
            R = q.to_matrix()
            gp = M @ Vector(lp)
            r.key_hand(s, f, SC.grip_target(r, s, gp, R @ Vector(fl), R @ Vector(pl), radius=0.012), fwd=R @ Vector(fl), palm=R @ Vector(pl))
            r.key_fingers(s, f, curl=0.18, thumb=0.25)

def set_world(o, M, f):
    if o.parent is not None:
        M = o.parent.matrix_world.inverted() @ M
    o.location = M.translation; o.rotation_quaternion = M.to_quaternion()
    o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_quaternion", frame=f)

def reach(ch, s, f0, f1, wrist_from, wrist_to, fwd, palm, elbow=None):
    r = ch.rig
    for f, w in ((f0, wrist_from), (f1, wrist_to)):
        r.key_hand(s, f, w, fwd=fwd, palm=palm, elbow=elbow)

RISER_TOP = {"tv": 0.80, "mw": 0.80, "tp": 0.80}
C_SPOT = (4.2, 2.5)
def scene_C(S, cam, P):
    """Montage: from a waist-high riser in front of her, she lifts each item with both hands,
    turns 90 deg to the cart parked on her right and sets it in. Items stack TV -> microwave -> TP."""
    a = S.alice; r = a.rig; cart = S.cart
    shots = [scn("C1", 11.27, 12.43), scn("C2", 12.43, 13.6), scn("C3", 13.6, 15.17)]
    D = S.set["D"]
    R0 = SB.CART_RIM_Z + 0.01
    place_local = {"tv": Matrix.Translation((0.0, -0.155, R0 + 0.07)) @ Matrix.Rotation(-math.pi / 2, 4, 'X'),
                   "mw": Matrix.Translation((0.0, 0.14, R0 + 0.14)) @ Matrix.Rotation(math.pi / 2, 4, 'Z'),
                   "tp": Matrix.Translation((0.0, 0.16, R0 + 0.14 + 0.29))}
    pick_rot = {"tv": Matrix.Rotation(math.pi / 2, 4, 'Z') @ Matrix.Rotation(-math.pi / 2, 4, 'X'),
                "mw": Matrix.Rotation(math.pi, 4, 'Z'), "tp": Matrix.Rotation(math.pi / 2, 4, 'Z')}
    half_w = {"tv": 0.275, "mw": 0.25, "tp": 0.175}       # half width across her shoulders at pick
    reach = {"tv": 0.62, "mw": 0.40, "tp": 0.40}           # item centre ahead of her at pick
    grip_back = {"tv": 0.25, "mw": 0.04, "tp": 0.06}
    height = {"tv": 0.14, "mw": 0.29, "tp": 0.24}
    items = [("tv", S.tv), ("mw", S.mw), ("tp", S.tp)]
    for k, ((f0, f1), (nm, item)) in enumerate(zip(shots, items)):
        ax, ay = C_SPOT
        ry = ay + reach[nm]
        for o in [item] + list(item.children):
            o.hide_render = False; o.keyframe_insert("hide_render", frame=f0)
        S.riser.location = (ax, ry, 0.40); S.riser.keyframe_insert("location", frame=f0)
        # Alice facing the riser (+Y)
        key_root(a, f0, ax, ay, 180); idle(a, f0)
        r.set_influence("arms", 1.0, f0); r.set_influence("legs", 0.0, f0)
        cart.location = (ax + 0.8, ay + 0.155, 0.0); cart.rotation_euler = (0, 0, 0)
        cart.keyframe_insert("location", frame=f0); cart.keyframe_insert("rotation_euler", frame=f0)
        bpy.context.scene.frame_set(f0)
        pick = Matrix.Translation((ax, ry, RISER_TOP[nm])) @ pick_rot[nm]
        place = cart.matrix_world @ place_local[nm]
        item.parent = None; item.rotation_mode = 'QUATERNION'
        set_world(item, pick, f0)
        # grips defined in world at pick, converted to item space
        zc = RISER_TOP[nm] + height[nm] * 0.55
        grips = []
        for s_, sx in (("Left", -1), ("Right", 1)):
            pt = Vector((ax + sx * half_w[nm], ry - grip_back[nm], zc))
            fw = Vector((0, 0.35, -1)).normalized(); pm = Vector((-sx, 0, 0))
            Pi = pick.inverted(); R = pick.to_3x3().inverted()
            grips.append((s_, tuple(Pi @ pt), tuple(R @ fw), tuple(R @ pm)))
        fr = f0 + 8; fl = fr + 4; fp = f1 - 6
        arms_down(a, f0)
        # reach in
        for (s_, lp, fl_, pl) in grips:
            Rw = pick.to_3x3(); gp = pick @ Vector(lp)
            w = SC.grip_target(r, s_, gp, Rw @ Vector(fl_), Rw @ Vector(pl), 0.012)
            out = Vector((-0.05 if s_ == "Left" else 0.05, -0.05, 0.08))
            r.key_hand(s_, fr - 3, w + out, fwd=Rw @ Vector(fl_), palm=Rw @ Vector(pl))
            r.key_fingers(s_, fr - 3, curl=0.1, thumb=0.2)
            r.key_hand(s_, fr, w, fwd=Rw @ Vector(fl_), palm=Rw @ Vector(pl))
            r.key_fingers(s_, fr, curl=0.18, thumb=0.25)
        lean(a, f0, 0, 0, 0, (8, 0, 0)); lean(a, fr, 12, 0, 0, (18, 0, 0))
        # hold still on the riser until fl, then carry while she turns right 90 deg and steps toward the cart
        set_world(item, pick, fl)
        for f in range(fl, fp + 1):
            t = ease((f - fl) / max(1, fp - fl), 'io')
            key_root(a, f, ax + 0.2 * t, ay, 180 - 90 * t)
        carry(S, a, item, fl, fp, f1, pick, place, grips, lift_h=0.10, ch_frame=True)
        lean(a, (fl + fp) // 2, 6, 0, 0, (6, 0, 0)); lean(a, fp, 12, 0, 0, (16, 0, 0)); lean(a, f1, 6, 0, 0, (10, 0, 0))
        set_world(item, place, f1)
        for (s_, lp, fl_, pl) in grips:
            Rw = place.to_3x3(); gp = place @ Vector(lp)
            w = SC.grip_target(r, s_, gp, Rw @ Vector(fl_), Rw @ Vector(pl), 0.0)
            r.key_hand(s_, f1, w + Vector((0, 0, 0.06)) + (Rw @ Vector(pl)) * -0.04, fwd=Rw @ Vector(fl_), palm=Rw @ Vector(pl))
            r.key_fingers(s_, f1, curl=0.05, thumb=0.1)
        S.placed[nm] = (place_local[nm], f1)
    (a0, a1), (b0, b1), (c0, c1) = shots
    cam.move(a0, a1, (3.0, 1.9, 2.4), (3.3, 1.95, 1.4), (4.2, 2.92, 0.8), (4.4, 2.7, 1.0), 20, 22, 'out')
    cam.move(b0, b1, (3.35, 1.9, 1.55), (3.4, 1.92, 1.55), (2.0, 3.6, 1.0), (4.45, 2.85, 1.0), 22, 22, 'out')
    cam.move(c0, c1, (3.4, 3.62, 0.7), (3.5, 3.55, 2.0), (4.3, 2.8, 1.0), (4.75, 2.7, 0.95), 20, 20, 'io')
    for o in [S.riser] + list(S.riser.children):
        o.hide_render = False; o.keyframe_insert("hide_render", frame=a0)
        o.hide_render = True; o.keyframe_insert("hide_render", frame=c1 + 1)

# ------------------------------------------------------------------ scene D
def scene_D(S, cam, P):
    a = S.alice; r = a.rig; cart = S.cart
    f0, f1 = scn("D", 15.17, 16.85)
    cart_pts = [Vector((7.05, 4.45, 0)), Vector((7.05, 2.25, 0))]
    speed = (cart_pts[0] - cart_pts[1]).length / ((f1 - f0) / FPS) * 1.0
    a_pts = [p + Vector((0, 1.01, 0)) for p in cart_pts]
    walk_path(S, a, S.walk_alice, f0, f1, a_pts, speed, arms=False, lift=0.008, abduct=5.0)
    for f in range(f0, f1 + 1):
        d = min(1.0, speed * (f - f0) / FPS / (cart_pts[0] - cart_pts[1]).length)
        cart.location = cart_pts[0].lerp(cart_pts[1], d); cart.rotation_euler = (0, 0, 0)
        cart.keyframe_insert("location", frame=f); cart.keyframe_insert("rotation_euler", frame=f)
        # wheels spin
        bpy.context.scene.frame_set(f)
        SC.pose_push_cart(S, f, 0)
    # camera tracks alongside (from the left, low)
    for f in range(f0, f1 + 1):
        bpy.context.scene.frame_set(f)
        c = cart.location.copy()
        t = (f - f0) / (f1 - f0)
        cam.put(f, Vector((c.x - 1.05, c.y + 0.1 - 0.25 * t, 1.7)), Vector((c.x + 0.05, c.y + 0.7, 0.9)), 18)

# ------------------------------------------------------------------ scene E
def scene_E(S, cam, P):
    a, c, bill = S.alice, S.cashier, S.bill
    e0, e1 = scn("E1", 16.85, 18.35)
    g0, g1 = scn("E2", 18.35, 20.10)
    ra, rc = a.rig, c.rig
    # positions as in A, cart parked behind her
    key_root(a, e0, 7.22, 0.95, 90); idle(a, e0)
    key_root(c, e0, 8.66, 0.90, -90); idle(c, e0)
    S.cart.location = (7.05, 2.25, 0); S.cart.keyframe_insert("location", frame=e0)
    ra.set_influence("arms", 1.0, e0); rc.set_influence("arms", 1.0, e0)
    hand_on_hip(a, "Left", e0); hand_on_hip(a, "Left", g1)
    hands_on_counter(c, e0, 8.37, 0.90)
    upd(); bpy.context.scene.frame_set(e0)
    # Alice: take bill from the counter? It's already in her hand: bill rides her right-hand pinch
    offA = bill_offset_pinch(a, "Right"); offC = bill_offset_pinch(c, "Left")
    hold = Vector((7.66, 0.84, 1.12))
    fwdA = Vector((1, 0.05, 0.12)).normalized(); palmA = Vector((0, 1, 0))
    ra.key_hand("Right", e0, Vector((7.42, 0.72, 1.0)), fwd=(0.5, 0, -0.8), palm=(0, 1, 0), elbow=Vector((7.25, 0.4, 1.05)))
    ra.key_hand("Right", e0 + 14, hold, fwd=fwdA, palm=palmA, elbow=Vector((7.3, 0.45, 1.0)))
    ra.key_hand("Right", g1, hold, fwd=fwdA, palm=palmA, elbow=Vector((7.3, 0.45, 1.0)))
    for f in (e0, g1): pinch_curl(ra, "Right", f)
    lean(a, e0, 0, 0, 0, (0, 0, 6)); lean(a, e0 + 14, 6, 0, 0, (0, 0, 8)); lean(a, g1, 6, 0, 0, (0, 0, 8))
    # bill follows Alice's pinch until the handoff, then the cashier's
    h = e0 + 30
    bake_follow(S.bill, a, "RightHand", e0, h, offA)
    bpy.context.scene.frame_set(h); upd()
    B = S.bill.matrix_world.copy()
    flip = B @ Matrix.Rotation(math.pi, 4, 'Z')
    Hc = flip @ offC.inverted()
    qC = Hc.to_quaternion()
    rc.key_hand("Left", h - 8, Hc.translation + Vector((0.12, 0.0, -0.05)), quat=qC, elbow=Hc.translation + Vector((0.3, 0.35, -0.3)))
    rc.key_hand("Left", h, Hc.translation, quat=qC, elbow=Hc.translation + Vector((0.3, 0.35, -0.3)))
    pinch_curl(rc, "Left", h - 4); rc.key_fingers("Left", h - 8, curl=0.15, thumb=0.2)
    lean(c, h - 8, 10, 0, 0, (0, 0, 0)); lean(c, h, 14, 0, 0, (4, 0, 0))
    # cashier brings it up close to his face and squints (head tilt, lean in)
    near = Vector((8.32, 0.70, 1.24))
    qN = rc.hand_quat("Left", (-0.15, 1, 0.15), (1, 0, 0))
    rc.key_hand("Left", h + 14, near, quat=qN, elbow=near + Vector((0.25, -0.25, -0.3)))
    rc.key_hand("Left", g1, near + Vector((0.0, 0.0, 0.015)), quat=qN, elbow=near + Vector((0.25, -0.25, -0.3)))
    pinch_curl(rc, "Left", g1)
    lean(c, h + 14, 4, 0, 0, (10, -8, 6)); lean(c, g1, 6, 0, 0, (12, -10, -6))
    # Alice's hand returns to her hip after letting go
    ra.key_hand("Right", h + 2, hold, fwd=fwdA, palm=palmA, elbow=Vector((7.3, 0.45, 1.0)))
    hand_on_hip(a, "Right", h + 16); hand_on_hip(a, "Right", g1)
    bake_follow(S.bill, c, "LeftHand", h + 1, g1, flip_inv_offset(c, offC))
    # cameras: E1 over Alice's shoulder (arc); E2 macro dolly-in on the bill + cashier's squint
    cam.move(e0, e1, (6.75, 0.55, 1.62), (6.85, 0.45, 1.58), (8.2, 1.05, 1.25), (8.0, 0.95, 1.2), 28, 32, 'out')
    cam.move(g0, g1, (7.55, 0.55, 1.36), (7.85, 0.68, 1.42), (8.45, 0.86, 1.48), (8.48, 0.86, 1.50), 30, 38, 'out')

def flip_inv_offset(c, offC):
    return offC @ Matrix.Rotation(math.pi, 4, 'Z').inverted()

# ------------------------------------------------------------------ scene F
def scene_F(S, cam, P):
    a, c = S.alice, S.cashier; ra, rc = a.rig, c.rig
    f0, f1 = scn("F", 20.10, 22.02)
    # Alice: palm out flat, waiting
    pal = Vector((7.70, 0.80, 1.02))
    ra.key_hand("Right", f0, pal - Vector((0.2, 0, 0.05)), fwd=(1, 0, 0.05), palm=(0, 0, 1), elbow=Vector((7.32, 0.45, 0.95)))
    ra.key_hand("Right", f0 + 8, pal, fwd=(1, 0, 0.05), palm=(0, 0, 1), elbow=Vector((7.32, 0.45, 0.95)))
    ra.key_hand("Right", f1, pal + Vector((0, 0, 0.01)), fwd=(1, 0, 0.05), palm=(0, 0, 1), elbow=Vector((7.32, 0.45, 0.95)))
    ra.key_fingers("Right", f0 + 8, curl=0.02, thumb=0.05); ra.key_fingers("Right", f1, curl=0.02, thumb=0.05)
    hand_on_hip(a, "Left", f1)
    lean(a, f0 + 8, 4, 0, 0, (-6, 0, 10)); lean(a, f1, 4, 0, 0, (-6, 0, 12))
    # cashier frozen, bill still held up
    lean(c, f0, 6, 0, 0, (12, -10, -6)); lean(c, f1, 6, 0, 0, (10, -12, -6))
    # register screen switches to the change
    S.screens[0].hide_render = True; S.screens[0].keyframe_insert("hide_render", frame=f0 + 3)
    S.screens[1].hide_render = False; S.screens[1].keyframe_insert("hide_render", frame=f0 + 3)
    bake_follow(S.bill, c, "LeftHand", f0, f1, flip_inv_offset(c, bill_offset_pinch(c, "Left")))
    # camera: fast pull-back revealing both of them and the screen
    cam.move(f0, f1, (6.75, -0.55, 1.45), (6.25, -1.35, 1.75), (7.95, 0.92, 1.2), (8.0, 0.92, 1.25), 24, 22, 'out')

# ------------------------------------------------------------------ scene G
BILL_SPOT = Vector((8.33, 1.0, 0.9 + 0.0004))
def scene_G(S, cam, P):
    c = S.cashier; rc = c.rig; hs = S.handset
    f0, f1 = scn("G", 22.02, 23.95)
    base = Vector((8.28, 1.35, 0.95 + 0.0175 + 0.002))
    hs.rotation_mode = 'QUATERNION'
    rest_q = Quaternion((0, 0, 1), 0)
    hs.location = base; hs.rotation_quaternion = rest_q
    hs.hide_render = False
    for f in (1, f0): hs.keyframe_insert("location", frame=f); hs.keyframe_insert("rotation_quaternion", frame=f); hs.keyframe_insert("hide_render", frame=f)
    # bill: cashier sets it down on the counter by the scanner first (left hand), picks up handset with right
    bill_spot = BILL_SPOT
    hands_on_counter(c, f0, 8.37, 0.9); hands_on_counter(c, f1, 8.37, 0.9)
    S.bill.rotation_mode = 'QUATERNION'
    set_world(S.bill, Matrix.Translation(bill_spot) @ Matrix.Rotation(math.radians(95), 4, 'Z'), f0)
    set_world(S.bill, Matrix.Translation(bill_spot) @ Matrix.Rotation(math.radians(95), 4, 'Z'), f1)
    # right hand: grab handset (palm down over it), lift to ear
    gq = rc.hand_quat("Right", (0, 1, 0), (0, 0, -1))
    w_grab = SC.grip_target(rc, "Right", base + Vector((0, 0, 0.0)), Vector((0, 1, 0)), Vector((0, 0, -1)), 0.02)
    rc.key_hand("Right", f0 + 4, w_grab + Vector((0.05, 0, 0.12)), quat=gq, elbow=w_grab + Vector((0.3, -0.3, 0.0)))
    rc.key_hand("Right", f0 + 12, w_grab, quat=gq, elbow=w_grab + Vector((0.3, -0.3, 0.0)))
    rc.key_fingers("Right", f0 + 8, curl=0.2); rc.key_fingers("Right", f0 + 12, curl=0.5, thumb=0.45)
    bpy.context.scene.frame_set(f0 + 12); upd()
    off = phone_offset(c, "Right", 0.06, 0.045)
    upd()
    head = ch_bone_world(c, "Head").translation
    fwd, left = char_axes(c)
    fd = (Vector((0, 0, 1)) + fwd * 0.35).normalized()
    cheek = head - left * 0.105 + fwd * 0.04
    eq = rc.hand_quat("Right", fd, left)
    wr = cheek - fd * 0.06 - left * 0.045
    rc.key_hand("Right", f0 + 26, wr, quat=eq, elbow=wr + Vector((0, 0, -0.3)) - left * 0.3 + fwd * 0.05)
    rc.key_hand("Right", f1, wr, quat=eq, elbow=wr + Vector((0, 0, -0.3)) - left * 0.3 + fwd * 0.05)
    rc.key_fingers("Right", f1, curl=0.5, thumb=0.45)
    lean(c, f0 + 26, 3, -4, 0, (6, 0, -10)); lean(c, f1 - 10, 3, -4, 0, (-4, 0, -14)); lean(c, f1, 3, -4, 0, (2, 0, -10))
    bake_follow(hs, c, "RightHand", f0 + 13, f1, off)
    # camera: low-angle orbit-rise around the cashier
    cam.orbit(f0, f1, (8.66, 0.9), 1.0, 1.3, 1.55, 215, 150, (8.66, 1.0, 1.45), 22, 'io')
    P["handset_off"] = True

# ------------------------------------------------------------------ scene H
def scene_H(S, cam, P):
    m, c = S.manager, S.cashier; rm = m.rig
    f0, f1 = scn("H", 23.95, 25.76)
    key_visible(char_objects(m) + [S.clip], f0, True)
    S.clip.hide_render = True; S.clip.keyframe_insert("hide_render", frame=f0)
    pts = [Vector((9.45, -1.65, 0.0)), Vector((9.45, 0.02, 0.0))]
    for p_ in pts: p_.z = ground_z(S, p_.x, p_.y) - 0.0
    rm.set_influence("arms", 0.0, f0)
    fw = f0 + 18
    walk_path(S, m, S.walk_manager, f0, fw, pts, 1.1, lift=0.005)
    idle(m, fw + 6)
    key_root(m, fw + 6, 9.45, 0.02, 180)
    rm.set_influence("arms", 0.0, fw); rm.set_influence("arms", 1.0, fw + 6)
    upd(); bpy.context.scene.frame_set(fw + 6)
    arms_down(m, fw + 6)
    # turns toward the counter, looks at the bill, pulls out phone (right hand) and raises it to ear
    lean(m, fw + 6, 6, 0, 0, (22, 30, 0)); lean(m, fw + 16, 6, 0, 0, (20, 25, 0)); lean(m, f1, 2, 0, 0, (0, 10, 0))
    ph = S.phone; ph.hide_render = False; ph.rotation_mode = 'QUATERNION'
    for o in [ph] + list(ph.children):
        o.hide_render = True; o.keyframe_insert("hide_render", frame=1)
        o.hide_render = False; o.keyframe_insert("hide_render", frame=fw + 14)
    bpy.context.scene.frame_set(fw + 14); upd()
    rmh = m.rig
    head = ch_bone_world(m, "Head").translation; fwd, left = char_axes(m)
    hip = rmh.wpos("RightUpLeg")
    pocket = Vector((m.root.location.x, m.root.location.y, hip.z)) - left * 0.2 + fwd * 0.02
    rmh.key_hand("Right", fw + 14, pocket, fwd=(Vector((0, 0, -1)) + fwd * 0.2).normalized(), palm=left, elbow=pocket + Vector((0, 0, 0.3)) - fwd * 0.3 - left * 0.05)
    rmh.key_fingers("Right", fw + 14, curl=0.45, thumb=0.4)
    fd = (Vector((0, 0, 1)) + fwd * 0.35).normalized()
    cheek = head - left * 0.10 + fwd * 0.04
    eq = rmh.hand_quat("Right", fd, left)
    wr = cheek - fd * 0.07 - left * 0.03
    mid = Vector((m.root.location.x, m.root.location.y, hip.z + 0.35)) + fwd * 0.38 - left * 0.15
    fm = (fwd + Vector((0, 0, 0.5))).normalized()
    rmh.key_hand("Right", (fw + 14 + f1 - 4) // 2, mid, fwd=fm, palm=-fwd + Vector((0, 0, 0.3)), elbow=mid - fwd * 0.2 - left * 0.25 + Vector((0, 0, -0.25)))
    rmh.key_hand("Right", f1 - 4, wr, quat=eq, elbow=wr + Vector((0, 0, -0.3)) - left * 0.3 + fwd * 0.05)
    rmh.key_hand("Right", f1, wr, quat=eq, elbow=wr + Vector((0, 0, -0.3)) - left * 0.3 + fwd * 0.05)
    rmh.key_fingers("Right", f1, curl=0.45, thumb=0.4)
    bpy.context.scene.frame_set(fw + 14); upd()
    H = ch_bone_world(m, "RightHand")
    offp = phone_offset(m, "Right", 0.07, 0.03)
    bake_follow(ph, m, "RightHand", fw + 14, f1, offp)
    # camera: fast tracking dolly alongside the manager as he walks in, ending on the call
    for f in range(f0, f1 + 1):
        bpy.context.scene.frame_set(f)
        p = m.root.location.copy(); t = ease((f - f0) / (f1 - f0), 'out')
        cam.put(f, Vector((9.1 + 0.15 * t, 1.85 - 0.25 * t, 1.62)), Vector((p.x, p.y, 1.4)), 24 + 8 * t)

# ------------------------------------------------------------------ scene I
def scene_I(S, cam, P):
    a = S.alice; ra = a.rig
    f0, f1 = scn("I", 25.76, 27.89)
    for cop in (S.cop1, S.cop2):
        key_visible(char_objects(cop), f0, True)
        cop.rig.set_influence("arms", 0.0, f0)
    p1 = [Vector((-0.45, -4.0, 0)), Vector((-0.45, 0.9, 0))]
    p2 = [Vector((0.45, -4.7, 0)), Vector((0.45, 0.0, 0)), Vector((0.9, 0.4, 0))]
    for pts in (p1, p2):
        for p_ in pts: p_.z = ground_z(S, p_.x, p_.y)
    walk_path(S, S.cop1, S.walk_mr, f0, f1, p1, 1.45, lift=0.004)
    walk_path(S, S.cop2, S.walk_mr, f0, f1, p2, 1.45, phase0=0.45, lift=0.004)
    doors_anim2(S, f0 + 2, f1 + 20)
    # Alice turns her head toward the doors, face drops (head down, shoulders slump)
    lean(a, f0, 4, 0, 0, (-6, 0, 12)); lean(a, f0 + 20, 2, 0, -15, (0, -55, 0))
    lean(a, f0 + 34, 10, 0, -18, (22, -50, 0)); lean(a, f1, 12, 0, -18, (26, -48, 0))
    ra.key_hand("Right", f0, Vector((7.70, 0.81, 1.03)), fwd=(1, 0, 0.05), palm=(0, 0, 1), elbow=Vector((7.32, 0.45, 0.95)))
    arms_down(a, f0 + 22)
    arms_down(a, f1)
    # camera swings (fast pan) from the doors to Alice's face
    for f in range(f0, f1 + 1):
        t = ease((f - f0 - 22) / 26.0, 'io')
        bpy.context.scene.frame_set(f)
        doors = Vector((0.0, -2.4, 1.25)); face = ch_bone_world(a, "Head").translation + Vector((0, 0, 0.05))
        tgt = doors.lerp(face, t)
        cam.put(f, Vector((0.5 + 5.9 * t, 0.45 - 0.95 * t, 1.65)), tgt, 22 + 14 * t)

def doors_anim2(S, f_open, f_close):
    for d in S.set["doors"]:
        x0 = d["closed_x"]; side = 1 if x0 > 0 else -1
        for f, x in ((f_open - 1, x0), (f_open + 12, x0 + side * 1.08), (f_close, x0 + side * 1.08), (f_close + 14, x0)):
            d.location.x = x; d.keyframe_insert("location", index=0, frame=f)

# ------------------------------------------------------------------ scene J (police car)
def scene_J(S, cam, P):
    a = S.alice; ra = a.rig
    f0, f1 = scn("J", 27.89, 29.58)
    car = S.car
    seat_y = car["oy"]
    sx = car["seat_front_x"]          # front edge of the cushion
    # place Alice sitting facing +X (car forward): hips above cushion, back against backrest
    hip_x = sx - 0.30; yaw = 90
    key_root(a, f0, hip_x, seat_y, yaw, 0.0); key_root(a, f1, hip_x, seat_y, yaw, 0.0)
    for o in (S.alice.purse, S.alice.strap):
        o.hide_render = True; o.keyframe_insert("hide_render", frame=f0)
        o.hide_render = False; o.keyframe_insert("hide_render", frame=f1 + 1)
    idle(a, f0)
    ra.set_influence("legs", 1.0, f0); ra.set_influence("legs", 1.0, f1)
    ra.set_influence("legs", 0.0, f0 - 1); ra.set_influence("legs", 0.0, f1 + 1)
    upd(); bpy.context.scene.frame_set(f0)
    sit_hips(a, f0, car["seat_top"] + 0.13); sit_hips(a, f1, car["seat_top"] + 0.13)
    fl = car["floor_z"]
    for s_, dy in (("Left", 0.11), ("Right", -0.11)):
        ra.key_foot(s_, f0, (hip_x + 0.52, seat_y + dy, fl + 0.085), yaw=math.radians(90), knee=(sx + 0.8, seat_y + dy, 0.9))
        ra.key_foot(s_, f1, (hip_x + 0.52, seat_y + dy, fl + 0.085), yaw=math.radians(90), knee=(sx + 0.8, seat_y + dy, 0.9))
    # hands cuffed behind her back
    upd(); bpy.context.scene.frame_set(f0)
    hp = ra.wpos("Hips")
    for s_, dy in (("Left", 0.05), ("Right", -0.05)):
        w = Vector((hp.x - 0.17, seat_y + dy, hp.z + 0.06))
        q = ra.hand_quat(s_, (0, 0, -1), (0, -1 if s_ == "Left" else 1, 0))
        ra.key_hand(s_, f0, w, quat=q, elbow=w + Vector((-0.15, dy * 8, 0.25)))
        ra.key_hand(s_, f1, w, quat=q, elbow=w + Vector((-0.15, dy * 8, 0.25)))
        ra.key_fingers(s_, f0, curl=0.45, thumb=0.3); ra.key_fingers(s_, f1, curl=0.45, thumb=0.3)
    ra.set_influence("arms", 1.0, f0)
    # head down reading the book on her lap
    lean(a, f0, -6, 0, 0, (22, 0, 0)); lean(a, f1, -6, 0, 0, (24, 5, 0))
    # cuffs around both wrists
    bpy.context.scene.frame_set(f0); upd()
    cw = (ra.wpos("LeftHand") + ra.wpos("RightHand")) / 2
    S.cuffs.location = cw + Vector((0, 0, 0.025)); S.cuffs.rotation_quaternion = Quaternion((0, 0, 1), math.radians(90))
    for f in (f0, f1):
        S.cuffs.keyframe_insert("location", frame=f); S.cuffs.keyframe_insert("rotation_quaternion", frame=f)
    for o in [S.cuffs] + list(S.cuffs.children):
        o.hide_render = True; o.keyframe_insert("hide_render", frame=1)
        o.hide_render = False; o.keyframe_insert("hide_render", frame=f0)
        o.hide_render = True; o.keyframe_insert("hide_render", frame=f1 + 1)
    # phone book open on her lap (on top of her thighs), a page flips
    bk, flip = S.book
    upd(); bpy.context.scene.frame_set(f0)
    knee = (ra.wpos("LeftLeg") + ra.wpos("RightLeg")) / 2
    thigh_top = max(ra.wpos("LeftLeg").z, ra.wpos("LeftUpLeg").z) + 0.07
    lap = (ra.wpos("LeftUpLeg") + ra.wpos("RightUpLeg")) / 2 * 0.45 + knee * 0.55
    body = a.meshes[0]; dg = bpy.context.evaluated_depsgraph_get(); be = body.evaluated_get(dg); mi = be.matrix_world.inverted()
    tops = []
    for dx in (-0.1, 0.0, 0.1):
        for dy in (-0.1, 0.0, 0.1):
            hit, loc, n_, i_ = be.ray_cast(mi @ Vector((lap.x + dx, lap.y + dy, lap.z + 0.2)), mi.to_3x3() @ Vector((0, 0, -1)))
            if hit and (be.matrix_world @ loc).z < lap.z + 0.15: tops.append((be.matrix_world @ loc).z)
    thigh_top = max(tops) + 0.004 if tops else thigh_top
    bk.location = Vector((lap.x, lap.y, thigh_top)); bk.rotation_quaternion = Quaternion((0, 0, 1), math.radians(90))
    for f in (f0, f1):
        bk.keyframe_insert("location", frame=f); bk.keyframe_insert("rotation_quaternion", frame=f)
    for o in [bk] + list(bk.children_recursive):
        o.hide_render = True; o.keyframe_insert("hide_render", frame=1)
        o.hide_render = False; o.keyframe_insert("hide_render", frame=f0)
        o.hide_render = True; o.keyframe_insert("hide_render", frame=f1 + 1)
    flip.rotation_euler = (0, 0, 0); flip.keyframe_insert("rotation_euler", frame=f0 + 10)
    flip.rotation_euler = (0, math.radians(-178), 0); flip.keyframe_insert("rotation_euler", frame=f0 + 26)
    P["J_sit"] = True
    # camera: push in from the front seat area through the cage toward her
    oz = car["oz"]
    cam.move(f0, f1, (hip_x + 0.3, seat_y + 1.85, oz + 0.8), (hip_x + 0.15, seat_y + 1.2, oz + 1.12), (hip_x + 0.1, seat_y, oz + 0.82), (hip_x + 0.1, seat_y, oz + 0.85), 22, 26, 'out')

def sit_hips(ch, f, hip_z):
    """Lower the hips to hip_z (world) keeping orientation upright."""
    pb = ch.bones["Hips"]
    M = pb.matrix.copy()
    w = ch.arm.matrix_world @ M.translation
    w2 = Vector((w.x, w.y, hip_z))
    M.translation = ch.arm.matrix_world.inverted() @ w2
    pb.matrix = M; upd()
    pb.keyframe_insert("location", frame=f); pb.keyframe_insert("rotation_quaternion", frame=f)

# ------------------------------------------------------------------ scene K
def scene_K(S, cam, P):
    c = S.cashier; rc = c.rig; a = S.alice
    k0, k1 = scn("K1", 29.58, 31.70)
    m0, m1 = scn("K2", 31.70, 33.80 + 1 / 30)
    # Alice gone (taken away); manager gone
    key_visible(char_objects(a), k0, False)
    key_visible(char_objects(S.manager) + [S.phone] + list(S.phone.children), k0, False)
    key_visible(char_objects(S.cop1) + char_objects(S.cop2), k0, False)
    key_visible([S.cart] + list(S.cart.children_recursive), k0, True)
    for o in (S.handset,):
        set_world(o, Matrix.Translation(Vector((8.28, 1.35, 0.95 + 0.0175 + 0.002))), k0)
    key_root(c, k0, 8.66, 0.90, -90); idle(c, k0)
    rc.set_influence("arms", 1.0, k0)
    hands_on_counter(c, k0, 8.37, 0.9)
    # pick bill from counter with right hand pinch, hold it up toward camera, then drop into trash
    offR = bill_offset_pinch(c, "Right")
    bill_spot = BILL_SPOT
    Bq = Matrix.Translation(bill_spot) @ Matrix.Rotation(math.radians(95), 4, 'Z')
    set_world(S.bill, Bq, k0)
    # hand goes to bill
    Hb = Bq @ Matrix.Rotation(math.pi, 4, 'Z') @ offR.inverted()
    rc.key_hand("Right", k0 + 6, Hb.translation, quat=Hb.to_quaternion(), elbow=Hb.translation + Vector((0.3, -0.3, -0.2)))
    pinch_curl(rc, "Right", k0 + 6)
    up = Vector((8.36, 1.12, 1.36))
    qup = rc.hand_quat("Right", (-0.15, 0.05, 1), (-1, 0, 0))
    rc.key_hand("Right", k0 + 22, up, quat=qup, elbow=up + Vector((0.2, 0.3, -0.35)))
    rc.key_hand("Right", k0 + 40, up + Vector((0.0, 0.0, 0.02)), quat=qup, elbow=up + Vector((0.2, 0.3, -0.35)))
    trash = Vector((8.92, 1.48, 0.86))
    qd = rc.hand_quat("Right", (0.1, 0.25, -1), (0, -1, 0))
    rc.key_hand("Right", k0 + 52, trash + Vector((-0.04, -0.06, 0.0)), quat=qd, elbow=trash + Vector((-0.15, 0.25, 0.45)))
    pinch_curl(rc, "Right", k0 + 52)
    rc.key_fingers("Right", k0 + 56, curl=0.05, thumb=0.05)
    rc.key_hand("Right", k1, trash + Vector((-0.06, -0.08, 0.12)), quat=qd, elbow=trash + Vector((-0.15, 0.25, 0.5)))
    lean(c, k0, 3, 0, 0, (0, 0, 0)); lean(c, k0 + 22, 0, 0, 0, (-6, 0, 0)); lean(c, k0 + 52, 22, -6, 25, (25, 20, 0)); lean(c, k1, 14, -4, 15, (10, 10, 0))
    bake_follow(S.bill, c, "RightHand", k0 + 7, k0 + 54, offR @ Matrix.Rotation(math.pi, 4, 'Z').inverted())
    # bill falls into the bin
    bpy.context.scene.frame_set(k0 + 54); upd()
    Bd = S.bill.matrix_world.copy()
    for i, f in enumerate(range(k0 + 55, k0 + 64)):
        t = (i + 1) / 9.0
        M = Matrix.Translation(Bd.translation.lerp(Vector((8.92, 1.48, 0.40)), t * t)) @ Bd.to_quaternion().slerp(Quaternion((0, 0, 1), 0.4), t).to_matrix().to_4x4()
        set_world(S.bill, M, f)
    for o in (S.bill,):
        o.hide_render = False; o.keyframe_insert("hide_render", frame=k0 + 63)
        o.hide_render = True; o.keyframe_insert("hide_render", frame=k0 + 64)
    # cameras: K1 fast push toward the bill held up, then follow it to the bin
    cam.move(k0, k0 + 30, (7.1, 0.75, 1.45), (7.72, 1.0, 1.42), (8.6, 0.95, 1.30), (8.36, 1.12, 1.42), 22, 34, 'out')
    cam.move(k0 + 31, k1, (7.72, 1.0, 1.42), (7.95, 2.35, 1.75), (8.36, 1.12, 1.42), (8.9, 1.45, 0.7), 34, 24, 'io')
    # K2: crane up over the checkout lane (keeps moving 1.5 s after the voice ends)
    cam.move(m0, m1, (6.2, 3.8, 1.6), (5.4, 4.6, 3.6), (8.0, 1.5, 1.0), (8.0, 1.3, 0.7), 20, 18, 'io')
    P["K2"] = (m0, m1)

# ------------------------------------------------------------------ main
def build(scenes):
    reset()
    S = SC.build()
    SC.load_cart(S, 0)
    S.placed = {}
    cam_obj = add_camera((0, -5, 2), (0, 0, 1), 30)
    cam = Cam(); P = {}
    S.ground_names = set()
    S.dynamic = set()
    S.screens = SB.register_screens(S.set["T"], S.set["lane"])
    S.screens[1].hide_render = True; S.screens[1].keyframe_insert("hide_render", frame=1)
    S.screens[0].keyframe_insert("hide_render", frame=1)
    S.book = SB.make_phone_book(S.set["T"])
    S.riser = SB.box("Riser", (0.5, 0.4, 0.80), (C_SPOT[0], C_SPOT[1] + 0.42, 0.40), SB.col_mat("Riser", (0.0, 0.33, 0.67), 0.5), bevel=0.01)
    S.riser.hide_render = True; S.riser.keyframe_insert("hide_render", frame=1)
    car = SB.make_police_car((14.0, -12.0, 0.0)); car.update(ox=14.0, oy=-12.0, oz=0.0); S.car = car
    # walk tables (source rigs imported without meshes)
    src_mr = WK.load_source("mr", "mixamo.com"); src_mr.root.location = (300, 300, -50)
    src_cm = WK.load_source("manager", "walking"); src_cm.root.location = (310, 300, -50)
    upd()
    S.walk_alice = WK.make_table(src_mr, S.alice, 24)
    S.walk_mr = WK.make_table(src_mr, S.cop1, 24)
    S.walk_manager = WK.make_table(src_mr, S.manager, 24)
    S.alice.stride = 1.47; S.cop1.stride = 1.61 * 1.03; S.cop2.stride = 1.61 * 0.97; S.manager.stride = 1.61
    for o in (src_mr.arm, src_cm.arm):
        o.animation_data.action = None
    key_visible(char_objects(S.alice) + char_objects(S.cashier) + [S.cart] + list(S.cart.children_recursive), 1, True)
    for ch in (S.cop1, S.cop2, S.manager):
        objs = char_objects(ch)
        if ch is S.manager: objs += [S.clip]
        key_visible(objs, 1, False)
    for o in (S.phone, S.handset, S.cuffs) + tuple(S.cuffs.children) + tuple(S.phone.children):
        o.location = (0, 0, -20) if o.parent is None else o.location
        o.hide_render = True; o.keyframe_insert("hide_render", frame=1)
    S.handset.hide_render = False; S.handset.keyframe_insert("hide_render", frame=1)
    S.handset.location = (8.28, 1.35, 0.95 + 0.0175 + 0.002); S.handset.rotation_mode = 'QUATERNION'
    S.handset.keyframe_insert("location", frame=1); S.handset.keyframe_insert("rotation_quaternion", frame=1)
    for ch in (S.alice, S.cashier, S.cop1, S.cop2, S.manager):
        S.dynamic |= {o.name for o in char_objects(ch)}
    S.dynamic |= {o.name for o in [S.cart] + list(S.cart.children_recursive)}
    scn("A", 0, 4.89)
    endA = scene_A(S, cam, P)
    stage = {"tv": 1, "mw": 2, "tp": 3}
    for nm, fn in (("B", scene_B), ("C", scene_C), ("D", scene_D), ("E", scene_E), ("F", scene_F), ("G", scene_G),
                   ("H", scene_H), ("I", scene_I), ("J", scene_J), ("K", scene_K)):
        if nm in scenes:
            fn(S, cam, P)
    # cart contents: items keyed in world in C; parent-space keys for the rest of the film handled by cart_state
    finalize_cuts(S)          # hold cart/characters across cuts before items ride the cart
    cart_state(S, scenes)
    cam.bake()
    finalize_cuts(S)
    return S, cam, P

CONST_OBJS = []
def cart_state(S, scenes):
    """A: cart fully loaded. Between A and C: hero items on their displays. In C each item is carried
    (keys from scene_C) and, once placed, rides the cart for the rest of the film."""
    L = {"tv": Matrix.Translation((0.0, -0.155, SB.CART_RIM_Z + 0.01 + 0.07)) @ Matrix.Rotation(-math.pi / 2, 4, 'X'),
         "mw": Matrix.Translation((0.0, 0.14, SB.CART_RIM_Z + 0.01 + 0.14)) @ Matrix.Rotation(math.pi / 2, 4, 'Z'),
         "tp": Matrix.Translation((0.0, 0.16, SB.CART_RIM_Z + 0.01 + 0.14 + 0.29)),
         "tp2": Matrix.Translation((0.0, 0.16, SB.CART_RIM_Z + 0.01 + 0.14 + 0.29 + 0.24)) @ Matrix.Rotation(math.radians(8), 4, 'Z')}
    objs = {"tv": S.tv, "mw": S.mw, "tp": S.tp, "tp2": S.tp2}
    endA = SCN["A"][1]; endC = SCN["C3"][1] if "C3" in SCN else endA
    D = S.set["D"]
    for nm, o in objs.items():
        o.rotation_mode = 'QUATERNION'
        if o.parent is not None:
            mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
        ride = list(range(1, endA + 1))
        if nm in S.placed: ride += list(range(S.placed[nm][1] + 1, 1016))
        elif nm == "tp2": ride += list(range(endC + 1, 1016))
        for f in ride:
            bpy.context.scene.frame_set(f)
            set_world(o, S.cart.matrix_world @ L[nm], f)
        if nm != "tp2":
            for ob in [o] + list(o.children):
                ob.hide_render = False; ob.keyframe_insert("hide_render", frame=1)
                ob.hide_render = True; ob.keyframe_insert("hide_render", frame=endA + 1)
        CONST_OBJS.append(o)
    for f, vis in ((1, True), (endA + 1, False), (endC + 1, True)):
        for ob in [S.tp2] + list(S.tp2.children):
            ob.hide_render = not vis; ob.keyframe_insert("hide_render", frame=f)
    CONST_OBJS.extend([S.cart, S.bill, S.handset, S.phone, S.cuffs, S.book[0]] + [ch.root for ch in (S.alice, S.cashier, S.cop1, S.cop2, S.manager)])

def finalize_cuts(S):
    """Scenes are separated by cuts. For every animated channel: hold the last value of a scene
    (CONSTANT) until the next scene's first key, and start each scene at its own first key value,
    so nothing drifts or tweens across a cut."""
    bounds = sorted(SCN.values())
    idbs = []
    for ob in bpy.data.objects:
        idbs.append(ob)
        if ob.data is not None and hasattr(ob.data, "animation_data"): idbs.append(ob.data)
    for idb in idbs:
        for fc in anim_curves(idb):
            if fc.data_path == "hide_render":
                for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'
                continue
            xs = [kp.co.x for kp in fc.keyframe_points]
            if len(xs) < 2: continue
            for (s0, e0) in bounds:
                inside = [kp for kp in fc.keyframe_points if s0 <= kp.co.x <= e0 + 0.5]
                before = [kp for kp in fc.keyframe_points if kp.co.x < s0]
                if inside and before and inside[0].co.x > s0 + 0.5:
                    first = min(inside, key=lambda k: k.co.x)
                    fc.keyframe_points.insert(s0, first.co.y, options={'FAST'})
            fc.update()
            kps = sorted(fc.keyframe_points, key=lambda k: k.co.x)
            for (s0, e0) in bounds:
                last = [k for k in kps if k.co.x <= e0 + 0.5]
                nxt = [k for k in kps if k.co.x > e0 + 0.5]
                if last and nxt: last[-1].interpolation = 'CONSTANT'
            fc.update()

def project_points(S, f0, f1, path):
    from bpy_extras.object_utils import world_to_camera_view
    sc = bpy.context.scene; out = {}
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        d = {}
        for nm, getp in (("alice_head", lambda: ch_bone_world(S.alice, "Head").translation + Vector((0, 0, 0.07))),
                         ("alice_chest", lambda: ch_bone_world(S.alice, "Spine2").translation),
                         ("bill", lambda: S.bill.matrix_world.translation),
                         ("cart_top", lambda: S.cart.matrix_world @ Vector((0, 0.1, 1.75)))):
            v = world_to_camera_view(sc, sc.camera, getp())
            d[nm] = (round(v.x, 4), round(1 - v.y, 4), round(v.z, 3))
        out[f] = d
    json.dump(out, open(path, "w"))

if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:]
    tag, start, end, w, h, spp = argv[0], int(argv[1]), int(argv[2]), int(argv[3]), int(argv[4]), int(argv[5])
    scenes = argv[6] if len(argv) > 6 else "ABCDEFGHIJK"
    t0 = time.time()
    S, cam, P = build(scenes)
    print("BUILD_SECONDS", round(time.time() - t0, 1))
    setup_render(w, h, spp)
    sc = bpy.context.scene
    sc.render.use_persistent_data = True
    sc.frame_start = start; sc.frame_end = end
    sc.frame_step = int(os.environ.get('STEP', '1'))
    out = A("build", "frames_" + tag); os.makedirs(out, exist_ok=True)
    project_points(S, start, end, os.path.join(out, "points.json"))
    json.dump(P, open(os.path.join(out, "params.json"), "w"))
    sc.render.filepath = out + "/f_"
    if os.environ.get("RESUME"):
        sc.render.use_overwrite = False; sc.render.use_placeholder = True
    if os.environ.get("SAVE_BLEND"): bpy.ops.wm.save_as_mainfile(filepath=A("build", tag + ".blend"))
    t1 = time.time()
    if os.environ.get("FRAMES"):
        for fr_ in [int(x) for x in os.environ["FRAMES"].split(",")]:
            sc.frame_set(fr_); sc.render.filepath = out + "/f_%04d.png" % fr_
            bpy.ops.render.render(write_still=True)
        sys.exit(0)
    bpy.ops.render.render(animation=True)
    print("RENDER_SECONDS", round(time.time() - t1, 1), "frames", end - start + 1)
