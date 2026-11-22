"""Street + bar exterior (Building + Interior Effect), chimney, lights, sky."""
import bpy, bmesh, math, os, glob, random
import numpy as np
from mathutils import Vector, Matrix
from lib import *

BAR_SCALE = 41.0
BTEX = os.path.join(ASSETS, "buildings/building_interior_effect/textures")
CH = dict(x=3.2, y=2.2, a=0.225, t=0.115, above=0.65, bend_z=6.6, run=0.95, bottom_z=0.35)  # chimney layout

def relink_images():
    for im in bpy.data.images:
        stem = os.path.splitext(os.path.basename(im.filepath))[0][:40]
        hits = [f for f in glob.glob(os.path.join(BTEX, "*")) if os.path.basename(f).startswith(stem[:30])]
        if hits: im.filepath = hits[0]; im.reload()

def neon_frame_image():
    from PIL import Image, ImageDraw, ImageFilter
    W, H = 256, 512; im = Image.new("RGB", (W, H), (8, 6, 10)); d = ImageDraw.Draw(im)
    # text-free neon: amber frame + a cocktail-glass shape
    for i in range(0, 2 * (W + H), 14):
        pass
    d.rounded_rectangle([18, 18, W - 18, H - 18], radius=30, outline=(255, 150, 40), width=10)
    d.polygon([(64, 170), (192, 170), (128, 270)], outline=(255, 60, 90), width=10)
    d.line([(128, 270), (128, 360)], fill=(255, 60, 90), width=10); d.line([(90, 360), (166, 360)], fill=(255, 60, 90), width=10)
    d.ellipse([150, 140, 180, 170], outline=(120, 255, 120), width=8)
    im = Image.blend(im, im.filter(ImageFilter.GaussianBlur(6)), 0.35)
    p = os.path.join(TEXD, "neon_blank.png"); im.save(p); return p

def build_bar_ext(interior_img=None, name="BAR_EXT", lit=1.0, x=0.0):
    objs = import_any(os.path.join(ASSETS, "buildings/building_interior_effect/source/maya2sketchfab.fbx"))
    root = group(objs, name)
    root.scale = (BAR_SCALE,) * 3
    bpy.context.view_layer.update()
    ms = [o for o in objs if o.type == 'MESH']
    plate = [o for o in ms if o.name.startswith("pCube3")][0]
    lo, hi = bounds([plate])
    root.location = (x, 0, -hi[2])
    bpy.context.view_layer.update()
    # the "person behind blinds" photo plane -> remove; neon OPEN sign -> text-free neon
    for o in ms:
        mname = o.material_slots[0].material.name if o.material_slots else ""
        if mname.startswith("lambert8"): o.hide_render = True; o.hide_viewport = True
    mats = {s_.material for o in ms for s_ in o.material_slots if s_.material}
    for m in mats:
        if not m.use_nodes: continue
        nt = m.node_tree; p = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED']
        if not p: continue
        p = p[0]
        tex = [n for n in nt.nodes if n.type == 'TEX_IMAGE']
        if m.name.startswith("lambert9") and tex:
            tex[0].image = bpy.data.images.load(neon_frame_image())
            nt.links.new(tex[0].outputs[0], p.inputs["Emission Color"]); p.inputs["Emission Strength"].default_value = 6 * lit
        if m.name.startswith("lambert10") and tex:   # ground-floor shop interior = the bar
            if interior_img: tex[0].image = bpy.data.images.load(interior_img)
            nt.links.new(tex[0].outputs[0], p.inputs["Emission Color"]); p.inputs["Emission Strength"].default_value = 1.6 * lit
        if m.name.startswith(("blinn1", "lambert6")) and tex:   # upper floors: some lit windows, dim
            nt.links.new(tex[0].outputs[0], p.inputs["Emission Color"]); p.inputs["Emission Strength"].default_value = 0.25 * (0.6 + 0.4 * lit)
        p.inputs["Specular IOR Level"].default_value = 0.3 if "Specular IOR Level" in p.inputs else 0.5
    return root, ms

def roof_z_at(x, y, objs):
    dg = bpy.context.evaluated_depsgraph_get()
    hit, loc, n, i, o, m = bpy.context.scene.ray_cast(dg, Vector((x, y, 60)), Vector((0, 0, -1)))
    return loc.z if hit else None

# ---------------- chimney ----------------
def _prism(bm, lo, hi):
    lo, hi = Vector(lo), Vector(hi); c = (lo + hi) / 2; s = hi - lo
    r = bmesh.ops.create_cube(bm, size=1.0)
    for v in r["verts"]: v.co = Vector((v.co.x * s.x, v.co.y * s.y, v.co.z * s.z)) + c
    return r

def _boolean(target, cutter, op):
    m = target.modifiers.new("b", 'BOOLEAN'); m.operation = op; m.object = cutter; m.solver = 'EXACT'
    bpy.context.view_layer.objects.active = target
    with bpy.context.temp_override(object=target, active_object=target):
        bpy.ops.object.modifier_apply(modifier=m.name)
    bpy.data.objects.remove(cutter, do_unlink=True)

def chimney_path(top_z):
    x, y, a, t = CH["x"], CH["y"], CH["a"], CH["t"]
    zb = CH["bend_z"]; run = CH["run"]
    return dict(top=Vector((x, y, top_z)), bend=Vector((x, y, zb)), bend2=Vector((x + run, y, zb)), bottom=Vector((x + run, y, CH["bottom_z"])))

def brick_mats():
    def soot(nt):
        g = nt.nodes.new("ShaderNodeAttribute"); g.attribute_name = "soot"; return g.outputs["Fac"]
    br = pbr_tex("Brick", "red_brick_03", scale=1.0, dark=soot, rough_mult=1.05)
    return br

def build_chimney(top_z, cut=False, name="Chimney", lower=True, c=None, zmin=None):
    """Hollow square brick chimney (inner 45 cm) with a 90-degree bend halfway down.
    cut=True removes the -Y wall for the X-ray cutaway."""
    P = chimney_path(top_z); a, t = CH["a"], CH["t"]; A = a + t
    bm = bmesh.new()
    if zmin is not None:
        lower = False
        _prism(bm, (P["top"].x - A, P["top"].y - A, zmin), (P["top"].x + A, P["top"].y + A, P["top"].z))
    else:
        _prism(bm, (P["top"].x - A, P["top"].y - A, P["bend"].z - A), (P["top"].x + A, P["top"].y + A, P["top"].z))
        _prism(bm, (P["bend"].x - A, P["bend"].y - A, P["bend"].z - A), (P["bend2"].x + A, P["bend2"].y + A, P["bend"].z + A))
    if lower: _prism(bm, (P["bend2"].x - A, P["bend2"].y - A, P["bottom"].z), (P["bend2"].x + A, P["bend2"].y + A, P["bend2"].z + A))
    outer = mesh_obj(name, bm, [], c)
    # merge overlapping prisms
    bm2 = bmesh.new(); _prism(bm2, (0, 0, 0), (0.001, 0.001, 0.001)); dummy = mesh_obj("dummy", bm2)
    m = outer.modifiers.new("u", 'BOOLEAN'); m.operation = 'UNION'; m.solver = 'EXACT'; m.use_self = True; m.object = dummy
    with bpy.context.temp_override(object=outer, active_object=outer): bpy.ops.object.modifier_apply(modifier="u")
    bpy.data.objects.remove(dummy, do_unlink=True)
    bm = bmesh.new()
    _prism(bm, (P["top"].x - a, P["top"].y - a, P["bend"].z - a), (P["top"].x + a, P["top"].y + a, P["top"].z + 0.5))
    _prism(bm, (P["bend"].x - a, P["bend"].y - a, P["bend"].z - a), (P["bend2"].x + a, P["bend2"].y + a, P["bend"].z + a))
    if lower: _prism(bm, (P["bend2"].x - a, P["bend2"].y - a, P["bottom"].z - 0.5), (P["bend2"].x + a, P["bend2"].y + a, P["bend2"].z + a))
    inner = mesh_obj("inner", bm); _boolean(outer, inner, 'DIFFERENCE')
    if cut:
        bm = bmesh.new(); _prism(bm, (P["top"].x - 3, P["top"].y - 3, -5), (P["top"].x + 4, P["top"].y - a + 0.002, P["top"].z + 3))
        _boolean(outer, mesh_obj("cut", bm), 'DIFFERENCE')
    # soot attribute: inside faces dark, fading up near the top
    me = outer.data
    at = me.attributes.new("soot", 'FLOAT', 'POINT')
    for v in me.vertices:
        p = v.co
        d_up = min(abs(p.x - P["top"].x), abs(p.y - P["top"].y))
        inside = (abs(p.x - P["top"].x) < a + 0.01 and abs(p.y - P["top"].y) < a + 0.01 and p.z > P["bend"].z - a - 0.01) or \
                 (abs(p.y - P["top"].y) < a + 0.01 and abs(p.z - P["bend"].z) < a + 0.01) or \
                 (abs(p.x - P["bend2"].x) < a + 0.01 and abs(p.y - P["bend2"].y) < a + 0.01 and p.z < P["bend"].z + a)
        depth = max(0.0, min(1.0, (P["top"].z - p.z) / 1.2))
        at.data[v.index].value = (0.55 + 0.4 * depth) if inside else 0.0
    me.materials.append(brick_mats())
    b = outer.modifiers.new("bev", 'BEVEL'); b.width = 0.012; b.segments = 2; b.limit_method = 'ANGLE'
    # brick crown (slightly wider capstone course) + concrete cap slab
    conc = pbr_tex("CrownConcrete", "concrete_floor_worn_001", scale=2.0, tint=(0.75, 0.74, 0.72))
    crown_parts = []
    for side in range(4):
        L = 2 * A + 0.08; w = t + 0.04
        dx, dy = [(0, -(A - t / 2)), (0, A - t / 2), (-(A - t / 2), 0), (A - t / 2, 0)][side]
        size = (L, w, 0.07) if side < 2 else (w, L - 2 * w, 0.07)
        crown_parts.append(box(f"{name}_crown{side}", size, (P["top"].x + dx * 1.0 + (0 if side < 2 else (0.02 if dx > 0 else -0.02)), P["top"].y + dy + (0.02 if dy > 0 else (-0.02 if dy < 0 else 0)), P["top"].z + 0.035), conc, bevel=0.01, c=c))
    if cut:
        for o in crown_parts[:1]: bpy.data.objects.remove(o, do_unlink=True)
        crown_parts = crown_parts[1:]
    return outer, crown_parts, P

def ghost_building(ms):
    """X-ray look for the cutaway shots: the building becomes a faint blue see-through shell."""
    g = bpy.data.materials.get("XRayGhost")
    if g is None:
        g = bpy.data.materials.new("XRayGhost"); g.use_nodes = True; nt = g.node_tree
        for n in list(nt.nodes): nt.nodes.remove(n)
        out = nt.nodes.new("ShaderNodeOutputMaterial"); tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        em = nt.nodes.new("ShaderNodeEmission"); em.inputs[0].default_value = (0.35, 0.6, 1.0, 1); em.inputs[1].default_value = 1.2
        lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs[0].default_value = 0.25
        mx = nt.nodes.new("ShaderNodeMixShader"); ramp = nt.nodes.new("ShaderNodeMath"); ramp.operation = 'MULTIPLY'; ramp.inputs[1].default_value = 0.16
        nt.links.new(lw.outputs["Facing"], ramp.inputs[0]); nt.links.new(ramp.outputs[0], mx.inputs[0])
        nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs[0])
    saved = {}
    for o in ms:   # interior-effect room boxes only add clutter in X-ray: hide them
        if o.name.startswith(("pCube", "pCylinder", "pPlane1", "pPlane4")) and not o.name.startswith("pCube3") or o.name.startswith("pCube3"):
            o.hide_render = True
        saved[o.name] = [s_.material for s_ in o.material_slots]
        for s_ in o.material_slots: s_.material = g
        o.visible_shadow = False
    return saved

def unghost(ms, saved):
    for o in ms:
        for s_, m in zip(o.material_slots, saved[o.name]): s_.material = m
        o.visible_shadow = True

def build_cap(P, opened=False, c=None):
    """Galvanised hinged rain cap on four legs; opened = flipped back on its rear hinge."""
    steel = mat("Galv", (0.62, 0.63, 0.64), 0.38, 1.0)
    A = CH["a"] + CH["t"]
    hinge = put(bpy.data.objects.new("CapHinge", None), c)
    hinge.location = P["top"] + Vector((0, A + 0.02, 0.07))
    legs = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            legs.append(cyl("CapLeg", 0.012, 0.32, P["top"] + Vector((sx * (A - 0.05), sy * (A - 0.05), 0.07 + 0.16)), steel, 10, c=c))
    # cap plate: shallow pyramid with a drip edge
    bm = bmesh.new(); s = A + 0.07
    v = [bm.verts.new((x, y, 0)) for x, y in ((-s, -s), (s, -s), (s, s), (-s, s))]
    top = bm.verts.new((0, 0, 0.13))
    for i in range(4): bm.faces.new((v[i], v[(i + 1) % 4], top))
    lo = [bm.verts.new((x, y, -0.05)) for x, y in ((-s, -s), (s, -s), (s, s), (-s, s))]
    for i in range(4): bm.faces.new((v[i], lo[i], lo[(i + 1) % 4], v[(i + 1) % 4]))
    plate = mesh_obj("CapPlate", bm, [steel], c)
    sol = plate.modifiers.new("sol", 'SOLIDIFY'); sol.thickness = 0.008
    plate.parent = hinge; plate.location = (0, -(A + 0.02), 0.32 + 0.05)
    bpy.context.view_layer.update()
    for L_ in legs:   # legs are welded to the plate: they swing with it
        L_.parent = hinge; L_.matrix_parent_inverse = hinge.matrix_world.inverted()
    if opened:   # lifted off and set down on the roof beside the stack, legs on the roof
        hinge.location = hinge.location + Vector((1.05, 0.35, -(P["top"].z - CH["above"]) - 0.07 + 0.0 + (P["top"].z - CH["above"]) - (P["top"].z) + CH["above"] - 0.0))
        hinge.location.z = P["top"].z - CH["above"] - 0.07 + 0.0
        hinge.rotation_euler = (0, 0, math.radians(20))
    return hinge, plate, legs

# ---------------- street + lights ----------------
def string_lights(p0, p1, sag, n, name, c=None, colors=None, strength=40.0):
    """Catenary wire with small glass bulbs (warm)."""
    p0, p1 = Vector(p0), Vector(p1)
    wire_m = mat("Wire", (0.02, 0.025, 0.02), 0.6)
    pts = []
    for i in range(n * 4 + 1):
        u = i / (n * 4); p = p0.lerp(p1, u); p.z -= sag * 4 * u * (1 - u); pts.append(p)
    cu = bpy.data.curves.new(name + "_w", 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.004
    sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts): sp.points[i].co = (*p, 1)
    w = put(bpy.data.objects.new(name + "_wire", cu), c); w.data.materials.append(wire_m)
    bulbs = []
    colors = colors or [(1.0, 0.72, 0.38)]
    mats = [emit_mat(f"Bulb{i}", col, strength) for i, col in enumerate(colors)]
    for i in range(n):
        u = (i + 0.5) / n; p = p0.lerp(p1, u); p.z -= sag * 4 * u * (1 - u)
        b = cyl(f"{name}_b{i}", 0.017, 0.045, p + Vector((0, 0, -0.03)), mats[i % len(mats)], 10, r2=0.009, c=c)
        bulbs.append(b)
    return w, bulbs

def build_street(c=None):
    asph = pbr_tex("Asphalt", "asphalt_02", scale=0.25, rough_mult=0.95)
    conc = pbr_tex("Sidewalk", "concrete_floor_worn_001", scale=0.35, tint=(0.8, 0.8, 0.8))
    road = box("Road", (240, 9.6, 0.2), (0, -7.65, -0.25), asph, c=c)
    walk = box("SidewalkExt", (240, 2.6, 0.2), (0, -1.45, -0.1), conc, bevel=0.03, c=c)
    back = box("Lots", (300, 300, 0.2), (0, 0, -0.32), conc, c=c)
    curb = box("Curb", (240, 0.18, 0.2), (0, -2.84, -0.1), mat("CurbC", (0.55, 0.55, 0.53), 0.8), bevel=0.02, c=c)
    return [road, walk, back, curb]

def street_lamp(x, y, c=None, face=1):
    pole_m = mat("LampPole", (0.12, 0.13, 0.14), 0.45, 0.8)
    pole = cyl("LampPole", 0.07, 6.5, (x, y, 3.25), pole_m, 16, r2=0.05, c=c)
    arm = cyl("LampArm", 0.035, 1.6, (x, y + face * 0.75, 6.4), pole_m, 12, rot=(math.radians(90), 0, 0), c=c)
    head = box("LampHead", (0.35, 0.6, 0.12), (x, y + face * 1.55, 6.35), pole_m, bevel=0.04, c=c)
    lens = box("LampLens", (0.28, 0.5, 0.02), (x, y + face * 1.55, 6.28), emit_mat("LampLens", (1.0, 0.75, 0.45), 25), c=c)
    bpy.ops.object.light_add(type='SPOT', location=(x, y + face * 1.55, 6.2)); L = bpy.context.object
    L.data.energy = 900; L.data.spot_size = math.radians(120); L.data.color = (1.0, 0.72, 0.42); L.data.shadow_soft_size = 0.3
    if c: c.objects.link(L); bpy.context.scene.collection.objects.unlink(L)
    return [pole, arm, head, lens, L]

def world_night(strength=0.35):
    w = bpy.data.worlds.new("Night"); bpy.context.scene.world = w; w.use_nodes = True; nt = w.node_tree
    bg = nt.nodes["Background"]; env = nt.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(os.path.join(PH, "kloppenheim_02_puresky_2k.hdr"))
    mp = nt.nodes.new("ShaderNodeMapping"); tc = nt.nodes.new("ShaderNodeTexCoord")
    nt.links.new(tc.outputs["Generated"], mp.inputs[0]); nt.links.new(mp.outputs[0], env.inputs[0])
    mp.inputs["Rotation"].default_value[2] = math.radians(140)
    tint = nt.nodes.new("ShaderNodeMix"); tint.data_type = 'RGBA'; tint.blend_type = 'MULTIPLY'; tint.inputs[0].default_value = 1
    nt.links.new(env.outputs[0], tint.inputs[6]); tint.inputs[7].default_value = (0.55, 0.7, 1.0, 1)
    nt.links.new(tint.outputs[2], bg.inputs[0]); bg.inputs[1].default_value = strength
    # moon: cool key light
    bpy.ops.object.light_add(type='SUN', rotation=(math.radians(52), 0, math.radians(-35)))
    moon = bpy.context.object; moon.name = "Moon"; moon.data.energy = 0.55; moon.data.color = (0.62, 0.74, 1.0); moon.data.angle = math.radians(1.5)
    return w, moon

def build_neighbors(src_root, c=None):
    """Two more copies of the building model left and right, slightly different light."""
    out = []
    for i, dx in enumerate((-14.5, 14.5)):
        e = put(bpy.data.objects.new(f"Neighbor{i}", None), c); e.instance_type = 'COLLECTION'
        out.append(e)
    return out

def bar_sign_image():
    """Hanging bar sign: dark wood board, gold beer-mug + holly shape, no text."""
    from PIL import Image, ImageDraw, ImageFilter
    W, H = 512, 360; im = Image.new("RGB", (W, H), (46, 26, 14)); d = ImageDraw.Draw(im)
    import random as R; r = R.Random(2)
    for y in range(0, H, 6): d.line([(0, y + r.randint(-1, 1)), (W, y)], fill=(54 + r.randint(-6, 6), 31, 17), width=2)
    d.rounded_rectangle([14, 14, W - 14, H - 14], 26, outline=(200, 150, 60), width=8)
    gold = (226, 172, 70)
    d.rounded_rectangle([190, 110, 310, 270], 14, outline=gold, width=10)                  # mug
    d.arc([280, 140, 360, 230], -90, 90, fill=gold, width=10)                             # handle
    for x in range(200, 300, 22): d.ellipse([x, 86, x + 34, 122], fill=(240, 232, 210))   # foam
    for cx, cy in ((110, 180), (400, 180)):                                                # holly
        d.ellipse([cx - 40, cy - 16, cx, cy + 16], fill=(40, 120, 50)); d.ellipse([cx, cy - 16, cx + 40, cy + 16], fill=(40, 120, 50))
        d.ellipse([cx - 9, cy - 9, cx + 9, cy + 9], fill=(190, 30, 30))
    p = os.path.join(TEXD, "bar_sign.png"); im.save(p); return p

def build_bar_dressing(c=None):
    """Christmas string lights on the roof edge + over the shop front, hanging blade sign."""
    parts = []
    warm = [(1.0, 0.70, 0.35), (1.0, 0.25, 0.18), (1.0, 0.70, 0.35), (0.35, 1.0, 0.35)]
    # roof edge (front cornice) - three swags
    for i, (x0, x1) in enumerate(((-6.0, -2.0), (-2.0, 2.0), (2.0, 6.0))):
        parts += [string_lights((x0, -0.42, 12.26), (x1, -0.42, 12.26), 0.22, 22, f"RoofLights{i}", c, warm, 30)[0]]
    for i, (x0, x1) in enumerate(((-6.0, -2.0), (-2.0, 2.0), (2.0, 6.0))):
        parts += [string_lights((x0, -0.12, 4.6), (x1, -0.12, 4.6), 0.2, 18, f"ShopLights{i}", c, warm, 35)[0]]
    # blade sign on a wrought bracket
    iron = mat("SignIron", (0.04, 0.04, 0.045), 0.5, 0.8)
    br = cyl("SignBracket", 0.018, 1.25, (-5.5, -0.62, 4.95), iron, 10, rot=(math.radians(90), 0, 0), c=c)
    sm = bpy.data.materials.new("BarSign"); sm.use_nodes = True; nt = sm.node_tree; p = nt.nodes["Principled BSDF"]
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(bar_sign_image())
    nt.links.new(t.outputs[0], p.inputs["Base Color"]); nt.links.new(t.outputs[0], p.inputs["Emission Color"]); p.inputs["Emission Strength"].default_value = 0.35
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=(0.04, 0.9, 0.64), verts=bm.verts)
    uv = bm.loops.layers.uv.new()
    for f in bm.faces:
        for l in f.loops: l[uv].uv = (l.vert.co.y / 0.9 + 0.5 if f.normal.x > 0 else 0.5 - l.vert.co.y / 0.9, l.vert.co.z / 0.64 + 0.5)
    board = mesh_obj("BarSignBoard", bm, [sm], c); board.location = (-5.5, -0.8, 4.5)
    bv = board.modifiers.new("bev", 'BEVEL'); bv.width = 0.01; bv.segments = 2
    for dy in (-0.35, 0.35):
        parts.append(cyl("SignChain", 0.005, 0.14, (-5.5, -0.8 + dy, 4.88), iron, 6, c=c))
    bpy.ops.object.light_add(type='SPOT', location=(-5.5, -2.2, 5.6)); L = bpy.context.object
    L.data.energy = 60; L.data.spot_size = math.radians(40); L.data.color = (1, 0.75, 0.45); L.rotation_euler = (math.radians(35), 0, 0)
    # warm light spilling out of the shop windows onto the sidewalk
    for x in (-4.5, 0.0, 4.5):
        bpy.ops.object.light_add(type='AREA', location=(x, 0.6, 2.2)); A = bpy.context.object
        A.data.energy = 260; A.data.size = 3.5; A.data.size_y = 2.6; A.data.shape = 'RECTANGLE'; A.data.color = (1.0, 0.68, 0.40)
        A.rotation_euler = (math.radians(90), 0, 0)
    parts += [br, board, L]
    return parts
