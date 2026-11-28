"""Props built in code (all small props, real sizes, bevelled, real materials):
painting (ORIGINAL abstract art made here), frame, ink dots, highlight rings, wall clock,
ballpoint pen, guard cap, badge, chest pocket, belt, radio."""
import bpy, bmesh, math, os, numpy as np
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(HERE, '..', 'tex')


# ------------------------------------------------------------------ materials
def mat(name, rgb, rough=0.5, metal=0.0, emit=None, coat=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*rgb, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    b.inputs['Coat Weight'].default_value = coat
    if emit:
        b.inputs['Emission Color'].default_value = (*emit[0], 1); b.inputs['Emission Strength'].default_value = emit[1]
    return m


def obj_from_bm(name, bm, material=None, smooth=True, coll=None):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); (coll or bpy.context.scene.collection).objects.link(o)
    if material: me.materials.append(material)
    if smooth:
        for p in me.polygons: p.use_smooth = True
    return o


def lathe(name, profile, segs=32, material=None, axis='Z'):
    """profile: list of (r, z) from bottom to top; closed caps if r==0 at ends"""
    bm = bmesh.new()
    rings = []
    for k in range(segs):
        a = 2 * math.pi * k / segs
        ring = []
        for r, z in profile:
            ring.append(bm.verts.new((r * math.cos(a), r * math.sin(a), z)))
        rings.append(ring)
    for k in range(segs):
        A, B = rings[k], rings[(k + 1) % segs]
        for i in range(len(profile) - 1):
            if profile[i][0] == 0 and profile[i + 1][0] == 0: continue
            bm.faces.new((A[i], B[i], B[i + 1], A[i + 1]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = obj_from_bm(name, bm, material)
    if axis == 'Y':
        o.data.transform(Matrix.Rotation(math.radians(-90), 4, 'X'))
    return o


def rounded_box(name, size, bevel, material=None, segs=3):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=segs, affect='EDGES', profile=0.5)
    return obj_from_bm(name, bm, material, smooth=True)


def auto_smooth(o, deg=40):
    try:
        with bpy.context.temp_override(object=o, active_object=o, selected_objects=[o], selected_editable_objects=[o]):
            bpy.ops.object.shade_smooth_by_angle(angle=math.radians(deg))
    except Exception:
        pass


# ------------------------------------------------------------------ the painting (original artwork)
PW, PH = 1.2, 1.4                     # canvas metres
FIG_X = (0.22, 0.50, 0.78)            # figure centres (fraction of width)
HEAD_Y = 0.79                          # head centre (fraction of height from bottom)
HEAD_R = (0.070, 0.090)                # head half width / half height (fraction of width)


def painting_texture(path):
    """ORIGINAL abstract painting made for this video: three standing figures in long robes,
    flat earthy colour fields, blank faces. Hand-painted feel via soft brush noise."""
    from PIL import Image, ImageDraw, ImageFilter
    W, H = 1200, 1400
    rng = np.random.default_rng(3)
    im = Image.new('RGB', (W, H), (176, 128, 74))
    d = ImageDraw.Draw(im)
    # colour fields
    d.rectangle((0, 0, W, int(H * 0.34)), fill=(196, 150, 92))          # ochre sky band
    d.rectangle((0, int(H * 0.34), W, int(H * 0.70)), fill=(158, 92, 58))  # sienna wall band
    d.rectangle((0, int(H * 0.70), W, H), fill=(92, 72, 52))             # umber ground
    d.polygon([(int(W * 0.60), 0), (W, 0), (W, int(H * 0.52)), (int(W * 0.80), int(H * 0.40))], fill=(210, 176, 120))
    d.rectangle((int(W * 0.05), int(H * 0.08), int(W * 0.30), int(H * 0.28)), fill=(120, 132, 112))  # olive square
    robes = [(122, 60, 44), (64, 80, 88), (138, 116, 70)]
    trims = [(84, 40, 30), (44, 56, 64), (102, 84, 50)]
    heads = [(222, 196, 160), (214, 186, 150), (226, 202, 168)]
    for k, fx in enumerate(FIG_X):
        cx = int(W * fx); top = int(H * (1 - HEAD_Y) + W * HEAD_R[1] * 0.9); bot = int(H * 0.95)
        sh = int(W * 0.085); hem = int(W * 0.125)
        body = [(cx - sh, top + 30), (cx + sh, top + 30), (cx + hem, bot), (cx - hem, bot)]
        d.polygon(body, fill=robes[k])
        d.ellipse((cx - sh - 4, top + 6, cx + sh + 4, top + 70), fill=robes[k])   # shoulders
        d.line([(cx, top + 70), (cx + int(hem * 0.25), bot)], fill=trims[k], width=10)   # robe fold
        d.line([(cx - int(hem * 0.55), bot - 20), (cx + int(hem * 0.55), bot - 20)], fill=trims[k], width=14)
        # neck + blank head
        d.rectangle((cx - 16, top - 6, cx + 16, top + 30), fill=heads[k])
        hw, hh = int(W * HEAD_R[0]), int(W * HEAD_R[1])
        hy = int(H * (1 - HEAD_Y))
        d.ellipse((cx - hw, hy - hh, cx + hw, hy + hh), fill=heads[k])
        d.chord((cx - hw - 3, hy - hh - 4, cx + hw + 3, hy + int(hh * 0.2)), 180, 360, fill=trims[k])   # simple hood/hair cap
    # brush texture: soft noise per channel
    a = np.asarray(im).astype(float)
    n = rng.normal(0, 1, (H // 8, W // 8, 1))
    n = np.asarray(Image.fromarray(((n[:, :, 0] * 30) + 128).clip(0, 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)).astype(float)[:, :, None] - 128
    fine = rng.normal(0, 5, (H, W, 1))
    a = (a + n * 0.15 + fine * 0.5).clip(0, 255).astype(np.uint8)
    im = Image.fromarray(a).filter(ImageFilter.GaussianBlur(1.2))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    im.save(path)
    return path


def canvas_point(u, v, origin, right, up):
    return origin + right * ((u - 0.5) * PW) + up * ((v - 0.5) * PH)


def build_painting(center, facing_y=-1):
    """canvas + plain dark wooden frame. Canvas faces -Y (into the room)."""
    path = painting_texture(os.path.join(TEX, 'painting_original.png'))
    m = bpy.data.materials.new('Canvas'); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(path)
    nt.links.new(t.outputs[0], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.62
    bump = nt.nodes.new('ShaderNodeBump'); nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 900
    bump.inputs['Strength'].default_value = 0.08; nt.links.new(nz.outputs[0], bump.inputs['Height']); nt.links.new(bump.outputs[0], b.inputs['Normal'])
    bpy.ops.mesh.primitive_plane_add(size=1)
    cv = bpy.context.object; cv.name = 'Canvas'
    cv.scale = (PW, PH, 1); bpy.ops.object.transform_apply(scale=True)
    cv.rotation_euler = (math.radians(90), 0, 0)          # plane normal -> -Y
    cv.location = center
    cv.data.materials.append(m)
    # stretcher depth behind the canvas (canvas wrapped round a 2.5 cm stretcher)
    sb = rounded_box('Stretcher', (PW, 0.025, PH), 0.002, mat('CanvasEdge', (0.62, 0.55, 0.45), 0.8))
    sb.location = center + Vector((0, 0.0126, 0))
    # frame: 6 cm moulding, 4.5 cm deep, dark walnut, bevelled
    fm = mat('Frame', (0.07, 0.045, 0.03), 0.42, coat=0.2)
    fw, fd = 0.06, 0.045
    parts = []
    for name, sz, off in (('FrameTop', (PW + 2 * fw, fd, fw), (0, PH / 2 + fw / 2)), ('FrameBot', (PW + 2 * fw, fd, fw), (0, -PH / 2 - fw / 2)),
                          ('FrameL', (fw, fd, PH), (-PW / 2 - fw / 2, 0)), ('FrameR', (fw, fd, PH), (PW / 2 + fw / 2, 0))):
        p = rounded_box(name, sz, 0.008, fm); p.location = center + Vector((off[0], fd / 2 - 0.012, off[1])); parts.append(p)
    origin = Vector(center); right = Vector((1, 0, 0)); up = Vector((0, 0, 1))
    return cv, parts, (origin, right, up)


def face_points(cv_frame):
    origin, right, up = cv_frame
    return [canvas_point(fx, HEAD_Y, origin, right, up) for fx in FIG_X]


def eye_dots(cv_frame, which=(1, 2)):
    """two small ballpoint dots per face (only figures in `which`); start at scale 0, keyed later.
    Returns {figure: [dotL, dotR]} and the pen-tip targets."""
    origin, right, up = cv_frame
    ink = mat('Ink', (0.012, 0.014, 0.03), 0.35)
    dots = {}
    for k in which:
        c = canvas_point(FIG_X[k], HEAD_Y, origin, right, up)
        pair = []
        for s in (-1, 1):
            bm = bmesh.new()
            bmesh.ops.create_circle(bm, cap_ends=True, radius=0.0065, segments=16)
            o = obj_from_bm(f'InkDot_{k}_{"L" if s < 0 else "R"}', bm, ink, smooth=False)
            o.rotation_euler = (math.radians(90), 0, 0)
            o.location = c + right * (s * PW * 0.026) + up * (PW * 0.012) + Vector((0, -0.0006, 0))
            pair.append(o)
        dots[k] = pair
    return dots


def glow_rings(cv_frame):
    """soft yellow highlight outline around each blank face (keyed on/off in the shot)"""
    origin, right, up = cv_frame
    m = bpy.data.materials.new('GlowRing'); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission')
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mx = nt.nodes.new('ShaderNodeMixShader')
    em.inputs['Color'].default_value = (1.0, 0.86, 0.2, 1); em.inputs['Strength'].default_value = 6.0
    nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs[0])
    mx.inputs[0].default_value = 0.0
    rings = []
    for k, fx in enumerate(FIG_X):
        c = canvas_point(fx, HEAD_Y, origin, right, up)
        bm = bmesh.new()
        n = 48; rx, ry = PW * HEAD_R[0] + 0.018, PW * HEAD_R[1] + 0.018; t = 0.008
        outer = [bm.verts.new((math.cos(2 * math.pi * i / n) * (rx + t), 0, math.sin(2 * math.pi * i / n) * (ry + t))) for i in range(n)]
        inner = [bm.verts.new((math.cos(2 * math.pi * i / n) * rx, 0, math.sin(2 * math.pi * i / n) * ry)) for i in range(n)]
        for i in range(n):
            bm.faces.new((outer[i], outer[(i + 1) % n], inner[(i + 1) % n], inner[i]))
        o = obj_from_bm(f'Glow_{k}', bm, m, smooth=False)
        o.location = c + Vector((0, -0.0015, 0))
        o.visible_shadow = False
        rings.append(o)
    return rings, mx


# ------------------------------------------------------------------ wall clock (tick marks only, no numbers)
def build_clock(loc, normal_yaw):
    """30 cm round wall clock. normal_yaw: direction the face looks (radians about Z, 0 = -Y)."""
    rim = lathe('ClockRim', [(0.0, 0.0), (0.150, 0.0), (0.157, 0.006), (0.158, 0.030), (0.152, 0.042), (0.144, 0.043),
                             (0.142, 0.036), (0.140, 0.034)], 64, mat('ClockRim', (0.03, 0.03, 0.032), 0.3, 0.6))
    face = lathe('ClockFace', [(0.0, 0.006), (0.140, 0.006)], 64, mat('ClockFace', (0.86, 0.86, 0.84), 0.5))
    glass = lathe('ClockGlass', [(0.0, 0.040), (0.142, 0.038)], 64)
    gm = bpy.data.materials.new('ClockGlass'); gm.use_nodes = True
    gb = gm.node_tree.nodes['Principled BSDF']; gb.inputs['Transmission Weight'].default_value = 1.0
    gb.inputs['Roughness'].default_value = 0.02; gb.inputs['IOR'].default_value = 1.5; gb.inputs['Alpha'].default_value = 0.25
    glass.data.materials.append(gm)
    ticks = bmesh.new()
    black = mat('ClockInk', (0.01, 0.01, 0.01), 0.4)
    for i in range(60):
        a = 2 * math.pi * i / 60
        L = 0.022 if i % 5 == 0 else 0.008; w = 0.0045 if i % 5 == 0 else 0.0016
        r0 = 0.128 - L
        geom = bmesh.ops.create_cube(ticks, size=1.0)['verts']
        for v in geom:
            v.co = Vector((v.co.x * w, v.co.y * L, v.co.z * 0.0006))
            v.co.y += r0 + L / 2
            v.co = Matrix.Rotation(-a, 3, 'Z') @ v.co
            v.co.z += 0.0066
    tk = obj_from_bm('ClockTicks', ticks, black, smooth=False)
    hands = {}
    for name, L, w, z in (('Hour', 0.075, 0.008, 0.0075), ('Minute', 0.112, 0.006, 0.0085), ('Second', 0.118, 0.0016, 0.0095)):
        bm = bmesh.new()
        geom = bmesh.ops.create_cube(bm, size=1.0)['verts']
        for v in geom:
            v.co = Vector((v.co.x * w, v.co.y * (L + 0.02) + (L - 0.02) / 2, v.co.z * 0.0008 + z))
        hm = black if name != 'Second' else mat('ClockRed', (0.6, 0.02, 0.02), 0.4)
        hands[name] = obj_from_bm('Clock' + name, bm, hm, smooth=False)
    hub = lathe('ClockHub', [(0, 0.0105), (0.006, 0.0105), (0.006, 0.006)], 24, black)
    root = bpy.data.objects.new('Clock', None); bpy.context.scene.collection.objects.link(root)
    for o in [rim, face, glass, tk, hub] + list(hands.values()):
        o.parent = root
    # clock local +Z = out of the wall. Point it along the room normal.
    root.rotation_euler = (math.radians(90), 0, normal_yaw)
    root.location = loc
    return root, hands


# ------------------------------------------------------------------ ballpoint pen (14 cm, 9 mm)
def build_pen():
    body = mat('PenBody', (0.02, 0.06, 0.25), 0.25, coat=0.5)
    metal = mat('PenMetal', (0.8, 0.8, 0.82), 0.18, 1.0)
    prof = [(0.0, 0.0), (0.0004, 0.0), (0.0006, 0.0006), (0.0012, 0.0016), (0.0016, 0.004), (0.0030, 0.010), (0.0040, 0.018),
            (0.0045, 0.024), (0.0045, 0.118), (0.0043, 0.122), (0.0, 0.122)]
    p = lathe('Pen', prof, 24, body)
    # metal tip cone (first 4 mm) as its own material slot
    p.data.materials.append(metal)
    for f in p.data.polygons:
        if max(p.data.vertices[i].co.z for i in f.vertices) <= 0.0041: f.material_index = 1
    btn = lathe('PenButton', [(0.0, 0.122), (0.0025, 0.122), (0.0026, 0.130), (0.0020, 0.133), (0.0, 0.133)], 20, metal)
    btn.parent = p
    clip = bmesh.new()
    pts = [(0.0050, 0.108), (0.0056, 0.109), (0.0062, 0.114), (0.0062, 0.125), (0.0050, 0.129)]
    prev = None
    for (y, z) in pts:
        a = clip.verts.new((-0.0018, y, z)); b = clip.verts.new((0.0018, y, z))
        c = clip.verts.new((0.0018, y + 0.0008, z)); d = clip.verts.new((-0.0018, y + 0.0008, z))
        if prev:
            for i in range(4):
                clip.faces.new((prev[i], prev[(i + 1) % 4], (a, b, c, d)[(i + 1) % 4], (a, b, c, d)[i]))
        prev = (a, b, c, d)
    cl = obj_from_bm('PenClip', clip, metal, smooth=False)
    cl.parent = p
    return p, btn


# ------------------------------------------------------------------ cap / badge / pocket / belt / radio
def build_cap(head_c, head_r, brow_z, forward):
    """security peaked cap: crown shell + band + visor. head_c: centre of the skull sphere,
    head_r: (rx, ry, rz) of the head at the band, brow_z: height of the band bottom (just above the brows)."""
    cloth = mat('CapCloth', (0.028, 0.033, 0.05), 0.85)
    band = mat('CapBand', (0.015, 0.015, 0.017), 0.45)
    visor = mat('CapVisor', (0.01, 0.01, 0.011), 0.2, coat=0.6)
    rx, ry = head_r[0] + 0.006, head_r[1] + 0.006
    n = 48
    bm = bmesh.new()
    rings = []
    # crown: from band bottom up, slight flare, then a flat-ish top
    prof = [(1.00, 0.0), (1.00, 0.035), (1.03, 0.055), (1.06, 0.075), (1.02, 0.090), (0.85, 0.098), (0.55, 0.103), (0.0, 0.105)]
    for k in range(n):
        a = 2 * math.pi * k / n
        ring = []
        for s, z in prof:
            ring.append(bm.verts.new((math.cos(a) * rx * s, math.sin(a) * ry * s, z)))
        rings.append(ring)
    for k in range(n):
        A, B = rings[k], rings[(k + 1) % n]
        for i in range(len(prof) - 1):
            bm.faces.new((A[i], B[i], B[i + 1], A[i + 1]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    crown = obj_from_bm('Cap', bm, cloth)
    sol = crown.modifiers.new('thick', 'SOLIDIFY'); sol.thickness = 0.003; sol.offset = 1
    crown.data.materials.append(band)
    for f in crown.data.polygons:
        if max(crown.data.vertices[i].co.z for i in f.vertices) <= 0.0351: f.material_index = 1
    # visor: half-ellipse, curved down
    vb = bmesh.new()
    rows = []
    for j in range(5):
        t = j / 4
        row = []
        for k in range(25):
            a = math.pi * (k / 24)                              # 0..pi across the front
            ex = math.cos(a) * rx * (1.0 + 0.0 * t); ey = -math.sin(a) * (ry + 0.065 * t * math.sin(a))
            z = 0.004 - 0.020 * t * t * math.sin(a)
            row.append(vb.verts.new((ex, ey, z)))
        rows.append(row)
    for j in range(4):
        for k in range(24):
            vb.faces.new((rows[j][k], rows[j][k + 1], rows[j + 1][k + 1], rows[j + 1][k]))
    vis = obj_from_bm('CapVisor', vb, visor)
    s2 = vis.modifiers.new('thick', 'SOLIDIFY'); s2.thickness = 0.003
    vis.parent = crown
    # orient: local -Y -> forward
    yaw = math.atan2(forward[0], -forward[1])
    crown.rotation_euler = (math.radians(-3), 0, yaw)   # front a little lower, like a worn cap
    crown.location = Vector((head_c[0], head_c[1], brow_z))
    return crown


def build_badge():
    """plain shield-shaped metal badge (no text): 5.5 x 6.5 cm, 3 mm thick"""
    gold = mat('Badge', (0.85, 0.66, 0.28), 0.25, 1.0)
    pts = []
    for i in range(41):
        t = i / 40
        if t <= 0.5:
            u = t / 0.5; x = -0.0275 + 0.055 * u; y = 0.030 + 0.004 * math.sin(math.pi * u)
        else:
            u = (t - 0.5) / 0.5; a = math.pi * u
            x = 0.0275 * math.cos(a); y = 0.030 - 0.062 * math.sin(a / 2 + 0.0) ** 1.0 * (1 if u < 1 else 1)
            y = 0.030 - (0.030 + 0.032) * math.sin(a * 0.5) if u <= 1 else y
        pts.append((x, y))
    bm = bmesh.new()
    vs = [bm.verts.new((x, 0, y)) for x, y in pts[:-1]]
    f = bm.faces.new(vs)
    ex = bmesh.ops.extrude_face_region(bm, geom=[f])
    for v in [e for e in ex['geom'] if isinstance(e, bmesh.types.BMVert)]:
        v.co.y -= 0.003
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.0008, segments=2, affect='EDGES')
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = obj_from_bm('Badge', bm, gold, smooth=False)
    auto_smooth(o)
    # star-less centre disc, raised 1 mm (plain, no text)
    disc = lathe('BadgeDisc', [(0.0, 0.0), (0.012, 0.0), (0.0125, 0.0008), (0.0, 0.0012)], 32, mat('BadgeDisc', (0.75, 0.75, 0.78), 0.3, 1.0), axis='Y')
    disc.location = (0, -0.0031, 0.002); disc.parent = o
    return o


def build_radio():
    """handheld radio on a belt clip: 5.8 x 3.4 x 11 cm body + antenna + knob"""
    plastic = mat('RadioBody', (0.02, 0.02, 0.022), 0.55)
    grille = mat('RadioGrille', (0.005, 0.005, 0.006), 0.8)
    body = rounded_box('Radio', (0.054, 0.030, 0.085), 0.006, plastic)
    ant = lathe('RadioAntenna', [(0.0, 0.0), (0.0055, 0.0), (0.0052, 0.03), (0.0040, 0.075), (0.0040, 0.078), (0.0, 0.080)], 16, plastic)
    ant.location = (-0.015, 0, 0.0405); ant.parent = body
    knob = lathe('RadioKnob', [(0.0, 0.0), (0.006, 0.0), (0.006, 0.014), (0.0, 0.014)], 16, grille)
    knob.location = (0.013, 0, 0.0405); knob.parent = body
    gr = rounded_box('RadioGrillePlate', (0.040, 0.002, 0.036), 0.0008, grille)
    gr.location = (0, -0.0152, 0.008); gr.parent = body
    return body


def build_pocket(w=0.10, h=0.115):
    """flat patch pocket with a button flap (follows the shirt by surface deform)"""
    cloth = bpy.data.materials.get('PocketCloth') or mat('PocketCloth', (0.075, 0.088, 0.11), 0.88)
    bm = bmesh.new()
    nx, nz = 8, 9
    vs = [[bm.verts.new(((i / (nx - 1) - 0.5) * w, 0, -j / (nz - 1) * h)) for i in range(nx)] for j in range(nz)]
    for j in range(nz - 1):
        for i in range(nx - 1):
            bm.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))
    p = obj_from_bm('Pocket', bm, cloth)
    s = p.modifiers.new('thick', 'SOLIDIFY'); s.thickness = 0.0015; s.offset = 0
    fl = bmesh.new()
    vs = [[fl.verts.new(((i / (nx - 1) - 0.5) * (w + 0.006), 0, -j / 3 * 0.035)) for i in range(nx)] for j in range(4)]
    for j in range(3):
        for i in range(nx - 1):
            fl.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))
    f = obj_from_bm('PocketFlap', fl, cloth)
    s = f.modifiers.new('thick', 'SOLIDIFY'); s.thickness = 0.0015; s.offset = 1
    return p, f
