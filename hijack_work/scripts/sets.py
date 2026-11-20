"""sets for the TV-hijacker Short (rooms, street, tower, masked man's set, office, control room, city)"""
import bpy, math, numpy as np
from mathutils import Vector
from hj import *  # noqa


def tv_screen_mat(name, image_path=None, seq_len=0, strength=1.4, offset=0, color=(0.6, 0.7, 0.9)):
    """CRT screen: emission from an image / image sequence; a slight curved-glass gloss on top.
    The Emission strength input is keyed by the shot scripts (flicker, off)."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.remove(nt.nodes['Principled BSDF'])
    em = nt.nodes.new('ShaderNodeEmission'); em.name = 'SCREEN'; em.inputs[1].default_value = strength
    if image_path:
        t = nt.nodes.new('ShaderNodeTexImage'); t.name = 'FEED'
        t.image = bpy.data.images.load(image_path)
        if seq_len:
            t.image.source = 'SEQUENCE'
            t.image_user.frame_duration = seq_len; t.image_user.frame_offset = offset
            t.image_user.use_auto_refresh = True
        t.extension = 'EXTEND'
        nt.links.new(t.outputs[0], em.inputs[0])
    else:
        em.inputs[0].default_value = (*color, 1)
    gl = nt.nodes.new('ShaderNodeBsdfGlossy'); gl.inputs[1].default_value = 0.12
    gl.inputs[0].default_value = (0.08, 0.08, 0.08, 1)
    add = nt.nodes.new('ShaderNodeAddShader')
    nt.links.new(em.outputs[0], add.inputs[0]); nt.links.new(gl.outputs[0], add.inputs[1])
    nt.links.new(add.outputs[0], nt.nodes['Material Output'].inputs[0])
    return m


def crt_tv(loc, rot_z, width=0.66, screen=None, name='TV'):
    """Poly Haven television_02 (CRT) + a curved screen mesh fitted onto its glass
    (ray-cast, 2 mm in front) that we can drive + rabbit-ear antennas"""
    from mathutils.bvhtree import BVHTree
    root = ph('television_02', loc=loc, rot_z=rot_z, size=(0, width))
    root.name = name
    tv = ph_meshes(root)[0]
    bpy.context.view_layer.update()
    s = width / 1.0
    # screen rectangle measured on the model (width 1.0): x +-0.375, z 0.353..0.933
    nx, nz = 24, 18
    dg = bpy.context.evaluated_depsgraph_get()
    tree = BVHTree.FromObject(tv, dg)
    mw = tv.matrix_world; mwi = mw.inverted()
    Rz = Matrix.Rotation(rot_z, 4, 'Z')
    fwd = Rz @ Vector((0, -1, 0)); right = Rz @ Vector((1, 0, 0))
    base = Vector(loc)
    verts, faces, uvs = [], [], []
    for i in range(nz + 1):
        for j in range(nx + 1):
            u, v = j / nx, i / nz
            x = (-0.372 + 0.744 * u) * s; z = (0.357 + 0.572 * v) * s
            p = base + right * x + Vector((0, 0, z)) + fwd * 1.0
            h = tree.ray_cast(mwi @ p, (mwi.to_3x3() @ (-fwd)).normalized())
            hit = mw @ h[0] if h[0] else base + right * x + Vector((0, 0, z))
            verts.append(hit + fwd * 0.002)
            uvs.append((u, v))
    for i in range(nz):
        for j in range(nx):
            a = i * (nx + 1) + j
            faces.append((a, a + 1, a + nx + 2, a + nx + 1))
    me = bpy.data.meshes.new(name + '_screen'); me.from_pydata([tuple(v) for v in verts], [], faces)
    uvl = me.uv_layers.new()
    for poly in me.polygons:
        for li in poly.loop_indices:
            uvl.data[li].uv = uvs[me.loops[li].vertex_index]
    scr = bpy.data.objects.new(name + '_screen', me); bpy.context.scene.collection.objects.link(scr)
    for poly in me.polygons:
        poly.use_smooth = True
    if screen:
        me.materials.append(screen)
    mws = scr.matrix_world.copy(); scr.parent = root; bpy.context.view_layer.update(); scr.matrix_world = mws
    # rabbit ears on top
    lo, hi = bounds([tv])
    met = mat('antenna', (0.75, 0.75, 0.78), 0.25, 1.0)
    blk = mat('antenna_base', (0.03, 0.03, 0.03), 0.4)
    top = hi[2]
    c = Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, top))
    base_o = cyl(name + '_ant_base', (c.x, c.y, top + 0.02), 0.055, 0.04, blk, verts=20)
    ears = [base_o]
    for sx in (-1, 1):
        L = 0.6
        ang = math.radians(30)
        d = Vector((sx * math.sin(ang), 0, math.cos(ang)))
        d = Rz @ d
        o = cyl(name + '_ear', c + Vector((0, 0, 0.04)) + d * (L / 2), 0.004, L, met, verts=8)
        o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
        ears.append(o)
    for o in ears:
        m2 = o.matrix_world.copy(); o.parent = root; bpy.context.view_layer.update(); o.matrix_world = m2
    root['screen'] = scr.name
    return root, scr


def wall_with_window(name, x0, x1, y, z0, z1, win, material, thick=0.12):
    """wall in the XZ plane at y with a rectangular opening win=(cx, w, sill, h)"""
    cx, w, sill, h = win
    parts = []
    parts.append(box(name + '_L', ((x0 + cx - w / 2) / 2, y, (z0 + z1) / 2), (cx - w / 2 - x0, thick, z1 - z0), material))
    parts.append(box(name + '_R', ((cx + w / 2 + x1) / 2, y, (z0 + z1) / 2), (x1 - cx - w / 2, thick, z1 - z0), material))
    parts.append(box(name + '_B', (cx, y, (z0 + sill) / 2), (w, thick, sill - z0), material))
    parts.append(box(name + '_T', (cx, y, (sill + h + z1) / 2), (w, thick, z1 - sill - h), material))
    return parts


def window_frame(cx, y, sill, w, h, material, glass=None, thick=0.14):
    fr = 0.06
    parts = [box('win_fr_b', (cx, y, sill + fr / 2), (w, thick, fr), material),
             box('win_fr_t', (cx, y, sill + h - fr / 2), (w, thick, fr), material),
             box('win_fr_l', (cx - w / 2 + fr / 2, y, sill + h / 2), (fr, thick, h), material),
             box('win_fr_r', (cx + w / 2 - fr / 2, y, sill + h / 2), (fr, thick, h), material),
             box('win_fr_m', (cx, y, sill + h / 2), (w, thick * 0.6, 0.04), material)]
    g = None
    if glass:
        g = plane('win_glass', (cx, y, sill + h / 2), (w - 2 * fr, h - 2 * fr), glass, rot=(math.pi / 2, 0, 0))
    return parts, g


def table_lamp(loc, height=0.62):
    brass = mat('lamp_base', (0.55, 0.42, 0.2), 0.3, 1.0)
    shade = mat('lamp_shade', (0.95, 0.85, 0.65), 0.8, emit=(1.0, 0.62, 0.3), estr=6.0)
    x, y, z = loc
    p = [cyl('lamp_foot', (x, y, z + 0.015), 0.09, 0.03, brass),
         cyl('lamp_body', (x, y, z + 0.2), 0.05, 0.34, brass),
         cyl('lamp_neck', (x, y, z + 0.42), 0.008, 0.12, brass)]
    bpy.ops.mesh.primitive_cone_add(radius1=0.2, radius2=0.12, depth=0.24, location=(x, y, z + height - 0.08), vertices=32)
    s = bpy.context.object; s.name = 'lamp_shade'; s.data.materials.append(shade)
    sol = s.modifiers.new('sol', 'SOLIDIFY'); sol.thickness = 0.004
    bpy.ops.object.shade_smooth()
    p.append(s)
    L = light('POINT', (x, y, z + height - 0.1), 120, (1.0, 0.62, 0.32), 0.06, name='lamp_light')
    return p, L


def living_room(variant='A'):
    """1980s living room: wood-panelled walls, shag carpet, couch facing a CRT TV,
    window behind the couch (front of the house, at y=-2.2). Returns a dict."""
    R = {}
    if variant == 'A':
        wall = pbr('panel_A', 'wood_plank_wall', 0.7, tint=(1.5, 1.05, 0.7), rot=(0, math.pi / 2, 0))
        wall_s = pbr('panel_As', 'wood_plank_wall', 0.7, tint=(1.5, 1.05, 0.7), rot=(math.pi / 2, 0, 0))
        carpet = pbr('carpet_A', 'dirty_carpet', 1.5, tint=(0.75, 0.5, 0.28))
        sofa_name, sofa_w = 'sofa_03', 2.25
    else:
        wall = pbr('paper_B', 'fabric_pattern_05', 1.6, tint=(0.75, 0.8, 0.55))
        wall_s = wall
        carpet = pbr('carpet_B', 'dirty_carpet', 1.5, tint=(0.45, 0.55, 0.42))
        sofa_name, sofa_w = 'Sofa_01', 1.9
    ceil = pbr('ceil_' + variant, 'white_plaster_02', 1.0, tint=(0.9, 0.86, 0.8))
    trim = mat('trim_' + variant, (0.25, 0.14, 0.07), 0.5)
    X0, X1, Y0, Y1, H = -2.6, 2.6, -2.2, 2.4, 2.5
    R['bounds'] = (X0, X1, Y0, Y1, H)
    R['floor'] = box('floor', (0, 0.1, -0.05), (X1 - X0 + 0.3, Y1 - Y0 + 0.3, 0.1), carpet)
    box('ceiling', (0, 0.1, H + 0.05), (X1 - X0 + 0.3, Y1 - Y0 + 0.3, 0.1), ceil)
    win = (0.0, 1.5, 0.85, 1.25)
    R['win'] = win
    wall_with_window('wall_front', X0, X1, Y0, 0, H, win, wall)
    box('wall_back', (0, Y1, H / 2), (X1 - X0, 0.12, H), wall)
    box('wall_left', (X0, (Y0 + Y1) / 2, H / 2), (0.12, Y1 - Y0, H), wall_s)
    box('wall_right', (X1, (Y0 + Y1) / 2, H / 2), (0.12, Y1 - Y0, H), wall_s)
    for y, sx in ((Y1 - 0.07, 1), (Y0 + 0.07, 1)):
        box('baseboard', (0, y, 0.05), (X1 - X0, 0.03, 0.1), trim)
    fr, glass = window_frame(win[0], Y0, win[2], win[1], win[3], trim, glass_mat('glass_' + variant))
    R['glass'] = glass
    # couch (back to the window), facing +Y
    sofa = ph(sofa_name, loc=(0, -1.15, 0), rot_z=math.pi, size=(0, sofa_w))
    R['sofa'] = sofa
    # TV on a wooden stand, facing -Y (towards the couch)
    stand = ph('side_table_01', loc=(0, 1.75, 0), rot_z=0, size=(0, 0.75))
    slo, shi = bounds(ph_meshes(stand))
    scr_m = tv_screen_mat('screen_' + variant)
    tv, scr = crt_tv((0, 1.80, shi[2]), 0.0, 0.84, scr_m, name='TV_' + variant)
    R['tv'], R['screen'], R['screen_mat'] = tv, scr, scr_m
    # side table + lamp next to the couch
    st = ph('side_table_01', loc=(1.55, -1.15, 0), size=(0, 0.5))
    lo, hi = bounds(ph_meshes(st))
    lamp, L = table_lamp((1.55, -1.15, hi[2]))
    R['lamp_light'] = L
    ph('potted_plant_01', loc=(-2.1, 1.9, 0), size=(2, 1.2))
    ct = ph('CoffeeTable_01', loc=(0, 0.35, 0), size=(0, 0.95))
    R['coffee'] = ct
    if variant == 'A':
        ph('throw_pillows_01', loc=(-0.75, -1.25, 0.47), rot_z=math.pi, size=(0, 0.5))
    # wall clock (hands animated by the shot) on the right wall
    clk = wall_clock((X1 - 0.07, 0.6, 1.85), -math.pi / 2)
    R['clock'] = clk
    # moonlight through the window + cool rim from behind
    moon = light('SUN', (0, 0, 10), 0.6, (0.55, 0.65, 1.0), rot=(math.radians(62), 0, math.radians(180)), name='moon')
    moon.data.angle = math.radians(1.0)
    R['moon'] = moon
    rim = light('AREA', (0, -2.0, 2.0), 40, (0.5, 0.62, 1.0), 1.2, name='rim')
    aim_at(rim, (0, -0.9, 1.0)); R['rim'] = rim
    # TV glow on the faces (driven with the feed)
    glow = light('AREA', (0, 1.28, shi[2] + 0.5), 30, (0.6, 0.75, 1.0), 0.5, name='tv_glow')
    aim_at(glow, (0, -1.1, 1.0)); R['glow'] = glow
    return R


def wall_clock(loc, rot_z, size=0.36):
    clk = ph('wall_clock', loc=loc, rot_z=rot_z, size=(0, size), ground=False)
    img = bpy.data.images.load(ROOT + '/tex/wall_clock_diff_clean.jpg', check_existing=True)
    for o in ph_meshes(clk):
        for m in o.data.materials:
            for n in m.node_tree.nodes:
                if n.type == 'TEX_IMAGE' and 'diff' in n.image.name:
                    n.image = img
    return clk


def clock_hand(clk, which):
    return [o for o in ph_meshes(clk) if o.name.startswith('wall_clock_' + which)][0]


def clock_hands(clock_root):
    """separate the second hand so it can tick; returns the hand objects found"""
    return [o for o in ph_meshes(clock_root)]


# ---------------------------------------------------------------- exterior
def house(name, origin, w, d, h, brick, roof_m, win_m, dark_win, rng, lit=0.6, front_window=None):
    """simple Chicago brick two-flat: box + gable roof + windows (lit or dark).
    origin = front-left-bottom corner; the front faces -Y."""
    x, y, z = origin
    parts = [box(name, (x + w / 2, y + d / 2, z + h / 2), (w, d, h), brick)]
    # gable roof
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=1, depth=1, location=(x + w / 2, y + d / 2, z + h + 0.9))
    r = bpy.context.object; r.name = name + '_roof'; r.rotation_euler = (0, 0, math.pi / 4)
    r.scale = (w * 0.75, d * 0.75, 1.8); r.data.materials.append(roof_m); parts.append(r)
    floors = max(1, int(h // 3.0))
    for fl in range(floors):
        for i in range(max(1, int(w // 2.2))):
            cx = x + (i + 0.5) * w / max(1, int(w // 2.2))
            cz = z + fl * 3.0 + 1.6
            if front_window and abs(cx - front_window[0]) < 1.0 and fl == 0:
                continue
            m = win_m if rng.random() < lit else dark_win
            parts.append(box(name + '_w', (cx, y - 0.02, cz), (1.0, 0.04, 1.3), m))
    return parts


def tower(loc, height=180):
    """lattice broadcast tower with blinking red beacons; returns beacon materials"""
    steel = mat('tower_steel', (0.18, 0.18, 0.2), 0.5, 0.8)
    x, y, z = loc
    parts = []
    n = 24
    for k in range(3):                      # 3 legs tapering
        a = k * 2 * math.pi / 3
        for i in range(n):
            z0, z1 = z + height * i / n, z + height * (i + 1) / n
            r0, r1 = 6 * (1 - i / n) + 1, 6 * (1 - (i + 1) / n) + 1
            p0 = Vector((x + r0 * math.cos(a), y + r0 * math.sin(a), z0))
            p1 = Vector((x + r1 * math.cos(a), y + r1 * math.sin(a), z1))
            parts.append(_strut(p0, p1, 0.35, steel))
            b = a + 2 * math.pi / 3
            q1 = Vector((x + r1 * math.cos(b), y + r1 * math.sin(b), z1))
            parts.append(_strut(p0, q1, 0.12, steel))
    beacons = []
    for i, frac in enumerate((0.33, 0.66, 1.0)):
        m = emit_mat(f'beacon{i}', (1.0, 0.05, 0.02), 60)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=1.0 if frac == 1.0 else 0.7, location=(x, y, z + height * frac + 1.5))
        s = bpy.context.object; s.data.materials.append(m); beacons.append(m)
    mast = cyl('mast', (x, y, z + height + 8), 0.4, 16, steel, verts=8)
    return beacons


def _strut(p0, p1, r, m):
    d = p1 - p0
    o = cyl('strut', (p0 + p1) / 2, r, d.length, m, verts=6)
    o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    return o


def window_shader(name, lit_frac=0.45, seed=0.0, warm=(1.0, 0.7, 0.35), scale=(0.33, 0.33, 0.28)):
    """procedural facade: grid of windows, a fraction glowing warm; for the big city"""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.05, 0.05, 0.06, 1); b.inputs['Roughness'].default_value = 0.8
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = scale
    nt.links.new(tc.outputs['Object'], mp.inputs[0])
    br = nt.nodes.new('ShaderNodeTexBrick')
    br.inputs['Mortar Size'].default_value = 0.25; br.inputs['Scale'].default_value = 1.0
    br.offset = 0.0; br.squash = 1.0
    br.inputs['Brick Width'].default_value = 1.0; br.inputs['Row Height'].default_value = 1.0
    br.inputs['Color1'].default_value = (1, 1, 1, 1); br.inputs['Color2'].default_value = (1, 1, 1, 1)
    br.inputs['Mortar'].default_value = (0, 0, 0, 1)
    nt.links.new(mp.outputs[0], br.inputs['Vector'])
    # per-window random: snap coords to cells
    sn = nt.nodes.new('ShaderNodeVectorMath'); sn.operation = 'SNAP'; sn.inputs[1].default_value = (1, 1, 1)
    nt.links.new(mp.outputs[0], sn.inputs[0])
    wn = nt.nodes.new('ShaderNodeTexWhiteNoise'); wn.noise_dimensions = '3D'
    nt.links.new(sn.outputs[0], wn.inputs['Vector'])
    gt = nt.nodes.new('ShaderNodeMath'); gt.operation = 'LESS_THAN'; gt.inputs[1].default_value = lit_frac
    nt.links.new(wn.outputs['Value'], gt.inputs[0])
    mu = nt.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'
    nt.links.new(gt.outputs[0], mu.inputs[0]); nt.links.new(br.outputs['Fac'], mu.inputs[1])
    # only on walls (not roofs): use the normal's z
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Normal'], sep.inputs[0])
    ab = nt.nodes.new('ShaderNodeMath'); ab.operation = 'ABSOLUTE'; nt.links.new(sep.outputs[2], ab.inputs[0])
    lt = nt.nodes.new('ShaderNodeMath'); lt.operation = 'LESS_THAN'; lt.inputs[1].default_value = 0.5
    nt.links.new(ab.outputs[0], lt.inputs[0])
    mu2 = nt.nodes.new('ShaderNodeMath'); mu2.operation = 'MULTIPLY'
    nt.links.new(mu.outputs[0], mu2.inputs[0]); nt.links.new(lt.outputs[0], mu2.inputs[1])
    col = nt.nodes.new('ShaderNodeMix'); col.data_type = 'RGBA'
    col.inputs[6].default_value = (*warm, 1); col.inputs[7].default_value = (0.7, 0.85, 1.0, 1)
    gt2 = nt.nodes.new('ShaderNodeMath'); gt2.operation = 'LESS_THAN'; gt2.inputs[1].default_value = lit_frac * 0.2
    nt.links.new(wn.outputs['Value'], gt2.inputs[0]); nt.links.new(gt2.outputs[0], col.inputs['Factor'])
    nt.links.new(col.outputs[2], b.inputs['Emission Color'])
    st = nt.nodes.new('ShaderNodeMath'); st.operation = 'MULTIPLY'; st.inputs[1].default_value = 1.3
    nt.links.new(mu2.outputs[0], st.inputs[0]); nt.links.new(st.outputs[0], b.inputs['Emission Strength'])
    return m


def corrugated_set(loc=(0, 0, 0)):
    """the masked man's set: big corrugated metal sheet behind him (rotates), dark studio"""
    iron = mat('corr_iron', (0.62, 0.64, 0.66), 0.32, 0.9)
    x, y, z = loc
    piv = bpy.data.objects.new('sheet_pivot', None); bpy.context.scene.collection.objects.link(piv)
    piv.location = (x, y + 1.6, z + 1.4)
    # corrugation as real geometry: a wave-displaced plane
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=300, y_subdivisions=2, size=1, location=(0, 0, 0))
    sh = bpy.context.object; sh.name = 'metal_sheet'; sh.scale = (9.0, 4.4, 1)
    bpy.ops.object.transform_apply(scale=True)
    for v in sh.data.vertices:
        v.co.z = 0.035 * math.sin(v.co.x * 2 * math.pi / 0.076)
    sh.rotation_euler = (math.pi / 2, 0, 0)
    sh.data.materials.append(iron)
    bpy.ops.object.shade_smooth()
    sh.parent = piv
    key = light('SPOT', (x - 1.8, y - 2.4, z + 2.6), 260, (1.0, 0.95, 0.9), 0.3, name='key', spot=math.radians(55))
    aim_at(key, (x, y, z + 1.5))
    fill = light('AREA', (x + 2.0, y - 1.5, z + 1.6), 60, (0.7, 0.8, 1.0), 1.5, name='fill')
    aim_at(fill, (x, y, z + 1.5))
    rim = light('AREA', (x + 0.4, y + 0.9, z + 2.4), 120, (0.8, 0.9, 1.0), 0.8, name='rimm')
    aim_at(rim, (x, y, z + 1.5))
    sheet_l = light('AREA', (x, y - 0.5, z + 3.3), 90, (0.85, 0.9, 1.0), 2.5, name='sheetlight')
    aim_at(sheet_l, (x, y + 1.6, z + 1.4))
    floor = box('studio_floor', (x, y, z - 0.05), (8, 8, 0.1), mat('studio_floor', (0.03, 0.03, 0.035), 0.7))
    return piv, sh, floor


# ---------------------------------------------------------------- street (exterior of a room)
def street(seed=1, room_house_w=5.5, own_tint=(0.85, 0.6, 0.5)):
    """night street of brick two-flats. The room is at the origin; its house
    front (with the room window) is at y=-2.3. Street at y=-9..-15, houses across at y<-17."""
    rng = np.random.default_rng(seed)
    brick = pbr('brick', 'brick_wall_02', 0.5, tint=(0.85, 0.6, 0.5))
    brick2 = pbr('brick2', 'brick_wall_02', 0.5, tint=(0.6, 0.55, 0.5))
    roof = mat('roof', (0.08, 0.07, 0.07), 0.8)
    winm = emit_mat('win_lit', (1.0, 0.68, 0.35), 3.0)
    winb = emit_mat('win_tv', (0.55, 0.7, 1.0), 2.0)
    dark = mat('win_dark', (0.02, 0.025, 0.035), 0.15, spec=0.8)
    asphalt = pbr('asphalt', 'asphalt_02', 0.25)
    walk = pbr('sidewalk', 'concrete_pavement', 0.4)
    trim = mat('ext_trim', (0.85, 0.82, 0.75), 0.6)
    P = []
    # the room's own house: brick shell around the room, front face at y=-2.3 with the window hole
    X0, X1 = -room_house_w / 2 - 0.2, room_house_w / 2 + 0.2
    own = pbr('brick_own', 'brick_wall_02', 0.5, tint=own_tint)
    P += wall_with_window('facade', X0, X1, -2.32, 0, 6.2, (0.0, 1.5, 0.85, 1.25), own, thick=0.1)
    P.append(box('house_side_l', (X0, 0.2, 3.1), (0.1, 5.0, 6.2), own))
    P.append(box('house_side_r', (X1, 0.2, 3.1), (0.1, 5.0, 6.2), own))
    P.append(box('house_back', (0, 2.65, 3.1), (X1 - X0, 0.1, 6.2), brick))
    P.append(box('house_upper_floor', (0, 0.2, 2.6), (X1 - X0, 5.0, 0.2), roof))
    for cx in (-1.4, 1.4):
        P.append(box('up_w', (cx, -2.39, 4.3), (1.0, 0.04, 1.3), winm if cx < 0 else dark))
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=1, depth=1, location=(0, 0.2, 7.1))
    r = bpy.context.object; r.rotation_euler = (0, 0, math.pi / 4); r.scale = ((X1 - X0) * 0.75, 3.8, 1.8); r.data.materials.append(roof)
    P.append(box('sill', (0, -2.42, 0.82), (1.7, 0.2, 0.06), trim))
    P.append(box('lintel', (0, -2.4, 2.16), (1.7, 0.16, 0.1), trim))
    # neighbours on this side
    for i, x in enumerate((-12.5, -6.5, 6.5, 12.5, 18.5, -18.5)):
        P += house(f'h{i}', (x - 2.7, -2.3, 0), 5.4, 9, 6.2, brick if i % 2 else brick2, roof, winm if rng.random() < 0.5 else winb, dark, rng, 0.45)
    # across the street (front faces +Y): build then rotate 180 deg about each centre
    for i, x in enumerate(np.arange(-24, 30, 6.2)):
        parts = house(f'a{i}', (x - 2.8, -26, 0), 5.6, 9, 6.0 + 3.0 * (i % 3 == 0), brick if i % 2 else brick2, roof, winm, dark, rng, 0.5)
        for p in parts:
            p.location.x = 2 * x - p.location.x
            p.location.y = 2 * (-21.5) - p.location.y
            p.rotation_euler.z += math.pi
        P += parts
    P.append(box('road', (0, -12.5, -0.05), (120, 7.0, 0.1), asphalt))
    P.append(box('walk_n', (0, -6.0, 0.0), (120, 6.0, 0.12), walk))
    P.append(box('walk_s', (0, -19.0, 0.0), (120, 6.0, 0.12), walk))
    P.append(box('ground', (0, 0, -0.12), (400, 400, 0.1), mat('ground', (0.02, 0.03, 0.02), 0.9)))
    lamps = []
    for x in (-15, 0.5, 16):
        l = ph('street_lamp_01', loc=(x + 3.0, -9.3, 0.06), rot_z=0, size=(2, 4.2))
        lamps.append(light('POINT', (x + 3.0, -9.3, 3.9), 250, (1.0, 0.72, 0.4), 0.15, name='streetlight'))
    # tree silhouettes would be nice; keep it clean
    return P


def neighborhood(seed=5, ymin=-210, ymax=-30, xr=170, avoid=((35, -160, 14),)):
    """rows of low houses with a few lit windows, filling the area the camera flies over"""
    rng = np.random.default_rng(seed)
    wm = window_shader('nb_windows', 0.12, scale=(0.45, 0.45, 0.38))
    roof = mat('nb_roof', (0.06, 0.055, 0.055), 0.8)
    for y in np.arange(ymin, ymax, 14.0):
        for x in np.arange(-xr, xr, 7.0):
            if any(abs(x - ax) < r and abs(y - ay) < r for ax, ay, r in avoid):
                continue
            h = rng.uniform(5, 7.5); w = rng.uniform(5, 6.4); d = rng.uniform(8, 10)
            box('nb', (x, y, h / 2), (w, d, h), wm)
            bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=1, depth=1, location=(x, y, h + 0.9))
            r = bpy.context.object; r.rotation_euler = (0, 0, math.pi / 4); r.scale = (w * 0.75, d * 0.75, 1.8); r.data.materials.append(roof)
    # street lights along the cross streets
    sl = emit_mat('nb_streetlight', (1.0, 0.7, 0.35), 30)
    for y in np.arange(ymin + 7, ymax, 14.0):
        for x in np.arange(-xr, xr, 21.0):
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.25, location=(x + 3.5, y, 4.0), segments=8, ring_count=4)
            bpy.context.object.data.materials.append(sl)


def city_far(seed=3, count=260, yr=(-420, -120), clear=0.0):
    """far skyline blocks with lit windows"""
    rng = np.random.default_rng(seed)
    wm = window_shader('far_windows', 0.22)
    for i in range(count):
        x = rng.uniform(-300, 300); y = rng.uniform(*yr)
        if (abs(x - 40) < 20 and abs(y + 200) < 20) or math.hypot(x, y) < clear:
            continue
        w = rng.uniform(10, 26); h = rng.uniform(8, 60) * (1.8 if rng.random() < 0.08 else 1)
        box('far', (x, y, h / 2), (w, rng.uniform(10, 26), h), wm)


# ---------------------------------------------------------------- FBI office (daytime)
def fbi_office():
    R = {}
    wall = pbr('office_wall', 'plastered_wall_02', 0.8, tint=(0.85, 0.85, 0.78))
    floor = pbr('office_floor', 'dirty_carpet', 1.2, tint=(0.35, 0.38, 0.45))
    ceil = pbr('office_ceil', 'white_plaster_02', 1.0)
    X0, X1, Y0, Y1, H = -3.0, 3.0, -2.5, 2.5, 2.8
    box('o_floor', (0, 0, -0.05), (6.3, 5.3, 0.1), floor)
    box('o_ceil', (0, 0, H + 0.05), (6.3, 5.3, 0.1), ceil)
    box('o_back', (0, Y1, H / 2), (6, 0.12, H), wall)
    wall_with_window('o_left', -2.5, 2.5, 0, 0, H, (0.0, 2.0, 0.9, 1.4), wall)
    for o in [o for o in bpy.data.objects if o.name.startswith('o_left')]:
        o.rotation_euler.z = math.pi / 2; o.location = (X0, o.location.x, o.location.z)
    box('o_right', (X1, 0, H / 2), (0.12, 5, H), wall)
    box('o_front', (0, Y0, H / 2), (6, 0.12, H), wall)
    sky = plane('o_sky', (X0 - 1.5, 0, 1.6), (6, 4), emit_mat('daysky', (0.75, 0.85, 1.0), 2.5), rot=(math.pi / 2, 0, math.pi / 2))
    sun = light('SUN', (0, 0, 5), 4.0, (1.0, 0.95, 0.85), rot=(math.radians(55), 0, math.radians(-70)), name='daysun')
    sky = light('AREA', (X0 + 0.3, 0, 1.6), 300, (0.85, 0.9, 1.0), 2.0, name='window_fill')
    aim_at(sky, (2, 0, 1.0))
    ceil_l = light('AREA', (0, 0, H - 0.05), 220, (1.0, 0.97, 0.9), 2.5, name='ceiling_panel')
    ceil_l.rotation_euler = (0, 0, 0)
    desk = ph('metal_office_desk', loc=(0, 0.6, 0), rot_z=math.pi, size=(0, 1.8))
    R['desk'] = desk
    lo, hi = bounds(ph_meshes(desk)); R['desk_top'] = hi[2]
    lamp = ph('desk_lamp_arm_01', loc=(0.7, 0.85, hi[2]), rot_z=math.radians(200), size=(2, 0.6))
    for k, (x, y) in enumerate(((2.3, 1.9), (2.3, 1.4), (1.85, 1.9))):
        ph('cardboard_box_01', loc=(x, y, 0 if k < 2 else 0), rot_z=k * 0.3, size=(0, 0.45))
    b3 = ph('cardboard_box_01', loc=(2.3, 1.9, 0.34), rot_z=0.5, size=(0, 0.42))
    # TV + VCR on the desk
    vcr, slot = vcr_deck((-0.35, 0.75, hi[2]))
    R['vcr'], R['vcr_slot'] = vcr, slot
    tvm = tv_screen_mat('office_screen', color=(0.1, 0.12, 0.2), strength=0.6)
    tv, scr = crt_tv((-0.35, 0.78, hi[2] + 0.1), 0.0, 0.5, tvm, name='TV_office')
    R['tv'], R['screen_mat'] = tv, tvm
    # corkboard on the back wall
    R['cork'] = corkboard((0.0, Y1 - 0.08, 1.55))
    plant = ph('potted_plant_01', loc=(-2.4, 2.0, 0), size=(2, 1.3))
    R['bounds'] = (X0, X1, Y0, Y1, H)
    return R


def vcr_deck(loc):
    x, y, z = loc
    body = mat('vcr_body', (0.04, 0.04, 0.045), 0.35, 0.3)
    face = mat('vcr_face', (0.12, 0.12, 0.13), 0.3, 0.6)
    led = emit_mat('vcr_led', (0.2, 1.0, 0.4), 4)
    v = box('VCR', (x, y, z + 0.05), (0.42, 0.32, 0.1), body, bevel=0.004)
    box('VCR_face', (x, y + 0.161 * -1 * -1, z + 0.05), (0.40, 0.004, 0.08), face)   # placeholder replaced below
    bpy.data.objects.remove(bpy.data.objects['VCR_face'])
    f = box('VCR_face', (x, y - 0.161, z + 0.05), (0.40, 0.004, 0.08), face)
    slot = box('VCR_slot', (x - 0.05, y - 0.164, z + 0.065), (0.2, 0.004, 0.028), mat('slot', (0.0, 0.0, 0.0), 0.8))
    for k in range(5):
        box('VCR_btn', (x + 0.08 + k * 0.022, y - 0.165, z + 0.035), (0.016, 0.006, 0.01), mat('btn', (0.5, 0.5, 0.52), 0.4))
    box('VCR_led', (x + 0.15, y - 0.165, z + 0.072), (0.02, 0.004, 0.008), led)
    return v, slot


def vhs_tape(name='VHS'):
    shell = mat('vhs_shell', (0.02, 0.02, 0.022), 0.35)
    lab = mat('vhs_label', (0.85, 0.83, 0.78), 0.7)       # plain label, nothing written
    win = mat('vhs_window', (0.1, 0.08, 0.06), 0.2)
    t = box(name, (0, 0, 0), (0.187, 0.025, 0.103), shell, bevel=0.002)
    l = box(name + '_label', (0, -0.0128, 0.012), (0.15, 0.001, 0.055), lab); l.parent = t
    w = box(name + '_win', (0, 0.0128, 0.0), (0.09, 0.001, 0.03), win); w.parent = t
    return t


def corkboard(loc):
    x, y, z = loc
    cork = pbr('cork', 'dirty_carpet', 3.0, tint=(0.75, 0.52, 0.32))
    frame = mat('cork_frame', (0.25, 0.15, 0.08), 0.5)
    board = box('corkboard', (x, y, z), (1.6, 0.03, 1.0), cork)
    for sx, sz, w, h in ((0, 0.515, 1.66, 0.04), (0, -0.515, 1.66, 0.04), (-0.81, 0, 0.04, 1.06), (0.81, 0, 0.04, 1.06)):
        box('cork_fr', (x + sx, y - 0.005, z + sz), (w, 0.045, h), frame)
    card = mat('card', (0.93, 0.92, 0.86), 0.8)
    card2 = mat('card_y', (0.95, 0.88, 0.55), 0.8)
    pin = mat('pin', (0.8, 0.05, 0.05), 0.3)
    rng = np.random.default_rng(7)
    pins = []
    spots = [(-0.6, 0.3), (-0.25, 0.32), (0.45, 0.28), (0.62, -0.05), (-0.55, -0.2), (-0.15, -0.3), (0.3, -0.3), (0.62, 0.32)]
    for k, (cx, cz) in enumerate(spots):
        c = box('card', (x + cx, y - 0.018, z + cz), (0.2, 0.002, 0.13), card if k % 3 else card2)
        c.rotation_euler.y = rng.uniform(-0.12, 0.12)
        pp = cyl('pin', (x + cx, y - 0.024, z + cz + 0.045), 0.008, 0.01, pin, rot=(math.pi / 2, 0, 0), verts=10)
        pins.append(Vector((x + cx, y - 0.03, z + cz + 0.045)))
    # red string between pins and the centre (the photo goes at the centre)
    centre = Vector((x + 0.08, y - 0.03, z + 0.02))
    smat = mat('string', (0.7, 0.03, 0.03), 0.6)
    for p in pins:
        d = centre - p
        s = cyl('string', (p + centre) / 2, 0.0018, d.length, smat, verts=6)
        s.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    return dict(board=board, centre=centre, y=y - 0.016)


# ---------------------------------------------------------------- TV station control room
def control_room(feed_mat):
    R = {}
    wall = mat('cr_wall', (0.12, 0.12, 0.14), 0.7)
    floor = pbr('cr_floor', 'dirty_carpet', 1.0, tint=(0.25, 0.25, 0.3))
    box('cr_floor', (0, 0, -0.05), (8, 7, 0.1), floor)
    box('cr_ceil', (0, 0, 3.0), (8, 7, 0.1), mat('cr_ceil', (0.2, 0.2, 0.2), 0.8))
    box('cr_back', (0, 2.6, 1.5), (8, 0.12, 3.0), wall)
    box('cr_l', (-3.5, 0, 1.5), (0.12, 7, 3.0), wall)
    box('cr_r', (3.5, 0, 1.5), (0.12, 7, 3.0), wall)
    box('cr_f', (0, -3.4, 1.5), (8, 0.12, 3.0), wall)
    # monitor wall: 3 rows x 5 CRTs on a rack, all showing the masked man (frozen)
    rack = mat('rack', (0.05, 0.05, 0.06), 0.4, 0.5)
    box('rack', (0, 2.35, 1.45), (4.6, 0.5, 2.3), rack)
    screens = []
    for r in range(3):
        for c in range(5):
            x = -1.84 + c * 0.92; z = 0.58 + r * 0.72
            tv, scr = crt_tv((x, 2.05, z), 0.0, 0.62, feed_mat, name=f'mon{r}{c}')
            for o in tv.children:
                if '_ant' in o.name or '_ear' in o.name:
                    o.hide_render = True
            screens.append(scr)
    # mixing desk: slanted console with fader rows, knobs, lit buttons
    desk_m = mat('console', (0.16, 0.16, 0.18), 0.4, 0.3)
    top_m = mat('console_top', (0.08, 0.08, 0.09), 0.5)
    box('console_base', (0, 0.6, 0.38), (3.2, 0.8, 0.76), desk_m)
    top = box('console_top', (0, 0.62, 0.8), (3.2, 0.85, 0.06), top_m)
    top.rotation_euler.x = math.radians(-10)
    R['console_top'] = top
    knob = mat('knob', (0.7, 0.7, 0.72), 0.3, 0.8)
    fader = mat('fader', (0.85, 0.85, 0.85), 0.4)
    btn_cols = [(1.0, 0.15, 0.1), (0.1, 1.0, 0.3), (1.0, 0.8, 0.1), (0.2, 0.5, 1.0)]
    rng = np.random.default_rng(4)
    import mathutils
    rot = mathutils.Matrix.Rotation(math.radians(-10), 3, 'X')
    base = Vector((0, 0.62, 0.8))
    for i in range(24):
        for row in range(4):
            lx = -1.45 + i * 0.126; ly = -0.3 + row * 0.18
            p = base + rot @ Vector((lx, ly, 0.035))
            if row == 0:
                o = box('fader', p + rot @ Vector((0, 0, 0.012)), (0.02, 0.05, 0.018), fader)
            elif row == 3:
                o = box('btn', p, (0.04, 0.03, 0.012), emit_mat(f'btn{i % 4}', btn_cols[(i + row) % 4], 3.0) if rng.random() < 0.5 else knob)
            else:
                o = cyl('knob', p + rot @ Vector((0, 0, 0.012)), 0.014, 0.024, knob, verts=12)
            o.rotation_euler.x = math.radians(-10)
    light('AREA', (0, -1.5, 2.9), 120, (0.8, 0.85, 1.0), 3.0, name='cr_top')
    glow = light('AREA', (0, 1.6, 1.4), 90, (0.7, 0.8, 1.0), 3.5, name='cr_glow'); aim_at(glow, (0, -1, 1.2))
    rim = light('AREA', (-2.0, 1.8, 2.4), 80, (0.6, 0.7, 1.0), 1.0, name='cr_rim'); aim_at(rim, (0, -0.2, 1.3))
    R['screens'] = screens
    return R


# ---------------------------------------------------------------- flyswatter, phone, popcorn
def flyswatter(name='swatter'):
    handle = mat('sw_handle', (0.9, 0.75, 0.1), 0.5)
    head = mat('sw_head', (0.1, 0.55, 0.15), 0.6)
    h = cyl(name, (0, 0, 0), 0.007, 0.42, handle, verts=10)
    p = box(name + '_head', (0, 0, 0.27), (0.12, 0.004, 0.13), head, bevel=0.01)
    p.parent = h
    # mesh holes pattern via a wireframe-ish second plate is overkill; plain plastic head
    return h


def smartphone(name='phone'):
    body = mat('ph_body', (0.02, 0.02, 0.025), 0.25, 0.6)
    p = box(name, (0, 0, 0), (0.072, 0.0085, 0.15), body, bevel=0.006)
    # blurred screen content: soft colour blobs, nothing readable
    m = bpy.data.materials.new('ph_screen'); m.use_nodes = True
    nt = m.node_tree; nt.nodes.remove(nt.nodes['Principled BSDF'])
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.name = 'SCROLL'
    nt.links.new(tc.outputs['Generated'], mp.inputs[0])
    wv = nt.nodes.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'Z'
    wv.inputs['Scale'].default_value = 2.2; wv.inputs['Distortion'].default_value = 0.0
    nt.links.new(mp.outputs[0], wv.inputs['Vector'])
    cr = nt.nodes.new('ShaderNodeValToRGB')
    cr.color_ramp.elements[0].color = (0.85, 0.88, 0.95, 1); cr.color_ramp.elements[1].color = (0.35, 0.5, 0.8, 1)
    cr.color_ramp.elements[0].position = 0.45; cr.color_ramp.elements[1].position = 0.75
    nt.links.new(wv.outputs['Fac'], cr.inputs[0])
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs[1].default_value = 2.5
    nt.links.new(cr.outputs[0], em.inputs[0]); nt.links.new(em.outputs[0], nt.nodes['Material Output'].inputs[0])
    s = box(name + '_screen', (0, -0.0044, 0), (0.064, 0.0005, 0.138), m)
    s.parent = p
    return p, m


def popcorn_bowl(name='bowl'):
    b = ph('wooden_bowl_01', size=(0, 0.30))
    b.name = name
    lo, hi = bounds(ph_meshes(b))
    pop = mat('popcorn', (0.98, 0.92, 0.7), 0.8)
    rng = np.random.default_rng(2)
    kernels = []
    for i in range(150):
        a = rng.uniform(0, 2 * math.pi); r = 0.11 * math.sqrt(rng.random())
        z = hi[2] - 0.02 + rng.uniform(0, 0.045) - r * 0.3
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=rng.uniform(0.011, 0.016), location=(r * math.cos(a), r * math.sin(a), z))
        k = bpy.context.object; k.data.materials.append(pop); k.parent = b
        kernels.append(k)
    return b


def moon(loc, r=6.0):
    m = emit_mat('moon', (0.85, 0.9, 1.0), 8.0)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=32, ring_count=16)
    o = bpy.context.object; o.name = 'MOON'; o.data.materials.append(m)
    return o
