"""Code-built props (real-world sizes, bevelled, real materials).
No text/numbers anywhere: banknotes, certificate and paddle are pattern-only."""
import bpy, bmesh, math, os, numpy as np
from mathutils import Vector, Matrix
from sets import pbr, move_to

TEXDIR = '/home/user/My-videos/invisible_short/props_tex/'


def _obj(me, name, c, loc=(0, 0, 0), mat=None):
    o = bpy.data.objects.new(name, me); c.objects.link(o); o.location = loc
    if mat: o.data.materials.append(mat)
    return o


def rounded_box(name, size, bevel, c, loc=(0, 0, 0), mat=None, segs=3):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = _obj(me, name, c, loc, mat)
    if bevel > 0:
        b = o.modifiers.new('bev', 'BEVEL'); b.width = bevel; b.segments = segs; b.limit_method = 'ANGLE'
    for p in o.data.polygons: p.use_smooth = True
    o.modifiers.new('wn', 'WEIGHTED_NORMAL')
    return o


def lathe(name, profile, c, loc=(0, 0, 0), mat=None, segs=48):
    """profile = [(r, z), ...] bottom->top; revolve around Z."""
    bm = bmesh.new()
    rings = []
    for r, z in profile:
        ring = []
        for i in range(segs):
            a = 2 * math.pi * i / segs
            ring.append(bm.verts.new((r * math.cos(a), r * math.sin(a), z)))
        rings.append(ring)
    for a, b in zip(rings[:-1], rings[1:]):
        for i in range(segs):
            j = (i + 1) % segs
            bm.faces.new((a[i], a[j], b[j], b[i]))
    if profile[0][0] > 0: bm.faces.new(list(reversed(rings[0])))
    if profile[-1][0] > 0: bm.faces.new(rings[-1])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = _obj(me, name, c, loc, mat)
    for p in o.data.polygons: p.use_smooth = True
    return o


def img_mat(name, path, rough=0.6, sheen=0.0, alpha=False):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(path, check_existing=True)
    nt.links.new(t.outputs['Color'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = rough
    if sheen: b.inputs['Sheen Weight'].default_value = sheen
    return m


def wood_mat(name, base=(0.16, 0.07, 0.03), rough=0.35, scale=6.0):
    from sets import tex_mat
    if name == 'walnut':
        return tex_mat(name, 'rosewood_veneer1', 1.2, tint=(0.75, 0.6, 0.5), rough_mul=0.6, coat=0.5)
    return tex_mat(name, 'dark_wood', 3.0, tint=(1.0, 0.85, 0.7), rough_mul=0.7, coat=0.4)
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (scale, scale * 0.15, scale)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    w = nt.nodes.new('ShaderNodeTexWave'); w.wave_type = 'RINGS'; w.inputs['Scale'].default_value = 2.0
    w.inputs['Distortion'].default_value = 6.0; w.inputs['Detail'].default_value = 4
    nt.links.new(mp.outputs['Vector'], w.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = (*[x * 0.55 for x in base], 1); ramp.color_ramp.elements[1].color = (*base, 1)
    nt.links.new(w.outputs['Fac'], ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough; b.inputs['Coat Weight'].default_value = 0.4
    return m


# ------------------------------------------------------------- textures (PIL)
def make_textures():
    from PIL import Image, ImageDraw, ImageFilter
    os.makedirs(TEXDIR, exist_ok=True)
    rng = np.random.default_rng(7)
    # banknote: generic made-up design (teal/green guilloche, abstract oval, no text/numbers)
    W, H = 1024, 432
    im = Image.new('RGB', (W, H), (196, 214, 196)); d = ImageDraw.Draw(im)
    for k in range(0, 60):
        y0 = 30 + k * 6
        pts = [(x, y0 + 14 * math.sin(x / 37 + k * 0.4) + 6 * math.sin(x / 11)) for x in range(0, W, 4)]
        d.line(pts, fill=(120 + k, 160 + k // 2, 140), width=1)
    d.rectangle((12, 12, W - 12, H - 12), outline=(40, 90, 70), width=10)
    d.rectangle((30, 30, W - 30, H - 30), outline=(70, 120, 95), width=3)
    cx, cy = 300, H // 2
    for r in range(150, 20, -6):
        d.ellipse((cx - r * 0.8, cy - r, cx + r * 0.8, cy + r), outline=(50 + r // 3, 100 + r // 4, 80), width=2)
    d.ellipse((cx - 95, cy - 120, cx + 95, cy + 120), fill=(150, 180, 160))
    # abstract laurel / rosettes (no numbers)
    for (x, y) in ((W - 160, 110), (W - 160, H - 110)):
        for a in range(0, 360, 12):
            d.line((x, y, x + 60 * math.cos(math.radians(a)), y + 60 * math.sin(math.radians(a))), fill=(60, 110, 85), width=3)
        d.ellipse((x - 25, y - 25, x + 25, y + 25), fill=(80, 130, 100))
    d.rectangle((560, 150, 760, 282), fill=(170, 198, 176), outline=(60, 110, 85), width=4)
    im = im.filter(ImageFilter.SMOOTH)
    im.save(TEXDIR + 'banknote.png')
    # band around stacks
    Image.new('RGB', (64, 64), (200, 170, 90)).save(TEXDIR + 'band.png')
    # certificate: cream paper, gold double border, squiggle "text" lines (unreadable), no words
    W, H = 900, 1200
    im = Image.new('RGB', (W, H), (243, 234, 210)); d = ImageDraw.Draw(im)
    for i in range(6000):  # paper fibre
        x, y = rng.integers(0, W), rng.integers(0, H); g = int(rng.integers(225, 245))
        d.point((int(x), int(y)), fill=(g, g - 8, g - 30))
    gold = (176, 134, 52)
    d.rectangle((28, 28, W - 28, H - 28), outline=gold, width=14)
    d.rectangle((58, 58, W - 58, H - 58), outline=gold, width=4)
    for (x, y) in ((58, 58), (W - 58, 58), (58, H - 58), (W - 58, H - 58)):
        d.ellipse((x - 26, y - 26, x + 26, y + 26), outline=gold, width=5)
    # big decorative flourish at top (not letters)
    pts = [(x, 200 + 28 * math.sin((x - 150) / 45) * math.exp(-((x - 450) / 260) ** 2)) for x in range(150, 751, 3)]
    d.line(pts, fill=(60, 45, 30), width=7)
    pts = [(x, 240 - 18 * math.sin((x - 200) / 30) * math.exp(-((x - 450) / 200) ** 2)) for x in range(200, 701, 3)]
    d.line(pts, fill=(60, 45, 30), width=4)
    # squiggly lines
    for row in range(12):
        y = 360 + row * 44
        x = 140 + (30 if row % 4 == 0 else 0)
        end = W - 140 - (rng.integers(0, 160) if row % 4 == 3 else 0)
        while x < end:
            seg = int(rng.integers(30, 90))
            pts = [(xx, y + 6 * math.sin(xx / 4.0 + row) + 3 * math.sin(xx / 1.7)) for xx in range(x, min(end, x + seg), 2)]
            if len(pts) > 1: d.line(pts, fill=(70, 60, 50), width=3)
            x += seg + int(rng.integers(12, 22))
    # signature squiggles bottom
    for sx in (200, 610):
        pts = [(sx + t, 1000 + 18 * math.sin(t / 9) * math.cos(t / 23)) for t in range(0, 160, 2)]
        d.line(pts, fill=(30, 30, 70), width=4)
        d.line((sx - 20, 1040, sx + 180, 1040), fill=(90, 80, 60), width=2)
    im.save(TEXDIR + 'certificate.png')
    # tape measure blade: yellow with black tick marks (no numbers)
    W, H = 2048, 64
    im = Image.new('RGB', (W, H), (236, 196, 30)); d = ImageDraw.Draw(im)
    for i in range(0, W, 8):
        L = 30 if i % 80 == 0 else (20 if i % 40 == 0 else 10)
        d.line((i, 0, i, L), fill=(20, 20, 20), width=2)
    im.save(TEXDIR + 'tape.png')


# ------------------------------------------------------------- props
def pedestal(c, loc, w=0.55, h=1.05):
    m = pbr('pedestal_white', (0.86, 0.86, 0.84), 0.35, coat=0.15)
    parts = [rounded_box('ped_body', (w, w, h - 0.12), 0.006, c, (0, 0, (h - 0.12) / 2 + 0.06), m),
             rounded_box('ped_base', (w + 0.06, w + 0.06, 0.06), 0.008, c, (0, 0, 0.03), m),
             rounded_box('ped_cap', (w + 0.05, w + 0.05, 0.06), 0.008, c, (0, 0, h - 0.03), m)]
    root = bpy.data.objects.new('pedestal', None); c.objects.link(root)
    for p in parts: p.parent = root
    root.location = loc
    return root, h


def spotlight(c, target, src, energy=2500, cone_deg=16):
    """Real spot light + a visible stage fixture + a soft beam cone."""
    bpy.ops.object.light_add(type='SPOT', location=src)
    L = bpy.context.object; L.name = 'pedestal_spot'; move_to([L], c)
    L.data.energy = energy; L.data.spot_size = math.radians(cone_deg * 2); L.data.spot_blend = 0.35
    L.data.color = (1.0, 0.95, 0.85); L.data.shadow_soft_size = 0.08
    L.rotation_euler = (Vector(target) - Vector(src)).to_track_quat('-Z', 'Y').to_euler()
    # fixture: can + barn ring + yoke, black satin metal
    blk = pbr('fixture_black', (0.02, 0.02, 0.02), 0.35, 0.8)
    can = lathe('spot_can', [(0.0, -0.30), (0.12, -0.30), (0.13, -0.26), (0.13, 0.10), (0.15, 0.12), (0.15, 0.16), (0.0, 0.16)], c, mat=blk)
    lens = lathe('spot_lens', [(0.0, 0.0), (0.12, 0.0), (0.0, 0.012)], c, mat=bpy.data.materials.get('spot_lens_m') or pbr('spot_lens_m', (1, 0.97, 0.9), 0.05))
    em = lens.data.materials[0].node_tree.nodes['Principled BSDF']
    em.inputs['Emission Color'].default_value = (1, 0.95, 0.85, 1); em.inputs['Emission Strength'].default_value = 25
    lens.location = (0, 0, 0.165); lens.parent = can
    rod = lathe('spot_rod', [(0.012, 0.0), (0.012, 3.0)], c, mat=blk)
    fx = bpy.data.objects.new('spot_fixture', None); c.objects.link(fx)
    can.parent = fx
    fx.location = src
    # can's +Z points to target
    fx.rotation_euler = (Vector(target) - Vector(src)).to_track_quat('Z', 'Y').to_euler()
    rod.location = Vector(src) + Vector((0, 0, 0.12))
    # beam: open cone, emission fading along its length (no volume = fast)
    length = (Vector(target) - Vector(src)).length
    r1 = math.tan(math.radians(cone_deg)) * length
    beam = lathe('spot_beam', [(0.11, 0.0), (r1, length)], c, segs=64)
    bm_ = bpy.data.materials.new('beam'); bm_.use_nodes = True; bm_.blend_method = 'BLEND'
    nt = bm_.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); add = nt.nodes.new('ShaderNodeAddShader')
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); emn = nt.nodes.new('ShaderNodeEmission')
    emn.inputs['Color'].default_value = (1.0, 0.96, 0.88, 1)
    geo = nt.nodes.new('ShaderNodeNewGeometry'); lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.35
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Object'], sep.inputs['Vector'])
    fade = nt.nodes.new('ShaderNodeMapRange'); fade.inputs['From Min'].default_value = 0; fade.inputs['From Max'].default_value = length
    fade.inputs['To Min'].default_value = 0.35; fade.inputs['To Max'].default_value = 0.12
    nt.links.new(sep.outputs['Z'], fade.inputs['Value'])
    edge = nt.nodes.new('ShaderNodeMath'); edge.operation = 'SUBTRACT'; edge.inputs[0].default_value = 1.0
    nt.links.new(lw.outputs['Facing'], edge.inputs[1])
    mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'
    nt.links.new(edge.outputs[0], mul.inputs[0]); nt.links.new(fade.outputs['Result'], mul.inputs[1])
    nt.links.new(mul.outputs[0], emn.inputs['Strength'])
    nt.links.new(tr.outputs[0], add.inputs[0]); nt.links.new(emn.outputs[0], add.inputs[1])
    nt.links.new(add.outputs[0], out.inputs['Surface'])
    beam.data.materials.append(bm_)
    beam.visible_shadow = False; beam.visible_diffuse = False; beam.visible_glossy = False
    beam.location = src
    beam.rotation_euler = (Vector(target) - Vector(src)).to_track_quat('Z', 'Y').to_euler()
    return L, fx, beam


def lectern(c, loc, rot_z=0.0):
    """Auctioneer's rostrum: walnut lectern with slanted top + small shelf."""
    wd = wood_mat('walnut', (0.20, 0.09, 0.04))
    root = bpy.data.objects.new('lectern', None); c.objects.link(root)
    body = rounded_box('lect_body', (0.62, 0.45, 1.0), 0.012, c, (0, 0, 0.5), wd)
    # taper the front: move top front verts back a little
    for v in body.data.vertices:
        if v.co.z > 0 and v.co.y < 0: v.co.y += 0.05
    top = rounded_box('lect_top', (0.72, 0.52, 0.04), 0.01, c, (0, 0.02, 1.08), wd)
    top.rotation_euler = (math.radians(-12), 0, 0)
    base = rounded_box('lect_base', (0.70, 0.52, 0.06), 0.01, c, (0, 0, 0.03), wd)
    trim = pbr('brass', (0.8, 0.62, 0.3), 0.25, 1.0)
    strip = rounded_box('lect_trim', (0.64, 0.005, 0.03), 0.002, c, (0, -0.228, 0.88), trim)
    for p in (body, top, base, strip): p.parent = root
    root.location = loc; root.rotation_euler = (0, 0, rot_z)
    return root, 1.10


def gavel(c, loc=(0, 0, 0), rot_z=0.0):
    wd = wood_mat('gavel_wood', (0.22, 0.10, 0.04), 0.3, 12)
    brass = bpy.data.materials.get('brass') or pbr('brass', (0.8, 0.62, 0.3), 0.25, 1.0)
    root = bpy.data.objects.new('gavel', None); c.objects.link(root)
    head = lathe('gavel_head', [(0.0, -0.055), (0.026, -0.055), (0.03, -0.045), (0.03, -0.02), (0.033, -0.015), (0.033, 0.015),
                                (0.03, 0.02), (0.03, 0.045), (0.026, 0.055), (0.0, 0.055)], c, mat=wd)
    head.rotation_euler = (0, math.radians(90), 0)
    band1 = lathe('gavel_band', [(0.0335, -0.006), (0.0335, 0.006)], c, mat=brass); band1.rotation_euler = (0, math.radians(90), 0)
    handle = lathe('gavel_handle', [(0.0, 0.0), (0.009, 0.0), (0.011, 0.04), (0.010, 0.16), (0.013, 0.2), (0.012, 0.23), (0.0, 0.235)], c, mat=wd)
    for p in (head, band1, handle): p.parent = root
    handle.location = (0, 0, 0.0)
    head.location = (0, 0, 0.0)
    handle.rotation_euler = (math.radians(-90), 0, 0)   # handle along -Y... toward the hand
    handle.location = (0, 0.0, 0)
    block = lathe('sound_block', [(0.0, 0.0), (0.06, 0.0), (0.062, 0.004), (0.062, 0.022), (0.058, 0.026), (0.0, 0.026)], c, mat=wd)
    root.location = loc; root.rotation_euler = (0, 0, rot_z)
    return root, head, block


def paddle(c):
    """Bidding paddle: plain cream oval face (no numbers), wooden handle."""
    root = bpy.data.objects.new('paddle', None); c.objects.link(root)
    face_m = pbr('paddle_face', (0.85, 0.82, 0.74), 0.5)
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=1, depth=1)
    f = bpy.context.object; f.name = 'paddle_face'; move_to([f], c)
    f.scale = (0.11, 0.008, 0.14); f.rotation_euler = (math.radians(90), 0, 0)
    bpy.ops.object.transform_apply(rotation=True, scale=True)
    f.data.materials.append(face_m)
    b = f.modifiers.new('b', 'BEVEL'); b.width = 0.003; b.segments = 2
    rim = pbr('paddle_rim', (0.05, 0.05, 0.06), 0.4)
    bpy.ops.mesh.primitive_torus_add(major_radius=1, minor_radius=0.03)
    t = bpy.context.object; t.name = 'paddle_rim'; move_to([t], c)
    t.scale = (0.11, 0.14, 0.15); t.rotation_euler = (math.radians(90), 0, 0)
    t.data.materials.append(rim)
    wd = bpy.data.materials.get('gavel_wood') or wood_mat('gavel_wood', (0.22, 0.10, 0.04), 0.3, 12)
    h = lathe('paddle_handle', [(0.0, 0.0), (0.012, 0.0), (0.014, 0.02), (0.013, 0.14), (0.010, 0.16), (0.0, 0.165)], c, mat=wd)
    h.rotation_euler = (math.pi, 0, 0); h.location = (0, 0, -0.13)
    for p in (f, t, h): p.parent = root
    f.location = (0, 0, 0.0); t.location = (0, 0, 0)
    # grip point = middle of the handle, origin of root at the face centre
    return root


def money_stack(c, n=60, loc=(0, 0, 0), rot_z=0.0, band=True, name='stack'):
    """A stack of made-up banknotes (156 x 66 mm, 0.11 mm each) with a paper band."""
    note = img_mat('banknote', TEXDIR + 'banknote.png', 0.7)
    edge = pbr('note_edge', (0.70, 0.76, 0.70), 0.8)
    h = n * 0.00011 * 1.4
    o = rounded_box(name, (0.156, 0.066, h), 0.0008, c, (0, 0, h / 2), note, segs=1)
    o.data.materials.append(edge)
    # UV: project top face
    me = o.data
    uv = me.uv_layers.new()
    for p in me.polygons:
        for li in p.loop_indices:
            v = me.vertices[me.loops[li].vertex_index].co
            uv.data[li].uv = (v.x / 0.156 + 0.5, v.y / 0.066 + 0.5)
        p.material_index = 0 if abs(p.normal.z) > 0.5 else 1
    root = bpy.data.objects.new(name + '_root', None); c.objects.link(root)
    o.parent = root
    if band:
        bandm = pbr('money_band', (0.78, 0.60, 0.22), 0.6)
        b = rounded_box(name + '_band', (0.04, 0.0675, h + 0.0012), 0.0004, c, (0, 0, h / 2), bandm, segs=1)
        b.parent = root
    root.location = loc; root.rotation_euler = (0, 0, rot_z)
    return root, h


def single_note(c, name='note'):
    note = bpy.data.materials.get('banknote') or img_mat('banknote', TEXDIR + 'banknote.png', 0.7)
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=8, y_subdivisions=2, size=1)
    o = bpy.context.object; o.name = name; move_to([o], c)
    o.scale = (0.156, 0.066, 1); bpy.ops.object.transform_apply(scale=True)
    o.data.materials.append(note)
    s = o.modifiers.new('s', 'SOLIDIFY'); s.thickness = 0.00011
    return o


def certificate(c):
    """A3-ish certificate on card stock with gold embossed seal + ribbon tails."""
    root = bpy.data.objects.new('certificate', None); c.objects.link(root)
    paper = img_mat('cert_paper', TEXDIR + 'certificate.png', 0.75, sheen=0.2)
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=10, y_subdivisions=12, size=1)
    p = bpy.context.object; p.name = 'cert_paper'; move_to([p], c)
    p.scale = (0.30, 0.40, 1); bpy.ops.object.transform_apply(scale=True)
    p.rotation_euler = (math.radians(90), 0, 0)  # stands up, faces -Y
    bpy.ops.object.transform_apply(rotation=True)
    p.data.materials.append(paper)
    s = p.modifiers.new('s', 'SOLIDIFY'); s.thickness = 0.0008
    gold = pbr('seal_gold', (0.85, 0.62, 0.22), 0.28, 1.0)
    # seal: serrated disc (lathe with wavy rim) on the lower-right
    prof = [(0.0, 0.0), (0.040, 0.0), (0.040, 0.003), (0.030, 0.0045), (0.0, 0.005)]
    seal = lathe('cert_seal', prof, c, mat=gold, segs=64)
    for v in seal.data.vertices:
        r = math.hypot(v.co.x, v.co.y)
        if r > 0.035:
            a = math.atan2(v.co.y, v.co.x); k = 1 + 0.06 * math.sin(a * 24)
            v.co.x *= k; v.co.y *= k
    seal.rotation_euler = (math.radians(-90), 0, 0); seal.location = (0.085, -0.002, -0.125)
    rib = pbr('ribbon_red', (0.45, 0.02, 0.03), 0.4, sheen=0.5)
    tails = []
    for sx in (-1, 1):
        bm = bmesh.new()
        v = [bm.verts.new(q) for q in ((0, 0, 0), (0.022, 0, 0), (0.022 + sx * 0.0, 0, -0.075), (0.011, 0, -0.06), (0.0, 0, -0.075))]
        bm.faces.new(v)
        me = bpy.data.meshes.new('ribbon'); bm.to_mesh(me); bm.free()
        t = _obj(me, 'cert_ribbon', c, mat=rib)
        t.modifiers.new('s', 'SOLIDIFY').thickness = 0.0006
        t.location = (0.085 + sx * 0.012 - 0.011, -0.0012, -0.14)
        t.rotation_euler = (0, math.radians(sx * 14), 0)
        tails.append(t)
    for o in [p, seal] + tails: o.parent = root
    return root


def tape_measure(c):
    """25 ft tape: yellow rubber case (rounded), black grip, blade + hook."""
    root = bpy.data.objects.new('tape_measure', None); c.objects.link(root)
    yel = pbr('tape_case', (0.85, 0.62, 0.02), 0.45)
    blk = pbr('tape_grip', (0.03, 0.03, 0.03), 0.7)
    case = rounded_box('tape_case', (0.075, 0.045, 0.075), 0.018, c, (0, 0, 0.0375), yel, segs=5)
    grip = rounded_box('tape_grip', (0.077, 0.03, 0.05), 0.012, c, (0, 0, 0.0375), blk, segs=4)
    for o in (case, grip): o.parent = root
    bladem = img_mat('tape_blade', TEXDIR + 'tape.png', 0.35)
    return root, bladem


def tape_blade(c, length, mat, name='tape_blade'):
    """Curved (cupped) steel blade along +X, 25 mm wide, with a hook at the end."""
    bm = bmesh.new()
    nx = max(2, int(length / 0.02)); ny = 4
    rows = []
    for i in range(nx + 1):
        x = length * i / nx
        row = []
        for j in range(ny + 1):
            y = -0.0125 + 0.025 * j / ny
            z = 0.0025 * (1 - (y / 0.0125) ** 2)
            row.append(bm.verts.new((x, y, z)))
        rows.append(row)
    for a, b in zip(rows[:-1], rows[1:]):
        for j in range(ny):
            bm.faces.new((a[j], b[j], b[j + 1], a[j + 1]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = _obj(me, name, c, mat=mat)
    uv = me.uv_layers.new()
    for p in me.polygons:
        for li in p.loop_indices:
            v = me.vertices[me.loops[li].vertex_index].co
            uv.data[li].uv = (v.x / 7.62, (v.y + 0.0125) / 0.025)
    o.modifiers.new('s', 'SOLIDIFY').thickness = 0.0004
    hook = rounded_box(name + '_hook', (0.002, 0.026, 0.012), 0.0005, c, (length, 0, 0.006),
                       bpy.data.materials.get('fixture_black') or pbr('fixture_black', (0.02, 0.02, 0.02), 0.35, 0.8), segs=1)
    hook.parent = o
    return o


def stanchion(c, loc, name='stanchion'):
    brass = bpy.data.materials.get('brass') or pbr('brass', (0.8, 0.62, 0.3), 0.25, 1.0)
    prof = [(0.0, 0.0), (0.16, 0.0), (0.16, 0.012), (0.13, 0.03), (0.05, 0.045), (0.022, 0.06), (0.019, 0.07),
            (0.019, 0.86), (0.024, 0.87), (0.024, 0.885), (0.03, 0.90), (0.036, 0.93), (0.03, 0.96), (0.0, 0.975)]
    o = lathe(name, prof, c, loc, brass, segs=40)
    return o, Vector(loc) + Vector((0, 0, 0.90))


def velvet_rope(c, a, b, sag=0.10, r=0.016, name='rope'):
    """Catenary-ish velvet rope between two hook points (world coords)."""
    vel = bpy.data.materials.get('rope_velvet')
    if not vel:
        from sets import tex_mat
        vel = tex_mat('rope_velvet', 'velour_velvet', 6.0, tint=(0.50, 0.02, 0.04))
    a, b = Vector(a), Vector(b)
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'
    sp = cu.splines.new('POLY'); n = 24; sp.points.add(n)
    for i in range(n + 1):
        t = i / n; p = a.lerp(b, t); p.z -= sag * 4 * t * (1 - t)
        sp.points[i].co = (*p, 1)
    cu.bevel_depth = r; cu.bevel_resolution = 4; cu.use_fill_caps = True
    o = bpy.data.objects.new(name, cu); c.objects.link(o)
    o.data.materials.append(vel)
    return o


def table_cloth_console(c, loc, rot_z=0.0):
    from sets import import_ph, bounds
    root, objs = import_ph('ClassicConsole_01', c, loc, rot_z, name='console')
    lo, hi = bounds(objs)
    return root, hi[2]
