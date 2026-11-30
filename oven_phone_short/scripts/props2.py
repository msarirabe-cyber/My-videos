"""New small props for oven_phone_short (built in code, real sizes, bevels, real materials,
no logos, no words): laptop with a generic browser screen, 1 kg rice bag, ceramic bowl of rice."""
from props import *
from PIL import Image, ImageDraw


# --------------------------------------------------------------------------
# screen images (no words, no logos)
# --------------------------------------------------------------------------
def browser_image(path, subscribe=False, W=1280, H=800):
    im = Image.new('RGB', (W, H), (246, 247, 249)); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 58], fill=(222, 225, 230))                     # tab strip
    d.rounded_rectangle([14, 12, 300, 58], 10, fill=(246, 247, 249))      # active tab
    for i, c in enumerate([(236, 95, 88), (245, 190, 80), (98, 196, 98)]):
        d.ellipse([W - 110 + i * 32, 22, W - 94 + i * 32, 38], fill=c)
    d.rounded_rectangle([90, 72, W - 90, 112], 20, fill=(232, 234, 238))  # address bar (empty)
    d.ellipse([110, 82, 130, 102], outline=(150, 154, 160), width=3)       # search glass
    d.line([127, 99, 136, 108], fill=(150, 154, 160), width=3)
    if not subscribe:
        # search results: grey bars instead of words
        y = 160
        for k in range(5):
            d.rounded_rectangle([140, y, 140 + 420 - 30 * (k % 3), y + 20], 8, fill=(80, 110, 200))
            d.rounded_rectangle([140, y + 34, 140 + 760, y + 46], 6, fill=(190, 193, 198))
            d.rounded_rectangle([140, y + 56, 140 + 640 - 40 * k, y + 68], 6, fill=(190, 193, 198))
            y += 120
    else:
        # video page: dark player, grey bars, and a big red subscribe-style button (no words)
        d.rounded_rectangle([140, 150, 140 + 760, 150 + 428], 16, fill=(20, 22, 26))
        d.polygon([(470, 300), (470, 430), (580, 365)], fill=(235, 235, 235))
        d.ellipse([140, 610, 200, 670], fill=(170, 175, 182))
        d.rounded_rectangle([220, 618, 520, 634], 7, fill=(150, 154, 160))
        d.rounded_rectangle([220, 646, 420, 658], 6, fill=(190, 193, 198))
        d.rounded_rectangle([640, 604, 900, 684], 40, fill=(214, 22, 28))   # the red button
        d.polygon([(745, 622), (745, 666), (790, 644)], fill=(255, 255, 255))
        for k in range(4):
            d.rounded_rectangle([960, 150 + k * 120, 1180, 250 + k * 120], 10, fill=(205, 208, 214))
    im.save(path)
    return path


# --------------------------------------------------------------------------
# laptop (origin = centre of the base underside; keyboard faces +Z, screen hinge at +Y edge... lid opens toward -Y viewer)
# --------------------------------------------------------------------------
def build_laptop(loc, yaw=0.0, image=None, open_deg=110):
    W, D, T = 0.325, 0.225, 0.014
    root = bpy.data.objects.new('Laptop', None); link(root); root.location = loc; root.rotation_euler = (0, 0, yaw)
    alu = pmat('lap_alu', (0.55, 0.56, 0.58), 0.32, 1.0)
    dark = pmat('lap_key', (0.025, 0.025, 0.028), 0.55)
    pad = pmat('lap_pad', (0.42, 0.43, 0.45), 0.22, 1.0)
    rubber = pmat('rubber', (0.02, 0.02, 0.02), 0.8)
    base = rr_slab('Lap_base', W, D, T, 0.012, alu, root, 0.002)
    # keys (one joined mesh), slightly recessed well
    bm = bmesh.new(); u = 0.0185
    rows = [[1.0] * 13 + [1.5], [1.5] + [1.0] * 12 + [1.0], [1.75] + [1.0] * 11 + [1.75], [2.25] + [1.0] * 10 + [2.25],
            [1.0, 1.0, 1.25, 1.25, 5.5, 1.25, 1.0, 1.0, 1.0]]
    x0 = -0.135
    for r, row in enumerate(rows):
        x = x0; y = 0.062 - r * u
        for w in row:
            ww = w * u - 0.003
            res = bmesh.ops.create_cube(bm, size=1.0)
            for v in res['verts']:
                v.co = Vector((x + ww / 2 + v.co.x * ww, y + v.co.y * (u - 0.003), T + 0.0004 + v.co.z * 0.0012))
            x += w * u
    keys = mesh_obj('Lap_keys', bm, dark, root)
    md = keys.modifiers.new('bev', 'BEVEL'); md.width = 0.0007; md.segments = 2
    tp = rr_slab('Lap_pad', 0.11, 0.07, 0.0004, 0.006, pad, root, 0.0)
    tp.location = (0, -0.068, T - 0.0001)
    for a in (-1, 1):
        for b in (-1, 1):
            cyl('Lap_foot', 0.006, 0.002, (a * (W / 2 - 0.03), b * (D / 2 - 0.025), -0.001), rubber, root, 16)
    # lid on a hinge at the back edge
    hinge = bpy.data.objects.new('Lap_hinge', None); link(hinge); hinge.parent = root
    hinge.location = (0, D / 2 - 0.004, T)
    hinge.rotation_euler = (math.radians(open_deg - 180), 0, 0)
    lid = rr_slab('Lap_lid', W, D - 0.006, 0.006, 0.012, alu, hinge, 0.0015)
    lid.location = (0, -(D - 0.006) / 2, 0)
    bez = rr_slab('Lap_bezel', W - 0.006, D - 0.012, 0.0004, 0.010, pmat('lap_bezel', (0.01, 0.01, 0.012), 0.2, coat=0.5), hinge, 0.0)
    bez.location = (0, -(D - 0.006) / 2, -0.0004)
    # screen: emissive image plane on the inside of the lid (facing -Z of the lid = toward the keys when closed)
    sw, sh = W - 0.024, D - 0.036
    scr_m = bpy.data.materials.new('lap_screen'); scr_m.use_nodes = True
    nt = scr_m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0, 0, 0, 1); b.inputs['Roughness'].default_value = 0.1
    tex = None
    if image:
        tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = bpy.data.images.load(image)
        nt.links.new(tex.outputs['Color'], b.inputs['Emission Color'])
    b.inputs['Emission Strength'].default_value = 1.6
    bm = bmesh.new()
    vs = [bm.verts.new(c) for c in ((-sw / 2, -sh / 2, 0), (sw / 2, -sh / 2, 0), (sw / 2, sh / 2, 0), (-sw / 2, sh / 2, 0))]
    f = bm.faces.new(vs[::-1])              # normal -Z
    uvl = bm.loops.layers.uv.new()
    for l in f.loops:
        l[uvl].uv = (l.vert.co.x / sw + 0.5, 1 - (l.vert.co.y / sh + 0.5))
    scr = mesh_obj('Lap_screen', bm, scr_m, hinge)
    scr.location = (0, -(D - 0.006) / 2 + 0.004, -0.0006)
    return dict(root=root, hinge=hinge, screen=scr, screen_tex=tex, screen_mat=scr_m, size=(W, D, T))


# --------------------------------------------------------------------------
# rice: grain object, bowl of rice, 1 kg bag
# --------------------------------------------------------------------------
def rice_mat():
    m = bpy.data.materials.get('rice')
    if m:
        return m
    m = pmat('rice', (0.80, 0.78, 0.72), 0.45)
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Subsurface Weight'].default_value = 0.4
    b.inputs['Subsurface Radius'].default_value = (1.0, 0.9, 0.7); b.inputs['Subsurface Scale'].default_value = 0.002
    return m


def grain():
    g = bpy.data.objects.get('RiceGrain')
    if g:
        return g
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=6, radius=0.5)
    for v in bm.verts:
        v.co = Vector((v.co.x * 0.0065, v.co.y * 0.0024, v.co.z * 0.0022))
    g = mesh_obj('RiceGrain', bm, rice_mat(), None, smooth=True)
    g.location = (0, 0, -50); g.hide_render = True
    return g


def scatter_grains(surface, count, seed=1):
    """rice grains lying on `surface` (particle hair instances, random orientation)"""
    ps = surface.modifiers.new('rice', 'PARTICLE_SYSTEM').particle_system
    st = ps.settings; st.type = 'HAIR'; st.count = count; st.hair_length = 0.004
    st.render_type = 'OBJECT'; st.instance_object = grain(); st.particle_size = 1.0; st.size_random = 0.25
    st.use_rotations = True; st.rotation_mode = 'NOR'; st.phase_factor_random = 2.0; st.rotation_factor_random = 0.35
    st.use_advanced_hair = True; st.emit_from = 'FACE'; st.use_emit_random = True; st.use_even_distribution = True
    ps.seed = seed
    surface.show_instancer_for_render = True
    return ps


def lathe(name, prof, mat, parent=None, segs=64):
    """revolve (r, z) profile points around Z"""
    bm = bmesh.new()
    rings = []
    for i in range(segs):
        a = 2 * math.pi * i / segs
        rings.append([bm.verts.new((r * math.cos(a), r * math.sin(a), z)) for r, z in prof])
    for i in range(segs):
        r0, r1 = rings[i], rings[(i + 1) % segs]
        for j in range(len(prof) - 1):
            bm.faces.new((r0[j], r1[j], r1[j + 1], r0[j + 1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = mesh_obj(name, bm, mat, parent, smooth=True)
    return o


def build_bowl(loc, fill=1.0):
    """ceramic cereal bowl, 15 cm wide, 7 cm tall; rice fill 0..1 (mound of grains)"""
    root = bpy.data.objects.new('RiceBowl', None); link(root); root.location = loc
    cer = pmat('bowl_ceramic', (0.78, 0.80, 0.82), 0.12, coat=0.6)
    R, H, t = 0.075, 0.068, 0.004
    outer = [(0.0, 0.0), (0.035, 0.0), (0.037, 0.003), (0.036, 0.008), (0.05, 0.016), (0.066, 0.036), (0.074, 0.058), (R, H)]
    inner = [(R - t, H), (0.069, 0.058), (0.061, 0.037), (0.045, 0.019), (0.025, 0.0125), (0.0, 0.011)]
    bowl = lathe('Bowl', outer + inner, cer, root)
    bowl.modifiers.new('sub', 'SUBSURF').levels = 1
    rice = None
    if fill > 0:
        top = 0.011 + 0.046 * fill
        rt = 0.025 + (0.069 - 0.025) * min(1, (top - 0.0125) / 0.0455) - 0.002
        prof = [(rt, top - 0.002), (rt * 0.7, top + 0.004), (rt * 0.35, top + 0.008), (0.0, top + 0.009)]
        rice = lathe('BowlRice', prof, rice_mat(), root)
        scatter_grains(rice, int(2600 * fill + 400), seed=3)
    return dict(root=root, bowl=bowl, rice=rice, rim_z=H)


def bag_film():
    m = bpy.data.materials.get('bag_film')
    if m:
        return m
    m = pmat('bag_film', (0.95, 0.95, 0.95), 0.05, coat=1.0)
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.25
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = 0.08; mr.inputs['To Max'].default_value = 0.5
    nt.links.new(lw.outputs['Facing'], mr.inputs['Value'])
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); ms = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(mr.outputs['Result'], ms.inputs[0]); nt.links.new(tr.outputs[0], ms.inputs[1]); nt.links.new(b.outputs[0], ms.inputs[2])
    nt.links.new(ms.outputs[0], nt.nodes['Material Output'].inputs['Surface'])
    return m


def build_rice_bag(loc, yaw=0.0):
    """1 kg rice in a clear plastic bag (18 x 8 x 24 cm) with a white paper label band (blank)
    and a crimped heat seal at the top. Origin = bottom centre."""
    root = bpy.data.objects.new('RiceBag', None); link(root); root.location = loc; root.rotation_euler = (0, 0, yaw)
    W, D, H = 0.17, 0.075, 0.23
    # rice block (pillow shape) inside
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=6, use_grid_fill=True)
    for v in bm.verts:
        x, y, z = v.co
        sx = 1 - 0.10 * (abs(z * 2) ** 3)
        sy = 1 - 0.45 * (z + 0.5) ** 2           # thinner toward the top (pillow)
        v.co = Vector((x * W * sx, y * D * sy, (z + 0.5) * (H - 0.03)))
    rice = mesh_obj('Bag_rice', bm, None, root, smooth=True)
    rice.modifiers.new('sub', 'SUBSURF').levels = 2
    # rice texture: grains seen through plastic = voronoi cells, slightly bumpy
    m = pmat('bag_rice_tex', (0.82, 0.80, 0.74), 0.5)
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (170, 450, 450)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    vo = nt.nodes.new('ShaderNodeTexVoronoi'); vo.feature = 'DISTANCE_TO_EDGE'
    nt.links.new(mp.outputs['Vector'], vo.inputs['Vector'])
    cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position = 0.0
    cr.color_ramp.elements[0].color = (0.45, 0.43, 0.38, 1); cr.color_ramp.elements[1].position = 0.12
    cr.color_ramp.elements[1].color = (0.84, 0.82, 0.76, 1)
    nt.links.new(vo.outputs['Distance'], cr.inputs[0]); nt.links.new(cr.outputs[0], b.inputs['Base Color'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.5
    nt.links.new(vo.outputs['Distance'], bp.inputs['Height']); nt.links.new(bp.outputs[0], b.inputs['Normal'])
    rice.data.materials.append(m)
    # plastic film around it (shrink-wrap-ish shell, slightly larger) + flat crimped top seal
    film = mesh_obj('Bag_film', bmesh.new(), bag_film(), root)
    film.data = rice.data.copy(); film.data.materials.clear(); film.data.materials.append(bag_film())
    film.modifiers.new('sub', 'SUBSURF').levels = 2
    so = film.modifiers.new('thick', 'SOLIDIFY'); so.thickness = 0.0004; so.offset = 1.0
    film.scale = (1.015, 1.03, 1.0)
    seal = rbox('Bag_seal', (W * 0.98, 0.004, 0.03), (0, 0, H - 0.015), 0.0015, bag_film(), root, segs=2)
    crimp = rbox('Bag_crimp', (W * 0.98, 0.0045, 0.008), (0, 0, H - 0.006), 0.001,
                 bag_film(), root, segs=2)
    # blank paper label band (no words): warm white paper with a plain red stripe, wrapped round the middle
    lab = bpy.data.objects.new('Bag_label', rice.data.copy()); link(lab); lab.parent = root
    lab.data.materials.clear(); lab.scale = (1.035, 1.07, 1.0)
    lab.modifiers.new('sub', 'SUBSURF').levels = 2
    lm = pmat('bag_label', (0.85, 0.82, 0.74), 0.7)
    nt = lm.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Object'], sep.inputs[0])
    def band(z0, z1):
        g = nt.nodes.new('ShaderNodeMath'); g.operation = 'GREATER_THAN'; g.inputs[1].default_value = z0
        l = nt.nodes.new('ShaderNodeMath'); l.operation = 'LESS_THAN'; l.inputs[1].default_value = z1
        nt.links.new(sep.outputs['Z'], g.inputs[0]); nt.links.new(sep.outputs['Z'], l.inputs[0])
        m_ = nt.nodes.new('ShaderNodeMath'); m_.operation = 'MULTIPLY'
        nt.links.new(g.outputs[0], m_.inputs[0]); nt.links.new(l.outputs[0], m_.inputs[1])
        return m_
    paper = band(0.05, 0.15); stripe = band(0.125, 0.14)
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'
    mx.inputs[6].default_value = (0.85, 0.82, 0.74, 1); mx.inputs[7].default_value = (0.55, 0.05, 0.04, 1)
    nt.links.new(stripe.outputs[0], mx.inputs['Factor']); nt.links.new(mx.outputs[2], b.inputs['Base Color'])
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); ms = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(paper.outputs[0], ms.inputs[0]); nt.links.new(tr.outputs[0], ms.inputs[1]); nt.links.new(b.outputs[0], ms.inputs[2])
    nt.links.new(ms.outputs[0], nt.nodes['Material Output'].inputs['Surface'])
    lab.data.materials.append(lm)
    return dict(root=root, rice=rice, film=film, label=lab, size=(W, D, H))
