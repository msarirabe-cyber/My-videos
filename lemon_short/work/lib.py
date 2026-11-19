import bpy, re, math, mathutils
from mathutils import Vector, Euler, Quaternion, Matrix
SCR = "/tmp/claude-0/-home-user-My-videos/501e217a-4143-5652-9df6-f80b2d3dece4/scratchpad/"
ASSET = "/home/user/My-videos/lemon_short/assets/"

def canon(n):
    n = n.replace("mixamorig:", "")
    return re.sub(r"_\d+$", "", n)

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)

def import_char(path, name, height=None):
    before = set(bpy.data.objects); bact = set(bpy.data.actions)
    if path.endswith("gltf"): bpy.ops.import_scene.gltf(filepath=path)
    else: bpy.ops.import_scene.fbx(filepath=path)
    for o in [o for o in bpy.data.objects if o not in before and o.name.startswith("Icosphere")]:
        bpy.data.objects.remove(o)
    new = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new("CHAR_" + name, None); bpy.context.scene.collection.objects.link(root)
    col = bpy.data.collections.new("C_" + name); bpy.context.scene.collection.children.link(col)
    for o in new:
        for c in list(o.users_collection): c.objects.unlink(o)
        col.objects.link(o)
        if o.parent is None: o.parent = root
    arm = [o for o in new if o.type == "ARMATURE"][0]
    meshes = [o for o in new if o.type == "MESH"]
    acts = {a.name: a for a in bpy.data.actions if a not in bact}
    bmap = {canon(b.name): b.name for b in arm.data.bones}
    ch = dict(root=root, arm=arm, meshes=meshes, acts=acts, bmap=bmap, name=name, col=col)
    if height:
        bpy.context.view_layer.update()
        zs = [(m.matrix_world @ Vector(v)).z for m in meshes for v in m.bound_box]
        root.scale *= height / (max(zs) - min(zs))
    return ch

# ---------------- materials ----------------
def mat(name, color, rough=0.6, metal=0.0, emit=None, estr=0.0, alpha=1.0, noise=None):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1); b.inputs["Emission Strength"].default_value = estr
    if alpha < 1:
        b.inputs["Alpha"].default_value = alpha
    if noise:  # (scale, contrast) -> subtle color variation for realism
        tc = nt.nodes.new("ShaderNodeTexNoise"); tc.inputs["Scale"].default_value = noise[0]
        tc.inputs["Detail"].default_value = 8
        mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"
        mix.inputs["A"].default_value = (*[c*(1-noise[1]) for c in color], 1)
        mix.inputs["B"].default_value = (*[min(1, c*(1+noise[1])) for c in color], 1)
        nt.links.new(tc.outputs["Fac"], mix.inputs["Factor"]); nt.links.new(mix.outputs["Result"], b.inputs["Base Color"])
        bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.15
        nt.links.new(tc.outputs["Fac"], bump.inputs["Height"]); nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m

def tex_mat(name, base, normal=None, rough=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(base); nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
    if normal:
        tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = bpy.data.images.load(normal); tn.image.colorspace_settings.name = "Non-Color"
        nm = nt.nodes.new("ShaderNodeNormalMap"); nt.links.new(tn.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
    if rough:
        tr = nt.nodes.new("ShaderNodeTexImage"); tr.image = bpy.data.images.load(rough); tr.image.colorspace_settings.name = "Non-Color"
        nt.links.new(tr.outputs["Color"], b.inputs["Roughness"])
    return m

def face_groups(ob):
    """dominant canonical bone name per polygon"""
    names = {g.index: canon(g.name) for g in ob.vertex_groups}
    vdom = []
    for v in ob.data.vertices:
        best = max(v.groups, key=lambda g: g.weight, default=None)
        vdom.append({g.group: g.weight for g in v.groups})
    out = []
    for p in ob.data.polygons:
        acc = {}
        for vi in p.vertices:
            for gi, w in vdom[vi].items(): acc[gi] = acc.get(gi, 0) + w
        out.append(names.get(max(acc, key=acc.get)) if acc else None)
    return out

def assign_by_bone(ob, rules, keep_slot=0):
    """rules: list of (predicate(bone_name, poly) -> bool, material or 'DELETE'). Unmatched keep current material."""
    fg = face_groups(ob)
    slots = {}
    for i, p in enumerate(ob.data.polygons):
        for pred, m in rules:
            if pred(fg[i] or "", p):
                if m == "DELETE": p.select = True; break
                p.select = False
                if m.name not in slots:
                    ob.data.materials.append(m); slots[m.name] = len(ob.data.materials) - 1
                p.material_index = slots[m.name]; break
        else:
            p.select = False
    dels = [p.index for p in ob.data.polygons if p.select]
    if dels:
        import bmesh
        bm = bmesh.new(); bm.from_mesh(ob.data); bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.faces[i] for i in dels], context="FACES")
        bm.to_mesh(ob.data); bm.free()

def mesh_by_mat(ch, key):
    for m in ch["meshes"]:
        if any(key in (s.name if s else "") for s in m.data.materials): return m

def bone_world(ch, cname, tail=False):
    arm = ch["arm"]; b = arm.pose.bones[ch["bmap"][cname]]
    return arm.matrix_world @ (b.tail if tail else b.head)

def parent_to_bone(ob, ch, cname):
    arm = ch["arm"]; bn = ch["bmap"][cname]
    bpy.context.view_layer.update()
    mw = ob.matrix_world.copy()
    ob.parent = arm; ob.parent_type = "BONE"; ob.parent_bone = bn
    bpy.context.view_layer.update()
    ob.matrix_world = mw

def new_obj(name, mesh, col=None):
    o = bpy.data.objects.new(name, mesh); (col or bpy.context.scene.collection).objects.link(o); return o

def add_prim(kind, name, loc=(0,0,0), rot=(0,0,0), scale=(1,1,1), m=None, col=None, **kw):
    fn = {"cube": bpy.ops.mesh.primitive_cube_add, "cyl": bpy.ops.mesh.primitive_cylinder_add,
          "sphere": bpy.ops.mesh.primitive_uv_sphere_add, "plane": bpy.ops.mesh.primitive_plane_add,
          "cone": bpy.ops.mesh.primitive_cone_add, "torus": bpy.ops.mesh.primitive_torus_add, "circle": bpy.ops.mesh.primitive_circle_add}[kind]
    fn(location=loc, rotation=rot, **kw)
    o = bpy.context.object; o.name = name; o.scale = scale
    if m: o.data.materials.append(m)
    if col:
        for c in list(o.users_collection): c.objects.unlink(o)
        col.objects.link(o)
    return o

def text_obj(name, body, size, loc, rot, m, col=None, extrude=0.0, align="CENTER"):
    cu = bpy.data.curves.new(name, "FONT"); cu.body = body; cu.size = size; cu.extrude = extrude
    cu.align_x = align; cu.align_y = "CENTER"
    try: cu.font = bpy.data.fonts.load("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", check_existing=True)
    except Exception: pass
    o = bpy.data.objects.new(name, cu); (col or bpy.context.scene.collection).objects.link(o)
    o.location = loc; o.rotation_euler = rot; cu.materials.append(m); return o

# ---------------- pose helpers ----------------
def char_axes(ch):
    bpy.context.view_layer.update()
    R = ch["root"].matrix_world.to_3x3().normalized()
    return dict(fwd=(R @ Vector((0, -1, 0))).normalized(), left=(R @ Vector((1, 0, 0))).normalized(), up=Vector((0, 0, 1)))

def rot_bone(ch, cname, axis, deg):
    """rotate bone about a WORLD axis through its head (applies on top of current pose)"""
    arm = ch["arm"]; pb = arm.pose.bones[ch["bmap"][cname]]
    bpy.context.view_layer.update()
    Mw = arm.matrix_world @ pb.matrix
    head = Mw.translation.copy()
    R = Matrix.Translation(head) @ Matrix.Rotation(math.radians(deg), 4, Vector(axis).normalized()) @ Matrix.Translation(-head)
    pb.matrix = arm.matrix_world.inverted() @ (R @ Mw)
    pb.scale = (1, 1, 1)
    bpy.context.view_layer.update()

def aim_bone(ch, cname, direction, amount=1.0):
    arm = ch["arm"]; pb = arm.pose.bones[ch["bmap"][cname]]
    bpy.context.view_layer.update()
    h = arm.matrix_world @ pb.head; t = arm.matrix_world @ pb.tail
    q = (t - h).normalized().rotation_difference(Vector(direction).normalized())
    ax, ang = q.to_axis_angle()
    if ang > 1e-5: rot_bone(ch, cname, ax, math.degrees(ang) * amount)

def capture(ch):
    return {pb.name: (pb.rotation_quaternion.copy(), pb.location.copy()) for pb in ch["arm"].pose.bones}

def apply_pose(ch, pose):
    if not pose:
        for pb in ch["arm"].pose.bones:
            pb.rotation_mode = "QUATERNION"; pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0); pb.scale = (1, 1, 1)
        bpy.context.view_layer.update(); return
    for pb in ch["arm"].pose.bones:
        if pb.name in pose:
            pb.rotation_mode = "QUATERNION"; pb.rotation_quaternion, pb.location = pose[pb.name][0].copy(), pose[pb.name][1].copy()
        pb.scale = (1, 1, 1)
    bpy.context.view_layer.update()

def ik_arm(ch, side, target, pole):
    """analytic two-bone IK: aim upper arm & forearm so the hand bone head lands on target"""
    S = bone_world(ch, side + "Arm"); E0 = bone_world(ch, side + "ForeArm"); H0 = bone_world(ch, side + "Hand")
    L1 = (E0 - S).length; L2 = (H0 - E0).length
    d = Vector(target) - S; D = min(d.length, (L1 + L2) * 0.999); D = max(D, abs(L1 - L2) + 1e-3)
    u = d.normalized(); p = Vector(pole) - u * Vector(pole).dot(u); p.normalize()
    a = (L1 * L1 - L2 * L2 + D * D) / (2 * D); h = math.sqrt(max(L1 * L1 - a * a, 0))
    E = S + u * a + p * h
    aim_bone(ch, side + "Arm", E - S)
    aim_bone(ch, side + "ForeArm", Vector(target) - bone_world(ch, side + "ForeArm"))
    return E

def ik_leg(ch, side, target, pole):
    S = bone_world(ch, side + "UpLeg"); E0 = bone_world(ch, side + "Leg"); H0 = bone_world(ch, side + "Foot")
    L1 = (E0 - S).length; L2 = (H0 - E0).length
    d = Vector(target) - S; D = min(d.length, (L1 + L2) * 0.999)
    u = d.normalized(); p = Vector(pole) - u * Vector(pole).dot(u); p.normalize()
    a = (L1 * L1 - L2 * L2 + D * D) / (2 * D); h = math.sqrt(max(L1 * L1 - a * a, 0))
    E = S + u * a + p * h
    aim_bone(ch, side + "UpLeg", E - S); aim_bone(ch, side + "Leg", Vector(target) - bone_world(ch, side + "Leg"))
    return E

def bone_dir(ch, cname):
    return (bone_world(ch, cname, True) - bone_world(ch, cname)).normalized()

def palm_normal(ch, side):
    d = bone_dir(ch, side + "Hand")
    lat = bone_world(ch, side + "HandIndex1") - bone_world(ch, side + "HandPinky1")
    n = d.cross(lat).normalized()
    return n if side == "Left" else -n

def set_palm(ch, side, want):
    """twist hand about its own axis so the palm faces `want` (world)"""
    d = bone_dir(ch, side + "Hand"); cur = palm_normal(ch, side)
    w = Vector(want) - d * Vector(want).dot(d); c = cur - d * cur.dot(d)
    if w.length < 1e-4 or c.length < 1e-4: return
    w.normalize(); c.normalize()
    ang = math.degrees(math.atan2(c.cross(w).dot(d), c.dot(w)))
    rot_bone(ch, side + "Hand", d, ang)

FINGERS = ("Index", "Middle", "Ring", "Pinky")
def curl(ch, side, amount, thumb=None, spread=0.0):
    """amount in degrees per joint (0 = straight). curls toward the palm"""
    for f in FINGERS:
        for j in (1, 2, 3):
            cn = f"{side}Hand{f}{j}"
            if cn not in ch["bmap"]: continue
            pn = palm_normal(ch, side); d = bone_dir(ch, cn)
            ax = d.cross(pn)
            if ax.length > 1e-4: rot_bone(ch, cn, ax, amount * (0.8 if j == 1 else 1.0))
    th = amount * 0.5 if thumb is None else thumb
    for j in (2, 3):
        cn = f"{side}HandThumb{j}"
        if cn not in ch["bmap"]: continue
        pn = palm_normal(ch, side); d = bone_dir(ch, cn); ax = d.cross(pn)
        if ax.length > 1e-4: rot_bone(ch, cn, ax, th)

def blend(p1, p2, w):
    if w <= 0: return p1
    if w >= 1: return p2
    out = {}
    for k, (q1, l1) in p1.items():
        q2, l2 = p2.get(k, (q1, l1))
        if q1.dot(q2) < 0: q2 = -q2
        out[k] = (q1.slerp(q2, w), l1.lerp(l2, w))
    return out

def smooth(x): x = min(max(x, 0.0), 1.0); return x * x * (3 - 2 * x)

class Sampler:
    """evaluate a (layered) action's fcurves into a pose dict without touching the scene"""
    def __init__(self, ch, action):
        cb = action.layers[0].strips[0].channelbag(action.slots[0])
        self.c = {}
        for fc in cb.fcurves:
            if not fc.data_path.startswith("pose.bones"): continue
            bn = fc.data_path.split('"')[1]; prop = fc.data_path.rsplit(".", 1)[1]
            self.c.setdefault(bn, {}).setdefault(prop, {})[fc.array_index] = fc
        self.rest = {pb.name: (Quaternion(), Vector()) for pb in ch["arm"].pose.bones}
        self.range = tuple(action.frame_range)
    def __call__(self, f, strip_root=None):
        out = dict(self.rest)
        for bn, props in self.c.items():
            q = Quaternion([props.get("rotation_quaternion", {}).get(i).evaluate(f) if i in props.get("rotation_quaternion", {}) else (1, 0, 0, 0)[i] for i in range(4)])
            q.normalize()
            l = Vector([props["location"][i].evaluate(f) if i in props.get("location", {}) else 0 for i in range(3)]) if "location" in props else Vector()
            out[bn] = (q, l)
        return out

# ---------------- direction-based retarget (handles T-pose vs A-pose rests) ----------------
RT_BONES = ["Hips", "Spine", "Spine1", "Spine2", "Neck", "Head",
            "LeftShoulder", "LeftArm", "LeftForeArm", "LeftHand", "RightShoulder", "RightArm", "RightForeArm", "RightHand",
            "LeftUpLeg", "LeftLeg", "LeftFoot", "LeftToeBase", "RightUpLeg", "RightLeg", "RightFoot", "RightToeBase"]

def local_dirs(ch, bones=RT_BONES):
    """bone directions + hips frame, expressed in the character root frame (rotation only)"""
    bpy.context.view_layer.update()
    Rinv = ch["root"].matrix_world.to_3x3().normalized().inverted()
    out = {}
    for b in bones:
        if b in ch["bmap"]: out[b] = (Rinv @ bone_dir(ch, b)).normalized()
    # hips side axis (left hip -> right hip) for pelvis twist
    out["_hipside"] = (Rinv @ (bone_world(ch, "RightUpLeg") - bone_world(ch, "LeftUpLeg"))).normalized()
    out["_hipz"] = (Rinv @ (bone_world(ch, "Hips") - ch["root"].matrix_world.translation)).z / ch["root"].matrix_world.to_scale().z
    return out

def apply_dirs(ch, dirs, hip_scale=1.0, rest_hipz=None):
    """pose target from rest so every bone points along dirs (root frame)"""
    for pb in ch["arm"].pose.bones: pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0)
    bpy.context.view_layer.update()
    R = ch["root"].matrix_world.to_3x3().normalized()
    # pelvis: align hip side axis and spine direction
    cur_side = (bone_world(ch, "RightUpLeg") - bone_world(ch, "LeftUpLeg")).normalized()
    q = cur_side.rotation_difference(R @ dirs["_hipside"]); ax, an = q.to_axis_angle()
    if an > 1e-4: rot_bone(ch, "Hips", ax, math.degrees(an))
    for b in RT_BONES[1:]:
        if b in dirs and b in ch["bmap"]: aim_bone(ch, b, R @ dirs[b])
    return capture(ch)
