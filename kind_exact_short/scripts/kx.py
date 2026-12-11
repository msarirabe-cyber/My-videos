"""kind_exact_short toolkit: characters (cast cache), mocap composition, hand poses, props, camera, look, render.

Usage inside a scene script:
    import sys; sys.path.insert(0, "<repo>/kind_exact_short/scripts"); import kx
    kx.new_scene(n_frames)
    hero = kx.spawn("lead", "jacket", "Hero")
    kx.compose(hero, base=[kx.Seg("walk", src=1, at=1, length=120)], overlays=[...], frames=(1, 120))
"""
import bpy, os, math, json
import numpy as np
from mathutils import Vector, Matrix, Quaternion, Euler

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
CAST = os.path.join(REPO, "assets/characters/cast")
CACHE = os.path.join(REPO, "kind_exact_short/cache")
FPS = 30

LIBS = dict(
    lead=("lead_man__", ["lead_man/lead_man_mocap_library.blend", "lead_man/lead_man.blend"]),
    woman=("woman__", ["woman/woman_mocap_library.blend", "woman/woman.blend"]),
    kid=("kid__", ["kid/kid_mocap_library_1.blend", "kid/kid_mocap_library_2.blend", "kid/kid.blend"]),
    friend=("friend_man__", ["friend_man/friend_man_mocap_library.blend", "friend_man/friend_man.blend"]),
    oldw=("old_woman__", ["old_woman/old_woman_mocap_library_1.blend", "old_woman/old_woman_mocap_library_2.blend"]),
)
LIBS["officer"] = LIBS["friend"]       # officer has no library: the friend_man clips (same MPFB rig) drive him

ARM_R = ["RightShoulder", "shoulder01.R", "RightArm", "upperarm02.R", "RightForeArm", "lowerarm02.R"]
ARM_L = [b.replace("Right", "Left").replace(".R", ".L") for b in ARM_R]
SPINE_UP = ["Spine1", "spine02", "Spine2", "Neck", "neck02", "neck03", "Head"]
LEGS = ["Hips", "pelvis.L", "pelvis.R", "LeftUpLeg", "upperleg02.L", "LeftLeg", "lowerleg02.L", "LeftFoot",
        "RightUpLeg", "upperleg02.R", "RightLeg", "lowerleg02.R", "RightFoot", "Spine", "spine04"]


# ------------------------------------------------------------------ scene
def new_scene(n_frames, res=(720, 1280)):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.fps = FPS
    sc.frame_start, sc.frame_end = 1, n_frames
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = 24
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.cycles.diffuse_bounces = 2
    sc.cycles.glossy_bounces = 2
    sc.cycles.transmission_bounces = 4
    sc.cycles.transparent_max_bounces = 8
    sc.render.use_motion_blur = False
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.render.film_transparent = False
    return sc


# ------------------------------------------------------------------ characters
def spawn(kind, outfit="default", name=None, loc=(0, 0, 0), heading=0.0, height=None):
    """append a cached character; heading in degrees (0 = faces -Y, 90 = faces +X)"""
    path = os.path.join(CACHE, f"{kind}_{outfit}.blend")
    with bpy.data.libraries.load(path) as (src, dst):
        dst.objects = list(src.objects)
    objs = [o for o in dst.objects if o is not None]
    rig = [o for o in objs if o.type == 'ARMATURE'][0]
    col = bpy.data.collections.new(name or rig.name)
    bpy.context.scene.collection.children.link(col)
    for o in objs:
        col.objects.link(o)
        if name:
            o.name = name + "." + o.name.split(".", 1)[-1] if o != rig else name + ".rig"
    rig["kx_name"] = name or rig.name
    z0 = rig.get("kx_ground_z", 0.0)
    if height:
        s = height / measured_height(rig)
        rig.scale = (s, s, s)
        z0 *= s
    rig.location = (loc[0], loc[1], loc[2] + z0)
    rig.rotation_mode = 'XYZ'
    rig.rotation_euler = (0, 0, math.radians(heading))
    for b in rig.pose.bones:
        b.rotation_mode = 'QUATERNION'
    return rig


def measured_height(rig):
    rig.data.pose_position = 'REST'
    bpy.context.view_layer.update()
    zs = []
    dg = bpy.context.evaluated_depsgraph_get()
    for o in meshes(rig):
        if not o.visible_get():
            continue
        e = o.evaluated_get(dg)
        me = e.to_mesh()
        c = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", c)
        c = c.reshape(-1, 3) @ np.array(o.matrix_world)[:3, :3].T + np.array(o.matrix_world)[:3, 3]
        zs.append((c[:, 2].min(), c[:, 2].max()))
        e.to_mesh_clear()
    rig.data.pose_position = 'POSE'
    return max(z[1] for z in zs) - min(z[0] for z in zs)


def meshes(rig):
    return [o for o in bpy.data.objects if o.parent == rig and o.type == 'MESH']


def body(rig):
    ms = meshes(rig)
    return max(ms, key=lambda o: len(o.data.vertices))


def part(rig, key):
    for o in meshes(rig):
        if key.lower() in o.name.lower():
            return o
    return None


def hide(obj, flag=True):
    obj.hide_render = flag
    obj.hide_viewport = flag


# ------------------------------------------------------------------ materials
def tint(obj, rgb, strength=1.0, slot=None, keep_value=False, sat=None):
    """give obj its own copies of its materials and multiply/replace base colour (keeps texture detail)."""
    for i, s in enumerate(obj.material_slots):
        if slot is not None and i != slot or s.material is None:
            continue
        m = s.material.copy()
        s.material = m
        nt = m.node_tree
        bs = [n for n in nt.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled']
        if not bs:
            continue
        bs = bs[0]
        links = [l for l in nt.links if l.to_socket == bs.inputs['Base Color']]
        if links:
            src = links[0].from_socket
            nt.links.remove(links[0])
            # grey-scale the texture (keeps folds/shading detail) then colourise
            bw = nt.nodes.new('ShaderNodeRGBToBW')
            nt.links.new(src, bw.inputs[0])
            # normalise around 0.5 so a dark or light texture both end up near rgb
            mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'
            mul.inputs[1].default_value = strength
            nt.links.new(bw.outputs[0], mul.inputs[0])
            mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
            mix.inputs['Factor'].default_value = 1.0
            nt.links.new(mul.outputs[0], mix.inputs['A'])
            mix.inputs['B'].default_value = (*rgb, 1)
            nt.links.new(mix.outputs['Result'], bs.inputs['Base Color'])
        else:
            bs.inputs['Base Color'].default_value = (*rgb, 1)


def tex_mean(obj):
    """mean grey value of the base-colour texture of obj (to set tint strength)"""
    for s in obj.material_slots:
        m = s.material
        if not m or not m.node_tree:
            continue
        for n in m.node_tree.nodes:
            if n.bl_idname == 'ShaderNodeTexImage' and n.image:
                px = np.array(n.image.pixels[:]).reshape(-1, 4)[::97, :3]
                return float((px @ np.array([0.2126, 0.7152, 0.0722])).mean())
    return 0.5


def recolor(obj, rgb):
    """colour a garment to rgb while keeping its texture's light/dark detail"""
    mval = max(tex_mean(obj), 0.05)
    tint(obj, rgb, strength=1.0 / mval)


def mat(name, rgb, rough=0.5, metal=0.0, spec=0.5, emit=None, emit_strength=0.0, alpha=1.0, trans=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*rgb, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    b.inputs['Specular IOR Level'].default_value = spec
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1)
        b.inputs['Emission Strength'].default_value = emit_strength
    if alpha < 1:
        b.inputs['Alpha'].default_value = alpha
    if trans:
        b.inputs['Transmission Weight'].default_value = trans
    return m


# ------------------------------------------------------------------ mocap actions
_act_cache = {}


def clip(kind, name):
    """the library action <prefix><name> for this character kind (loaded once)"""
    prefix, libs = LIBS[kind]
    full = prefix + name
    if full in bpy.data.actions:
        return bpy.data.actions[full]
    for lib in libs:
        p = os.path.join(CAST, lib)
        with bpy.data.libraries.load(p) as (src, dst):
            if full in src.actions:
                dst.actions = [full]
            else:
                continue
        a = dst.actions[0]
        a.use_fake_user = True
        return a
    raise KeyError(full)


def mirror_name(b):
    for a, c in (("Left", "Right"), ("Right", "Left"), (".L", ".R"), (".R", ".L")):
        if a in b:
            return b.replace(a, c)
    return b


class Sampler:
    """evaluates an action's pose-bone channels at fractional frames"""

    def __init__(self, action, mirror=False):
        self.a = action
        self.mirror = mirror
        self.ch = {}
        for fc in action.fcurves:
            dp = fc.data_path
            if not dp.startswith('pose.bones["'):
                continue
            bone = dp.split('"')[1]
            prop = dp.rsplit('.', 1)[1]
            self.ch.setdefault(bone, {}).setdefault(prop, {})[fc.array_index] = fc
        self.f0, self.f1 = action.frame_range

    def bones(self):
        return self.ch.keys()

    def get(self, bone, f):
        if self.mirror:
            ob = mirror_name(bone)
            f = min(max(f, self.f0), self.f1)
            l, q = self._get(ob, f)
            return Vector((-l.x, l.y, l.z)) if bone == "Hips" else l, Quaternion((q.w, q.x, -q.y, -q.z))
        return self._get(bone, min(max(f, self.f0), self.f1))

    def _get(self, bone, f):
        d = self.ch.get(bone, {})
        q = d.get('rotation_quaternion')
        quat = Quaternion([q[i].evaluate(f) if i in q else (1 if i == 0 else 0) for i in range(4)]) if q else Quaternion()
        quat.normalize()
        l = d.get('location')
        loc = Vector([l[i].evaluate(f) if i in l else 0.0 for i in range(3)]) if l else Vector()
        return loc, quat


class Seg:
    """one piece of a clip placed on the timeline.
    src: first source frame in the clip, at: output frame where it starts, length: frames,
    speed: source frames per output frame, bones: None = all (base) or a list (overlay),
    fade: blend frames in/out (overlay) or crossfade from the previous segment (base),
    hold: freeze the source at src (for a held pose)"""

    def __init__(self, name, src=1, at=1, length=60, speed=1.0, bones=None, fade=10, hold=False, kind=None,
                 fade_out=None, weight=1.0, mirror=False):
        self.mirror = mirror
        self.name, self.src, self.at, self.length, self.speed = name, src, at, length, speed
        self.bones, self.fade, self.hold, self.kind = bones, fade, hold, kind
        self.fade_out = fade if fade_out is None else fade_out
        self.weight = weight

    def srcf(self, f):
        return self.src if self.hold else self.src + (f - self.at) * self.speed


def _smooth(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def compose(rig, base, overlays=(), frames=None, extra=None, root_follow=True):
    """bake base segments (crossfaded, root motion continuous) + masked overlay segments into one action.
    extra(f, pose) -> may edit pose dict {bone: [loc, quat]} per frame before writing."""
    kind = rig.get("kx_kind")
    for s in list(base) + list(overlays):
        s.sampler = Sampler(clip(s.kind or kind, s.name), mirror=s.mirror)
    f0 = frames[0] if frames else base[0].at
    f1 = frames[1] if frames else base[-1].at + base[-1].length - 1
    allb = set()
    for s in base:
        allb |= set(s.sampler.bones())
    allb = [b for b in allb if b in rig.pose.bones]
    # root offsets so each base segment starts where the previous one is
    hips_rest = rig.data.bones["Hips"].matrix_local.to_3x3()
    horiz = [i for i in range(3) if abs((hips_rest @ Vector([1 if j == i else 0 for j in range(3)])).z) < 0.5]
    offsets = [Vector()]
    for k in range(1, len(base)):
        prev, cur = base[k - 1], base[k]
        lp, _ = prev.sampler.get("Hips", prev.srcf(cur.at)) if True else None
        lp = lp + offsets[k - 1]
        lc, _ = cur.sampler.get("Hips", cur.srcf(cur.at))
        off = Vector()
        for i in horiz:
            off[i] = lp[i] - lc[i]
        offsets.append(off if root_follow else Vector())
    out = {}
    for f in range(f0, f1 + 1):
        pose = {}
        # base: last segment that has started, crossfaded with the one before
        k = max([i for i, s in enumerate(base) if s.at <= f] or [0])
        for b in allb:
            l, q = base[k].sampler.get(b, base[k].srcf(f))
            if b == "Hips":
                l = l + offsets[k]
            if k > 0 and base[k].fade > 0 and f < base[k].at + base[k].fade:
                w = _smooth((f - base[k].at) / base[k].fade)
                lp, qp = base[k - 1].sampler.get(b, base[k - 1].srcf(f))
                if b == "Hips":
                    lp = lp + offsets[k - 1]
                l = lp.lerp(l, w)
                if qp.dot(q) < 0:
                    q = -q
                q = qp.slerp(q, w)
            pose[b] = [l, q]
        for s in overlays:
            if not (s.at <= f < s.at + s.length):
                continue
            w = 1.0
            if s.fade > 0:
                w = min(w, _smooth((f - s.at) / s.fade))
            if s.fade_out > 0:
                w = min(w, _smooth((s.at + s.length - 1 - f) / s.fade_out))
            w *= s.weight
            for b in s.bones:
                if b not in pose:
                    pose[b] = [Vector(), Quaternion()]
                l, q = s.sampler.get(b, s.srcf(f))
                q0 = pose[b][1]
                if q0.dot(q) < 0:
                    q = -q
                pose[b][1] = q0.slerp(q, w)
        if extra:
            extra(f, pose)
        out[f] = pose
    write_pose_action(rig, out, rig.get("kx_name", rig.name) + "_act")
    return out


def write_pose_action(rig, out, name):
    act = bpy.data.actions.new(name)
    rig.animation_data_create()
    frames = sorted(out)
    bones = set()
    for f in frames:
        bones |= set(out[f])
    for b in bones:
        for prop, n in (("location", 3), ("rotation_quaternion", 4)):
            if prop == "location" and b != "Hips":
                continue
            for i in range(n):
                fc = act.fcurves.new(f'pose.bones["{b}"].{prop}', index=i, action_group=b)
                vals = []
                for f in frames:
                    l, q = out[f].get(b, (Vector(), Quaternion()))
                    vals.extend([f, (l if prop == "location" else q)[i]])
                fc.keyframe_points.add(len(frames))
                fc.keyframe_points.foreach_set("co", vals)
                for kp in fc.keyframe_points:
                    kp.interpolation = 'LINEAR'
                fc.update()
    rig.animation_data.action = act
    return act


# ------------------------------------------------------------------ hands
FINGERS = ["Thumb", "Index", "Middle", "Ring", "Pinky"]


def finger_bones(side):
    S = "Right" if side in ("R", "Right") else "Left"
    return {fn: [f"{S}Hand{fn}{i}" for i in (1, 2, 3)] for fn in FINGERS}


def hand_pose(curls, side, thumb=None, spread=0.0):
    """curls: dict finger -> (deg1, deg2, deg3) or a single number; returns {bone: quat}"""
    fb = finger_bones(side)
    res = {}
    for fn, bones in fb.items():
        c = curls.get(fn, curls.get("all", 15))
        if not isinstance(c, (list, tuple)):
            c = (c, c, c)
        for b, d in zip(bones, c):
            res[b] = Quaternion(Vector((1, 0, 0)), math.radians(d))
    if thumb:
        for b, e in zip(fb["Thumb"], thumb):
            res[b] = Euler([math.radians(v) for v in e]).to_quaternion()
    return res


RELAXED = dict(Thumb=(5, 10, 10), Index=(12, 18, 10), Middle=(15, 22, 12), Ring=(18, 25, 14), Pinky=(22, 28, 16))
GRIP_HANDLE = dict(Thumb=(10, 25, 20), Index=(60, 75, 45), Middle=(65, 80, 45), Ring=(68, 80, 45), Pinky=(70, 80, 45))
GRIP_CUP = dict(Thumb=(5, 18, 15), Index=(35, 45, 30), Middle=(38, 48, 30), Ring=(40, 50, 30), Pinky=(45, 50, 30))


def add_hand_pose(out, side, pose_fn):
    """pose_fn(f) -> {bone: quat}; written into an existing composed pose dict"""
    for f, pose in out.items():
        for b, q in pose_fn(f).items():
            pose[b] = [Vector(), q]


def hold(rig, side, prop, frame, roll_hint=None, palm_gap=0.004, along=0.0, slide=0.0, flip=False,
         thumb_max=50):
    """fit `prop` into the hand: its grip cylinder (local axis prop['grip_axis'], radius prop['grip_radius'],
    through the prop origin) is laid across the palm (index->pinky), then every finger joint curls until its
    phalanx touches the cylinder (CLAUDE.md 10.2 limits). Attaches the prop to the hand bone and returns the
    finger quaternions {bone: quat} (constant: the prop is rigid in the hand)."""
    sc = bpy.context.scene
    sc.frame_set(frame)
    R = side in ("R", "Right")
    S = "Right" if R else "Left"
    P = rig.pose.bones
    W = rig.matrix_world
    fb = finger_bones(side)
    for bones in fb.values():
        for b in bones:
            P[b].rotation_quaternion = Quaternion()
    bpy.context.view_layer.update()
    Mh = W @ P[S + "Hand"].matrix
    i1 = W @ P[S + "HandIndex1"].head; p1 = W @ P[S + "HandPinky1"].head
    m1 = W @ P[S + "HandMiddle1"].head
    a = (i1 - p1).normalized()
    if flip:
        a = -a
    n = (Mh.col[0].xyz * (-1 if R else 1)).normalized()
    d = (W @ P[S + "HandMiddle1"].tail - m1).normalized()
    r = prop.get("grip_radius", 0.015)
    center = (i1 + p1) / 2 + n * (r + 0.012 + palm_gap) + d * along + a * slide
    skin = {1: 0.0095, 2: 0.0085, 3: 0.0075}

    def dist_seg(h, t):
        best = 1e9
        for k in range(6):
            p = h.lerp(t, k / 5)
            v = p - center
            best = min(best, (v - a * v.dot(a)).length)
        return best

    res = {}
    for fn, bones in fb.items():
        lim = {1: 90, 2: 105, 3: 80} if fn != "Thumb" else {1: 25, 2: thumb_max, 3: thumb_max}
        for j, b in enumerate(bones, 1):
            ang = 0.0
            while ang < lim[j]:
                q = Quaternion((1, 0, 0), math.radians(ang + 3))
                P[b].rotation_quaternion = q
                bpy.context.view_layer.update()
                h = W @ P[b].head; t = W @ P[b].tail
                hit = False
                for bb in bones[j - 1:]:
                    hh = W @ P[bb].head; tt = W @ P[bb].tail
                    if dist_seg(hh, tt) < r + skin[bones.index(bb) + 1] + 0.001:
                        hit = True
                if hit:
                    break
                ang += 3
            P[b].rotation_quaternion = Quaternion((1, 0, 0), math.radians(ang))
            bpy.context.view_layer.update()
            res[b] = P[b].rotation_quaternion.copy()
    # prop orientation: grip axis -> a, roll so the prop's other axis follows roll_hint (default: finger dir)
    ax = prop.get("grip_axis", "Z")
    hint = Vector(roll_hint) if roll_hint is not None else d
    hint = (hint - a * hint.dot(a)).normalized()
    third = a.cross(hint)
    if ax == "Z":       # Z = a, X = hint
        M3 = Matrix((hint, third, a)).transposed() if False else Matrix([[hint[i], (a.cross(hint))[i], a[i]] for i in range(3)])
    else:               # Y = a, Z = -hint (the hanging part points along the fingers)
        z = -hint
        x = a.cross(z)
        M3 = Matrix([[x[i], a[i], z[i]] for i in range(3)])
    Mp = Matrix.Translation(center) @ M3.to_4x4()
    attach(prop, rig, S + "Hand", Mh.inverted() @ Mp)
    return res


# ------------------------------------------------------------------ props
def attach(obj, rig, bone, offset=Matrix()):
    """parent obj to a pose bone with a local offset (in the bone's head space, Y along the bone)"""
    obj.parent = rig
    obj.parent_type = 'BONE'
    obj.parent_bone = bone
    pb = rig.pose.bones[bone]
    # bone parent puts the child at the bone TAIL; shift back to the head
    obj.matrix_parent_inverse = Matrix.Translation((0, -pb.bone.length, 0))
    obj.matrix_basis = offset


def obj_from_mesh(name, verts, faces, material=None, smooth=True, col=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    o = bpy.data.objects.new(name, me)
    (col or bpy.context.scene.collection).objects.link(o)
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    if material:
        me.materials.append(material)
    return o


def lathe(name, profile, segs=32, material=None, cap=True):
    """revolve a (r, z) profile around Z"""
    verts, faces = [], []
    n = len(profile)
    for i in range(segs):
        a = 2 * math.pi * i / segs
        for r, z in profile:
            verts.append((r * math.cos(a), r * math.sin(a), z))
    for i in range(segs):
        j = (i + 1) % segs
        for k in range(n - 1):
            faces.append((i * n + k, j * n + k, j * n + k + 1, i * n + k + 1))
    if cap:
        verts.append((0, 0, profile[0][1])); c0 = len(verts) - 1
        verts.append((0, 0, profile[-1][1])); c1 = len(verts) - 1
        for i in range(segs):
            j = (i + 1) % segs
            if profile[0][0] > 0:
                faces.append((c0, j * n, i * n))
            if profile[-1][0] > 0:
                faces.append((c1, i * n + n - 1, j * n + n - 1))
    return obj_from_mesh(name, verts, faces, material)


def tube(name, pts, radius, segs=12, material=None, cap=True):
    """sweep a circle along a polyline of Vectors"""
    pts = [Vector(p) for p in pts]
    verts, faces = [], []
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        up = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
        a = t.cross(up).normalized(); b = t.cross(a).normalized()
        r = radius(i / (len(pts) - 1)) if callable(radius) else radius
        for k in range(segs):
            ang = 2 * math.pi * k / segs
            verts.append(p + (a * math.cos(ang) + b * math.sin(ang)) * r)
    for i in range(len(pts) - 1):
        for k in range(segs):
            k2 = (k + 1) % segs
            faces.append((i * segs + k, i * segs + k2, (i + 1) * segs + k2, (i + 1) * segs + k))
    if cap:
        verts.append(pts[0]); verts.append(pts[-1])
        c0, c1 = len(verts) - 2, len(verts) - 1
        last = (len(pts) - 1) * segs
        for k in range(segs):
            k2 = (k + 1) % segs
            faces.append((c0, k2, k)); faces.append((c1, last + k, last + k2))
    return obj_from_mesh(name, verts, faces, material)


def bevel_box(name, size, bevel=0.005, material=None, segments=2):
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.active_object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    m = o.modifiers.new("bev", 'BEVEL'); m.width = bevel; m.segments = segments; m.limit_method = 'ANGLE'
    if material:
        o.data.materials.append(material)
    for p in o.data.polygons:
        p.use_smooth = True
    o.data.shade_smooth() if hasattr(o.data, "shade_smooth") else None
    return o


def umbrella(name="Umbrella"):
    """closed black umbrella, 0.88 m: J-hook handle at the top (origin = middle of the straight grip part),
    shaft runs down -Z to the tip. Grip section (where the hand holds) is at the origin."""
    black = mat(name + "_canopy", (0.012, 0.012, 0.014), rough=0.55, spec=0.4)
    wood = mat(name + "_handle", (0.06, 0.035, 0.02), rough=0.35, spec=0.6)
    steel = mat(name + "_steel", (0.6, 0.6, 0.62), rough=0.25, metal=1.0)
    parts = []
    # straight grip (in the fist) z -0.05..+0.06, then the hook curling over toward +Y at the top
    pts = [Vector((0, 0, z)) for z in np.linspace(-0.06, 0.06, 6)]
    for a in np.linspace(0, math.pi, 16)[1:]:
        pts.append(Vector((0, 0.042 - 0.042 * math.cos(a), 0.06 + 0.042 * math.sin(a))))
    pts.append(Vector((0, 0.084, 0.045)))
    h = tube(name + "_hook", pts, 0.0125, segs=14, material=wood); parts.append(h)
    # ferrule ring between handle and canopy
    r = lathe(name + "_ring", [(0.0, -0.075), (0.012, -0.075), (0.013, -0.065), (0.012, -0.06), (0.0, -0.06)],
              segs=20, material=steel); parts.append(r)
    # folded canopy: a slim spindle with 8 soft flutes, from z=-0.08 to -0.80
    segs, rings = 48, 40
    verts, faces = [], []
    zs = np.linspace(-0.08, -0.80, rings)
    for zi, z in enumerate(zs):
        t = (z + 0.08) / -0.72
        rad = 0.008 + 0.034 * math.sin(math.pi * min(1, t * 1.25) ** 0.9) * (1 - 0.6 * t) + 0.006 * (1 - t)
        if t > 0.92:
            rad *= max(0.15, (1 - t) / 0.08)
        for k in range(segs):
            a = 2 * math.pi * k / segs
            flute = 1 + 0.12 * math.cos(8 * a + 0.4 * t * 8)
            verts.append((rad * flute * math.cos(a), rad * flute * math.sin(a), z))
    for zi in range(rings - 1):
        for k in range(segs):
            k2 = (k + 1) % segs
            faces.append((zi * segs + k, zi * segs + k2, (zi + 1) * segs + k2, (zi + 1) * segs + k))
    c = obj_from_mesh(name + "_canopy", verts, faces, black); parts.append(c)
    # strap with button around the canopy
    s = lathe(name + "_strap", [(0.0, -0.30), (0.030, -0.30), (0.031, -0.285), (0.030, -0.27), (0.0, -0.27)],
              segs=32, material=black); parts.append(s)
    # tip shaft + metal tip
    t = lathe(name + "_tip", [(0.0, -0.80), (0.004, -0.80), (0.004, -0.86), (0.006, -0.865), (0.005, -0.88),
                              (0.0, -0.885)], segs=16, material=steel); parts.append(t)
    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)
    root.empty_display_size = 0.05
    for p in parts:
        p.parent = root
        p.location = (0, -0.042, -0.102)      # origin = top of the hook (where the fingers hold it)
    root["grip_axis"] = "Y"; root["grip_radius"] = 0.0125
    return root


def coffee_cup(name="Cup"):
    """paper take-away cup 12 oz with lid and sleeve; origin = centre of the cup at grip height"""
    paper = mat(name + "_paper", (0.92, 0.90, 0.86), rough=0.6)
    sleeve = mat(name + "_sleeve", (0.45, 0.30, 0.18), rough=0.8)
    lid = mat(name + "_lid", (0.05, 0.05, 0.05), rough=0.35, spec=0.6)
    h0 = -0.055
    body = lathe(name + "_body", [(0.0, h0), (0.028, h0), (0.0285, h0 + 0.003), (0.040, h0 + 0.115),
                                  (0.0405, h0 + 0.118), (0.0, h0 + 0.118)], segs=40, material=paper)
    sl = lathe(name + "_sleeve", [(0.0, h0 + 0.03), (0.0335, h0 + 0.03), (0.0372, h0 + 0.085),
                                  (0.0, h0 + 0.085)], segs=40, material=sleeve)
    ld = lathe(name + "_lid", [(0.0, h0 + 0.115), (0.042, h0 + 0.115), (0.043, h0 + 0.122), (0.038, h0 + 0.126),
                               (0.036, h0 + 0.134), (0.0, h0 + 0.136)], segs=40, material=lid)
    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)
    for p in (body, sl, ld):
        p.parent = root
    root["grip_axis"] = "Z"; root["grip_radius"] = 0.037
    return root


# ------------------------------------------------------------------ camera
def camera(name="Cam", lens=35):
    cam = bpy.data.objects.new(name, bpy.data.cameras.new(name))
    bpy.context.scene.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    cam.data.lens = lens
    cam.data.sensor_fit = 'VERTICAL'
    cam.data.sensor_height = 24
    cam.data.clip_start = 0.05
    cam.data.clip_end = 2000
    return cam


def look_at(cam, loc, target, roll=0.0):
    cam.location = Vector(loc)
    d = Vector(target) - Vector(loc)
    q = d.to_track_quat('-Z', 'Y')
    if roll:
        q = q @ Quaternion((0, 0, 1), math.radians(roll))
    cam.rotation_mode = 'QUATERNION'
    cam.rotation_quaternion = q


def cam_path(cam, keys, ease=True):
    """keys: list of (frame, loc, target, lens, roll) -> keyed, smooth (Bezier auto-clamped)"""
    for f, loc, tgt, lens, roll in keys:
        look_at(cam, loc, tgt, roll)
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_quaternion", frame=f)
        cam.data.lens = lens
        cam.data.keyframe_insert("lens", frame=f)
    for a in (cam.animation_data.action, cam.data.animation_data.action):
        for fc in a.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = 'BEZIER' if ease else 'LINEAR'
                kp.handle_left_type = kp.handle_right_type = 'AUTO_CLAMPED'


# ------------------------------------------------------------------ world / light
def sky(strength=1.0, hdri=None, rot=0.0, color=None):
    w = bpy.data.worlds.new("World")
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes['Background']
    bg.inputs[1].default_value = strength
    if hdri:
        tex = nt.nodes.new('ShaderNodeTexEnvironment')
        tex.image = bpy.data.images.load(hdri)
        mp = nt.nodes.new('ShaderNodeMapping'); tc = nt.nodes.new('ShaderNodeTexCoord')
        mp.inputs['Rotation'].default_value = (0, 0, math.radians(rot))
        nt.links.new(tc.outputs['Generated'], mp.inputs['Vector'])
        nt.links.new(mp.outputs['Vector'], tex.inputs['Vector'])
        nt.links.new(tex.outputs['Color'], bg.inputs['Color'])
    elif color:
        bg.inputs[0].default_value = (*color, 1)
    return w


def light(kind, name, loc, rot=(0, 0, 0), energy=100, color=(1, 1, 1), size=1.0, target=None):
    L = bpy.data.lights.new(name, kind)
    L.energy = energy
    L.color = color
    if kind == 'AREA':
        L.size = size
    elif kind in ('POINT', 'SPOT'):
        L.shadow_soft_size = size
    elif kind == 'SUN':
        L.angle = math.radians(size)
    o = bpy.data.objects.new(name, L)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    if target is not None:
        o.rotation_mode = 'QUATERNION'
        o.rotation_quaternion = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y')
    else:
        o.rotation_euler = [math.radians(v) for v in rot]
    return o


# ------------------------------------------------------------------ imports
def import_asset(path, name=None, col=None):
    before = set(bpy.data.objects)
    if path.endswith('.usdz') or path.endswith('.usd'):
        bpy.ops.wm.usd_import(filepath=path)
    elif path.endswith(('.glb', '.gltf')):
        bpy.ops.import_scene.gltf(filepath=path)
    elif path.endswith('.fbx'):
        bpy.ops.import_scene.fbx(filepath=path)
    elif path.endswith('.obj'):
        bpy.ops.wm.obj_import(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new(name or os.path.basename(path), None)
    bpy.context.scene.collection.objects.link(root)
    for o in new:
        if o.parent is None:
            o.parent = root
    return root, new


def bbox(objs):
    pts = [o.matrix_world @ Vector(c) for o in objs if o.type == 'MESH' for c in o.bound_box]
    mn = Vector([min(p[i] for p in pts) for i in range(3)])
    mx = Vector([max(p[i] for p in pts) for i in range(3)])
    return mn, mx


def render_frames(frames, outdir, prefix="f"):
    sc = bpy.context.scene
    os.makedirs(outdir, exist_ok=True)
    for f in frames:
        sc.frame_set(f)
        sc.render.filepath = os.path.join(outdir, f"{prefix}{f:04d}.png")
        bpy.ops.render.render(write_still=True)


# ------------------------------------------------------------------ hero look
def suit05(o, jacket=None, shirt=None, trousers=None, name="suit05"):
    """recolour a male_casualsuit05 mesh by texture region: jacket (the padded jacket panels), shirt (the shirt
    front + collar seen in the open jacket), trousers. Each colour keeps the texture's shading."""
    m = o.material_slots[0].material.copy(); o.material_slots[0].material = m
    img = [n for n in m.node_tree.nodes if n.bl_idname == 'ShaderNodeTexImage' and 'normal' not in n.image.name.lower()][0]
    src = img.image
    W, H = src.size
    px = np.array(src.pixels[:], dtype=np.float32).reshape(H, W, 4)
    u = (np.arange(W) + 0.5) / W; v = 1 - (np.arange(H) + 0.5) / H      # v from top
    U, V = np.meshgrid(u, v)
    lum = px[..., :3] @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)
    beige = (px[..., 0] > px[..., 2] * 1.25) & (lum > 0.12)
    shirt_m = (((U > 0.57) & (U < 0.70) & (V < 0.31)) | ((U > 0.83) & (U < 0.95) & (V > 0.24) & (V < 0.56))) & ~beige
    collar = (((U < 0.21) & (V > 0.11) & (V < 0.22)) | ((U > 0.60) & (U < 0.80) & (V > 0.56) & (V < 0.64))) & ~beige
    trous = (U < 0.60) & (V > 0.55) & ~beige
    out = px.copy()

    def paint(mask, rgb, lo, hi, gain):
        ref = max(float(lum[mask].mean()) if mask.any() else 0.2, 1e-3)
        sh = np.clip(lum / ref, lo, hi) if gain is None else np.clip(gain[0] + lum * gain[1], lo, hi)
        for c in range(3):
            out[..., c] = np.where(mask, rgb[c] * sh, out[..., c])
    if jacket:
        paint(beige, jacket, 0.6, 1.3, None)
    if shirt:
        paint(shirt_m | collar, shirt, 0.75, 1.0, (0.75, 2.0))
    if trousers:
        paint(trous, trousers, 0.5, 1.6, None)
    new = bpy.data.images.new(name + "_diffuse", W, H, alpha=True)
    new.pixels.foreach_set(out.ravel())
    new.pack()
    img.image = new
    return o


def hero_look(rig):
    """black jacket, white shirt, black trousers (black tie: make_tie)."""
    return suit05(part(rig, "casualsuit05"), jacket=(0.022, 0.022, 0.026), shirt=(0.86, 0.86, 0.84), name="hero_suit")


def make_tie(rig, name="Tie", top=None, length=0.42):
    """black necktie hanging from the collar along the shirt front; parented to Spine2"""
    P = rig.pose.bones; W = rig.matrix_world
    rig.data.pose_position = 'REST'; bpy.context.view_layer.update()
    neck = W @ P["Neck"].head
    chest = W @ P["Spine2"].head
    fwd = Vector((0, -1, 0))
    fwd = (rig.matrix_world.to_3x3() @ fwd).normalized()
    # find the shirt surface in front of the sternum by ray casting the evaluated body/suit
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    zs = np.linspace(0, length, 14)
    for z in zs:
        p0 = neck - Vector((0, 0, 0.035 + z)) + fwd * 0.4
        hit = bpy.context.scene.ray_cast(dg, p0, -fwd)
        pts.append(hit[1] + fwd * 0.006 if hit[0] else p0 - fwd * 0.3)
    rig.data.pose_position = 'POSE'
    tie_mat = mat(name + "_mat", (0.012, 0.012, 0.014), rough=0.45, spec=0.5)
    verts, faces = [], []
    for i, (p, z) in enumerate(zip(pts, zs)):
        t = z / length
        w = 0.018 + 0.03 * t if t < 0.9 else 0.048 * (1 - (t - 0.9) / 0.1 * 0.9)
        if i == 0:
            w = 0.022
        side = fwd.cross(Vector((0, 0, 1))).normalized()
        verts += [p - side * w / 2, p + side * w / 2, p - side * w / 2 + fwd * 0.004, p + side * w / 2 + fwd * 0.004]
    for i in range(len(pts) - 1):
        a = i * 4
        faces += [(a, a + 1, a + 5, a + 4), (a + 2, a + 6, a + 7, a + 3), (a, a + 4, a + 6, a + 2), (a + 1, a + 3, a + 7, a + 5)]
    # knot
    o = obj_from_mesh(name, verts, faces, tie_mat)
    knot = lathe(name + "_knot", [(0.0, -0.016), (0.012, -0.014), (0.016, 0.0), (0.013, 0.012), (0.0, 0.014)],
                 segs=16, material=tie_mat)
    knot.scale = (1.0, 0.6, 1.0)
    knot.location = pts[0] + Vector((0, 0, 0.012))
    knot.rotation_euler = (0, 0, math.atan2(fwd.y, fwd.x) + math.pi / 2)
    for ob in (o, knot):
        mw = ob.matrix_world.copy()
        ob.parent = rig; ob.parent_type = 'BONE'; ob.parent_bone = "Spine2"
        rig.data.pose_position = 'REST'; bpy.context.view_layer.update()
        ob.matrix_world = mw
        rig.data.pose_position = 'POSE'
    return o


# ------------------------------------------------------------------ Poly Haven assets
PH = os.path.join(REPO, "kind_exact_short/ph")


def pbr(name, tex, scale=1.0, tint_rgb=None, rough_mul=1.0, rot=0.0):
    """PBR material from ph/tex/<tex>/ (diff/nor/rough), box-free: uses object UV * scale, or generated coords"""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (scale, scale, scale)
    mp.inputs['Rotation'].default_value = (0, 0, math.radians(rot))
    nt.links.new(tc.outputs['UV'], mp.inputs['Vector'])
    d = os.path.join(PH, "tex", tex)

    def img(fn, color=True):
        t = nt.nodes.new('ShaderNodeTexImage')
        t.image = bpy.data.images.load(os.path.join(d, fn), check_existing=True)
        if not color:
            t.image.colorspace_settings.name = 'Non-Color'
        nt.links.new(mp.outputs['Vector'], t.inputs['Vector'])
        return t
    dif = img("diff.jpg")
    if tint_rgb:
        mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
        mix.inputs['Factor'].default_value = 1.0
        nt.links.new(dif.outputs['Color'], mix.inputs['A']); mix.inputs['B'].default_value = (*tint_rgb, 1)
        nt.links.new(mix.outputs['Result'], b.inputs['Base Color'])
    else:
        nt.links.new(dif.outputs['Color'], b.inputs['Base Color'])
    if os.path.exists(os.path.join(d, "rough.jpg")):
        r = img("rough.jpg", False)
        mm = nt.nodes.new('ShaderNodeMath'); mm.operation = 'MULTIPLY'; mm.inputs[1].default_value = rough_mul
        nt.links.new(r.outputs['Color'], mm.inputs[0]); nt.links.new(mm.outputs[0], b.inputs['Roughness'])
    if os.path.exists(os.path.join(d, "nor.jpg")):
        n = img("nor.jpg", False)
        nm = nt.nodes.new('ShaderNodeNormalMap')
        nt.links.new(n.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    return m


def plane(name, size, loc=(0, 0, 0), material=None, uv_scale=1.0, rot=(0, 0, 0)):
    """a quad of size (x, y) with UVs in metres (so a pbr scale of 1/texture-size-in-metres works)"""
    sx, sy = size
    verts = [(-sx / 2, -sy / 2, 0), (sx / 2, -sy / 2, 0), (sx / 2, sy / 2, 0), (-sx / 2, sy / 2, 0)]
    o = obj_from_mesh(name, verts, [(0, 1, 2, 3)], material, smooth=False)
    uv = o.data.uv_layers.new()
    for i, l in enumerate(o.data.loops):
        x, y, _ = verts[l.vertex_index]
        uv.data[i].uv = ((x + sx / 2) * uv_scale, (y + sy / 2) * uv_scale)
    o.location = loc
    o.rotation_euler = [math.radians(v) for v in rot]
    return o


def box_uv(name, size, loc=(0, 0, 0), material=None, bevel=0.0):
    """a box with metre-scaled UVs on every face (for walls/curbs)"""
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.active_object; o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.uv.cube_project(cube_size=1.0, scale_to_bounds=False, correct_aspect=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    if material:
        o.data.materials.append(material)
    if bevel:
        m = o.modifiers.new("bev", 'BEVEL'); m.width = bevel; m.segments = 2
    return o


def ph_model(name, loc=(0, 0, 0), rot_z=0.0, scale=1.0):
    d = os.path.join(PH, "models", name)
    f = [x for x in os.listdir(d) if x.endswith(".gltf")][0]
    root, new = import_asset(os.path.join(d, f), name)
    root.location = loc
    root.rotation_euler = (0, 0, math.radians(rot_z))
    root.scale = (scale,) * 3
    return root, new


# ------------------------------------------------------------------ sets
BLD = os.path.join(REPO, "assets/buildings/building_interior_effect/source/maya2sketchfab.fbx")


def storefront(name="Shop", loc=(0, 0, 0), rot_z=0.0, scale=46.0, hide_signs=True):
    """the 'Building + Interior Effect' corner building at real size; front face at local y=0, ground z=0,
    centred on x. Facing -Y before rotation."""
    root, new = import_asset(BLD, name)
    root.scale = (scale,) * 3
    bpy.context.view_layer.update()
    mn, mx = bbox(new)
    root.location = (-(mn.x + mx.x) / 2, -mn.y, -mn.z)
    if hide_signs:
        for o in new:
            if o.type == 'MESH' and any(s.material and s.material.name.startswith('lambert9') for s in o.material_slots):
                hide(o)
            if o.type == 'MESH' and o.name.startswith('pPlane4'):
                hide(o)
    pivot = bpy.data.objects.new(name + "_pivot", None)
    bpy.context.scene.collection.objects.link(pivot)
    root.parent = pivot
    pivot.location = loc
    pivot.rotation_euler = (0, 0, math.radians(rot_z))
    return pivot, new


def manhole_cover(name="Manhole", r=0.33, t=0.035):
    """cast-iron cover: disc with a raised grid, no lettering. Origin at the centre of its bottom face."""
    iron = mat(name + "_iron", (0.06, 0.055, 0.05), rough=0.55, metal=0.6)
    disc = lathe(name + "_disc", [(0.0, 0.0), (r, 0.0), (r, t * 0.8), (r - 0.01, t), (0.0, t)], segs=64, material=iron)
    parts = [disc]
    # raised rings + radial ribs + a diamond grid
    for rr in (r * 0.92, r * 0.55, r * 0.2):
        ring = tube(name + "_ring", [Vector((rr * math.cos(a), rr * math.sin(a), t)) for a in np.linspace(0, 2 * math.pi, 65)],
                    0.006, segs=8, material=iron, cap=False)
        parts.append(ring)
    for k in range(16):
        a = 2 * math.pi * k / 16
        rib = tube(name + "_rib", [Vector((0.2 * r * math.cos(a), 0.2 * r * math.sin(a), t)),
                                   Vector((0.92 * r * math.cos(a), 0.92 * r * math.sin(a), t))], 0.005, segs=6,
                   material=iron)
        parts.append(rib)
    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)
    for p in parts:
        p.parent = root
    return root


def scarf(rig, rgb=(0.55, 0.04, 0.04), name="Scarf"):
    """knit scarf wrapped round the neck with two ends hanging in front; parented to Neck/Spine2 (rest pose fit)"""
    P = rig.pose.bones; W = rig.matrix_world
    rig.data.pose_position = 'REST'; bpy.context.view_layer.update()
    nk = W @ P["Neck"].head; ch = W @ P["Spine2"].head
    fwd = (W.to_3x3() @ Vector((0, -1, 0))).normalized()
    side = fwd.cross(Vector((0, 0, 1))).normalized()
    m = mat(name + "_mat", rgb, rough=0.9, spec=0.2)
    # neck ring: ellipse round the neck base
    c = nk + Vector((0, 0, 0.03)) + fwd * 0.005
    ring = [c + side * 0.075 * math.cos(a) + fwd * 0.07 * math.sin(a) + Vector((0, 0, -0.012 * math.sin(a)))
            for a in np.linspace(0, 2 * math.pi, 33)]
    o1 = tube(name + "_ring", ring, 0.032, segs=14, material=m, cap=False)
    # two hanging ends down the chest
    ends = []
    for s, ln in ((-1, 0.36), (1, 0.30)):
        p0 = c + fwd * 0.08 + side * 0.03 * s
        pts = [p0 + Vector((0, 0, -z)) + fwd * (0.06 * min(z / 0.15, 1.0) ** 0.5) for z in np.linspace(0, ln, 10)]
        ends.append(tube(name + "_end", pts, lambda t: 0.028 - 0.006 * t, segs=10, material=m))
    for ob in [o1] + ends:
        for poly in ob.data.polygons:
            poly.use_smooth = True
        mw = ob.matrix_world.copy()
        ob.parent = rig; ob.parent_type = 'BONE'; ob.parent_bone = "Spine2"
        bpy.context.view_layer.update()
        ob.matrix_world = mw
    rig.data.pose_position = 'POSE'
    return [o1] + ends


def phone(name="Phone"):
    case = mat(name + "_case", (0.03, 0.03, 0.035), rough=0.3, spec=0.6)
    scr = mat(name + "_screen", (0.02, 0.03, 0.05), rough=0.1, spec=0.8, emit=(0.55, 0.7, 0.9), emit_strength=0.6)
    b = bevel_box(name + "_body", (0.072, 0.009, 0.148), bevel=0.006, material=case, segments=3)
    s = bevel_box(name + "_screen", (0.066, 0.001, 0.140), bevel=0.0005, material=scr, segments=1)
    s.location = (0, -0.0047, 0)
    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)
    for p in (b, s):
        p.parent = root
    root["grip_axis"] = "Z"; root["grip_radius"] = 0.008
    return root


def keyframe_obj(o, f, loc=None, rot=None, interp='BEZIER'):
    if loc is not None:
        o.location = loc; o.keyframe_insert("location", frame=f)
    if rot is not None:
        o.rotation_euler = [math.radians(v) for v in rot]; o.keyframe_insert("rotation_euler", frame=f)
    if o.animation_data and o.animation_data.action:
        for fc in o.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                if kp.co.x == f:
                    kp.interpolation = interp


def main(build, n_frames, scene_id):
    """standard CLI for scene scripts: --still F[,F..] | --range A B [--res WxH] [--samples N] | --save"""
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--still", default="")
    ap.add_argument("--range", nargs=2, type=int)
    ap.add_argument("--res", default="720x1280")
    ap.add_argument("--samples", type=int, default=24)
    ap.add_argument("--out", default=os.path.join(REPO, "kind_exact_short/render", scene_id))
    ap.add_argument("--save", action="store_true")
    argv = __import__("sys").argv
    args = ap.parse_args(argv[argv.index("--") + 1:] if "--" in argv else [])
    w, h = [int(v) for v in args.res.split("x")]
    sc = new_scene(n_frames, (w, h))
    sc.cycles.samples = args.samples
    build(sc)
    if args.save:
        os.makedirs(os.path.join(REPO, "kind_exact_short/work"), exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(REPO, f"kind_exact_short/work/{scene_id}.blend"))
    if args.still:
        render_frames([int(x) for x in args.still.split(",")], args.out, "s")
    if args.range:
        render_frames(range(args.range[0], args.range[1] + 1), args.out, "f")
