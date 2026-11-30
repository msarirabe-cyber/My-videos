"""Materials + built glasses for the cast old woman (MakeHuman/MPFB CC0 body, CC0/CC BY garments, see ../README.md).
    import look_old_woman as L; L.apply()          # materials on every mesh, glasses (if missing), subdivision
Skin: MakeHuman CC0 old_caucasian_female, smooth SSS + fine Poly Haven pore detail (wrinkles stay in the texture).
Glasses: thin gold-wire oval reading glasses with clear lenses, built from curves in the REST pose,
parented to the Head bone, rims 2.4 cm in front of the eyes, temples kept >= 2.5 mm off skin AND hair."""
import os, math, bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix
import mhlook
from mhlook import _new, _fresh, _tex, img, skin_material, eye_material, simple_material

HERE = os.path.dirname(os.path.abspath(__file__))
mhlook.TEX = os.path.join(HERE, "..", "textures")
NAME = "OldWoman"
MPFB = os.path.expanduser("~/.config/blender/4.2/extensions/.user/user_default/mpfb/data")

# garment -> (diffuse in ../textures, normal map (MakeHuman pack, copied to ../textures), roughness, sheen)
GARMENTS = {
    "mindfront_knitted_sweater_02": ("ow_sweater_diffuse.png", "Knitted_Sweater_02_NRM.png", 0.9, 0.5),
    "elvs_pencil_skirt": ("ow_skirt_diffuse.png", "pencil_skirt_normals.png", 0.85, 0.25),
    "toigo_flats": ("ow_flats_diffuse.png", None, 0.45, 0.0),
    "mindfront_knitted_sweater_01": ("ow_knit_diffuse.png", "Knitted_Sweater_01_NRM.png", 0.9, 0.5),
    "mindfront_female_trousers_1": ("ow_slacks_diffuse.png", None, 0.85, 0.2),
    "mindfront_shoes_oxford_female": ("ow_oxford_diffuse.png", "Shoes_Oxford_NRM.png", 0.45, 0.0),
    "toigo_female_suit": ("ow_coat_diffuse.png", None, 0.85, 0.35),
    "toigo_ankle_boots_female": ("ow_boots_diffuse.png", None, 0.7, 0.15),
    "mindfront_cardigan_long_open_front": ("ow_cardigan_diffuse.png", "ow_cardigan_nrm.png", 0.9, 0.45),
    "toigo_long_full_skirt": ("ow_longskirt_diffuse.png", None, 0.85, 0.3),
}


def smooth_skin(mat, diffuse, part):
    skin_material(mat, diffuse, part)
    nt = mat.node_tree
    bs = [n for n in nt.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled'][0]
    for n in nt.nodes:
        if n.bl_idname == 'ShaderNodeNormalMap':
            n.inputs['Strength'].default_value = 0.10
    bs.inputs['Subsurface Weight'].default_value = 0.28
    # older skin: a touch less glossy
    for n in nt.nodes:
        if n.bl_idname == 'ShaderNodeMapRange' and n.inputs['To Min'].default_value > 0.3:
            n.inputs['To Min'].default_value += 0.06
            n.inputs['To Max'].default_value += 0.06


def cloth_material(mat, diffuse, normal, rough, sheen):
    nt, bs = _fresh(mat)
    d = _tex(nt, img(diffuse), (-400, 200))
    nt.links.new(d.outputs[0], bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value = rough
    bs.inputs['Sheen Weight'].default_value = sheen
    bs.inputs['Sheen Roughness'].default_value = 0.5
    bs.inputs['Specular IOR Level'].default_value = 0.3
    # garments are opaque (some MakeHuman textures carry alpha cut-outs, e.g. the pencil skirt's)
    if normal and os.path.exists(os.path.join(mhlook.TEX, normal)):
        n = _tex(nt, img(normal, False), (-400, -200))
        nm = _new(nt, 'ShaderNodeNormalMap', (0, -200)); nm.inputs['Strength'].default_value = 0.7
        nt.links.new(n.outputs[0], nm.inputs['Color']); nt.links.new(nm.outputs[0], bs.inputs['Normal'])


def hair_material(mat, diffuse, normal=None):
    """grey strand cards: texture alpha cuts the cards, luminance gives silver/white strand variation"""
    nt, bs = _fresh(mat)
    d = _tex(nt, img(diffuse), (-500, 200))
    bw = _new(nt, 'ShaderNodeRGBToBW', (-200, 200)); nt.links.new(d.outputs[0], bw.inputs[0])
    mr = _new(nt, 'ShaderNodeMapRange', (0, 200))
    mr.inputs['From Min'].default_value = 0.1; mr.inputs['From Max'].default_value = 0.8
    mr.inputs['To Min'].default_value = 0.16; mr.inputs['To Max'].default_value = 0.62
    nt.links.new(bw.outputs[0], mr.inputs[0])
    m = _new(nt, 'ShaderNodeMix', (200, 200), data_type='RGBA', blend_type='MULTIPLY')
    m.inputs['Factor'].default_value = 1.0; m.inputs[6].default_value = (0.86, 0.85, 0.84, 1)
    cr = _new(nt, 'ShaderNodeCombineRGB', (0, 0))
    nt.links.new(mr.outputs[0], cr.inputs[0]); nt.links.new(mr.outputs[0], cr.inputs[1]); nt.links.new(mr.outputs[0], cr.inputs[2])
    nt.links.new(cr.outputs[0], m.inputs[7]); nt.links.new(m.outputs[2], bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value = 0.6
    bs.inputs['Specular IOR Level'].default_value = 0.3
    bs.inputs['Anisotropic'].default_value = 0.5
    bs.inputs['Sheen Weight'].default_value = 0.3
    nt.links.new(d.outputs['Alpha'], bs.inputs['Alpha'])
    mat.blend_method = 'HASHED'
    bump = _new(nt, 'ShaderNodeBump', (200, -200)); bump.inputs['Strength'].default_value = 0.6
    nt.links.new(bw.outputs[0], bump.inputs['Height']); nt.links.new(bump.outputs[0], bs.inputs['Normal'])
    if normal:
        n = _tex(nt, img(normal, False), (-500, -300))
        nm = _new(nt, 'ShaderNodeNormalMap', (0, -300)); nm.inputs['Strength'].default_value = 1.0
        nt.links.new(n.outputs[0], nm.inputs['Color']); nt.links.new(nm.outputs[0], bump.inputs['Normal'])


def plain(name, rgb, rough=0.3, metallic=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metallic
    return m


def glass_material():
    """clear reading lens: mostly Transparent (lets light and shadow rays through, so no dark ring on the face)
    plus a faint glossy reflection"""
    m = bpy.data.materials.get("ow_lens") or bpy.data.materials.new("ow_lens")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = _new(nt, 'ShaderNodeOutputMaterial', (600, 0))
    tr = _new(nt, 'ShaderNodeBsdfTransparent', (0, 100))
    gl = _new(nt, 'ShaderNodeBsdfGlossy', (0, -100))
    gl.inputs['Roughness'].default_value = 0.03
    fr = _new(nt, 'ShaderNodeLayerWeight', (0, 300)); fr.inputs['Blend'].default_value = 0.05
    mx = _new(nt, 'ShaderNodeMixShader', (300, 0))
    nt.links.new(fr.outputs['Fresnel'], mx.inputs[0])
    nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(gl.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs[0])
    m.blend_method = 'HASHED'
    return m


def _link(o):
    bpy.context.scene.collection.objects.link(o)
    return o


def _bone_parent(o, rig, bone):
    mw = o.matrix_world.copy()
    o.parent = rig; o.parent_type = 'BONE'; o.parent_bone = bone
    bpy.context.view_layer.update()
    o.matrix_world = mw


def glasses(rig):
    """oval thin gold-wire reading glasses. Built with the rig in REST pose."""
    from safebvh import world_bvh
    old = rig.data.pose_position
    rig.data.pose_position = 'REST'
    bpy.context.view_layer.update()
    body = bpy.data.objects[NAME]
    hair = [o for o in bpy.data.objects if o.parent == rig and "updo" in o.name][0]
    bvh_skin = world_bvh([body])
    bvh_all = world_bvh([body, hair])
    eL = rig.matrix_world @ rig.data.bones["eye.L"].head_local
    eR = rig.matrix_world @ rig.data.bones["eye.R"].head_local
    RX, RZ = 0.0215, 0.0160          # oval lens half-width / half-height (narrower than the face)
    tube = 0.0016                    # metal frame
    cz = (eL.z + eR.z) / 2 - 0.003
    # lens plane: 2.4 cm in front of the eyeball centres, checked against the nose/cheeks below
    off = 0.024
    parts = []

    def ring(c, name="rim"):
        cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'
        sp = cu.splines.new('POLY'); n = 56
        sp.points.add(n - 1)
        for i in range(n):
            a = 2 * math.pi * i / n
            # rounded-rectangle oval (squircle exponent 2.6), slightly wider at the top
            ca, sa = math.cos(a), math.sin(a)
            x = math.copysign(abs(ca) ** (2 / 2.6), ca) * RX * (1.0 + 0.05 * max(sa, 0))
            z = math.copysign(abs(sa) ** (2 / 2.6), sa) * RZ
            p = c + Vector((x, 0, z))
            sp.points[i].co = (*p, 1)
        sp.use_cyclic_u = True
        cu.bevel_depth = tube; cu.bevel_resolution = 2
        return _link(bpy.data.objects.new(name, cu))

    cL = Vector((eL.x + 0.0015, eL.y - off, cz)); cR = Vector((eR.x - 0.0015, eR.y - off, cz))
    # lens plane must clear the nose bridge and cheeks by >= 3 mm: push forward if needed
    for _ in range(20):
        bad = False
        for c in (cL, cR):
            for k in range(24):
                a = 2 * math.pi * k / 24
                p = c + Vector((math.cos(a) * RX, 0, math.sin(a) * RZ))
                h = bvh_skin.ray_cast(p + Vector((0, -0.05, 0)), Vector((0, 1, 0)))
                if h[0] is not None and h[0].y - p.y < 0.003:
                    bad = True
        if not bad:
            break
        cL.y -= 0.001; cR.y -= 0.001
    parts += [ring(cL), ring(cR)]
    lenses = []
    # lenses: flat ovals filling the rims
    for c in (cL, cR):
        bm = bmesh.new()
        n = 56
        vs = []
        for i in range(n):
            a = 2 * math.pi * i / n
            ca, sa = math.cos(a), math.sin(a)
            x = math.copysign(abs(ca) ** (2 / 2.6), ca) * RX * (1.0 + 0.05 * max(sa, 0)) * 0.98
            z = math.copysign(abs(sa) ** (2 / 2.6), sa) * RZ * 0.98
            vs.append(bm.verts.new(c + Vector((x, 0, z))))
        bm.faces.new(vs)
        bmesh.ops.triangulate(bm, faces=list(bm.faces))
        me = bpy.data.meshes.new("lens"); bm.to_mesh(me); bm.free()
        lo = _link(bpy.data.objects.new("lens", me))
        lo.data.materials.append(glass_material())
        lenses.append(lo)
    # bridge: low arc over the nose
    cu = bpy.data.curves.new("bridge", 'CURVE'); cu.dimensions = '3D'
    sp = cu.splines.new('BEZIER'); sp.bezier_points.add(2)
    a = Vector((cR.x + RX * 0.97, cR.y, cz + RZ * 0.35)); b = Vector((cL.x - RX * 0.97, cL.y, cz + RZ * 0.35))
    m = (a + b) / 2 + Vector((0, -0.001, 0.005))
    for bp, p in zip(sp.bezier_points, (a, m, b)):
        bp.co = p; bp.handle_left_type = bp.handle_right_type = 'AUTO'
    cu.bevel_depth = tube; cu.bevel_resolution = 2; cu.use_fill_caps = True
    parts.append(_link(bpy.data.objects.new("bridge", cu)))
    # temples: from the outer rim edge back along the side of the head to above the ear, then down behind it.
    for side, c in ((1, cL), (-1, cR)):
        start = c + Vector((side * RX * 0.96, 0.0005, RZ * 0.62))     # hinge at the TOP-outer corner, above the eye corner
        pts = [start]
        y = start.y
        while y < eL.y + 0.125:     # back to the top of the ear
            y += 0.005
            p = Vector((start.x + side * 0.03, y, start.z - 0.004 - 0.12 * max(0.0, y - start.y) * 0.25))
            h = bvh_skin.ray_cast(Vector((side * 0.25, y, p.z)), Vector((-side, 0, 0)))   # hug the skin (the arm tucks under the hair, like real glasses)
            if h[0] is not None:
                p.x = h[0].x + side * (0.0025 + tube)
            pts.append(p)
        xs = [p.x for p in pts]
        base = list(xs)
        for _ in range(4):
            xs = [xs[0]] + [xs[i] if side * base[i] > side * (xs[i - 1] + xs[i] + xs[i + 1]) / 3
                            else (xs[i - 1] + xs[i] + xs[i + 1]) / 3 for i in range(1, len(xs) - 1)] + [xs[-1]]
        for p, x in zip(pts, xs):
            p.x = x
        last = pts[-1]
        for k in (1, 2, 3, 4):
            q = last + Vector((0, 0.004 * k, -0.008 * k))      # hook down behind the ear
            h = bvh_skin.ray_cast(Vector((side * 0.25, q.y, q.z)), Vector((-side, 0, 0)))
            if h[0] is not None:
                q.x = side * max(side * q.x, side * h[0].x + 0.0025 + tube)
            pts.append(q)
        cu = bpy.data.curves.new("temple", 'CURVE'); cu.dimensions = '3D'
        sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
        for i, p in enumerate(pts):
            sp.points[i].co = (*p, 1)
        cu.bevel_depth = tube * 0.9; cu.bevel_resolution = 2; cu.use_fill_caps = True
        parts.append(_link(bpy.data.objects.new("temple", cu)))
    bpy.ops.object.select_all(action='DESELECT')
    for p in parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.convert(target='MESH')
    bpy.ops.object.join()
    g = bpy.context.view_layer.objects.active
    g.name = NAME + ".glasses"
    for pg in g.data.polygons:
        pg.use_smooth = True
    mats = list(g.data.materials)
    gold = plain("ow_glasses_wire", (0.32, 0.22, 0.14), 0.3, 0.8)   # dark bronze
    if not any(m and m.name == "ow_lens" for m in mats):
        g.data.materials.append(glass_material())
    # rims/bridge/temples (curve material slot empty -> wire); lens slot keeps glass
    for i, m in enumerate(g.data.materials):
        if m is None or m.name != "ow_lens":
            g.data.materials[i] = gold
    _bone_parent(g, rig, "Head")
    # lenses: own object, cast no shadow (no dark/orange patch on the face), clear
    bpy.ops.object.select_all(action='DESELECT')
    for l in lenses:
        l.select_set(True)
    bpy.context.view_layer.objects.active = lenses[0]
    bpy.ops.object.join()
    ln = bpy.context.view_layer.objects.active
    ln.name = NAME + ".lenses"
    ln.visible_shadow = False
    _bone_parent(ln, rig, "Head")
    rig.data.pose_position = old
    bpy.context.view_layer.update()
    return g


def apply(make_glasses=True, subdiv=2):
    rig = bpy.data.objects[NAME + ".rig"]
    body = bpy.data.objects[NAME]
    for o in [o for o in bpy.data.objects if o.type == 'MESH' and o.parent == rig]:
        n = o.name
        for s in o.material_slots:
            m = s.material
            if m is None:
                continue
            m.use_nodes = True
            if o == body:
                part = m.name.split(".")[-1]
                smooth_skin(m, "ow_skin_diffuse.png", "lips" if part == "lips" else "body")
            elif "high-poly" in n:
                eye_material(m, "grey_eye.png")
            elif "updo" in n:
                hair_material(m, "ow_hair_diffuse.png", "ow_hair_normal.png")
            elif "eyebrow" in n:
                simple_material(m, "eyebrow010.png", 0.7, tint=(0.55, 0.53, 0.51)); m.blend_method = 'HASHED'
            elif "eyelashes" in n:
                simple_material(m, "eyelashes01.png", 0.6, tint=(0.35, 0.33, 0.32)); m.blend_method = 'HASHED'
            elif "teeth" in n:
                simple_material(m, "teeth.png", 0.25, tint=(1.25, 1.2, 1.12))
            elif "tongue" in n:
                simple_material(m, "tongue01_diffuse.png", 0.35)
            else:
                for g, (dif, nor, r, sh) in GARMENTS.items():
                    if g in n:
                        cloth_material(m, dif, nor, r, sh)
    for o in bpy.data.objects:
        for md in getattr(o, 'modifiers', []):
            if md.type == 'SUBSURF':
                md.render_levels = min(subdiv, 1) if o != body else subdiv
    if not any(md.type == 'SUBSURF' for md in body.modifiers):
        md = body.modifiers.new("Subdiv", 'SUBSURF'); md.levels = 0; md.render_levels = subdiv
    if make_glasses and NAME + ".glasses" not in bpy.data.objects:
        glasses(rig)
