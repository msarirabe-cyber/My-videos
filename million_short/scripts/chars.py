"""Character outfits: Alice (dancer-girl), cashier/police (mr_man_walking), manager (cool_man)."""
import bpy, bmesh, math
from mathutils import Vector, Matrix
from common import *

TEX = A("assets/dancer/textures")

def bone_head(c, n):
    return c.arm.matrix_world @ c.bones[n].head

def bone_tail(c, n):
    return c.arm.matrix_world @ c.bones[n].tail

def base_color_socket_source(mat):
    nt = mat.node_tree
    p = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]
    s = p.inputs["Base Color"]
    return nt, p, (s.links[0].from_socket if s.links else None), tuple(s.default_value)

def apply_outfit(obj, fn, fabric_bump=0.15, drop_normal=False):
    """fn(world_co) -> (r,g,b,a) override colour; a=0 keeps original texture."""
    me = obj.data
    mw = obj.matrix_world
    attr = me.color_attributes.new("outfit", 'FLOAT_COLOR', 'POINT')
    for i, v in enumerate(me.vertices):
        attr.data[i].color = fn(mw @ v.co)
    for slot in obj.material_slots:
        mat = slot.material
        nt, p, src, dflt = base_color_socket_source(mat)
        ca = nt.nodes.new("ShaderNodeVertexColor"); ca.layer_name = "outfit"
        mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = 'RGBA'
        nt.links.new(ca.outputs["Alpha"], mix.inputs["Factor"])
        if src: nt.links.new(src, mix.inputs[6])
        else: mix.inputs[6].default_value = dflt
        nt.links.new(ca.outputs["Color"], mix.inputs[7])
        nt.links.new(mix.outputs[2], p.inputs["Base Color"])
        # fabric micro-bump where overridden
        if fabric_bump:
            noise = nt.nodes.new("ShaderNodeTexNoise"); noise.inputs["Scale"].default_value = 900
            bump = nt.nodes.new("ShaderNodeBump")
            mul = nt.nodes.new("ShaderNodeMath"); mul.operation = 'MULTIPLY'
            nt.links.new(ca.outputs["Alpha"], mul.inputs[0]); mul.inputs[1].default_value = fabric_bump
            nt.links.new(mul.outputs[0], bump.inputs["Strength"])
            nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
            nl = p.inputs["Normal"].links
            if nl and not drop_normal:
                nt.links.new(nl[0].from_socket, bump.inputs["Normal"])
            nt.links.new(bump.outputs["Normal"], p.inputs["Normal"])
        # cloth is not shiny
        r = p.inputs["Roughness"]
        rmix = nt.nodes.new("ShaderNodeMix"); rmix.data_type = 'FLOAT'
        nt.links.new(ca.outputs["Alpha"], rmix.inputs["Factor"])
        if r.links: nt.links.new(r.links[0].from_socket, rmix.inputs[2])
        else: rmix.inputs[2].default_value = r.default_value
        rmix.inputs[3].default_value = 0.85
        nt.links.new(rmix.outputs[0], r)

def vest_shader(obj, vest, shirt, shx, z0, k, shirt_alpha=1.0, sleeves=True):
    """Crisp per-pixel vest: rest-pose position attribute drives sleeve + V-neck masks."""
    me = obj.data; mw = obj.matrix_world
    at = me.attributes.new("restp", 'FLOAT_VECTOR', 'POINT')
    for i, v in enumerate(me.vertices): at.data[i].vector = mw @ v.co
    for slot in obj.material_slots:
        nt, p, src, dflt = base_color_socket_source(slot.material)
        N = nt.nodes.new; L = nt.links.new
        attr = N("ShaderNodeAttribute"); attr.attribute_name = "restp"
        sep = N("ShaderNodeSeparateXYZ"); L(attr.outputs["Vector"], sep.inputs[0])
        ax = N("ShaderNodeMath"); ax.operation = 'ABSOLUTE'; L(sep.outputs[0], ax.inputs[0])
        def mth(op, a, b):
            m = N("ShaderNodeMath"); m.operation = op
            for i, v in enumerate((a, b)):
                if isinstance(v, (int, float)): m.inputs[i].default_value = v
                else: L(v, m.inputs[i])
            return m.outputs[0]
        sleeve = mth('GREATER_THAN', ax.outputs[0], shx) if sleeves else mth('MULTIPLY', ax.outputs[0], 0.0)
        front = mth('LESS_THAN', sep.outputs[1], 0.0)
        lim = mth('MULTIPLY', mth('SUBTRACT', sep.outputs[2], z0), k)
        vn = mth('MULTIPLY', front, mth('LESS_THAN', ax.outputs[0], lim))
        shirtm = mth('MAXIMUM', sleeve, vn)
        mix1 = N("ShaderNodeMix"); mix1.data_type = 'RGBA'
        mix1.inputs[6].default_value = (*vest, 1)
        # shirt: either flat colour or blend over original texture
        mix2 = N("ShaderNodeMix"); mix2.data_type = 'RGBA'; mix2.inputs["Factor"].default_value = shirt_alpha
        if src: L(src, mix2.inputs[6])
        else: mix2.inputs[6].default_value = dflt
        mix2.inputs[7].default_value = (*shirt, 1)
        L(mix2.outputs[2], mix1.inputs[7]); L(shirtm, mix1.inputs["Factor"])
        L(mix1.outputs[2], p.inputs["Base Color"])
        p.inputs["Roughness"].default_value = 0.8
        if p.inputs["Roughness"].links: nt.links.remove(p.inputs["Roughness"].links[0])
    return obj

def smooth(e0, e1, x):
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0))); return t * t * (3 - 2 * t)

def lin(c):  # sRGB hex-ish tuple 0..1 -> linear
    return tuple(((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in c)

def attach(c, obj, bone_short):
    """Parent obj to a bone keeping its current world transform."""
    pb = c.bones[bone_short]
    mw = obj.matrix_world.copy()
    obj.parent = c.arm; obj.parent_type = 'BONE'; obj.parent_bone = pb.name
    bpy.context.view_layer.update()
    obj.matrix_world = mw

def link(o):
    bpy.context.scene.collection.objects.link(o); return o

def box(name, size, loc, mat, bevel=0.0):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    bm.to_mesh(me); bm.free()
    o = link(bpy.data.objects.new(name, me)); o.location = loc
    if mat: me.materials.append(mat)
    if bevel:
        m = o.modifiers.new("bev", 'BEVEL'); m.width = bevel; m.segments = 2
    return o

# ---------------- ALICE ----------------
CROP_HEM = 0.20   # crop-top hem height above the hip joint (midriff shows below it)
def make_alice():
    c = load_char("alice", "alice")
    body = c.meshes[0]
    m = bpy.data.materials.new("Alice_skin"); m.use_nodes = True
    nt = m.node_tree; p = nt.nodes["Principled BSDF"]
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(TEX + "/Sasha3_Coat_BaseColor.tga.png")
    nt.links.new(t.outputs[0], p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = 0.55
    body.data.materials.clear(); body.data.materials.append(m)
    for poly in body.data.polygons: poly.use_smooth = True
    neck = bone_head(c, "Neck").z
    hipz = bone_head(c, "LeftUpLeg").z
    wristx = abs(bone_head(c, "LeftHand").x)
    ankz = bone_head(c, "LeftFoot").z
    shx = abs(bone_head(c, "LeftArm").x)
    purple = lin((0.42, 0.22, 0.62)); jeans = lin((0.20, 0.30, 0.52))
    def fn(p):
        ax = abs(p.x)
        # hands keep skin
        if ax > wristx - 0.035: return (0, 0, 0, 0)
        if p.z > neck - (0.035 if ax < 0.055 else -0.015) and ax < shx: return (0, 0, 0, 0)   # neck/head
        if ax < shx and hipz + 0.07 < p.z < hipz + CROP_HEM: return (0, 0, 0, 0)   # bare midriff (crop top)
        if p.z > hipz + 0.07 or ax > shx + 0.02:                       # cropped top (torso + arms)
            # ribbed hem slightly darker
            if p.z < hipz + CROP_HEM + 0.025 and ax < shx: return (*[v * 0.8 for v in purple], 1)
            if ax > wristx - 0.09: return (*[v * 0.8 for v in purple], 1)   # cuffs
            return (*purple, 1)
        if p.z > ankz + 0.06: return (*jeans, 1)
        return (0, 0, 0, 0)  # sneakers keep their texture (white/lilac)
    apply_outfit(body, fn, fabric_bump=0.25)
    return c

# ---------------- MR MAN variants ----------------
def make_mr(role, name):
    c = load_char("mr", name)
    bpy.context.view_layer.update()
    shx = abs(bone_head(c, "LeftArm").x); neck = bone_head(c, "Neck").z
    chest = bone_head(c, "Spine2").z
    byname = {}
    for o in c.meshes:
        byname[o.material_slots[0].material.name.split(".")[0]] = o
    top = byname["Topmat"]; bottom = byname["Bottommat"]
    if role == "cashier":
        blue = lin((0.10, 0.33, 0.78)); shirt = lin((0.85, 0.86, 0.90))
        vest_shader(top, blue, shirt, shx + 0.03, chest - 0.10, 0.55, shirt_alpha=0.75)
        # name tag
        tagm = name_tag_mat("RAY")
        tag = box(name + "_tag", (0.07, 0.006, 0.03), (0.09, 0, chest + 0.02), tagm)
        place_on_surface(c, tag, top, side=-1)
        attach(c, tag, "Spine2")
    else:
        navy = lin((0.07, 0.09, 0.20)); navy2 = lin((0.09, 0.10, 0.18))
        apply_outfit(top, lambda p: (*navy, 1))
        apply_outfit(bottom, lambda p: (*navy2, 1))
        badge = box(name + "_badge", (0.045, 0.006, 0.055), (0.09, 0, chest + 0.03),
                    principled("Badge", (0.8, 0.62, 0.2), 0.25, 1.0))
        place_on_surface(c, badge, top, side=-1); attach(c, badge, "Spine2")
        # cap
        cap = police_cap(c, name)
        if role == "cop1":
            for k in ("Eyewearmat", "Beardmat"): byname[k].hide_render = True; byname[k].hide_viewport = True
        else:
            for k in ("Eyewearmat", "Moustachemat", "Beardmat"): byname[k].hide_render = True; byname[k].hide_viewport = True
            # darker skin tone for the second officer
            for k in ("Bodymat_1", "Bodymat", "Bodymat_0"):
                if k in byname: tint_mat(byname[k].material_slots[0].material, (0.55, 0.40, 0.30))
            # name tag
    c.byname = byname
    return c

def tint_mat(mat, mult):
    nt, p, src, dflt = base_color_socket_source(mat)
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
    mix.inputs["Factor"].default_value = 1.0
    if src: nt.links.new(src, mix.inputs[6])
    mix.inputs[7].default_value = (*mult, 1)
    nt.links.new(mix.outputs[2], p.inputs["Base Color"])

def place_on_surface(c, obj, mesh, side=-1):
    """Push obj in +/-Y until it sits on the evaluated mesh surface (no float / no intersection)."""
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    me = mesh.evaluated_get(dg)
    mi = me.matrix_world.inverted()
    origin = Vector((obj.location.x, -1.0 * -side * 0 + side * 1.0, obj.location.z))
    hit, loc, nor, idx = me.ray_cast(mi @ origin, (mi.to_3x3() @ Vector((0, -side, 0))).normalized())
    if hit:
        w = me.matrix_world @ loc
        obj.location.y = w.y + side * (obj.dimensions.y / 2 + 0.002)

def name_tag_mat(text):
    img = text_image(text, 256, 110, (1, 1, 1), (0.1, 0.1, 0.1), 60, border=(0.1, 0.33, 0.78))
    m = bpy.data.materials.new("tag_" + text); m.use_nodes = True
    nt = m.node_tree; p = nt.nodes["Principled BSDF"]
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = img
    nt.links.new(t.outputs[0], p.inputs["Base Color"]); p.inputs["Roughness"].default_value = 0.4
    return m

def text_image(text, w, h, bg, fg, size, border=None, font=None):
    from PIL import Image, ImageDraw, ImageFont
    im = Image.new("RGB", (w, h), tuple(int(v * 255) for v in bg)); d = ImageDraw.Draw(im)
    f = ImageFont.truetype(font or FONT_BOLD, size)
    bb = d.textbbox((0, 0), text, font=f)
    d.text(((w - bb[2] - bb[0]) / 2, (h - bb[3] - bb[1]) / 2), text, font=f, fill=tuple(int(v * 255) for v in fg))
    if border: d.rectangle([0, 0, w - 1, h - 1], outline=tuple(int(v * 255) for v in border), width=max(3, h // 12))
    path = os.path.join(ROOT, "build", "tex", "txt_%s_%dx%d.png" % ("".join(ch for ch in text if ch.isalnum()), w, h))
    os.makedirs(os.path.dirname(path), exist_ok=True); im.save(path)
    return bpy.data.images.load(path)

FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

def police_cap(c, name):
    head = c.bones["Head"]; top = bone_tail(c, "HeadTop_End") if "HeadTop_End" in c.bones else bone_tail(c, "Head")
    hz = (c.arm.matrix_world @ head.head).z
    topz = world_bbox(c.meshes)[1].z
    navy = principled("CapNavy", lin((0.06, 0.07, 0.16)), 0.6)
    black = principled("CapBrim", (0.01, 0.01, 0.01), 0.3)
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.118, depth=0.085, location=(0, 0, 0))
    cap = bpy.context.active_object; cap.name = name + "_cap"; cap.data.materials.append(navy)
    cap.location = ((c.arm.matrix_world @ head.head).x, (c.arm.matrix_world @ head.head).y - 0.012, topz - 0.058)
    cap.scale = (1.0, 1.17, 1.0)
    # widen crown
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.132, depth=0.02, location=(0, 0, 0))
    crown = bpy.context.active_object; crown.name = name + "_crown"; crown.data.materials.append(navy)
    crown.location = cap.location + Vector((0, 0, 0.05)); crown.scale = (1.0, 1.15, 1.0)
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.09, depth=0.01, location=(0, 0, 0))
    brim = bpy.context.active_object; brim.name = name + "_brim"; brim.data.materials.append(black)
    brim.scale = (1.0, 0.75, 1); brim.location = cap.location + Vector((0, -0.115, -0.035)); brim.rotation_euler = (math.radians(-10), 0, 0)
    bdg = box(name + "_capbadge", (0.03, 0.005, 0.035), cap.location + Vector((0, -0.139, 0.005)), principled("CapBadge", (0.8, 0.62, 0.2), 0.25, 1.0))
    for o in (cap, crown, brim, bdg): attach(c, o, "Head")
    c.cap = cap
    return cap

# ---------------- MANAGER ----------------
def make_manager():
    c = load_char("manager", "manager")
    bpy.context.view_layer.update()
    byname = {o.material_slots[0].material.name.split(".")[0]: o for o in c.meshes}
    top = byname["Wolf3D_Outfit_Top"]
    shx = abs(bone_head(c, "LeftArm").x); neck = bone_head(c, "Neck").z
    hip = bone_head(c, "Hips").z; chest = bone_head(c, "Spine2").z
    white = lin((0.93, 0.93, 0.92)); blue = lin((0.10, 0.33, 0.78))
    # remove coat tails below the belt
    me = top.data; mw = top.matrix_world
    bm = bmesh.new(); bm.from_mesh(me)
    kill = [v for v in bm.verts if (mw @ v.co).z < hip - 0.02 or ((mw @ v.co).z > neck - 0.06 and (mw @ v.co).y > 0.02 and abs((mw @ v.co).x) < 0.2)]
    bmesh.ops.delete(bm, geom=kill, context='VERTS'); bm.to_mesh(me); bm.free()
    vest_shader(top, blue, white, shx + 0.02, chest - 0.12, 0.5, shirt_alpha=1.0)
    # tie: tapered strip down the V-neck, skinned to Spine2/Spine1
    tie_m = principled("Tie", lin((0.55, 0.08, 0.10)), 0.5)
    make_tie(c, top, tie_m, neck, chest)
    apply_outfit(byname["Wolf3D_Outfit_Footwear"], lambda p: (0.02, 0.02, 0.02, 0.85))
    apply_outfit(byname["Wolf3D_Outfit_Bottom"], lambda p: (*lin((0.18, 0.18, 0.20)), 0.9))
    c.byname = byname
    return c


def make_tie(c, top, mat, neck, chest):
    """Tie strip conforming to the shirt front, skinned to the spine bones."""
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get(); te = top.evaluated_get(dg); mi = te.matrix_world.inverted()
    me = bpy.data.meshes.new("Tie"); bm = bmesh.new()
    z_top = neck - 0.035; z_bot = chest - 0.30
    rows = []
    n = 16
    for i in range(n + 1):
        t = i / n; z = z_top + (z_bot - z_top) * t
        w = 0.022 + 0.030 * min(1, t * 1.6) if t < 0.92 else 0.052 * (1 - (t - 0.92) / 0.08 * 0.9)
        if i == 0: w = 0.02
        row = []
        for x in (-w, 0.0, w):
            o = Vector((x, -0.6, z)); hit, loc, nor, idx = te.ray_cast(mi @ o, mi.to_3x3() @ Vector((0, 1, 0)))
            pw = te.matrix_world @ loc if hit else Vector((x, -0.12, z))
            off = 0.006 + (0.004 if i == 0 else 0)
            row.append(bm.verts.new(pw + Vector((0, -off, 0))))
        rows.append(row)
    for i in range(n):
        for j in range(2):
            bm.faces.new((rows[i][j], rows[i][j + 1], rows[i + 1][j + 1], rows[i + 1][j]))
    bm.to_mesh(me); bm.free()
    tie = bpy.data.objects.new("Tie", me); bpy.context.scene.collection.objects.link(tie)
    me.materials.append(mat)
    sol = tie.modifiers.new("sol", 'SOLIDIFY'); sol.thickness = 0.004; sol.offset = 1
    g2 = tie.vertex_groups.new(name=c.bones["Spine2"].name); g1 = tie.vertex_groups.new(name=c.bones["Spine1"].name)
    for v in me.vertices:
        t = max(0, min(1, (z_top - v.co.z) / (z_top - z_bot)))
        g2.add([v.index], 1 - t * 0.6, 'REPLACE'); g1.add([v.index], t * 0.6, 'REPLACE')
    mw = tie.matrix_world.copy(); tie.parent = c.arm; tie.matrix_world = mw
    m = tie.modifiers.new("arm", 'ARMATURE'); m.object = c.arm
    tie.modifiers.move(1, 0)
    return tie
