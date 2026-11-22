"""Criminal Santa - full film. Run:
  bpy python film.py -- <tag> <start> <end> <w> <h> <spp> [shots]
Frames go to build/frames_<tag>/f_####.png; projected points to points.json."""
import sys, os, json, math, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from world import *
from chars import *
from props import *
from vehicles import *
import mocap

FPS = 30
def F(t): return int(round(t * FPS)) + 1

# ---------------- timing (Whisper word times when available) ----------------
WORDS = os.path.join(ROOT, "build", "words.json")
APPROX = {   # plan times, replaced by Whisper word starts once the voice is in
    "idiot": 0.35, "rob": 1.2, "bar": 1.75, "calling": 2.6, "police": 3.15, "himself": 3.55,
    "seventeen": 5.2, "california": 6.0, "jesse": 6.8, "subscribed": 8.4, "channel": 8.9, "break": 9.8,
    "door": 11.2, "window": 11.9, "roof": 13.2, "slid": 14.5, "problem": 16.5, "eighteen": 19.2, "belly": 20.8,
    "halfway": 22.2, "stuck": 23.6, "upside": 24.2, "dark": 25.3, "up": 26.3, "down": 27.1, "only": 28.6,
    "phone": 30.3, "911": 31.1, "himself2": 32.2, "firefighters": 33.4, "arrested": 35.0, "posted": 36.5,
    "santa": 38.3, "encounter": 40.5, "comments": 42.3, "best": 44.0, "end": 44.5,
}
T = dict(APPROX)
if os.path.exists(WORDS):
    T.update(json.load(open(WORDS)).get("marks", {}))
DUR = T["end"] + 1.5
NF = F(DUR) - 1

# shot boundaries (seconds) - each starts where the voice moves to its FOCUS
def shots():
    return [
        ("s01", 0.0, T["seventeen"] - 0.9), ("s02", T["seventeen"] - 0.9, T["jesse"] - 0.35),
        ("s03", T["jesse"] - 0.35, T["subscribed"] - 0.3), ("s04", T["subscribed"] - 0.3, T["break"] - 0.25),
        ("s05", T["break"] - 0.25, T["door"] - 0.35), ("s06", T["door"] - 0.35, T["slid"] - 0.4),
        ("s07", T["slid"] - 0.4, T["problem"] - 0.3), ("s08", T["problem"] - 0.3, T["belly"] - 0.5),
        ("s09", T["belly"] - 0.5, T["halfway"] - 0.2), ("s10", T["halfway"] - 0.2, T["upside"] - 0.15),
        ("s11", T["upside"] - 0.15, T["dark"] - 0.15), ("s12", T["dark"] - 0.15, T["up"] - 0.25),
        ("s13", T["up"] - 0.25, T["down"] - 0.2), ("s14", T["down"] - 0.2, T["only"] - 0.3),
        ("s15", T["only"] - 0.3, T["911"] - 0.35), ("s16", T["911"] - 0.35, T["firefighters"] - 0.3),
        ("s17", T["firefighters"] - 0.3, T["arrested"] - 0.4), ("s18", T["arrested"] - 0.4, T["posted"] - 0.4),
        ("s19", T["posted"] - 0.4, T["santa"] - 0.7), ("s20", T["santa"] - 0.7, T["encounter"] - 1.0),
        ("s21", T["encounter"] - 1.0, DUR),
    ]
SH = {n: (a, b) for n, a, b in shots()}
def fr(name): a, b = SH[name]; return F(a), F(b) - 1

# ---------------- easing + camera baking ----------------
def ease_out(u): u = max(0.0, min(1.0, u)); return 1 - (1 - u) ** 3          # start fast, land soft
def ease_io(u): u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)
def lerp(a, b, u): return Vector(a).lerp(Vector(b), u)

class Cam:
    def __init__(self):
        self.ob = camera(lens=30); self.spec = []   # (f0, f1, fn(t_frame)->(loc, tgt, lens, roll))
        self.ob.data.sensor_width = 36; self.ob.data.sensor_fit = 'HORIZONTAL'
    def add(self, f0, f1, fn): self.spec.append((f0, f1, fn))
    def bake(self, f0=1, f1=None):
        f1 = f1 or NF
        o = self.ob; o.rotation_mode = 'QUATERNION'
        for f in range(f0, f1 + 1):
            for a, b, fn in self.spec:
                if a <= f <= b:
                    loc, tgt, lens, roll = fn(f)
                    aim(o, loc, tgt, roll); o.data.lens = lens
                    o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_quaternion", frame=f)
                    o.data.keyframe_insert("lens", frame=f)
                    break
        for fc in list(o.animation_data.action.fcurves) + list(o.data.animation_data.action.fcurves):
            for k in fc.keyframe_points: k.interpolation = 'LINEAR'

def seg(f, f0, f1): return (f - f0) / max(1, f1 - f0)

# ---------------- visibility per shot ----------------
VIS = []   # (objects, [(f0, f1), ...])
def show_in(objs, ranges):
    VIS.append((list(objs), ranges))
def apply_visibility():
    for objs, ranges in VIS:
        for o in objs:
            o.hide_render = True; o.keyframe_insert("hide_render", frame=1)
            for a, b in ranges:
                o.hide_render = False; o.keyframe_insert("hide_render", frame=a)
                o.hide_render = True; o.keyframe_insert("hide_render", frame=b + 1)
            if o.animation_data:
                for fc in o.animation_data.action.fcurves:
                    for k in fc.keyframe_points: k.interpolation = 'CONSTANT'

def char_objs(c):
    out = [o for o in c.meshes if not o.hide_render] + list(getattr(c, "hat", [])) + list(getattr(c, "extra", []))
    return out

# ---------------- helpers ----------------
def invert_char(c, head_top_target, yaw_deg=45.0, xy=(0, 0)):
    """Turn a (mocap-posed) character upside down inside the shaft: rotate 180 deg about the
    character's own left-right axis, then place so the top of the head is at head_top_target."""
    root = c.root
    bpy.context.view_layer.update()
    piv = Vector((xy[0], xy[1], 0.9))
    R = Matrix.Translation(piv) @ Matrix.Rotation(math.radians(yaw_deg), 4, 'Z') @ Matrix.Rotation(math.pi, 4, 'Y') @ Matrix.Rotation(math.radians(-yaw_deg), 4, 'Z') @ Matrix.Translation(-piv)
    root.matrix_world = R @ root.matrix_world
    return root

def hold_at(c, obj, bone, frame, world_mx):
    """Parent obj to a bone so that at `frame` it sits exactly at world_mx (then it follows the hand)."""
    bpy.context.scene.frame_set(frame); bpy.context.view_layer.update()
    pb = c.bones[bone]
    obj.parent = c.arm; obj.parent_type = 'BONE'; obj.parent_bone = pb.name
    bone_w = c.arm.matrix_world @ pb.matrix @ Matrix.Translation((0, pb.bone.length, 0))
    obj.matrix_parent_inverse = Matrix()
    obj.matrix_basis = bone_w.inverted() @ world_mx

def phone_to_ear(c, ph, frame, side="Right"):
    """Phone pressed between palm and ear: screen toward the cheek, long axis from ear to mouth."""
    bpy.context.scene.frame_set(frame); bpy.context.view_layer.update()
    mw = c.arm.matrix_world
    hand = mw @ c.bones[side + "Hand"].head; mid = mw @ c.bones[side + "HandMiddle1"].head if (side + "HandMiddle1") in c.bones else hand
    head = mw @ c.bones["Head"].head; neck = mw @ c.bones["Neck"].head
    up = (mw @ c.bones["HeadTop_End"].head - head).normalized() if "HeadTop_End" in c.bones else (head - neck).normalized()
    out = (mid - head); out -= up * out.dot(up); out.normalize()           # from head toward the hand side
    ear = head + up * 0.03 + out * 0.075
    pos = ear + out * 0.012 - up * 0.02
    fwd = up.cross(out).normalized()                                        # toward the face
    z = (up * 0.8 + fwd * -0.6).normalized() * -1                           # phone long axis: ear -> mouth
    y = out                                                                 # phone back faces the palm (local +Y = back)
    x = y.cross(z).normalized(); z = x.cross(y).normalized()
    M = Matrix((x, y, z)).transposed().to_4x4(); M.translation = pos
    hold_at(c, ph, side + "Hand", frame, M)

def world_hips(c, f):
    bpy.context.scene.frame_set(f); bpy.context.view_layer.update()
    return c.arm.matrix_world @ c.bones["Hips"].head

def world_heading(c, f):
    bpy.context.scene.frame_set(f); bpy.context.view_layer.update(); mw = c.arm.matrix_world
    l = mw @ c.bones["LeftUpLeg"].head; r = mw @ c.bones["RightUpLeg"].head
    fwd = (l - r).cross(Vector((0, 0, 1)))
    return math.degrees(math.atan2(fwd.x, -fwd.y))

def mocap_to_world(c, res, frames=None):
    """Rigid 2D transform (rotation about Z + translation) that maps mocap-space hips to the real world hips."""
    ks = frames or list(range(0, len(res.hips), max(1, len(res.hips) // 12)))
    A = np.array([res.hips[k][:2] for k in ks]); B = np.array([list(world_hips(c, res.frames[0] + k))[:2] for k in ks])
    ca, cb = A.mean(0), B.mean(0); H = (A - ca).T @ (B - cb)
    U, S, Vt = np.linalg.svd(H); R = Vt.T @ U.T
    if np.linalg.det(R) < 0: Vt[1] *= -1; R = Vt.T @ U.T
    ang = math.atan2(R[1, 0], R[0, 0]); t = cb - R @ ca
    dz = float(np.mean([world_hips(c, res.frames[0] + k).z - res.hips[k][2] for k in ks[:3]]))
    return Matrix.Translation((t[0], t[1], dz)) @ Matrix.Rotation(ang, 4, 'Z')

def place_char(c, f, xy=None, heading=None, hips_z=None, extra=()):
    """Move/turn the character's root (and `extra` objects with it) so that at frame f the hips are at xy (and hips_z)
    and the body faces `heading` (0 = -Y, 90 = +X)."""
    h = world_hips(c, f); M = Matrix.Identity(4)
    if heading is not None:
        d = math.radians(heading - world_heading(c, f))
        M = Matrix.Translation(h) @ Matrix.Rotation(d, 4, 'Z') @ Matrix.Translation(-h)
    nh = M @ h
    t = Vector((0, 0, 0))
    if xy is not None: t.x, t.y = xy[0] - nh.x, xy[1] - nh.y
    if hips_z is not None: t.z = hips_z - nh.z
    M = Matrix.Translation(t) @ M
    for o in [c.root] + list(extra): o.matrix_world = M @ o.matrix_world
    bpy.context.view_layer.update()
    return M

def mesh_low(c, frame):
    bpy.context.scene.frame_set(frame); bpy.context.view_layer.update()
    lo, hi = bounds([o for o in c.meshes if not o.hide_render]); return lo, hi

def hand_attach(c, obj, bone="RightHand", local=(0, 0, 0), rot=(0, 0, 0)):
    pb = c.bones[bone]
    obj.parent = c.arm; obj.parent_type = 'BONE'; obj.parent_bone = pb.name
    obj.matrix_parent_inverse = Matrix()
    obj.location = local; obj.rotation_euler = rot

# ---------------- build ----------------
def ladder_rungs(base, rung_z, width, top):
    """Aluminium ladder standing vertically on the ground with rungs exactly at rung_z (world)."""
    al = aluminium(); rub = mat("Rubber", (0.03, 0.03, 0.03), 0.9)
    root = put(bpy.data.objects.new("LadderRoot", None)); root.location = base
    parts = []
    for sgn in (-1, 1):
        y = sgn * (width / 2 + 0.012)
        web = box(f"Lweb{sgn}", (0.075, 0.004, top), (0, y, top / 2), al, bevel=0.0015); web.parent = root; parts.append(web)
        for fx in (-1, 1):
            fl_ = box(f"Lfl{sgn}{fx}", (0.004, 0.028, top), (fx * 0.036, y - sgn * 0.012, top / 2), al, bevel=0.0012); fl_.parent = root; parts.append(fl_)
        ft = box(f"Lfoot{sgn}", (0.095, 0.05, 0.05), (0, y - sgn * 0.008, 0.025), rub, bevel=0.01); ft.parent = root; parts.append(ft)
        cp = box(f"Lcap{sgn}", (0.08, 0.035, 0.03), (0, y - sgn * 0.008, top - 0.015), rub, bevel=0.008); cp.parent = root; parts.append(cp)
    for i, z in enumerate(rung_z):
        r = cyl(f"Lrung{i}", 0.016, width + 0.02, (0, 0, z - 0.016), al, 16, rot=(math.radians(90), 0, 0)); r.scale = (1.15, 1, 1)
        r.parent = root; parts.append(r)
    return root, parts

def build(shot_filter=None):
    reset(); W = build_world(neighbors=True)
    W["town"] = build_town()
    # X-ray versions: ghost building + cut chimney (only visible in cutaway shots)
    gbar, gms = build_bar_ext(name="BAR_GHOST")
    ghost_building(gms)
    gch, gcrown, _ = build_chimney(W["ch_top"], cut=True, name="ChimneyCut")
    W["xray"] = [o for o in gms if not o.hide_render] + [gch] + gcrown
    W["solid"] = [o for o in W["bar_ms"] if not o.hide_render] + [W["chimney"]] + W["crown"]
    cam = Cam(); W["cam"] = cam
    want = shot_filter or []
    W["cap_open"] = build_cap(W["P"], opened=True)
    capc = [W["cap"][1]] + list(W["cap"][2]); capo = [W["cap_open"][1]] + list(W["cap_open"][2])
    show_in(capc, [(1, fr("s06")[1])]); show_in(capo, [(fr("s07")[0], NF)])
    if any(n in want for n in ("s03", "s04", "s05", "s06")):
        W["J_street"] = street_jesse(W)
        a, _ = fr("s03"); _, b = fr("s06"); show_in(char_objs(W["J_street"]), [(a, b)])
    if "s06" in want: W["J_ladder"] = ladder_jesse(W)
    if any(n in want for n in ("s07", "s08", "s09", "s10")):
        W["J_dive"] = dive_jesse(W); show_in(char_objs(W["J_dive"]), [(fr("s07")[0], fr("s10")[1])])
        # cap was lifted off and set down on the roof before the dive
    
    return W

def build_town():
    """Fill the blocks around the bar with more copies of the building model (dim, closed shops)."""
    out = []
    src = bpy.data.collections.new("TownSrc"); bpy.context.scene.collection.children.link(src)
    root, ms = build_bar_ext(name="TownProto", lit=0.12)
    for o in [root] + ms:
        for c in o.users_collection: c.objects.unlink(o)
        src.objects.link(o)
    root.location = (0, 0, root.location.z)
    src.hide_render = False
    lc = bpy.context.view_layer.layer_collection.children["TownSrc"]; lc.exclude = True
    spots = [(-33.2, 0, 0), (33.2, 0, 0), (-49.8, 0, 0), (49.8, 0, 0)]
    spots += [(x, -14.85, 180) for x in (-41.5, -24.9, -8.3, 8.3, 24.9, 41.5)]
    spots += [(x, 23.0, 0) for x in (-41.5, -24.9, -8.3, 8.3, 24.9, 41.5)]
    for i, (x, y, r) in enumerate(spots):
        e = put(bpy.data.objects.new(f"Town{i}", None)); e.instance_type = 'COLLECTION'; e.instance_collection = src
        e.location = (x, y, 0); e.rotation_euler = (0, 0, math.radians(r)); out.append(e)
    # second street (behind) + cross streets so the town reads from the air
    asph = bpy.data.materials.get("Asphalt")
    out.append(box("Road2", (240, 8.4, 0.2), (0, 18.3, -0.25), asph))
    return out

# ---------------- SHOT 1: stuck upside down at the bend, phone at ear (X-ray) ----------------
def stuck_jesse(W, name, clip_items, f0, head_top_z=None, yaw=45.0):
    """A Jesse copy jammed head-down in the upper shaft, head at the bend."""
    P = W["P"]; c = make_jesse(); c.root.name = name
    for o in c.meshes: o["soot"] = 0.35
    seq = mocap.Sequence(30)
    for it in clip_items:
        kw = it[4] if len(it) > 4 else {}
        seq.add(it[0], it[1], it[2], blend=it[3] if len(it) > 3 else 0.4, **kw)
    res = mocap.apply(c.arm, seq, start_frame=f0, at=(0, 0), heading=yaw, plant_feet=False)
    c.res = res
    bpy.context.scene.frame_set(f0 + 2); bpy.context.view_layer.update()
    invert_char(c, None, yaw)
    bpy.context.scene.frame_set(f0 + 2); bpy.context.view_layer.update()
    lo, hi = bounds([o for o in c.meshes if not o.hide_render])
    # head-down: lowest point = top of the head -> rests just above the elbow floor
    target_low = P["bend"].z - CH["a"] + 0.06 if head_top_z is None else head_top_z
    cx = (lo[0] + hi[0]) / 2; cy = (lo[1] + hi[1]) / 2
    c.root.location += Vector((P["top"].x - cx, P["top"].y - cy, target_low - lo[2]))
    return c

def shot01(W):
    f0, f1 = fr("s01"); P = W["P"]
    # phone_answer: phone comes to the right ear ~1.8 s in the clip; start the clip so it is there from frame 1
    # the hand is at the ear 1.9-3.1 s in the clip: play that part slowly so it stays there for the whole shot
    sp = 1.2 / ((f1 - f0 + 10) / 30.0)
    j = stuck_jesse(W, "J_stuck1", [("phone_answer", 1.9, 3.1, 0.3, {"speed": sp})], f0)
    ph = smartphone("Phone1"); phone_to_ear(j, ph, f0 + 20)
    bpy.ops.object.light_add(type='POINT', location=(0, 0, 0)); L = bpy.context.object; L.name = "PhoneGlow1"
    L.data.energy = 6; L.data.color = (0.75, 0.85, 1.0); L.data.shadow_soft_size = 0.03
    L.parent = ph; L.location = (0, -0.05, 0)
    j.extra = [ph] + list(ph.children) + [L]
    show_in(char_objs(j), [(f0, f1)])
    W["J_stuck1"] = j
    # camera: tight on the upside-down face -> fast pull back through the cutaway -> push in on the phone
    bpy.context.scene.frame_set(f0); bpy.context.view_layer.update()
    def face(f):
        bpy.context.scene.frame_set(f); return j.arm.matrix_world @ j.bones["Head"].head
    hd0 = face(f0 + 1); body_c = Vector((P["top"].x, P["top"].y, P["bend"].z + 1.0))
    fA = F(T["rob"] - 0.25); fB = F(T["calling"] - 0.1)
    def cam_fn(f):
        if f < fA:   # pull back fast from the face to the whole jammed body
            u = ease_out(seg(f, f0, fA))
            loc = lerp(hd0 + Vector((0.15, -0.42, -0.05)), body_c + Vector((0.9, -2.9, -0.3)), u)
            tgt = lerp(hd0, body_c, u); return loc, tgt, 26 + 6 * u, 180.0 * (1 - u) * 0 + 0
        if f < fB:   # slow creep, keep moving
            u = ease_io(seg(f, fA, fB))
            loc = lerp(body_c + Vector((0.9, -2.9, -0.3)), body_c + Vector((0.5, -2.6, -0.5)), u)
            return loc, body_c + Vector((0, 0, -0.1 * u)), 32, 0.0
        u = ease_out(seg(f, fB, f1))  # push in on the phone at his ear
        hd = face(f); tgt = lerp(body_c + Vector((0, 0, -0.1)), hd, u)
        loc = lerp(body_c + Vector((0.5, -2.6, -0.5)), hd + Vector((0.35, -0.95, 0.1)), u)
        return loc, tgt, 32 + 8 * u, 0.0
    W["cam"].add(f0, f1, cam_fn)
    return [(f0, f1)]

# ---------------- SHOT 2: glide down from the night sky to the bar ----------------
def shot02(W):
    f0, f1 = fr("s02"); P = W["P"]
    a = Vector((-38, -46, 42)); b = Vector((7.0, -10.5, 6.5))
    ta = Vector((0, 4, 4)); tb = Vector((1.5, 1.5, 8.5))
    def cam_fn(f):
        u = ease_out(seg(f, f0, f1))
        # slight arc: come in over the roofs across the street
        loc = lerp(a, b, u) + Vector((0, 0, 6 * math.sin(u * math.pi)))
        return loc, lerp(ta, tb, u), 22 + 6 * u, 0.0
    W["cam"].add(f0, f1, cam_fn)
    return [(f0, f1)]

# ---------------- SHOTS 3-6: street, phone, door, window, ladder ----------------
DOOR = Vector((0.0, 0.0, 0.0))
def head_shake(c, res, at_frame, count=2, deg=14.0, cycle=0.5):
    """Small 'no' head shake layered on the mocap (allowed: small head turns)."""
    Tg = res.T; M = res.M.copy(); f0 = at_frame - res.frames[0]; n = int(count * cycle * 30)
    t = np.arange(len(M)) - f0
    env = np.where((t >= 0) & (t < n), np.sin(np.clip(t, 0, n) / max(n, 1) * math.pi), 0.0)
    w = np.where((t >= 0) & (t < n), np.sin(np.clip(t, 0, n) / max(n, 1) * math.pi * 2 * count), 0.0) * env
    P = mocap.target_fk(Tg, M, res.hips)
    for bone, share in (("Neck", 0.35), ("Head", 0.65)):
        ib = Tg.j(bone)
        if ib is None: continue
        up = P[:, Tg.map["Head"]] - P[:, Tg.map["Neck"]]
        R = mocap.rot_axis(up, np.radians(deg * share) * w)
        desc = {ib}
        for i in Tg.order:
            if Tg.parent[i] in desc: desc.add(i)
        for i in desc: M[:, i] = R @ M[:, i]
    res.M = M; mocap.write_action(Tg, M, res.hips, res.frames[0], res.action.name)

def street_jesse(W):
    """One Jesse for shots 3-6 on the sidewalk: sneak walk -> phone -> rub hands at the door -> to the window."""
    a3, _ = fr("s03"); _, b6 = fr("s06")
    c = make_jesse(); c.root.name = "J_street"
    L3 = (fr("s03")[1] - a3 + 1) / 30.0; L4 = (fr("s04")[1] - fr("s04")[0] + 1) / 30.0; L5 = (fr("s05")[1] - fr("s05")[0] + 1) / 30.0
    seq = mocap.Sequence(30)
    seq.add("walk_sneak", 0.6, 0.6 + L3 + 0.2)
    seq.add("look_at_device", 2.2, 2.2 + L4 + 0.2, blend=0.4, turn=90)
    seq.add("two_hand_work", 2.6, 2.6 + L5 + 0.4, blend=0.35)
    seq.add("walk_sneak", 1.2, 1.2 + 1.6, blend=0.4, turn=-90)
    seq.add("idle", 0.5, 2.5, blend=0.4, turn=90)
    res = mocap.apply(c.arm, seq, start_frame=a3, at=(0, 0), heading=90)
    # he stands right in front of the door, facing it, during shot 5
    place_char(c, fr("s05")[0] + 10, xy=(DOOR.x - 0.3, DOOR.y - 0.75), heading=180)
    c.res = res
    return c

def shot03(W):
    f0, f1 = fr("s03"); j = W["J_street"]
    def cam_fn(f):   # side tracking at his pace, pushing in on his face on "Jesse"
        bpy.context.scene.frame_set(f); h = j.arm.matrix_world @ j.bones["Head"].head
        u = ease_out(seg(f, f0, f1))
        loc = h + lerp((0.6, -3.2, -0.3), (0.35, -1.25, -0.05), u)
        return loc, h + Vector((0.15, 0, -0.12 * (1 - u))), 32 + 14 * u, 0.0
    W["cam"].add(f0, f1, cam_fn); return [(f0, f1)]

def shot04(W):
    f0, f1 = fr("s04"); j = W["J_street"]
    ph = smartphone("Phone4"); W["phone4"] = ph
    # phone held in the right hand at chest, screen up toward his face; the feed scrolls past a channel
    bpy.context.scene.frame_set(f0 + 8); bpy.context.view_layer.update()
    mw = j.arm.matrix_world
    hand = mw @ j.bones["RightHand"].head; mid = mw @ j.bones["RightHandMiddle1"].head
    head = mw @ j.bones["Head"].head
    pos = mid + (mid - hand).normalized() * 0.02 + Vector((0, 0, 0.025))
    view = (head - pos).normalized()
    y = -view                     # screen (-Y) faces his eyes
    z = (mid - hand).normalized(); z -= y * z.dot(y); z.normalize()
    x = y.cross(z).normalized()
    M = Matrix((x, y, z)).transposed().to_4x4(); M.translation = pos
    hold_at(j, ph, "RightHand", f0 + 8, M)
    feed = feed_screen_image("p4", rows=14)
    sm = bpy.data.materials[ph["screen_mat"]]; nt = sm.node_tree
    t = [n for n in nt.nodes if n.type == 'TEX_IMAGE'][0]; t.image = bpy.data.images.load(feed); t.extension = 'REPEAT'
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1, 0.5, 1)
    nt.links.new(tc.outputs["UV"], mp.inputs[0]); nt.links.new(mp.outputs[0], t.inputs[0])
    for f, v in ((f0, 0.0), (f1, 0.9)):
        mp.inputs["Location"].default_value[1] = v; mp.inputs["Location"].keyframe_insert("default_value", index=1, frame=f)
    for fc in nt.animation_data.action.fcurves:
        for k in fc.keyframe_points: k.interpolation = 'LINEAR'
    show_in([ph] + list(ph.children), [(f0, f1 + 2)])
    def cam_fn(f):   # macro insert on the hand + phone, slow creep
        bpy.context.scene.frame_set(f); p = ph.matrix_world.translation; hd = j.arm.matrix_world @ j.bones["Head"].head
        u = ease_io(seg(f, f0, f1))
        side = (p - hd); side.z = 0; side.normalize()
        loc = p + Vector((0, 0, 0.32 - 0.06 * u)) + side * (0.20 - 0.05 * u) + Vector((0.08, -0.1, 0))
        return loc, p, 40, 0.0
    W["cam"].add(f0, f1, cam_fn); return [(f0, f1)]

def shot05(W):
    f0, f1 = fr("s05"); j = W["J_street"]
    def cam_fn(f):   # over his shoulder, pushing toward the locked door
        bpy.context.scene.frame_set(f); mw = j.arm.matrix_world
        sh = mw @ j.bones["RightShoulder"].head; hd = mw @ j.bones["Head"].head
        u = ease_out(seg(f, f0, f1))
        loc = sh + Vector((0.45, -0.75, 0.18)) + Vector((-0.1, 0.35, 0)) * u
        return loc, Vector((DOOR.x - 0.1, 0.0, 1.3)), 28 - 2 * u, 0.0
    W["cam"].add(f0, f1, cam_fn); return [(f0, f1)]

def ladder_jesse(W):
    """Climb at the top of an extension ladder against the right side wall; the ladder matches the clip's rungs."""
    a, b = fr("s06"); fl = a + int((b - a) * 0.45)
    c = make_jesse(); c.root.name = "J_ladder"
    seq = mocap.Sequence(30); seq.add("climb_ladder_2", 1.6, 1.6 + (b - fl + 30) / 30.0)
    res = mocap.apply(c.arm, seq, start_frame=fl, at=(0, 0), heading=0, plant_feet=True)
    parts = mocap.fit_ladder(c.arm, res, None)
    C = mocap_to_world(c, res)                     # boxes were made in mocap space -> bring them onto the body
    for p in parts: p.matrix_world = C @ p.matrix_world
    bpy.context.view_layer.update()
    # whole climber + ladder: facing the right side wall (-X), climbing near the top of the ladder
    place_char(c, fl, xy=(6.15 + 0.62, 1.4), heading=-90, hips_z=12.29 - 1.5 + 0.95, extra=parts)
    rz = sorted({round(p.matrix_world.translation.z, 3) for p in parts if "rung" in p.name})
    rails = [p for p in parts if "rail" in p.name]
    rx = sum(p.matrix_world.translation.x for p in rails) / 2; ry = sum(p.matrix_world.translation.y for p in rails) / 2
    width = abs(rails[0].matrix_world.translation.y - rails[1].matrix_world.translation.y) - 0.05
    sp = rz[1] - rz[0] if len(rz) > 1 else 0.3
    for p in parts: bpy.data.objects.remove(p, do_unlink=True)
    allz = list(rz)
    while allz[0] - sp > 0.2: allz.insert(0, allz[0] - sp)
    while allz[-1] < 12.6: allz.append(allz[-1] + sp)
    lroot, lparts = ladder_rungs((rx, ry, 0.0), allz, width, top=13.3)
    c.res = res; c.ladder = [lroot] + lparts
    return c, fl

def shot06(W):
    f0, f1 = fr("s06"); j = W["J_street"]; jl, fl = W["J_ladder"]
    sh_door = f0 + 4; sh_win = f0 + int((fl - f0) * 0.62)
    head_shake(j, j.res, sh_door, 2, 16)
    head_shake(j, j.res, sh_win, 2, 16)
    def cam_fn(f):
        if f < fl:   # lateral dolly past the door to the window, he shakes his head at each
            u = ease_io(seg(f, f0, fl)); bpy.context.scene.frame_set(f); hd = j.arm.matrix_world @ j.bones["Head"].head
            loc = lerp((-1.2, -3.6, 1.7), (3.2, -3.4, 1.9), u)
            tgt = lerp((0.2, 0.0, 1.35), (3.0, 0.0, 1.5), u).lerp(hd, 0.35)
            return loc, tgt, 26, 0.0
        u = ease_out(seg(f, fl, f1)); bpy.context.scene.frame_set(f)   # crane up the ladder following him to the roof edge
        hd = jl.arm.matrix_world @ jl.bones["Hips"].head
        loc = lerp((9.8, -4.5, 5.0), hd + Vector((3.2, -3.4, 0.6)), u)
        return loc, hd + Vector((0, 0, 0.3)), 24, 0.0
    W["cam"].add(f0, f1, cam_fn)
    show_in(char_objs(jl) + jl.ladder, [(fl, f1)])
    return [(f0, f1)]



# ---------------- SHOTS 7-10: the dive, the tiny opening, the belly, the slide to the bend ----------------
def dive_jesse(W):
    """Stands beside the chimney, bends over it and kicks up into a handstand with his hands in the opening,
    then the whole body slides down the shaft (s08-s10) and jams at the bend."""
    P = W["P"]; a7, b7 = fr("s07"); _, b10 = fr("s10")
    c = make_jesse(); c.root.name = "J_dive"
    seq = mocap.Sequence(30)
    seq.add("handstand_flips", 8.85, 11.1, hold=(b10 - a7) / 30.0)
    res = mocap.apply(c.arm, seq, start_frame=a7, at=(0, 0), heading=0, plant_feet=False)
    c.res = res
    k_inv = a7 + int(0.95 * 30)          # fully inverted ~0.95 s in
    # inverted: hips straight above the opening; he started standing next to it on the roof
    place_char(c, k_inv, xy=(P["top"].x, P["top"].y))
    bpy.context.scene.frame_set(a7); lo, hi = bounds([o for o in c.meshes if not o.hide_render])
    c.root.location.z += W["roof_z"] - lo[2] + 0.002
    # slide: slow squeeze at the rim (s08-s09), then down the shaft to the bend (s10)
    bpy.context.scene.frame_set(k_inv); lo, hi = bounds([o for o in c.meshes if not o.hide_render])
    z0 = c.root.location.z
    a8, _ = fr("s08"); a10, _ = fr("s10")
    head_low_at_jam = P["bend"].z - CH["a"] + 0.06
    jam_dz = head_low_at_jam - lo[2]
    keys = [(k_inv, 0.0), (a8, -0.25), (a10 - 4, -0.85), (a10 + int((b10 - a10) * 0.55), jam_dz + 0.06), (a10 + int((b10 - a10) * 0.7), jam_dz), (b10, jam_dz)]
    for f, dz in keys:
        c.root.location.z = z0 + dz; c.root.keyframe_insert("location", index=2, frame=f)
    for fc in c.root.animation_data.action.fcurves:
        for kp in fc.keyframe_points: kp.interpolation = 'BEZIER'; kp.easing = 'EASE_IN_OUT'
    c.k_inv = k_inv
    return c

def shot07(W):
    f0, f1 = fr("s07"); P = W["P"]; j = W["J_dive"]
    top = P["top"]
    def cam_fn(f):   # top-down over the chimney, rotating as he goes in
        u = ease_out(seg(f, f0, f1)); ang = math.radians(-40 + 70 * u)
        r = 1.1 - 0.4 * u; h = 3.0 - 0.6 * u
        loc = top + Vector((math.sin(ang) * r, -math.cos(ang) * r, h))
        return loc, top + Vector((0, 0, 0.2)), 24, 0.0
    W["cam"].add(f0, f1, cam_fn); return [(f0, f1)]

def shot08(W):
    f0, f1 = fr("s08"); P = W["P"]; top = P["top"]
    def cam_fn(f):   # push in on the opening and down toward it - it is tiny
        u = ease_out(seg(f, f0, f1))
        loc = lerp(top + Vector((1.3, -1.6, 1.4)), top + Vector((0.42, -0.55, 0.55)), u)
        return loc, top + Vector((0, 0, -0.1)), 26 + 10 * u, 0.0
    W["cam"].add(f0, f1, cam_fn); return [(f0, f1)]

def shot09(W):
    f0, f1 = fr("s09"); P = W["P"]; top = P["top"]
    def cam_fn(f):   # side view at the rim: belly squeezing into the opening (pull back a little)
        u = ease_io(seg(f, f0, f1))
        loc = lerp(top + Vector((-0.2, -1.05, 0.15)), top + Vector((-0.55, -1.5, 0.3)), u)
        return loc, top + Vector((0, 0, 0.05 + 0.1 * u)), 30, 0.0
    W["cam"].add(f0, f1, cam_fn); return [(f0, f1)]

def shot10(W):
    f0, f1 = fr("s10"); P = W["P"]; j = W["J_dive"]
    def cam_fn(f):   # X-ray: follow him down the shaft, arrive at the bend as he jams
        bpy.context.scene.frame_set(f); hd = j.arm.matrix_world @ j.bones["Head"].head
        u = ease_out(seg(f, f0, f1))
        tgt = Vector((P["top"].x, P["top"].y, hd.z + 0.3))
        loc = tgt + lerp((1.4, -3.8, 1.2), (0.9, -2.6, 0.3), u)
        return loc, tgt, 28, 0.0
    W["cam"].add(f0, f1, cam_fn); return [(f0, f1)]

XRAY = ("s01", "s10", "s11", "s12", "s13", "s14", "s15", "s16")
SHOTS = {"s01": shot01, "s02": shot02, "s03": shot03, "s04": shot04, "s05": shot05, "s06": shot06,
         "s07": shot07, "s08": shot08, "s09": shot09, "s10": shot10}

def finalize(W, ranges_solid, ranges_xray=()):
    # solid building + chimney everywhere except the X-ray shots
    show_in(W["solid"], ranges_solid); show_in(W["xray"], list(ranges_xray))
    apply_visibility()

def render_range(tag, a, b, w, h, spp, W):
    setup_render(w, h, spp); sc = bpy.context.scene
    out = os.path.join(ROOT, "build", f"frames_{tag}"); os.makedirs(out, exist_ok=True)
    sc.render.use_overwrite = not os.environ.get("RESUME"); sc.render.use_placeholder = bool(os.environ.get("RESUME"))
    sc.frame_start, sc.frame_end = a, b
    sc.render.filepath = os.path.join(out, "f_")
    t0 = time.time(); bpy.ops.render.render(animation=True)
    print("RENDER_SECONDS", round(time.time() - t0, 1), "frames", b - a + 1)

if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:]
    tag, a, b, w, h, spp = argv[0], int(argv[1]), int(argv[2]), int(argv[3]), int(argv[4]), int(argv[5])
    want = argv[6].split(",") if len(argv) > 6 else list(SHOTS)
    W = build(want)
    solid = []; xray_r = []
    for n in want:
        rs = SHOTS[n](W)
        if n not in XRAY: solid += rs
        else: xray_r += rs
    finalize(W, solid, xray_r)
    W["cam"].bake(min(fr(n)[0] for n in want), max(fr(n)[1] for n in want))
    bpy.context.scene.frame_end = NF
    if os.environ.get("FRAMES"):
        out = os.path.join(ROOT, "build", f"frames_{tag}"); os.makedirs(out, exist_ok=True); setup_render(w, h, spp)
        for f in [int(x) for x in os.environ["FRAMES"].split(",")]:
            bpy.context.scene.frame_set(f); render(os.path.join(out, "f_%04d.png" % f))
    else:
        render_range(tag, a, b, w, h, spp, W)
