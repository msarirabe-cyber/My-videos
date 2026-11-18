import bpy, re, math, mathutils
from mathutils import Vector, Euler, Quaternion, Matrix
SCR = "/tmp/claude-0/-home-user-My-videos/501e217a-4143-5652-9df6-f80b2d3dece4/scratchpad/"
ASSET = "/home/user/My-videos/gas_short/assets/"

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
          "cone": bpy.ops.mesh.primitive_cone_add, "torus": bpy.ops.mesh.primitive_torus_add}[kind]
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
    for pb in ch["arm"].pose.bones:
        if pb.name in pose:
            pb.rotation_mode = "QUATERNION"; pb.rotation_quaternion, pb.location = pose[pb.name][0].copy(), pose[pb.name][1].copy()
    bpy.context.view_layer.update()
