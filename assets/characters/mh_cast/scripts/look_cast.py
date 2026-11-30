"""Materials + small built props for the copcar cast (MakeHuman/MPFB, CC0 textures, see ../README.md).
    import look_cast; look_cast.apply("idiot")   # or "officer"
Skin: MakeHuman CC0 skin, smooth (subsurface, low pore detail) for a clean game look.
idiot  : black hair, round dark glasses (built here, parented to the Head bone), dark jacket/tee/jeans, dark boots
officer: very short brown hair, light stubble (shader mask), navy uniform, metal badge on the chest,
         holster + cuff case on the belt (built here, parented to the Hips bone)."""
import os, math, bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix
import mhlook
from mhlook import _new, _fresh, _tex, img, skin_material, eye_material, simple_material

HERE = os.path.dirname(os.path.abspath(__file__))
mhlook.TEX = os.path.join(HERE, "..", "textures")

CFG = {
    "idiot": dict(name="Idiot", skin="young_lightskinned_male_diffuse3.png", eye="brown_eye.png",
                  suit="male_casualsuit05", suit_tex="idiot_suit_diffuse.png", suit_nor="male_casualsuit05_normal.png",
                  hair="short02", hair_tex="short02_diffuse.png", hair_nor="short02_normal.png", hair_rgb=(0.03, 0.024, 0.021),
                  brows="eyebrow002", brow_tex="eyebrow002.png", brow_tint=(0.10, 0.08, 0.07),
                  shoes="shoes03", shoes_tex="shoes03_diffuse.png", shoes_tint=(0.55, 0.45, 0.4)),
    "idiot_home": dict(name="Idiot", skin="young_lightskinned_male_diffuse3.png", eye="brown_eye.png",
                  suit="male_casualsuit06", suit_tex="idiot_home_suit_diffuse.png", suit_nor="male_casualsuit06_normal.png",
                  hair="short02", hair_tex="short02_diffuse.png", hair_nor="short02_normal.png", hair_rgb=(0.03, 0.024, 0.021),
                  brows="eyebrow002", brow_tex="eyebrow002.png", brow_tint=(0.10, 0.08, 0.07),
                  shoes="shoes04", shoes_tex="shoes04_diffuse.png", shoes_tint=(0.30, 0.24, 0.20)),
    "officer": dict(name="Officer", skin="middleage_lightskinned_male_diffuse.png", eye="bluegreen_eye.png",
                    suit="male_casualsuit01", suit_tex="officer_suit_diffuse.png", suit_nor="male_casualsuit01_normal.png",
                    hair="short01", hair_tex="short01_diffuse.png", hair_rgb=(0.06, 0.04, 0.025),
                    brows="eyebrow001", brow_tex="eyebrow001.png", brow_tint=(0.30, 0.22, 0.16),
                    shoes="shoes04", shoes_tex="shoes04_diffuse.png", shoes_tint=(0.35, 0.35, 0.35)),
}


def smooth_skin(mat, diffuse, part, stubble=False):
    skin_material(mat, diffuse, part)
    nt = mat.node_tree
    bs = [n for n in nt.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled'][0]
    # smoother, cleaner skin: weaker pore normal, a touch more subsurface
    for n in nt.nodes:
        if n.bl_idname == 'ShaderNodeNormalMap':
            n.inputs['Strength'].default_value = 0.06
    bs.inputs['Subsurface Weight'].default_value = 0.3
    if stubble and part != "lips":
        # stubble = fine dark dots, masked by the 'stubble' vertex attribute (jaw, chin, upper lip)
        attr = _new(nt, 'ShaderNodeAttribute', (-700, 600)); attr.attribute_name = "stubble"
        vn = _new(nt, 'ShaderNodeTexVoronoi', (-700, 800)); vn.inputs['Scale'].default_value = 900.0
        dots = _new(nt, 'ShaderNodeMapRange', (-450, 800))
        dots.inputs['From Min'].default_value = 0.0; dots.inputs['From Max'].default_value = 0.35
        dots.inputs['To Min'].default_value = 1.0; dots.inputs['To Max'].default_value = 0.0
        nt.links.new(vn.outputs['Distance'], dots.inputs[0])
        f = _new(nt, 'ShaderNodeMath', (-250, 700), operation='MULTIPLY')
        nt.links.new(attr.outputs['Fac'], f.inputs[0])
        g = _new(nt, 'ShaderNodeMath', (-250, 900), operation='MULTIPLY_ADD')
        nt.links.new(dots.outputs[0], g.inputs[0]); g.inputs[1].default_value = 0.55; g.inputs[2].default_value = 0.25
        nt.links.new(g.outputs[0], f.inputs[1])
        mix = _new(nt, 'ShaderNodeMix', (350, 500), data_type='RGBA', blend_type='MULTIPLY')
        mix.inputs[7].default_value = (0.28, 0.22, 0.19, 1)
        link = [l for l in nt.links if l.to_socket == bs.inputs['Base Color']][0]
        src = link.from_socket
        nt.links.remove(link)
        nt.links.new(src, mix.inputs[6]); nt.links.new(f.outputs[0], mix.inputs['Factor'])
        nt.links.new(mix.outputs[2], bs.inputs['Base Color'])


def suit_material(mat, diffuse, normal):
    nt, bs = _fresh(mat)
    d = _tex(nt, img(diffuse), (-400, 200))
    nt.links.new(d.outputs[0], bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value = 0.82
    bs.inputs['Sheen Weight'].default_value = 0.08
    bs.inputs['Sheen Roughness'].default_value = 0.5
    n = _tex(nt, img(normal, False), (-400, -200))
    nm = _new(nt, 'ShaderNodeNormalMap', (0, -200)); nm.inputs['Strength'].default_value = 0.8
    nt.links.new(n.outputs[0], nm.inputs['Color']); nt.links.new(nm.outputs[0], bs.inputs['Normal'])


def hair_material(mat, diffuse, rgb, normal=None):
    """strand-card hair: texture alpha cuts the cards, luminance gives strand variation, satin (not plastic) shine"""
    nt, bs = _fresh(mat)
    d = _tex(nt, img(diffuse), (-500, 200))
    bw = _new(nt, 'ShaderNodeRGBToBW', (-200, 200)); nt.links.new(d.outputs[0], bw.inputs[0])
    mr = _new(nt, 'ShaderNodeMapRange', (0, 200))
    mr.inputs['To Min'].default_value = 0.45; mr.inputs['To Max'].default_value = 2.2
    nt.links.new(bw.outputs[0], mr.inputs[0])
    m = _new(nt, 'ShaderNodeMix', (200, 200), data_type='RGBA', blend_type='MULTIPLY')
    m.inputs['Factor'].default_value = 1.0; m.inputs[6].default_value = (*rgb, 1)
    nt.links.new(mr.outputs[0], m.inputs[7]); nt.links.new(m.outputs[2], bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value = 0.72
    bs.inputs['Specular IOR Level'].default_value = 0.25
    bs.inputs['Anisotropic'].default_value = 0.5
    nt.links.new(d.outputs['Alpha'], bs.inputs['Alpha'])
    mat.blend_method = 'HASHED'
    # strand bump from the texture luminance (+ MakeHuman normal map where there is one)
    bump = _new(nt, 'ShaderNodeBump', (200, -200)); bump.inputs['Strength'].default_value = 0.35
    nt.links.new(bw.outputs[0], bump.inputs['Height'])
    if normal:
        n = _tex(nt, img(normal, False), (-500, -300))
        nm = _new(nt, 'ShaderNodeNormalMap', (0, -300)); nm.inputs['Strength'].default_value = 0.7
        nt.links.new(n.outputs[0], nm.inputs['Color']); nt.links.new(nm.outputs[0], bump.inputs['Normal'])
    nt.links.new(bump.outputs[0], bs.inputs['Normal'])


def metal(name, rgb, rough=0.3):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Metallic'].default_value = 1.0
    b.inputs['Roughness'].default_value = rough
    return m


def plastic(name, rgb, rough=0.45, metallic=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metallic
    return m


def _link(o, coll=None):
    (coll or bpy.context.scene.collection).objects.link(o)
    return o


def _bone_parent(o, rig, bone):
    """parent o to rig/bone keeping its current world transform"""
    mw = o.matrix_world.copy()
    o.parent = rig; o.parent_type = 'BONE'; o.parent_bone = bone
    bpy.context.view_layer.update()
    o.matrix_world = mw


def _evaluated_bvh(obj):
    from safebvh import world_bvh
    return world_bvh([obj])


def _ray_hit(objs, origin, direction):
    best = None
    for o in objs:
        t = _evaluated_bvh(o)
        h = t.ray_cast(Vector(origin), Vector(direction).normalized())
        if h[0] is not None and (best is None or h[3] < best[3]):
            best = h
    return best


# ---------------------------------------------------------------- idiot: round glasses
def glasses(rig, body, hair):
    """round dark frames like Cool Man's: two rims, a keyhole bridge, temples running back to the ears
    1-2 mm off the skin. Built from curves (bevelled tube) -> mesh, parented to the Head bone."""
    eL = rig.matrix_world @ rig.data.bones["eye.L"].head_local
    eR = rig.matrix_world @ rig.data.bones["eye.R"].head_local
    fwd = Vector((0, -1, 0))
    R = 0.0215                    # lens radius
    tube = 0.0022
    cz = (eL.z + eR.z) / 2 - 0.002
    # rims sit 2.6 cm in front of the eyeball centre (cornea ~1.2 cm) -> clear of lashes and brows
    parts = []

    def ring(c):
        cu = bpy.data.curves.new("rim", 'CURVE'); cu.dimensions = '3D'
        sp = cu.splines.new('POLY'); n = 48
        sp.points.add(n - 1)
        for i in range(n):
            a = 2 * math.pi * i / n
            # slightly wider than tall (panto-round)
            p = c + Vector((math.cos(a) * R * 1.05, 0, math.sin(a) * R * 0.92))
            sp.points[i].co = (*p, 1)
        sp.use_cyclic_u = True
        cu.bevel_depth = tube; cu.bevel_resolution = 3
        return _link(bpy.data.objects.new("rim", cu))

    cL = Vector((eL.x + 0.002, eL.y - 0.026, cz)); cR = Vector((eR.x - 0.002, eR.y - 0.026, cz))
    parts += [ring(cL), ring(cR)]
    # bridge: arc between the inner rim edges, a little above centre
    cu = bpy.data.curves.new("bridge", 'CURVE'); cu.dimensions = '3D'
    sp = cu.splines.new('BEZIER'); sp.bezier_points.add(2)
    a = Vector((cR.x + R * 1.05 * 0.93, cR.y, cz + R * 0.35)); b = Vector((cL.x - R * 1.05 * 0.93, cL.y, cz + R * 0.35))
    m = (a + b) / 2 + Vector((0, -0.002, 0.006))
    for bp, p in zip(sp.bezier_points, (a, m, b)):
        bp.co = p; bp.handle_left_type = bp.handle_right_type = 'AUTO'
    cu.bevel_depth = tube * 0.9; cu.bevel_resolution = 3
    parts.append(_link(bpy.data.objects.new("bridge", cu)))
    # temples: from the outer rim edge straight back along the side of the head, kept 2 mm off the skin
    bvh = _evaluated_bvh(body)
    for side, c in ((1, cL), (-1, cR)):
        start = c + Vector((side * R * 1.05, 0, R * 0.25))
        pts = [start]
        y = start.y
        while y < eL.y + 0.085:
            y += 0.006
            p = Vector((start.x + side * 0.03, y, start.z - 0.002))
            # push sideways out of the skin: find skin surface along x and keep 2.5 mm outside
            h = bvh.ray_cast(Vector((side * 0.2, y, p.z)), Vector((-side, 0, 0)))
            if h[0] is not None:
                p.x = h[0].x + side * (0.0025 + tube)
            pts.append(p)
        # smooth x (no kinks) and never closer than the measured skin offset
        xs = [p.x for p in pts]
        base = list(xs)
        for _ in range(4):        # smooth, but never closer to the skin than measured
            xs = [xs[0]] + [xs[i] if side * base[i] > side * (xs[i - 1] + xs[i] + xs[i + 1]) / 3
                            else (xs[i - 1] + xs[i] + xs[i + 1]) / 3 for i in range(1, len(xs) - 1)] + [xs[-1]]
        for p, x in zip(pts, xs):
            p.x = x
        # hook down behind the ear
        last = pts[-1]
        pts.append(last + Vector((0, 0.012, -0.012)))
        cu = bpy.data.curves.new("temple", 'CURVE'); cu.dimensions = '3D'
        sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
        for i, p in enumerate(pts):
            sp.points[i].co = (*p, 1)
        cu.bevel_depth = tube * 0.8; cu.bevel_resolution = 2
        parts.append(_link(bpy.data.objects.new("temple", cu)))
    # convert all to mesh and join
    bpy.ops.object.select_all(action='DESELECT')
    for p in parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.convert(target='MESH')
    bpy.ops.object.join()
    g = bpy.context.view_layer.objects.active
    g.name = "Idiot.glasses"
    for pg in g.data.polygons:
        pg.use_smooth = True
    g.data.materials.clear()
    g.data.materials.append(plastic("glasses_frame", (0.02, 0.02, 0.022), 0.35))
    _bone_parent(g, rig, "Head")
    return g


# ---------------------------------------------------------------- officer: stubble mask, badge, belt kit
def stubble_mask(body, rig):
    """vertex attribute 'stubble' (0..1) in rest pose: jaw, chin, upper lip, cheeks below the cheekbone"""
    eL = rig.matrix_world @ rig.data.bones["eye.L"].head_local
    jaw = rig.matrix_world @ rig.data.bones["jaw"].tail_local     # chin
    me = body.data
    a = me.attributes.get("stubble") or me.attributes.new("stubble", 'FLOAT', 'POINT')
    mw = body.matrix_world
    # MPFB keeps the body shape in shape keys: mix them to get the real rest positions
    import numpy as np
    n = len(me.vertices)
    co = np.empty(n * 3); me.vertices.foreach_get("co", co); co = co.reshape(n, 3)
    if me.shape_keys:
        kbs = me.shape_keys.key_blocks
        base = np.empty(n * 3); kbs[0].data.foreach_get("co", base); base = base.reshape(n, 3)
        co = base.copy()
        for kb in kbs[1:]:
            if kb.value and not kb.mute:
                k = np.empty(n * 3); kb.data.foreach_get("co", k)
                co += kb.value * (k.reshape(n, 3) - base)
    top = eL.z - 0.045            # just under the cheekbone / nose base
    bot = jaw.z - 0.02            # a little under the chin line
    for v in me.vertices:
        p = mw @ Vector(co[v.index])
        f = 0.0
        if bot - 0.02 < p.z < top + 0.02 and p.y < eL.y + 0.075 and abs(p.x) < 0.08:
            s = lambda e0, e1, x: max(0.0, min(1.0, (x - e0) / (e1 - e0)))
            f = s(top + 0.012, top - 0.012, p.z) * s(bot - 0.015, bot + 0.01, p.z) * s(eL.y + 0.075, eL.y + 0.045, p.y)
            # keep it off the neck below the jaw at the back
        a.data[v.index].value = f


def badge(rig, suit):
    """shield-shaped metal badge on the left chest, 1 mm off the shirt, parented to Spine2"""
    sp2 = rig.matrix_world @ rig.data.bones["Spine2"].tail_local
    target_z = sp2.z - 0.13
    h = _ray_hit([suit], (0.085, -1.0, target_z), (0, 1, 0))
    assert h, "badge ray missed"
    loc, nrm = h[0], h[1]
    bm = bmesh.new()
    # shield outline (5.5 cm tall)
    outline = [(0, 0.028), (0.012, 0.024), (0.022, 0.026), (0.023, 0.006), (0.016, -0.014), (0, -0.027),
               (-0.016, -0.014), (-0.023, 0.006), (-0.022, 0.026), (-0.012, 0.024)]
    vs = [bm.verts.new((x * 1.3, 0, z * 1.3)) for x, z in outline]
    f = bm.faces.new(vs)
    ext = bmesh.ops.extrude_face_region(bm, geom=[f])
    for v in [e for e in ext['geom'] if isinstance(e, bmesh.types.BMVert)]:
        v.co.y -= 0.0025
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.0008, segments=2, affect='EDGES')
    me = bpy.data.meshes.new("badge"); bm.to_mesh(me); bm.free()
    o = _link(bpy.data.objects.new("Officer.badge", me))
    rot = (-nrm).to_track_quat('Y', 'Z').to_matrix().to_4x4()
    o.matrix_world = Matrix.Translation(loc + nrm * 0.001) @ rot
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(metal("badge_metal", (0.85, 0.66, 0.3), 0.28))
    _bone_parent(o, rig, "Spine2")
    return o


def _rounded_box(name, size, bevel, mat):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=3, affect='EDGES')
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(mat)
    return _link(bpy.data.objects.new(name, me))


def belt_kit(rig, suit):
    """duty-belt pieces ON the trouser belt, parented to Hips: holster at the back of the right hip
    (clear of the hanging right arm), cuff case at the back of the belt, left of centre"""
    hips = rig.matrix_world @ rig.data.bones["Hips"].head_local
    leather = plastic("duty_leather", (0.012, 0.012, 0.013), 0.4)
    z = hips.z + 0.06
    out = []
    # holster: probe from behind-right toward the hip
    d = Vector((0.55, -0.8, 0)).normalized()          # pointing into the body from back-right (char faces -Y)
    o0 = Vector((hips.x - 0.55 * 0.6, hips.y + 0.8 * 0.6, z))
    h = _ray_hit([suit], o0, d)
    assert h, "holster"
    hol = _rounded_box("Officer.holster", (0.045, 0.035, 0.15), 0.008, leather)
    n = h[1].normalized()
    hol.matrix_world = Matrix.Translation(h[0] + n * (0.0175 + 0.002) + Vector((0, 0, -0.05))) @ n.to_track_quat('Y', 'Z').to_matrix().to_4x4()
    out.append(hol)
    # cuff case: probe from straight behind, left of centre
    h = _ray_hit([suit], (hips.x + 0.07, hips.y + 0.6, z), (0, -1, 0))
    assert h, "cuffcase"
    cc = _rounded_box("Officer.cuffcase", (0.07, 0.03, 0.06), 0.008, leather)
    n = h[1].normalized()
    cc.matrix_world = Matrix.Translation(h[0] + n * (0.015 + 0.002)) @ n.to_track_quat('Y', 'Z').to_matrix().to_4x4()
    out.append(cc)
    bpy.context.view_layer.update()
    for o in out:
        _bone_parent(o, rig, "Hips")
    return out


def _rest_coords(o):
    """object-space rest positions incl. MPFB shape keys"""
    me = o.data
    n = len(me.vertices)
    co = np.empty(n * 3); me.vertices.foreach_get("co", co); co = co.reshape(n, 3)
    if me.shape_keys:
        kbs = me.shape_keys.key_blocks
        base = np.empty(n * 3); kbs[0].data.foreach_get("co", base); base = base.reshape(n, 3)
        co = base.copy()
        for kb in kbs[1:]:
            if kb.value and not kb.mute:
                k = np.empty(n * 3); kb.data.foreach_get("co", k)
                co += kb.value * (k.reshape(n, 3) - base)
    return co


def snug_cuffs(rig, body, suit, ease=0.005):
    """taper the sleeve ends onto the wrist (ribbed-cuff look) so cuffs can close snugly around them.
    Only moves sleeve vertices inward, never closer than `ease` to the skin."""
    mw = np.array(suit.matrix_world); bw = np.array(body.matrix_world)
    S = _rest_coords(suit) @ mw[:3, :3].T + mw[:3, 3]
    B = _rest_coords(body) @ bw[:3, :3].T + bw[:3, 3]
    newS = S.copy()
    for side in ("Left", "Right"):
        W = np.array(rig.matrix_world @ rig.data.bones[side + "Hand"].head_local)
        E = np.array(rig.matrix_world @ rig.data.bones[side + "ForeArm"].head_local)
        ax = (W - E) / np.linalg.norm(W - E)

        def loc(P):
            d = P - W; a = d @ ax; r = np.linalg.norm(d - np.outer(a, ax), axis=1)
            return a, r, d - np.outer(a, ax)
        sa, sr, sv = loc(S)
        ba, br, _ = loc(B)
        selS = (sa > -0.12) & (sa < 0.07) & (sr < 0.09)
        for i in np.where(selS)[0]:
            a = sa[i]
            near = (np.abs(ba - a) < 0.008) & (br < 0.07)
            if not near.any():
                continue
            skin = br[near].max()
            ramp = np.clip((a + 0.10) / 0.05, 0.0, 1.0)          # 0 at 10 cm above the wrist, 1 from 5 cm
            target = skin + ease
            if sr[i] > target and ramp > 0:
                r_new = sr[i] + (target - sr[i]) * ramp
                newS[i] = W + ax * a + sv[i] / max(sr[i], 1e-6) * r_new
    inv = np.linalg.inv(mw)
    loc_new = newS @ inv[:3, :3].T + inv[:3, 3]
    me = suit.data
    flat = loc_new.ravel()
    me.vertices.foreach_set("co", flat)
    if me.shape_keys:
        for kb in me.shape_keys.key_blocks:
            kb.data.foreach_set("co", flat)
    me.update()


def apply(who):
    C = CFG[who]
    N = C["name"]
    rig = bpy.data.objects[N + ".rig"]
    body = bpy.data.objects[N]
    for o in [o for o in bpy.data.objects if o.type == 'MESH' and o.parent == rig]:
        n = o.name
        for s in o.material_slots:
            m = s.material
            if m is None:
                continue
            m.use_nodes = True
            if o == body:
                part = m.name.split(".")[-1]
                smooth_skin(m, C["skin"], "lips" if part == "lips" else "body", stubble=(who == "officer"))
            elif "high-poly" in n:
                eye_material(m, C["eye"])
            elif C["suit"] in n:
                suit_material(m, C["suit_tex"], C["suit_nor"])
            elif C["hair"] in n:
                hair_material(m, C["hair_tex"], C["hair_rgb"], C.get("hair_nor"))
            elif C["shoes"] in n:
                simple_material(m, C["shoes_tex"], 0.45, tint=C["shoes_tint"])
            elif C["brows"] in n:
                simple_material(m, C["brow_tex"], 0.7, tint=C["brow_tint"]); m.blend_method = 'HASHED'
            elif "eyelashes" in n:
                simple_material(m, "eyelashes01.png", 0.6, tint=(0.12, 0.12, 0.12)); m.blend_method = 'HASHED'
            elif "teeth" in n:
                simple_material(m, "teeth.png", 0.25)
            elif "tongue" in n:
                simple_material(m, "tongue01_diffuse.png", 0.35)
    for o in bpy.data.objects:
        for md in getattr(o, 'modifiers', []):
            if md.type == 'SUBSURF':
                md.render_levels = 2
    if not any(md.type == 'SUBSURF' for md in body.modifiers):
        md = body.modifiers.new("Subdiv", 'SUBSURF'); md.levels = 1; md.render_levels = 2
    for p in body.data.polygons:
        p.use_smooth = True
    suit = [o for o in bpy.data.objects if C["suit"] in o.name][0]
    hair = [o for o in bpy.data.objects if C["hair"] in o.name][0]
    pp = rig.data.pose_position
    rig.data.pose_position = 'REST'          # fit props to the rest pose, then parent them to bones
    bpy.context.view_layer.update()
    if who.startswith("idiot"):
        glasses(rig, body, hair)
        snug_cuffs(rig, body, suit)
    else:
        stubble_mask(body, rig)
        badge(rig, suit)
        belt_kit(rig, suit)
    rig.data.pose_position = pp
    bpy.context.view_layer.update()
    return rig
