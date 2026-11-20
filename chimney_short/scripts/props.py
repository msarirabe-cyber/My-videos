"""Small props built in code - real shapes, bevels, real-world sizes."""
import bpy, bmesh, math, os, random
import numpy as np
from mathutils import Vector, Matrix
from lib import *

def aluminium():
    return mat("Aluminium", (0.75, 0.76, 0.78), 0.32, 1.0)

def ladder(base, top, width=0.46, spacing=0.30, name="Ladder", c=None):
    """Aluminium extension ladder from base (x,y,z feet) to top (x,y,z of rail tops):
    C-channel rails, round D-rungs with swaged ends, rubber feet."""
    base, top = Vector(base), Vector(top); axis = (top - base); L = axis.length; up = axis.normalized()
    al = aluminium(); rub = mat("Rubber", (0.03, 0.03, 0.03), 0.9)
    side = up.cross(Vector((0, 0, 1))).normalized() if abs(up.z) < 0.999 else Vector((1, 0, 0))
    if side.length < 0.5: side = Vector((1, 0, 0))
    rot = Matrix((side, up.cross(side).normalized() * -1, up)).transposed().to_4x4()
    root = put(bpy.data.objects.new(name, None), c); root.matrix_world = Matrix.Translation(base) @ rot
    parts = []
    for sgn in (-1, 1):   # C-channel rail: web + two flanges
        x = sgn * (width / 2 + 0.012)
        web = box(f"{name}_web{sgn}", (0.004, 0.075, L), (x, 0, L / 2), al, bevel=0.0015, c=c)
        for fy in (-1, 1):
            fl = box(f"{name}_fl{sgn}{fy}", (0.028, 0.004, L), (x - sgn * 0.012, fy * 0.036, L / 2), al, bevel=0.0012, c=c)
            fl.parent = root; parts.append(fl)
        web.parent = root; parts.append(web)
        foot = box(f"{name}_foot{sgn}", (0.05, 0.095, 0.05), (x - sgn * 0.008, 0, 0.025), rub, bevel=0.01, c=c)
        foot.parent = root; parts.append(foot)
        cap = box(f"{name}_cap{sgn}", (0.035, 0.08, 0.03), (x - sgn * 0.008, 0, L - 0.015), rub, bevel=0.008, c=c)
        cap.parent = root; parts.append(cap)
    n = int((L - 0.2) / spacing)
    for i in range(n):
        z = 0.25 + i * spacing
        r = cyl(f"{name}_rung{i}", 0.016, width + 0.02, (0, 0, z), al, 16, rot=(0, math.radians(90), 0), c=c)
        r.scale = (1, 1.15, 1)   # D-rung profile
        r.parent = root; parts.append(r)
        # serrated tread: a few ridges
    root.matrix_world = Matrix.Translation(base) @ rot
    return root, parts

def smartphone(name="Phone", screen_on=True, c=None):
    """6.3 in phone: rounded slab, glass screen with a text-free glowing UI, camera bump."""
    body_m = mat(name + "_Body", (0.06, 0.06, 0.07), 0.3, 0.6)
    W, H, D = 0.072, 0.152, 0.008
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=(W, D, H), verts=bm.verts)
    body = mesh_obj(name, bm, [body_m], c)
    b = body.modifiers.new("bev", 'BEVEL'); b.width = 0.007; b.segments = 6; b.limit_method = 'ANGLE'
    smooth_shade(body, 50)
    img = phone_screen_image(name)
    sm = bpy.data.materials.new(name + "_Screen"); sm.use_nodes = True; nt = sm.node_tree; p = nt.nodes["Principled BSDF"]
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(img)
    nt.links.new(t.outputs[0], p.inputs["Base Color"]); nt.links.new(t.outputs[0], p.inputs["Emission Color"])
    p.inputs["Emission Strength"].default_value = 2.5 if screen_on else 0.0; p.inputs["Roughness"].default_value = 0.08
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5)
    for v in bm.verts: v.co = Vector((v.co.x * (W - 0.006), 0, v.co.y * (H - 0.008)))
    uv = bm.loops.layers.uv.new()
    for f in bm.faces:
        for l in f.loops: l[uv].uv = (l.vert.co.x / (W - 0.006) + 0.5, l.vert.co.z / (H - 0.008) + 0.5)
    scr = mesh_obj(name + "_scr", bm, [sm], c); scr.location = (0, -D / 2 - 0.0004, 0); scr.parent = body
    scr.rotation_euler = (0, 0, 0)
    cam_m = mat(name + "_lens", (0.01, 0.01, 0.01), 0.1)
    bump = box(name + "_cambump", (0.028, 0.002, 0.028), (-0.016, D / 2 + 0.001, H / 2 - 0.022), body_m, bevel=0.004, c=c); bump.parent = body
    for i, (dx, dz) in enumerate(((-0.006, 0.006), (-0.006, -0.006), (0.006, 0.0))):
        l = cyl(name + f"_lens{i}", 0.0042, 0.003, (-0.016 + dx, D / 2 + 0.0025, H / 2 - 0.022 + dz), cam_m, 16, rot=(math.radians(90), 0, 0), c=c); l.parent = body
    body["screen_mat"] = sm.name
    return body

def phone_screen_image(name, kind="call"):
    from PIL import Image, ImageDraw, ImageFilter
    W, H = 360, 760; im = Image.new("RGB", (W, H), (10, 14, 30)); d = ImageDraw.Draw(im)
    for y in range(H):
        k = y / H; d.line([(0, y), (W, y)], fill=(int(14 + 30 * k), int(24 + 26 * k), int(60 + 40 * k)))
    if kind == "call":     # keypad dots, no numbers
        for r in range(4):
            for cc in range(3):
                x, y = 70 + cc * 110, 300 + r * 95
                d.ellipse([x - 38, y - 38, x + 38, y + 38], fill=(60, 70, 100))
        d.ellipse([W / 2 - 40, 690 - 40, W / 2 + 40, 690 + 40], fill=(40, 190, 90))
    path = os.path.join(TEXD, f"screen_{name}_{kind}.png"); im.save(path); return path

def feed_screen_image(name, rows=7, photo=None):
    """Social/video feed with no readable text: thumbnail blocks + grey bars."""
    from PIL import Image, ImageDraw
    W, H = 360, 760; im = Image.new("RGB", (W, H), (245, 245, 247)); d = ImageDraw.Draw(im)
    rnd = random.Random(5)
    for r in range(rows):
        y = 20 + r * 112
        col = tuple(rnd.randint(40, 200) for _ in range(3))
        d.rounded_rectangle([14, y, 150, y + 90], 10, fill=col)
        d.rounded_rectangle([162, y + 10, 330, y + 24], 6, fill=(170, 170, 175))
        d.rounded_rectangle([162, y + 36, 290, y + 48], 6, fill=(205, 205, 210))
    path = os.path.join(TEXD, f"screen_{name}_feed.png"); im.save(path); return path

def santa_hat(name="SantaHat", c=None):
    """Red felt Santa hat: curved, floppy cone, thick white fur band, pompom and a small brass bell."""
    red = mat(name + "_Felt", (0.62, 0.03, 0.04), 0.9)
    fur_m = mat(name + "_Fur", (0.95, 0.95, 0.93), 0.95)
    # cone made of rings along a curved spine (droops to one side)
    bm = bmesh.new(); rings = []; segs = 24; n = 18
    for i in range(n + 1):
        t = i / n; r = 0.115 * (1 - t) ** 1.15 + 0.008
        spine = Vector((0.11 * t ** 2.2, 0.03 * t ** 2, 0.20 * math.sin(t * math.pi * 0.62)))
        ring = [bm.verts.new(spine + Vector((math.cos(a) * r, math.sin(a) * r * 1.08, 0))) for a in [2 * math.pi * k / segs for k in range(segs)]]
        rings.append(ring)
    for i in range(n):
        for k in range(segs):
            bm.faces.new((rings[i][k], rings[i][(k + 1) % segs], rings[i + 1][(k + 1) % segs], rings[i + 1][k]))
    cone = mesh_obj(name, bm, [red], c); smooth_shade(cone, 80)
    sub = cone.modifiers.new("sub", 'SUBSURF'); sub.levels = 1; sub.render_levels = 2
    nz = cone.modifiers.new("solid", 'SOLIDIFY'); nz.thickness = 0.006
    tex = bpy.data.textures.new(name + "_wr", 'CLOUDS'); tex.noise_scale = 0.03
    dsp = cone.modifiers.new("felt", 'DISPLACE'); dsp.texture = tex; dsp.strength = 0.004
    # fur band: thick torus with fluffy displacement
    bpy.ops.mesh.primitive_torus_add(major_radius=0.118, minor_radius=0.032, major_segments=48, minor_segments=16, location=(0, 0, 0))
    band = bpy.context.object; band.name = name + "_band"; band.scale = (1.0, 1.08, 0.9); band.data.materials.append(fur_m)
    ft = bpy.data.textures.new(name + "_fur", 'CLOUDS'); ft.noise_scale = 0.012
    d2 = band.modifiers.new("fluff", 'DISPLACE'); d2.texture = ft; d2.strength = 0.008; smooth_shade(band)
    tip = Vector((0.11, 0.03, 0.20 * math.sin(math.pi * 0.62)))
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.034, location=tip + Vector((0.01, 0, -0.025)))
    pom = bpy.context.object; pom.name = name + "_pom"; pom.data.materials.append(fur_m)
    d3 = pom.modifiers.new("fluff", 'DISPLACE'); d3.texture = ft; d3.strength = 0.01; smooth_shade(pom)
    brass = mat(name + "_Brass", (0.85, 0.65, 0.25), 0.25, 1.0)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.012, location=tip + Vector((0.012, 0, -0.064)))
    bell = bpy.context.object; bell.name = name + "_bell"; bell.data.materials.append(brass); smooth_shade(bell)
    for o in (band, pom, bell):
        if c: c.objects.link(o); bpy.context.scene.collection.objects.unlink(o)
        o.parent = cone; o.matrix_parent_inverse = Matrix()
    return cone

def handcuffs(name="Cuffs", c=None):
    """Two steel cuffs (rings with a ratchet arm) joined by a short chain."""
    steel = mat(name + "_Steel", (0.78, 0.78, 0.8), 0.22, 1.0)
    root = put(bpy.data.objects.new(name, None), c); parts = []
    for i, x in enumerate((-0.045, 0.045)):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.036, minor_radius=0.0055, major_segments=40, minor_segments=10, location=(x, 0, 0), rotation=(math.radians(90), 0, 0))
        r = bpy.context.object; r.name = f"{name}_ring{i}"; r.scale = (1.0, 1.0, 1.0); r.data.materials.append(steel); smooth_shade(r)
        lock = box(f"{name}_lock{i}", (0.022, 0.012, 0.03), (x + (0.03 if x > 0 else -0.03) * 0, 0, 0.04), steel, bevel=0.003, c=c)
        for o in (r, lock): o.parent = root; parts.append(o)
        if c: c.objects.link(r); bpy.context.scene.collection.objects.unlink(r)
    for k in range(3):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.007, minor_radius=0.002, location=(-0.012 + k * 0.012, 0, 0.055), rotation=(0, math.radians(90 * (k % 2)), 0))
        l = bpy.context.object; l.name = f"{name}_link{k}"; l.data.materials.append(steel); l.parent = root; parts.append(l)
    return root, parts

def loose_brick(name, c=None):
    """One real brick (21.5 x 10.2 x 6.5 cm) with chipped bevels and a little mortar on it."""
    from sets import brick_mats
    m = bpy.data.materials.get("LooseBrickClay")
    if m is None:
        m = bpy.data.materials.new("LooseBrickClay"); m.use_nodes = True; nt = m.node_tree; p = nt.nodes["Principled BSDF"]
        nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 40; nz.inputs["Detail"].default_value = 10
        ramp = nt.nodes.new("ShaderNodeValToRGB"); ramp.color_ramp.elements[0].color = (*lin((0.42, 0.17, 0.11)), 1); ramp.color_ramp.elements[1].color = (*lin((0.62, 0.29, 0.19)), 1)
        nt.links.new(nz.outputs["Fac"], ramp.inputs[0]); nt.links.new(ramp.outputs[0], p.inputs["Base Color"])
        bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.35; nz2 = nt.nodes.new("ShaderNodeTexNoise"); nz2.inputs["Scale"].default_value = 160
        nt.links.new(nz2.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs[0], p.inputs["Normal"]); p.inputs["Roughness"].default_value = 0.9
    b = box(name, (0.215, 0.102, 0.065), (0, 0, 0), m, bevel=0.006, c=c, seg=3)
    tex = bpy.data.textures.new(name + "_chip", 'VORONOI'); tex.noise_scale = 0.04
    sub = b.modifiers.new("sub", 'SUBSURF'); sub.levels = 2; sub.render_levels = 2; sub.subdivision_type = 'SIMPLE'
    d = b.modifiers.new("chip", 'DISPLACE'); d.texture = tex; d.strength = 0.003
    return b

def snow(area_center, size, top_z, bottom_z, count=900, c=None, seed=3):
    """Falling snow: small flakes as an instanced particle-like set (keyframed via a Wave of z offsets in film)."""
    flake_m = emit_mat("Snow", (0.95, 0.97, 1.0), 0.6)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.012); f = bpy.context.object; f.name = "Flake"
    f.data.materials.append(flake_m); f.hide_render = True; f.hide_viewport = True
    rnd = random.Random(seed); flakes = []
    for i in range(count):
        o = bpy.data.objects.new(f"flake{i}", f.data); put(o, c)
        o.location = (area_center[0] + rnd.uniform(-size[0], size[0]) / 2, area_center[1] + rnd.uniform(-size[1], size[1]) / 2, rnd.uniform(bottom_z, top_z))
        s = rnd.uniform(0.5, 1.4); o.scale = (s, s, s); o["fall"] = rnd.uniform(0.5, 0.9); o["sway"] = rnd.uniform(0, 6.28)
        flakes.append(o)
    return flakes
