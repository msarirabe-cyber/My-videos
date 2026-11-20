"""Animation of the whole short. Builds the scene, keys characters/props/camera per scene.
Usage: python3 scripts/film.py -- <tag> <start> <end> <w> <h> <samples> [scenes]"""
import sys, os, math, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import scene as SC, set_build as SB
from rig import upd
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

def anim_curves(idb):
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

def hands_on_counter(ch, f, edge_x, y, z=0.95, dy=0.22):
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
    place(a, 7.30, 0.95, 90, f0)
    place(c, 8.85, 0.90, -90, f0)
    upd()
    ra = a.rig; rc = c.rig
    ra.set_influence("arms", 1.0, f0)
    # left hand on hip throughout
    for f in (f0, f1 + 40):
        hand_on_hip(a, "Left", f)
    # bill slap with right hand: raised (f1..12) -> down (20) -> hold -> to hip (60)
    slap = F(0.62)
    bill_rest = Vector((7.71, 0.76, 0.9 + 0.0004))
    k = SC.knuckle_len(ra, "Right")
    palm_down = Vector((0, 0, -1)); fingers = Vector((1, 0, 0))
    wrist_slap = bill_rest - fingers * (0.55 * k) + Vector((0, 0, 0.026))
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
    hand_on_hip(a, "Right", f1 + 40)
    # body: lean in to slap, settle back, slight sassy head tilt
    lean(a, f0, 2, 0, 0, (0, 0, 0))
    lean(a, slap - 9, -3, 0, -6, (-4, 0, 0))
    lean(a, slap, 14, 0, 4, (6, 0, 0))
    lean(a, slap + 16, 12, 0, 3, (4, 0, 0))
    lean(a, slap + 34, 0, -2, 0, (0, 0, 7))
    lean(a, f1 + 40, 1, -2, 0, (0, 0, 7))
    # cashier: hands on counter, recoils at the slap
    rc.set_influence("arms", 1.0, f0)
    hands_on_counter(c, f0, 8.47, 0.90)
    hands_on_counter(c, f1 + 40, 8.47, 0.90)
    lean(c, f0, 3, 0, 0, (0, 0, 0)); lean(c, slap, 3, 0, 0, (0, 0, 0))
    lean(c, slap + 5, -6, 0, 0, (-8, 0, 0)); lean(c, slap + 30, -2, 0, 0, (4, 0, 0))
    lean(c, f1 + 40, 0, 0, 0, (6, 0, 0))
    # bill: rides the palm until the slap, then lies flat on the counter
    bill.rotation_mode = 'QUATERNION'
    bill.location = bill_rest; bill.rotation_quaternion = Quaternion((0, 0, 1), math.radians(2))
    bill.keyframe_insert("location", frame=slap); bill.keyframe_insert("rotation_quaternion", frame=slap)
    bill.keyframe_insert("location", frame=f1 + 60); bill.keyframe_insert("rotation_quaternion", frame=f1 + 60)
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

def scene_B_aerial(S, cam, P, f0, f1):
    cam.move(f0, f1, (210, -470, 300), (24, -130, 34), (5, -25, 0), (0, -30, 4), 30, 28, 'out')

# ------------------------------------------------------------------ main
def build(scenes):
    reset()
    S = SC.build()
    SC.load_cart(S, 4)
    cam_obj = add_camera((0, -5, 2), (0, 0, 1), 30)
    cam = Cam(); P = {}
    hidden = []
    for ch in (S.cop1, S.cop2, S.manager):
        objs = char_objects(ch)
        if ch is S.manager: objs += [S.clip]
        key_visible(objs, 1, False)
    for o in (S.phone, S.handset, S.cuffs) + tuple(S.cuffs.children):
        o.location = (0, 0, -20); o.hide_render = True
    endA = scene_A(S, cam, P)
    if 'B' in scenes:
        scene_B_aerial(S, cam, P, endA + 1, F(6.2))
    cam.bake()
    return S, cam, P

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
    scenes = argv[6] if len(argv) > 6 else "AB"
    t0 = time.time()
    S, cam, P = build(scenes)
    print("BUILD_SECONDS", round(time.time() - t0, 1))
    setup_render(w, h, spp)
    sc = bpy.context.scene
    sc.render.use_persistent_data = True
    sc.frame_start = start; sc.frame_end = end
    out = A("build", "frames_" + tag); os.makedirs(out, exist_ok=True)
    project_points(S, start, end, os.path.join(out, "points.json"))
    json.dump(P, open(os.path.join(out, "params.json"), "w"))
    sc.render.filepath = out + "/f_"
    if os.environ.get("SAVE_BLEND"): bpy.ops.wm.save_as_mainfile(filepath=A("build", tag + ".blend"))
    t1 = time.time()
    bpy.ops.render.render(animation=True)
    print("RENDER_SECONDS", round(time.time() - t1, 1), "frames", end - start + 1)
