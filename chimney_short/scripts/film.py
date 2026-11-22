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
from mathutils import Quaternion

from timing import *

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
    per = {}
    for objs, ranges in VIS:
        for o in objs: per.setdefault(o.name, [o, []])[1].extend(ranges)
    for o, ranges in per.values():
        merged = []
        for a, b in sorted(ranges):
            if merged and a <= merged[-1][1] + 1: merged[-1] = (merged[-1][0], max(b, merged[-1][1]))
            else: merged.append((a, b))
        o.hide_render = True; o.keyframe_insert("hide_render", frame=1)
        for a, b in merged:
            o.hide_render = False; o.keyframe_insert("hide_render", frame=max(1, a))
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
    bpy.context.scene.frame_set(frame); bpy.context.view_layer.update()
    mw = c.arm.matrix_world
    hand = mw @ c.bones[side + "Hand"].head; mid = mw @ c.bones[side + "HandMiddle1"].head
    head = mw @ c.bones["Head"].head + (mw @ c.bones["HeadTop_End"].head - mw @ c.bones["Head"].head) * 0.35
    palm = (hand + mid) / 2
    dg = bpy.context.evaluated_depsgraph_get(); best = None
    for o in c.meshes:
        if o.hide_render: continue
        e = o.evaluated_get(dg); mi = e.matrix_world.inverted()
        ok, loc, nor, idx = e.ray_cast(mi @ palm, (mi.to_3x3() @ (head - palm)).normalized())
        if ok:
            w = e.matrix_world @ loc; d = (w - palm).length
            if best is None or d < best[0]: best = (d, w, (e.matrix_world.to_3x3() @ nor).normalized())
    surf, n = (best[1], best[2]) if best else (head + (palm - head).normalized() * 0.09, (palm - head).normalized())
    up = (mw @ c.bones["HeadTop_End"].head - mw @ c.bones["Head"].head).normalized()
    pos = surf + n * 0.006
    y = n                                           # phone back faces the palm, screen against the ear
    z = up - y * up.dot(y); z.normalize(); x = y.cross(z).normalized(); z = x.cross(y)
    M = Matrix((x, y, z)).transposed().to_4x4(); M.translation = pos + z * -0.055
    hold_at(c, ph, side + "Hand", frame, M)
    return

def _phone_to_ear_old(c, ph, frame, side="Right"):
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
    for sgn in (-1, 1):           # rails side by side along X (the climber faces +Y, the wall)
        x = sgn * (width / 2 + 0.012)
        web = box(f"Lweb{sgn}", (0.004, 0.075, top), (x, 0, top / 2), al, bevel=0.0015); web.parent = root; parts.append(web)
        for fy in (-1, 1):
            fl_ = box(f"Lfl{sgn}{fy}", (0.028, 0.004, top), (x - sgn * 0.012, fy * 0.036, top / 2), al, bevel=0.0012); fl_.parent = root; parts.append(fl_)
        ft = box(f"Lfoot{sgn}", (0.05, 0.095, 0.05), (x - sgn * 0.008, 0, 0.025), rub, bevel=0.01); ft.parent = root; parts.append(ft)
        cp = box(f"Lcap{sgn}", (0.035, 0.08, 0.03), (x - sgn * 0.008, 0, top - 0.015), rub, bevel=0.008); cp.parent = root; parts.append(cp)
    for i, z in enumerate(rung_z):
        r = cyl(f"Lrung{i}", 0.016, width + 0.02, (0, 0, z - 0.016), al, 16, rot=(0, math.radians(90), 0)); r.scale = (1, 1.15, 1)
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
        snap_ground(W["J_street"], a, b, 0.0)
    if "s06" in want: W["J_ladder"] = ladder_jesse(W)
    if any(n in want for n in ("s10", "s11", "s12", "s13", "s14")):
        W["J_stuck11"] = stuck_seq_11_14(W); show_in(char_objs(W["J_stuck11"]), [(fr("s10")[0], fr("s14")[1])])
    if "s14" in want:
        from interior import build_interior, interior_lights, build_fireplace, FP
        P = W["P"]
        W["XFP"] = build_fireplace(fp=dict(x=P["bend2"].x, wall_y=P["bend2"].y + 0.25 - 0.05, floor_z=0.0, ceil_z=4.0))
        n0 = set(bpy.data.objects)
        root, objs = build_interior(); Ls = interior_lights(); fpp = build_fireplace()
        new = [o for o in bpy.data.objects if o not in n0]
        for o in objs:
            if o.type == 'MESH':
                lo_, hi_ = bounds([o])
                if hi_[1] > FP["wall_y"] - 2.8 and lo_[1] < FP["wall_y"] - 0.4 and abs((lo_[0] + hi_[0]) / 2 - FP["x"]) < 1.6 and lo_[2] > 1.9 and hi_[2] < 3.7 and (hi_[0] - lo_[0]) < 2.5:
                    o.hide_render = True; o.hide_viewport = True
        piv = put(bpy.data.objects.new("INT_PIV", None))
        for o in new:
            if o.parent is None: o.parent = piv
        piv.location = (220, 0, -60)
        for L_ in Ls: L_.data.energy *= 0.35        # it is night - the bar is dark, only dim lights
        W["INT"] = dict(objs=[o for o in new if o.type in ('MESH', 'LIGHT') and not o.hide_viewport], fp=Vector((FP["x"] + 220, FP["wall_y"] - 0.5, FP["floor_z"] - 60)))
    if any(n in want for n in ("s18", "s19", "s20", "s21")):
        street_arrest(W)
    if any(n in want for n in ("s07", "s08", "s09")):
        W["J_dive"] = dive_jesse(W); show_in(char_objs(W["J_dive"]), [(fr("s07")[0], fr("s09")[1])])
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
    for _ in range(4):   # re-measure until he really is in the shaft (depsgraph can lag behind big moves)
        bpy.context.scene.frame_set(f0 + 3); bpy.context.scene.frame_set(f0 + 2); bpy.context.view_layer.update()
        lo, hi = bounds([o for o in c.meshes if not o.hide_render])
        d = Vector((P["top"].x - (lo[0] + hi[0]) / 2, P["top"].y - (lo[1] + hi[1]) / 2, target_low - lo[2]))
        if d.length < 0.01: break
        c.root.location += d
    return c

def fit_in_shaft(W, c, f0, f1, step=3):
    """Keep a stuck Jesse inside the brick shaft: pick the yaw that fits best, then per frame shift him
    sideways so nothing goes into the +X / -X / +Y walls (the -Y side is the open cutaway)."""
    P = W["P"]; a = CH["a"] - 0.012; cx, cy = P["top"].x, P["top"].y
    sc = bpy.context.scene; ms = [o for o in c.meshes if not o.hide_render]
    piv = Vector((cx, cy, 0))
    def pts_at(f):
        sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); return mocap._eval_points(mocap.body_meshes(c.arm), dg, 4)
    samples = list(range(f0, f1 + 1, max(1, (f1 - f0) // 5)))
    base = c.root.matrix_world.copy(); best = None
    for yaw in range(-60, 61, 10):
        c.root.matrix_world = Matrix.Translation(piv) @ Matrix.Rotation(math.radians(yaw), 4, 'Z') @ Matrix.Translation(-piv) @ base
        bpy.context.view_layer.update(); worst = 0
        for f in samples:
            q = pts_at(f); wx = q[:, 0].max() - q[:, 0].min(); wy = max(0, q[:, 1].max() - (q[:, 1].min()))
            worst = max(worst, wx - 2 * a, (q[:, 1].max() - q[:, 1].min()) - 2 * a - 0.25)
        if best is None or worst < best[0]: best = (worst, yaw)
    c.root.matrix_world = Matrix.Translation(piv) @ Matrix.Rotation(math.radians(best[1]), 4, 'Z') @ Matrix.Translation(-piv) @ base
    bpy.context.view_layer.update()
    x0, y0 = c.root.location.x, c.root.location.y
    if c.root.animation_data and c.root.animation_data.action:
        for fc in list(c.root.animation_data.action.fcurves):
            if fc.data_path == "location" and fc.array_index in (0, 1): c.root.animation_data.action.fcurves.remove(fc)
    offs = []
    fs = list(range(f0, f1 + 1, step)) + ([f1] if (f1 - f0) % step else [])
    for f in fs:
        q = pts_at(f)
        dx = cx - (q[:, 0].max() + q[:, 0].min()) / 2
        dy = min(0.0, (cy + a) - q[:, 1].max())          # pull back from the far wall toward the open side
        offs.append((f, dx, dy))
    for f, dx, dy in offs:
        c.root.location.x, c.root.location.y = x0 + dx, y0 + dy
        c.root.keyframe_insert("location", index=0, frame=f); c.root.keyframe_insert("location", index=1, frame=f)
    return best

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
    fit_in_shaft(W, j, f0, f1)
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
            loc = lerp(hd0 + Vector((0.15, -0.42, -0.05)), body_c + Vector((0.7, -2.3, -0.3)), u)
            tgt = lerp(hd0, body_c, u); return loc, tgt, 26 + 6 * u, 180.0 * (1 - u) * 0 + 0
        if f < fB:   # slow creep, keep moving
            u = ease_io(seg(f, fA, fB))
            loc = lerp(body_c + Vector((0.7, -2.3, -0.3)), body_c + Vector((0.4, -2.05, -0.45)), u)
            return loc, body_c + Vector((0, 0, -0.1 * u)), 32, 0.0
        u = ease_out(seg(f, fB, f1))  # push in on the phone at his ear
        hd = face(f); tgt = lerp(body_c + Vector((0, 0, -0.1)), hd, u)
        loc = lerp(body_c + Vector((0.4, -2.05, -0.45)), hd + Vector((0.35, -0.95, 0.1)), u)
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
    place_char(c, fl, xy=(6.3, -0.95), heading=180, hips_z=12.29 - 1.5 + 0.95, extra=parts)
    rz = sorted({round(p.matrix_world.translation.z, 3) for p in parts if "rung" in p.name})
    rails = [p for p in parts if "rail" in p.name]
    rx = sum(p.matrix_world.translation.x for p in rails) / 2; ry = sum(p.matrix_world.translation.y for p in rails) / 2
    width = (rails[0].matrix_world.translation - rails[1].matrix_world.translation).length - 0.05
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
        loc = lerp((8.5, -5.5, 6.0), hd + Vector((1.2, -2.1, 0.1)), u)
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
    f0, f1 = fr("s10"); P = W["P"]; j = W["J_stuck11"]
    def cam_fn(f):   # X-ray: follow him down the shaft, arrive at the bend as he jams
        bpy.context.scene.frame_set(f); hd = j.arm.matrix_world @ j.bones["Head"].head
        u = ease_out(seg(f, f0, f1))
        tgt = Vector((P["top"].x, P["top"].y, hd.z + 0.3))
        loc = tgt + lerp((0.8, -2.3, 0.6), (0.5, -1.6, 0.2), u)
        return loc, tgt, 28, 0.0
    W["cam"].add(f0, f1, cam_fn); return [(f0, f1)]

# ---------------- SHOTS 11-16: stuck in the dark, can't go up / down, the phone, 911 ----------------
def shot_len(n): a, b = fr(n); return (b - a + 1) / 30.0

def stuck_seq_11_14(W):
    """One stuck Jesse for s11-s14: looks around (face), still in the dark, arm reaching (wave) toward the bend."""
    a, _ = fr("s10"); _, b = fr("s14")
    items = [("idle", 0.5, 0.5 + shot_len("s10"), 0.3),
             ("look_around", 0.5, 0.5 + shot_len("s11") + 0.3, 0.3),
             ("idle", 0.5, 0.5 + shot_len("s12") + shot_len("s13") + 0.3, 0.4),
             ("wave", 0.8, 0.8 + shot_len("s14") + 0.5, 0.35)]
    j = stuck_jesse(W, "J_stuck11", items, a)
    fit_in_shaft(W, j, a, b)
    # s10: he slides down the shaft from just under the rim and jams at the bend
    P = W["P"]; a10, b10 = fr("s10"); zj = j.root.location.z
    bpy.context.scene.frame_set(a10); lo, hi = bounds([o for o in j.meshes if not o.hide_render])
    rise = (P["top"].z - 0.4) - hi[2]
    for f, dz in ((a10, rise), (a10 + int((b10 - a10) * 0.5), 0.06), (a10 + int((b10 - a10) * 0.62), 0.0)):
        j.root.location.z = zj + dz; j.root.keyframe_insert("location", index=2, frame=f)
    for fc in j.root.animation_data.action.fcurves:
        if fc.array_index == 2:
            for k in fc.keyframe_points: k.interpolation = 'BEZIER'; k.easing = 'EASE_IN_OUT'
    return j

def eye_glow(j, f_on, f_off, strength=0.9):
    for o in j.meshes:
        for sl in o.material_slots:
            if sl.material and sl.material.name.startswith("Wolf3D_Eye"):
                p = [n for n in sl.material.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'][0]
                src = p.inputs["Base Color"].links[0].from_socket if p.inputs["Base Color"].links else None
                if src: sl.material.node_tree.links.new(src, p.inputs["Emission Color"])
                sock = p.inputs["Emission Strength"]
                for f, v in ((f_on - 6, 0.0), (f_on + 6, strength), (f_off - 4, strength), (f_off + 2, 0.0)):
                    sock.default_value = v; sock.keyframe_insert("default_value", frame=f)

def darken(W, f0, f1):
    """'In the dark': the X-ray glow and the moon fade down, then come back."""
    moon = W["moon"]; wbg = bpy.context.scene.world.node_tree.nodes["Background"].inputs[1]
    gm = bpy.data.materials.get("XRayGhost"); em = [n for n in gm.node_tree.nodes if n.type == 'EMISSION'][0].inputs[1]
    base = (moon.data.energy, wbg.default_value, em.default_value)
    for f, k in ((f0 - 1, 1.0), (f0 + 10, 0.08), (f1 - 3, 0.08), (f1 + 6, 1.0)):
        moon.data.energy = base[0] * max(k, 0.25); moon.data.keyframe_insert("energy", frame=f)
        wbg.default_value = base[1] * k; wbg.keyframe_insert("default_value", frame=f)
        em.default_value = base[2] * k; em.keyframe_insert("default_value", frame=f)

def shot11(W):
    f0, f1 = fr("s11"); j = W["J_stuck11"]; P = W["P"]
    def cam_fn(f):   # turn with him to his upside-down face, pushing in
        bpy.context.scene.frame_set(f); hd = j.arm.matrix_world @ j.bones["Head"].head
        u = ease_out(seg(f, f0, f1)); ang = math.radians(35 - 30 * u)
        r = 1.5 - 0.95 * u
        loc = hd + Vector((math.sin(ang) * r, -math.cos(ang) * r, 0.05))
        return loc, hd, 30 + 10 * u, 0.0
    W["cam"].add(f0, f1, cam_fn); return [(f0, f1)]

def shot12(W):
    f0, f1 = fr("s12"); j = W["J_stuck11"]
    darken(W, f0, f1); eye_glow(j, f0, f1)
    def cam_fn(f):   # slow pull back in the dark - only the eyes and moonlight
        bpy.context.scene.frame_set(f); hd = j.arm.matrix_world @ j.bones["Head"].head
        u = ease_io(seg(f, f0, f1))
        loc = hd + Vector((0.12, -0.55 - 0.35 * u, 0.05 + 0.15 * u))
        return loc, hd + Vector((0, 0, 0.08 * u)), 40, 0.0
    W["cam"].add(f0, f1, cam_fn); return [(f0, f1)]

def shot13(W):
    f0, f1 = fr("s13"); j = W["J_stuck11"]; P = W["P"]
    def cam_fn(f):   # crane up the cutaway from his hands to the small square of sky far above
        bpy.context.scene.frame_set(f); hip = j.arm.matrix_world @ j.bones["Hips"].head
        u = ease_out(seg(f, f0, f1))
        loc = lerp(hip + Vector((0.05, -0.75, -0.55)), hip + Vector((0.04, -0.42, -0.25)), u)
        tgt = lerp(hip + Vector((0, 0, 0.8)), P["top"] + Vector((0, 0, 0.3)), u)
        return loc, tgt, 22, 0.0
    W["cam"].add(f0, f1, cam_fn); return [(f0, f1)]

def shot14(W):
    f0, f1 = fr("s14"); j = W["J_stuck11"]; P = W["P"]; I = W["INT"]
    fm = f0 + int((f1 - f0) * 0.62)
    fx = I["fp"]
    def cam_fn(f):
        if f < fm:   # dive from his reaching hand down the lower shaft (X-ray)
            bpy.context.scene.frame_set(f); hn = j.arm.matrix_world @ j.bones["RightHand"].head
            u = ease_io(seg(f, f0, fm))
            tgt = lerp(hn, P["bottom"] + Vector((0, 0, 0.6)), u)
            loc = lerp(hn + Vector((0.6, -1.3, 0.4)), P["bottom"] + Vector((0.5, -1.4, 1.6)), u)
            return loc, tgt, 26, 0.0
        u = ease_out(seg(f, fm, f1))   # ... and out of the fireplace inside the dark bar
        a = fx + Vector((0, -0.35, 0.65)); b = fx + Vector((0.35, -2.4, 1.0))
        return lerp(a, b, u), fx + Vector((0, 0.1, 0.4)), 18 + 6 * u, 0.0
    W["cam"].add(f0, f1, cam_fn)
    show_in(W["XFP"], [(f0, fm - 1)]); show_in(I["objs"], [(fm, f1)])
    return [(f0, f1)]

def shot15(W):
    f0, f1 = fr("s15"); P = W["P"]
    L = shot_len("s15")
    j = stuck_jesse(W, "J_stuck15", [("pay_handover", 1.0, 3.0, 0.3, {"speed": 2.0 / (L + 0.3)})], f0)
    ph = smartphone("Phone15"); fgrab = f0 + int((1.5 - 1.0) / (2.0 / (L + 0.3)) * 30)
    bpy.context.scene.frame_set(fgrab + 12); bpy.context.view_layer.update()
    mw = j.arm.matrix_world; hand = mw @ j.bones["RightHand"].head; mid = mw @ j.bones["RightHandMiddle1"].head
    z = (mid - hand).normalized(); y = Vector((0, -1, 0)); y -= z * y.dot(z); y.normalize(); x = y.cross(z)
    M = Matrix((x, y, z)).transposed().to_4x4(); M.translation = mid + z * 0.03
    hold_at(j, ph, "RightHand", fgrab + 12, M)
    fit_in_shaft(W, j, f0, f1)
    show_in(char_objs(j), [(f0, f1)]); show_in([ph] + list(ph.children), [(fgrab, f1)])
    fA = f0 + int((f1 - f0) * 0.5)
    def cam_fn(f):
        bpy.context.scene.frame_set(f); hn = j.arm.matrix_world @ j.bones["RightHand"].head
        if f < fA:   # macro on the hand working the phone out of his pocket
            u = ease_io(seg(f, f0, fA)); hd_ = j.arm.matrix_world @ j.bones["Head"].head; t_ = hn.lerp(hd_, 0.3)
            return t_ + Vector((0.05, -1.05 + 0.15 * u, 0.1)), t_, 32, 0.0
        u = ease_out(seg(f, fA, f1)); hd = j.arm.matrix_world @ j.bones["Head"].head   # pull back as the phone comes out
        tgt = hn.lerp(hd, 0.35 * u)
        return tgt + Vector((0.05 + 0.1 * u, -0.6 - 0.7 * u, 0.1)), tgt, 38 - 8 * u, 0.0
    W["cam"].add(f0, f1, cam_fn); W["J_stuck15"] = j
    return [(f0, f1)]

def shot16(W):
    f0, f1 = fr("s16"); P = W["P"]
    L = shot_len("s16")
    # dialing at chest 1.4-2.6 s, then the left hand brings the phone to the ear 3.0-4.0 s
    j = stuck_jesse(W, "J_stuck16", [("phone_dial", 1.3, 4.2, 0.3, {"speed": 2.9 / (L + 0.3)})], f0)
    ph = smartphone("Phone16"); sp = 2.9 / (L + 0.3)
    fdial = f0 + int((1.9 - 1.3) / sp * 30); fear = f0 + int((3.5 - 1.3) / sp * 30)
    bpy.context.scene.frame_set(fdial); bpy.context.view_layer.update()
    mw = j.arm.matrix_world; hand = mw @ j.bones["LeftHand"].head; mid = mw @ j.bones["LeftHandMiddle1"].head
    idx = mw @ j.bones["LeftHandIndex1"].head; pk = mw @ j.bones["LeftHandPinky1"].head
    hd = mw @ j.bones["Head"].head
    pn = (idx - pk).cross(mid - hand).normalized()
    if pn.dot(hd - hand) < 0: pn = -pn                      # palm side faces his eyes
    z = (mid - hand).normalized(); y = -pn; x = y.cross(z).normalized(); z = x.cross(y)
    pos = (hand + mid) / 2 + pn * 0.032 + z * 0.03
    M = Matrix((x, y, z)).transposed().to_4x4(); M.translation = pos
    hold_at(j, ph, "LeftHand", fdial, M)
    fit_in_shaft(W, j, f0, f1)
    show_in(char_objs(j) + [ph] + list(ph.children), [(f0, f1)])
    W["J_stuck16"] = j
    fB = F(T["911"] + 0.8)
    def cam_fn(f):
        bpy.context.scene.frame_set(f); p = ph.matrix_world.translation; hd = j.arm.matrix_world @ j.bones["Head"].head
        if f < fB:   # close on the screen as the thumb taps three times
            u = ease_io(seg(f, f0, fB)); n = ph.matrix_world.to_3x3() @ Vector((0, -1, 0))
            return p + n * (0.3 - 0.06 * u), p, 40, 0.0
        u = ease_out(seg(f, fB, f1))   # ... then to his embarrassed face with the phone at his ear
        tgt = p.lerp(hd, 0.6)
        return tgt + Vector((0.35 + 0.15 * u, -0.7 - 0.2 * u, 0.05)), tgt, 40, 0.0
    W["cam"].add(f0, f1, cam_fn)
    return [(f0, f1)]

# ---------------- SHOTS 17-21: rescue, arrest, photo, Santa hat, drive-off ----------------
STREET_CAR = Vector((-7.5, -4.15, 0.0))     # police car at the curb, facing -X
def pin_xy(c, f0, f1, xy):
    """Root offsets so the hips stay over xy (used where the set can't allow the clip's travel)."""
    for f in range(f0, f1 + 1):
        h = world_hips(c, f); c.root.location.x += xy[0] - h.x; c.root.location.y += xy[1] - h.y
        c.root.keyframe_insert("location", index=0, frame=f); c.root.keyframe_insert("location", index=1, frame=f)

def snap_ground(c, f0, f1, z):
    """Per frame: the lowest point of the body touches the floor at z (no floating, no sinking)."""
    z0 = c.root.location.z; offs = []
    for f in range(f0, f1 + 1):
        bpy.context.scene.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
        q = mocap._eval_points(mocap.body_meshes(c.arm), dg, 3); offs.append((f, z - q[:, 2].min()))
    for f, dz in offs:
        c.root.location.z = z0 + dz; c.root.keyframe_insert("location", index=2, frame=f)

def ground_on(c, f, z):
    bpy.context.scene.frame_set(f); lo, hi = bounds([o for o in c.meshes if not o.hide_render]); c.root.location.z += z - lo[2]

def apply_clip(c, items, f0, plant=True):
    seq = mocap.Sequence(30)
    for it in items:
        kw = it[4] if len(it) > 4 else {}
        seq.add(it[0], it[1], it[2], blend=it[3] if len(it) > 3 else 0.4, **kw)
    c.res = mocap.apply(c.arm, seq, start_frame=f0, at=(0, 0), heading=0, plant_feet=plant); return c.res

def shot17(W):
    f0, f1 = fr("s17"); P = W["P"]; rz = W["roof_z"]; L = shot_len("s17")
    # the chimney top is broken open: a short stump + loose bricks on the roof
    stump, scrown, _ = build_chimney(rz + 0.06, name="ChimneyStump", zmin=rz - 0.45)
    bricks = []
    import random as _r; rr = _r.Random(4)
    for i in range(9):
        b = loose_brick(f"RoofBrick{i}"); b.location = (P["top"].x + rr.uniform(0.7, 1.5) * (1 if i % 2 else -1), P["top"].y + rr.uniform(-0.9, 0.9), rz + 0.0325 + (0.065 if i == 8 else 0))
        b.rotation_euler = (0, 0, rr.uniform(0, 3.14)); bricks.append(b)
    W["broken"] = [stump] + scrown + bricks
    # Jesse comes up out of the hole (pulled up), firefighter in front pulls him by the arms, the second one clears bricks
    j = make_jesse(); j.root.name = "J_rescue"
    for o in j.meshes: o["soot"] = 0.6
    bpy.ops.object.light_add(type='AREA', location=(P["top"].x - 2.5, P["top"].y - 3.0, rz + 3.0)); Af = bpy.context.object
    Af.data.energy = 0; Af.data.size = 2.5; Af.data.color = (0.85, 0.9, 1.0); Af.data.keyframe_insert("energy", frame=f0 - 1)
    Af.rotation_euler = (Vector((P["top"].x, P["top"].y, rz + 1)) - Af.location).to_track_quat('-Z', 'Y').to_euler()
    Af.data.energy = 450; Af.data.keyframe_insert("energy", frame=f0); Af.data.keyframe_insert("energy", frame=f1)
    Af.data.energy = 0; Af.data.keyframe_insert("energy", frame=f1 + 1)
    for fc in Af.data.animation_data.action.fcurves:
        for k in fc.keyframe_points: k.interpolation = 'CONSTANT'
    apply_clip(j, [("pulled_up", 3.1, 3.1 + L * 1.25 + 0.3, 0.3, {"speed": 1.25})], f0, plant=False)
    place_char(j, f0, xy=(P["top"].x, P["top"].y), heading=0); ground_on(j, f0, rz - 0.42)
    pin_xy(j, f0, f1 + 2, (P["top"].x, P["top"].y))
    ff1 = make_mr("ff1", "FF1_roof"); apply_clip(ff1, [("pull_up_person", 3.3, 3.3 + L * 1.25 + 0.3, 0.3, {"speed": 1.25})], f0)
    place_char(ff1, f0, xy=(P["top"].x, P["top"].y - 0.95), heading=180); ground_on(ff1, f0, rz)
    ff2 = make_mr("ff2", "FF2_roof"); apply_clip(ff2, [("place_object", 2.8, 2.8 + L + 0.3, 0.3)], f0)
    place_char(ff2, f0, xy=(P["top"].x + 1.05, P["top"].y + 0.35), heading=-100); ground_on(ff2, f0, rz)
    # fire truck in the street below, light bar flashing (red only - no random colours)
    ft, fms = fire_truck((P["top"].x - 1.0, -7.7, 0), 0)
    flash = []
    for i, dx in enumerate((-1.2, 1.2)):
        bpy.ops.object.light_add(type='POINT', location=(P["top"].x - 1.0 + 3.3 + dx * 0.3, -7.7 + dx, 3.7)); Lg = bpy.context.object
        Lg.data.color = (1.0, 0.08, 0.05); Lg.data.shadow_soft_size = 0.2; flash.append(Lg)
        for f in range(f0 - 30, NF + 1, 8):
            Lg.data.energy = 900 if ((f // 8) + i) % 2 == 0 else 60; Lg.data.keyframe_insert("energy", frame=f)
    W["truck"] = [o for o in fms] + flash
    show_in(char_objs(j) + char_objs(ff1) + char_objs(ff2), [(f0, f1)])
    snap_ground(ff1, f0, f1, rz); snap_ground(ff2, f0, f1, rz)
    W["J_rescue"] = j; W["FF1_roof"] = ff1; W["FF2_roof"] = ff2
    def cam_fn(f):   # low on the roof: fire-truck lights below, push to the lift
        u = ease_out(seg(f, f0, f1))
        tgt = Vector((P["top"].x, P["top"].y - 0.45, rz + 0.85 + 0.35 * u))
        loc = tgt + lerp((-2.2, -1.6, 0.1), (-1.4, -1.0, 0.25), u)
        return loc, tgt, 22, -8.0 * (1 - u)
    W["cam"].add(f0, f1, cam_fn); return [(f0, f1)]

def arms_behind_back(c, f_on, name):
    """Hands-behind-the-back hold for the cuffing (approved exception): two-bone IK on each arm to wrist
    targets just behind the lower back, poles out to the sides and back so the elbows bend naturally."""
    ems = {}
    for side, sx in (("Left", 1), ("Right", -1)):
        tgt = put(bpy.data.objects.new(f"{name}_{side}_wrist", None)); pole = put(bpy.data.objects.new(f"{name}_{side}_pole", None))
        tgt.parent = c.arm; tgt.parent_type = 'BONE'; tgt.parent_bone = c.bones["Hips"].name
        pole.parent = c.arm; pole.parent_type = 'BONE'; pole.parent_bone = c.bones["Hips"].name
        bpy.context.view_layer.update()
        hp = c.arm.matrix_world @ c.bones["Hips"].head
        fwd_h = world_heading(c, f_on); fv = Vector((math.sin(math.radians(fwd_h)), -math.cos(math.radians(fwd_h)), 0))
        right = fv.cross(Vector((0, 0, 1)))
        tw = hp + fv * -0.17 + right * (-0.045 * sx) + Vector((0, 0, 0.02))
        pw = hp + fv * -0.55 + right * (-0.45 * sx) + Vector((0, 0, 0.35))
        tgt.matrix_world = Matrix.Translation(tw); pole.matrix_world = Matrix.Translation(pw)
        pb = c.bones[side + "ForeArm"]
        k = pb.constraints.new('IK'); k.target = tgt; k.pole_target = pole; k.chain_count = 2; k.pole_angle = math.radians(-90 if sx > 0 else -90)
        k.influence = 0.0; k.keyframe_insert("influence", frame=f_on - 8); k.influence = 1.0; k.keyframe_insert("influence", frame=f_on + 6)
        ems[side] = tgt
    return ems

def street_arrest(W):
    """Jesse + two officers on the sidewalk by the police car for s18-s20."""
    a, _ = fr("s18"); _, b = fr("s20")
    j = make_jesse(); j.root.name = "J_arrest"
    for o in j.meshes: o["soot"] = 0.55
    apply_clip(j, [("idle_standing", 10.6, 10.6 + (b - a) / 30.0 + 0.3, 0.3)], a)
    jx, jy = STREET_CAR.x - 0.6, -1.95
    place_char(j, a, xy=(jx, jy), heading=0); ground_on(j, a, 0.0)
    wr = arms_behind_back(j, a + 10, "Jcuff")
    c1 = make_mr("cop1", "Cop1"); apply_clip(c1, [("two_hand_work", 2.6, 2.6 + shot_len("s18") + 0.3, 0.3), ("idle", 0.5, 0.5 + shot_len("s19") + 0.4, 0.4), ("hang_picture", 1.1, 1.1 + shot_len("s20") + 0.4, 0.35)], a)
    place_char(c1, a, xy=(jx + 0.12, jy + 0.78), heading=0); ground_on(c1, a, 0.0)
    c2 = make_mr("cop2", "Cop2"); apply_clip(c2, [("idle", 0.5, 0.5 + shot_len("s18") + 0.3, 0.3), ("look_at_device", 2.2, 2.2 + shot_len("s19") + 0.3, 0.4), ("idle", 0.8, 0.8 + shot_len("s20") + 0.4, 0.4)], a)
    place_char(c2, a, xy=(jx - 1.55, jy + 0.15), heading=90); ground_on(c2, a, 0.0)
    cuffs, _ = handcuffs("Cuffs18")
    mid = (wr["Left"].matrix_world.translation + wr["Right"].matrix_world.translation) / 2
    cuffs.parent = j.arm; cuffs.parent_type = 'BONE'; cuffs.parent_bone = j.bones["Hips"].name
    bpy.context.view_layer.update(); cuffs.matrix_world = Matrix.Translation(mid) @ Matrix.Rotation(math.radians(90), 4, 'X')
    pc, pms = police_car(STREET_CAR, 90)
    W.update(J_arrest=j, Cop1=c1, Cop2=c2, cuffs=cuffs, pcar=pc, pcar_ms=pms)
    for c_ in (j, c1, c2): snap_ground(c_, a, b, 0.0)
    show_in(char_objs(j) + char_objs(c2), [(a, b)]); show_in(char_objs(c1), [(a, fr("s19")[1])])
    show_in([cuffs] + list(cuffs.children), [(a + 18, b)])
    return j

def shot18(W):
    f0, f1 = fr("s18"); j = W["J_arrest"]
    def cam_fn(f):   # macro on the cuffs closing, then pull back to the sooty face + police car
        bpy.context.scene.frame_set(f); cpos = W["cuffs"].matrix_world.translation; hd = j.arm.matrix_world @ j.bones["Head"].head
        u = ease_out(seg(f, f0, f1)); tgt = cpos.lerp(hd, 0.55 * u)
        return tgt + lerp((0.75, 0.25, 0.05), (1.7, -1.3, 0.25), u), tgt, 34 - 6 * u, 0.0
    W["cam"].add(f0, f1, cam_fn); return [(f0, f1)]

def shot19(W):
    f0, f1 = fr("s19"); c2 = W["Cop2"]; j = W["J_arrest"]
    ph = smartphone("Phone19"); fh = f0 + 10
    bpy.context.scene.frame_set(fh); bpy.context.view_layer.update()
    mw = c2.arm.matrix_world; hand = mw @ c2.bones["RightHand"].head; mid = mw @ c2.bones["RightHandMiddle1"].head
    jh = j.arm.matrix_world @ j.bones["Head"].head
    pos = mid + (mid - hand).normalized() * 0.02 + Vector((0, 0, 0.03))
    y = (jh - pos).normalized()   # camera lenses (back, +Y) toward Jesse, screen toward the officer
    z = Vector((0, 0, 1)); z -= y * z.dot(y); z.normalize(); x = y.cross(z).normalized()
    M = Matrix((x, y, z)).transposed().to_4x4(); M.translation = pos
    hold_at(c2, ph, "RightHand", fh, M)
    W["phone19"] = ph
    show_in([ph] + list(ph.children), [(f0, f1)])
    def cam_fn(f):   # past the officer's shoulder onto the photo on his screen
        bpy.context.scene.frame_set(f); p = ph.matrix_world.translation; sh = c2.arm.matrix_world @ c2.bones["RightShoulder"].head
        u = ease_out(seg(f, f0, f1)); n = ph.matrix_world.to_3x3() @ Vector((0, -1, 0))
        side = n.cross(Vector((0, 0, 1))).normalized()
        a = p + n * 0.55 + side * 0.75 + Vector((0, 0, 0.35)); b = p + n * 0.2 + side * 0.22 + Vector((0, 0, 0.1))
        return lerp(a, b, u), p.lerp(j.arm.matrix_world @ j.bones["Head"].head, 0.45 * (1 - u)), 30 + 10 * u, 0.0
    W["cam"].add(f0, f1, cam_fn); return [(f0, f1)]

def shot20(W):
    f0, f1 = fr("s20"); j = W["J_arrest"]
    # an officer (same look as Cop1) beside Jesse, facing him, reaches up and puts the hat on his head
    c1 = make_mr("cop1", "Cop1b"); apply_clip(c1, [("hang_picture", 1.1, 1.1 + shot_len("s20") + 0.4, 0.35)], f0)
    jh = world_hips(j, f0)
    place_char(c1, f0, xy=(jh.x - 0.62, jh.y + 0.1), heading=-90); ground_on(c1, f0, 0.0)
    zs = [(c1.arm.matrix_world @ c1.bones["RightHand"].head).z if (bpy.context.scene.frame_set(f) or True) else 0 for f in range(f0 + 6, f0 + int((f1 - f0) * 0.55))]
    fland = f0 + 6 + int(np.argmax(zs))
    bpy.context.scene.frame_set(fland); bpy.context.view_layer.update()
    hat_h = santa_hat("HatHand"); hat_j = santa_hat("HatHead"); fit_hat(j, hat_j, (-6, 0, 200))
    palm = (c1.arm.matrix_world @ c1.bones["RightHand"].head + c1.arm.matrix_world @ c1.bones["RightHandMiddle1"].head) / 2
    tgt = hat_j.matrix_world.translation + Vector((0, 0, 0.13))
    # move him so the palm is over the hat, but never closer than a safe body gap
    d = Vector((tgt.x - palm.x, tgt.y - palm.y, 0)); hp = world_hips(c1, fland); jhp = world_hips(j, fland)
    for k in range(20):
        nh = hp + d; gap = (Vector((nh.x, nh.y, 0)) - Vector((jhp.x, jhp.y, 0))).length
        if gap >= 0.5: break
        d *= 0.9
    c1.root.location.x += d.x; c1.root.location.y += d.y
    bpy.context.view_layer.update()
    print("HAT reach gap", round(((c1.arm.matrix_world @ c1.bones["RightHand"].head) - tgt).length, 3), "hips gap", round((world_hips(c1, fland) - jhp).length, 3))
    snap_ground(c1, f0, f1, 0.0)
    show_in(char_objs(c1), [(f0, f1)]); W["Cop1b"] = c1
    # toss: the hat sits in his hand; at the release frame (hand moving toward Jesse, closest to his head) it leaves the hand
    # and flies a short arc onto the head, landing at fland
    hd_j = lambda f: (bpy.context.scene.frame_set(f) or True) and (j.arm.matrix_world @ j.bones["Head"].head)
    dists = []
    for f in range(f0 + 4, f0 + int((f1 - f0) * 0.4)):
        bpy.context.scene.frame_set(f); h = c1.arm.matrix_world @ c1.bones["RightHand"].head
        dists.append(((h - (j.arm.matrix_world @ j.bones["Head"].head)).length, f))
    frel = min(dists)[1]; fland = frel + 12
    bpy.context.scene.frame_set(fland); bpy.context.view_layer.update()
    end_mw = hat_j.matrix_world.copy()
    bpy.context.scene.frame_set(frel); bpy.context.view_layer.update()
    palm = (c1.arm.matrix_world @ c1.bones["RightHand"].head + c1.arm.matrix_world @ c1.bones["RightHandMiddle1"].head) / 2
    start_mw = Matrix.Translation(palm + Vector((0, 0, 0.05))) @ end_mw.to_3x3().to_4x4()
    hat_h.matrix_world = start_mw
    hold_at(c1, hat_h, "RightHand", frel, start_mw.copy())
    fly = santa_hat("HatFly")
    for f in range(frel, fland + 1):
        u = (f - frel) / max(1, fland - frel); bpy.context.scene.frame_set(f)
        endp = j.arm.matrix_world @ j.bones["Head"].head + (end_mw.translation - hd_j(fland))
        p_ = start_mw.translation.lerp(endp, u) + Vector((0, 0, 0.25 * math.sin(math.pi * u)))
        q = start_mw.to_quaternion().slerp(end_mw.to_quaternion(), u) @ Quaternion((0, 0, 1), math.radians(160 * (1 - u)))
        fly.matrix_world = Matrix.Translation(p_) @ q.to_matrix().to_4x4() @ Matrix.Diagonal(end_mw.to_scale().to_4d() if False else (*end_mw.to_scale(), 1.0))
        fly.keyframe_insert("location", frame=f); fly.keyframe_insert("rotation_euler", frame=f); fly.keyframe_insert("scale", frame=f)
    show_in([hat_h] + list(hat_h.children), [(f0, frel - 1)]); show_in([fly] + list(fly.children), [(frel, fland - 1)])
    show_in([hat_j] + list(hat_j.children), [(fland, f1)])
    W["hat_j"] = hat_j
    def cam_fn(f):   # push in on his face as the hat lands
        bpy.context.scene.frame_set(f); hd = j.arm.matrix_world @ j.bones["Head"].head
        u = ease_out(seg(f, f0, f1)); tgt = hd + Vector((0, 0, 0.06))
        return tgt + lerp((0.9, -1.9, 0.15), (0.25, -0.75, 0.0), u), tgt, 32 + 18 * u, 0.0
    W["cam"].add(f0, f1, cam_fn); return [(f0, f1)]

def shot21(W):
    f0, f1 = fr("s21"); P = W["P"]
    # Jesse in the back seat (sitting), hat on, the car pulls away; camera tracks then rises past the chimney into the snow
    j = make_jesse(); j.root.name = "J_car"
    for o in j.meshes: o["soot"] = 0.55
    apply_clip(j, [("sit_down_get_up", 2.0, 2.0 + 0.05, 0.2, {"hold": (f1 - f0) / 30.0 + 0.5})], f0, plant=False)
    pc = W["pcar"]
    place_char(j, f0 + 2, xy=(STREET_CAR.x + 0.35, STREET_CAR.y + 0.42), heading=90)
    bpy.context.scene.frame_set(f0 + 2); lo, hi = bounds([o for o in j.meshes if not o.hide_render])
    hp = world_hips(j, f0 + 2); j.root.location.z += 0.42 - hp.z
    W["J_car"] = j
    bpy.context.scene.frame_set(f0 + 2); bpy.context.view_layer.update()
    hat = santa_hat("HatCar"); fit_hat(j, hat, (-6, 0, 200))
    bpy.context.view_layer.update()
    for o in [j.root]:
        mw = o.matrix_world.copy(); o.parent = pc; o.matrix_parent_inverse = pc.matrix_world.inverted()
    for f, dx in ((f0, 0.0), (f0 + 6, -0.15), (f1, -9.0)):
        pc.location.x = STREET_CAR.x + dx; pc.keyframe_insert("location", index=0, frame=f)
    for fc in pc.animation_data.action.fcurves:
        for k in fc.keyframe_points: k.interpolation = 'BEZIER'; k.easing = 'EASE_IN'
    flakes = snow((P["top"].x - 3, P["top"].y - 4, 0), (24, 16), 20, 0, 1600)
    for fl in flakes: fl.scale = tuple(v * 2.2 for v in fl.scale)
    for fl in flakes:
        z0 = fl.location.z
        for f in (f0 - 30, f1):
            t = (f - (f0 - 30)) / 30.0; fl.location.z = z0 - fl["fall"] * t; fl.keyframe_insert("location", index=2, frame=f)
    for fl in flakes:
        for fc in fl.animation_data.action.fcurves:
            for k in fc.keyframe_points: k.interpolation = 'LINEAR'
    flakes_ref = flakes
    show_in(char_objs(j) + [hat] + list(hat.children), [(f0, f1)])
    fm = f0 + int((f1 - f0) * 0.45)
    def cam_fn(f):
        bpy.context.scene.frame_set(f); hd = j.arm.matrix_world @ j.bones["Head"].head
        if f < fm:   # tracking alongside the car, Jesse at the back window
            u = ease_io(seg(f, f0, fm)); return hd + Vector((0.25 - 0.1 * u, 0.95, 0.1)), hd, 34, 0.0
        u = ease_out(seg(f, fm, f1)); a = hd + Vector((0.15, 0.95, 0.1))   # rise up the bar front (sidewalk side) past the lights into the snowy sky
        b = Vector((P["top"].x - 1.5, -1.7, P["top"].z + 3.5)); tgt = (hd.lerp(P["top"] + Vector((0, 0, 4.0)), u))
        return lerp(a, b, u), tgt, 32 - 8 * u, 0.0
    W["cam"].add(f0, f1, cam_fn)
    # warm dome light inside the car so Jesse reads through the window
    bpy.ops.object.light_add(type='POINT', location=(0, 0, 0)); Lc = bpy.context.object; Lc.data.energy = 18; Lc.data.color = (1.0, 0.8, 0.6); Lc.data.shadow_soft_size = 0.2
    Lc.parent = j.arm; Lc.parent_type = 'BONE'; Lc.parent_bone = j.bones["Head"].name; Lc.location = (0, 0.25, 0.25)
    # no snowflake may pass close to the lens
    camp = [(f, Vector(cam_fn(f)[0])) for f in range(f0, f1 + 1, 2)]
    near = []
    for fl in flakes:
        fc = fl.animation_data.action.fcurves[0]
        for f, cl in camp:
            p_ = fl.location.copy(); p_.z = fc.evaluate(f)
            if (p_ - cl).length < 1.6: near.append(fl); break
    for fl in near: bpy.data.objects.remove(fl, do_unlink=True)
    print("removed flakes near lens:", len(near))
    show_in([fl for fl in flakes if fl not in near], [(f0 - 30, NF)])
    return [(f0, f1)]

XRAY = ("s01", "s10", "s11", "s12", "s13", "s14", "s15", "s16")
SHOTS = {"s01": shot01, "s02": shot02, "s03": shot03, "s04": shot04, "s05": shot05, "s06": shot06,
         "s07": shot07, "s08": shot08, "s09": shot09, "s10": shot10, "s11": shot11, "s12": shot12,
         "s13": shot13, "s14": shot14, "s15": shot15, "s16": shot16, "s17": shot17, "s18": shot18,
         "s19": shot19, "s20": shot20, "s21": shot21}

def finalize(W, ranges_solid, ranges_xray=()):
    # solid building + chimney everywhere except the X-ray shots
    show_in(W["solid"], ranges_solid); show_in(W["xray"], list(ranges_xray))
    # X-ray shots: a soft cool light in front of the cut-open shaft so Jesse reads clearly
    P = W["P"]
    bpy.ops.object.light_add(type='AREA', location=(P["top"].x + 0.3, P["top"].y - 1.6, (P["top"].z + P["bend"].z) / 2))
    A = bpy.context.object; A.name = "XrayFill"; A.data.shape = 'RECTANGLE'; A.data.size = 1.2; A.data.size_y = 9.0
    A.rotation_euler = (math.radians(90), 0, 0); A.data.color = (0.75, 0.82, 1.0)
    A.data.energy = 0; A.data.keyframe_insert("energy", frame=1)
    merged = []
    for a_, b_ in sorted(ranges_xray):
        if merged and a_ <= merged[-1][1] + 1: merged[-1] = (merged[-1][0], max(b_, merged[-1][1]))
        else: merged.append((a_, b_))
    for a_, b_ in merged:
        A.data.energy = 0; A.data.keyframe_insert("energy", frame=a_ - 1)
        A.data.energy = 220; A.data.keyframe_insert("energy", frame=a_)
        A.data.energy = 220; A.data.keyframe_insert("energy", frame=b_)
        A.data.energy = 0; A.data.keyframe_insert("energy", frame=b_ + 1)
    for fc in A.data.animation_data.action.fcurves:
        for k in fc.keyframe_points: k.interpolation = 'CONSTANT'
    a12, b12 = fr("s12")
    for f, e in ((a12, 220), (a12 + 10, 12), (b12 - 3, 12), (b12 + 4, 220)):
        A.data.energy = e; A.data.keyframe_insert("energy", frame=f)
    for fc in A.data.animation_data.action.fcurves:
        for k in fc.keyframe_points: k.interpolation = 'LINEAR' if a12 <= k.co[0] <= b12 + 4 else 'CONSTANT'
    W["xfill"] = A
    # rooftop: a soft cool fill at the chimney while he dives in (s07-s09), so he reads against the dark roof
    if any(n in SH for n in ("s07",)):
        bpy.ops.object.light_add(type='AREA', location=(P["top"].x - 1.8, P["top"].y - 2.4, P["top"].z + 2.6)); R = bpy.context.object
        R.rotation_euler = (Vector(P["top"]) - R.location).to_track_quat('-Z', 'Y').to_euler(); R.data.size = 2.0; R.data.color = (0.75, 0.85, 1.0)
        a7 = fr("s07")[0]; b9 = fr("s09")[1]
        for f, e in ((1, 0), (a7 - 1, 0), (a7, 260), (b9, 260), (b9 + 1, 0)):
            R.data.energy = e; R.data.keyframe_insert("energy", frame=f)
        for fc in R.data.animation_data.action.fcurves:
            for k in fc.keyframe_points: k.interpolation = 'CONSTANT'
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
    # props that only exist after their story beat
    if "truck" in W: show_in(W["truck"], [(fr("s17")[0], NF)])
    if "broken" in W:
        show_in(W["broken"], [(fr("s17")[0], NF)])
        solid = [(a_, min(b_, fr("s17")[0] - 1)) for a_, b_ in solid if a_ < fr("s17")[0]]
        rest = [(fr("s17")[0], NF)]
        intact = [W["chimney"]] + W["crown"]
        show_in(intact, solid); W["solid"] = [o for o in W["solid"] if o not in intact]
        show_in(W["solid"], solid + rest); W["solid"] = []
    if "pcar" in W:
        pc_objs = [o for o in W["pcar_ms"]]
        show_in(pc_objs, [(fr("s18")[0], NF)])
    finalize(W, solid, xray_r)
    if "phone19" in W:   # the photo on the officer's screen is a real snapshot of the scene from the phone
        sc = bpy.context.scene; f = fr("s19")[0] + 6; sc.frame_set(f)
        ph = W["phone19"]; tmp = camera("PhotoCam", 30); jj = W["J_arrest"]
        jh = jj.arm.matrix_world @ jj.bones["Head"].head
        p0 = ph.matrix_world.translation; d = (jh - p0).normalized()
        aim(tmp, p0 + d * 0.12, jh - Vector((0, 0, 0.12)))
        print("PHOTO", p0, jh, (jh - p0).length)
        bpy.ops.object.light_add(type='POINT', location=p0 + d * 0.15); fl_ = bpy.context.object; fl_.data.energy = 25; fl_.data.shadow_soft_size = 0.02
        setup_render(360, 640, 16)
        sc.camera = tmp; out = os.path.join(TEXD, "photo19.png"); render(out); sc.camera = W["cam"].ob
        from PIL import Image as _I, ImageEnhance as _E   # phone cameras brighten night shots
        bpy.data.objects.remove(fl_, do_unlink=True)
        im = _I.open(out).convert("RGB"); print("PHOTO extrema", im.getextrema()); im = _E.Brightness(im).enhance(1.6); im.save(out)
        sm = bpy.data.materials[ph["screen_mat"]]; t = [n for n in sm.node_tree.nodes if n.type == 'TEX_IMAGE'][0]
        t.image = bpy.data.images.load(out)
    W["cam"].bake(min(fr(n)[0] for n in want), max(fr(n)[1] for n in want))
    bpy.context.scene.frame_end = NF
    # projected points for overlays (IDIOT arrow at Jesse's head)
    from bpy_extras.object_utils import world_to_camera_view
    pts = {}; sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = w, h
    if "J_stuck1" in W:
        j = W["J_stuck1"]; f0_, f1_ = fr("s01")
        for f in range(f0_, f1_ + 1):
            sc.frame_set(f); p = j.arm.matrix_world @ j.bones["Head"].head
            v = world_to_camera_view(sc, W["cam"].ob, p); pts[str(f)] = {"head": [v.x, 1 - v.y]}
    out_dir = os.path.join(ROOT, "build", f"frames_{tag}"); os.makedirs(out_dir, exist_ok=True)
    json.dump(pts, open(os.path.join(out_dir, "points.json"), "w"))
    if os.environ.get("POINTS_ONLY"):
        sys.exit(0)
    if os.environ.get("FRAMES"):
        out = os.path.join(ROOT, "build", f"frames_{tag}"); os.makedirs(out, exist_ok=True); setup_render(w, h, spp)
        for f in [int(x) for x in os.environ["FRAMES"].split(",")]:
            bpy.context.scene.frame_set(f); render(os.path.join(out, "f_%04d.png" % f))
    else:
        render_range(tag, a, b, w, h, spp, W)
