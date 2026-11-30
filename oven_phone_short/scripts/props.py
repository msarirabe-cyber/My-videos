"""Props built in code (no model available): microwave, smartphone (+ scorched copy),
monitor, keyboard, mouse. Real sizes, bevelled edges, real materials, no logos."""
from scene import *


def _rr_profile(w, h, r, n=8):
    """rounded-rectangle outline points (x, y) centred on 0"""
    pts = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def rr_slab(name, w, h, t, r, mat=None, parent=None, bevel=0.0015):
    """rounded-rect slab lying in XY, thickness t along Z (bottom at z=0)"""
    bm = bmesh.new()
    vs = [bm.verts.new((x, y, 0)) for x, y in _rr_profile(w, h, r)]
    f = bm.faces.new(vs)
    ext = bmesh.ops.extrude_face_region(bm, geom=[f])
    for v in ext['geom']:
        if isinstance(v, bmesh.types.BMVert):
            v.co.z = t
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = mesh_obj(name, bm, mat, parent)
    if bevel:
        md = o.modifiers.new('bev', 'BEVEL'); md.width = bevel; md.segments = 3; md.limit_method = 'ANGLE'
        md.angle_limit = math.radians(50)
    for p in o.data.polygons:
        p.use_smooth = True
    o.modifiers.new('wn', 'WEIGHTED_NORMAL').keep_sharp = True
    return o


# --------------------------------------------------------------------------
# microwave  (origin = centre of the footprint, on the counter; door faces -Y)
# --------------------------------------------------------------------------
MW = dict(W=0.50, H=0.30, D=0.40, cav_x=(-0.225, 0.095), cav_z=(0.045, 0.255), cav_back=0.155)


def build_microwave(loc, yaw=0.0):
    W, H, D = MW['W'], MW['H'], MW['D']
    root = bpy.data.objects.new('Microwave', None); link(root)
    root.location = loc; root.rotation_euler = (0, 0, yaw)
    steel = brushed_steel()
    black = pmat('mw_black', (0.012, 0.012, 0.014), 0.25, coat=0.6)
    enamel = pmat('mw_enamel', (0.72, 0.72, 0.70), 0.45)
    rubber = pmat('rubber', (0.02, 0.02, 0.02), 0.8)
    # outer shell (steel) with the cavity cut out
    shell = rbox('MW_shell', (W, D, H), (0, 0, H / 2), 0.012, steel, root, segs=4)
    cx0, cx1 = MW['cav_x']; cz0, cz1 = MW['cav_z']
    fy = -D / 2
    cav_d = D - 0.07
    cut = rbox('MW_cut', (cx1 - cx0 + 0.004, cav_d + 0.052, cz1 - cz0 + 0.004), ((cx0 + cx1) / 2, fy + (cav_d - 0.05) / 2 + 0.001, (cz0 + cz1) / 2), 0.0, None, root)
    cut.hide_render = True; cut.hide_viewport = True; cut.display_type = 'WIRE'
    bo = shell.modifiers.new('cav', 'BOOLEAN'); bo.object = cut; bo.operation = 'DIFFERENCE'; bo.solver = 'EXACT'
    shell.modifiers.move(len(shell.modifiers) - 1, 0)
    # cavity liner (enamel, visible from inside)
    bm = bmesh.new()
    x0, x1, y0, y1, z0, z1 = cx0, cx1, fy + 0.001, fy + cav_d, cz0, cz1
    V = [bm.verts.new(c) for c in ((x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1))]
    for f in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 4, 7, 3), (1, 2, 6, 5), (3, 7, 6, 2)):   # floor, ceiling, left, right, back (normals inward)
        bm.faces.new([V[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        f.normal_flip()
    liner = mesh_obj('MW_liner', bm, enamel, root)
    # front panel (black glass) right of the door, with display, keypad and start button
    px0, px1 = cx1 + 0.03, W / 2 - 0.006
    panel = rbox('MW_panel', (px1 - px0, 0.006, H - 0.03), ((px0 + px1) / 2, fy - 0.002, H / 2), 0.002, black, root)
    disp_m = pmat('mw_display', (0.01, 0.02, 0.015), 0.15, emit=(0.2, 1.0, 0.5), estr=0.0)
    disp = rbox('MW_display', (px1 - px0 - 0.03, 0.003, 0.028), ((px0 + px1) / 2, fy - 0.0055, H - 0.055), 0.001, disp_m, root)
    keym = pmat('mw_key', (0.33, 0.34, 0.36), 0.35, 0.6)
    keys = []
    kw = (px1 - px0 - 0.034) / 3
    for i in range(4):
        for j in range(3):
            k = rbox(f'MW_key{i}{j}', (kw - 0.006, 0.006, 0.018), (px0 + 0.017 + kw * (j + 0.5), fy - 0.007, H - 0.10 - i * 0.026), 0.002, keym, root)
            keys.append(k)
    startm = pmat('mw_start', (0.06, 0.32, 0.12), 0.3, emit=(0.2, 1.0, 0.3), estr=0.0)
    start = rbox('MW_start', (px1 - px0 - 0.034, 0.008, 0.026), ((px0 + px1) / 2, fy - 0.008, 0.052), 0.003, startm, root)
    # feet
    for a in (-1, 1):
        for b in (-1, 1):
            cyl('MW_foot', 0.012, 0.008, (a * (W / 2 - 0.04), b * (D / 2 - 0.04), 0.004), rubber, root, 16)
    # side vents
    for i in range(7):
        rbox(f'MW_vent{i}', (0.004, 0.10, 0.004), (W / 2 + 0.0005, 0.04, 0.12 + i * 0.016), 0.001, black, root)
    # door: hinge on the left edge; door spans the cavity + frame
    hinge = bpy.data.objects.new('MW_hinge', None); link(hinge); hinge.parent = root
    hinge.location = (-W / 2 + 0.004, fy - 0.004, 0)
    dw, dh, dt = cx1 + 0.022 - (-W / 2 + 0.004), H - 0.012, 0.03
    door = rbox('MW_door', (dw, dt, dh), (dw / 2, -dt / 2, H / 2), 0.006, black, hinge, segs=3)
    # window: tinted glass with a perforated screen
    win_w, win_h = dw - 0.075, dh - 0.085
    glass = pmat('mw_glass', (0.05, 0.05, 0.05), 0.08, trans=0.0, alpha=1.0)
    nt = glass.node_tree; b = nt.nodes['Principled BSDF']
    # perforated metal screen: dots let light through (transparent), between them black
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (260, 260, 260)
    wav = nt.nodes.new('ShaderNodeTexVoronoi'); wav.feature = 'F1'; wav.inputs['Randomness'].default_value = 0.0
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], wav.inputs['Vector'])
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.36; mr.inputs['From Max'].default_value = 0.42
    mr.inputs['To Min'].default_value = 0.0; mr.inputs['To Max'].default_value = 0.62      # holes see-through, mesh between (2 faces)
    nt.links.new(wav.outputs['Distance'], mr.inputs['Value'])
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mix = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(mr.outputs['Result'], mix.inputs[0]); nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(b.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], nt.nodes['Material Output'].inputs['Surface'])
    glass.blend_method = 'HASHED'
    win = rbox('MW_window', (win_w, dt + 0.002, win_h), (0.035 + win_w / 2, -dt / 2, H / 2), 0.0, None, hinge)
    win.hide_render = True; win.hide_viewport = True
    bd = door.modifiers.new('win', 'BOOLEAN'); bd.object = win; bd.operation = 'DIFFERENCE'; bd.solver = 'EXACT'
    door.modifiers.move(len(door.modifiers) - 1, 0)
    pane = rbox('MW_pane', (win_w + 0.004, 0.004, win_h + 0.004), (0.035 + win_w / 2, -dt * 0.45, H / 2), 0.0, glass, hinge)
    # handle: vertical bar on the right edge of the door (steel)
    hx = dw - 0.016
    for z in (H / 2 - 0.09, H / 2 + 0.09):
        rbox('MW_handle_post', (0.014, 0.022, 0.014), (hx, -dt - 0.011, z), 0.003, steel, hinge)
    handle = rbox('MW_handle', (0.018, 0.016, 0.21), (hx, -dt - 0.026, H / 2), 0.006, steel, hinge, segs=4)
    # turntable: roller ring + glass plate (plate pivot = cavity centre)
    tcx, tcy = (cx0 + cx1) / 2, fy + cav_d / 2
    for i in range(3):
        a = math.radians(120 * i + 30)
        cyl('MW_roller', 0.006, 0.006, (tcx + 0.09 * math.cos(a), tcy + 0.09 * math.sin(a), cz0 + 0.006), pmat('mw_roll', (0.1, 0.1, 0.1), 0.6), root, 16, rot=(0, math.pi / 2, a))
    plate_piv = bpy.data.objects.new('MW_plate_pivot', None); link(plate_piv); plate_piv.parent = root
    plate_piv.location = (tcx, tcy, cz0 + 0.012)
    gl = pmat('mw_plate', (0.85, 0.9, 0.88), 0.02, trans=1.0, ior=1.5)
    plate = cyl('MW_plate', 0.135, 0.006, (0, 0, 0.003), gl, plate_piv, 64, bevel=0.002)
    hub = cyl('MW_hub', 0.012, 0.012, (tcx, tcy, cz0 + 0.003), pmat('mw_roll', (0.1, 0.1, 0.1), 0.6), root, 16)
    # inside light (off until START)
    lamp = point('MW_lamp', (0, 0, 0), 0.0, (1.0, 0.85, 0.6), 0.02)
    lamp.parent = root; lamp.location = (cx1 - 0.02, fy + cav_d * 0.6, cz1 - 0.012)
    lampb = rbox('MW_lampcover', (0.04, 0.03, 0.004), (cx1 - 0.03, fy + cav_d * 0.6, cz1 - 0.002), 0.001,
                 pmat('mw_lampmat', (0.9, 0.85, 0.7), 0.3, emit=(1, 0.85, 0.6), estr=0.0), root)
    return dict(root=root, shell=shell, liner=liner, door=door, hinge=hinge, handle=handle, plate_pivot=plate_piv,
                start=start, lamp=lamp, lampmat=bpy.data.materials['mw_lampmat'], display=disp_m, startmat=startm,
                cav=(cx0, cx1, fy, fy + cav_d, cz0, cz1), plate_top=cz0 + 0.012 + 0.006)


# --------------------------------------------------------------------------
# smartphone  (origin = centre of the back face; lies flat, screen up)
# --------------------------------------------------------------------------
def build_phone(name='Phone', scorched=False):
    L, Wd, T = 0.162, 0.077, 0.0085
    root = bpy.data.objects.new(name, None); link(root)
    if not scorched:
        body_m = pmat('phone_frame', (0.08, 0.09, 0.12), 0.25, 1.0)
        back_m = pmat('phone_back', (0.03, 0.05, 0.11), 0.18, 0.0, coat=1.0)
        scr_m = pmat('phone_screen', (0.005, 0.005, 0.007), 0.05, coat=1.0)
    else:
        body_m = back_m = scr_m = char_material()
    body = rr_slab(name + '_body', Wd, L, T, 0.010, body_m, root, 0.0015)
    body.location = (0, 0, 0)
    back = rr_slab(name + '_back', Wd - 0.002, L - 0.002, 0.0006, 0.0095, back_m, root, 0.0)
    back.location = (0, 0, -0.0003)
    scr = rr_slab(name + '_screen', Wd - 0.003, L - 0.003, 0.0006, 0.009, scr_m, root, 0.0)
    scr.location = (0, 0, T - 0.0002)
    # camera bump on the back (3 lenses)
    lens_m = pmat('phone_lens', (0.0, 0.0, 0.0), 0.05, coat=1.0) if not scorched else body_m
    bump = rr_slab(name + '_bump', 0.032, 0.032, 0.0015, 0.007, body_m, root, 0.0006)
    bump.location = (Wd / 2 - 0.022, L / 2 - 0.022, -0.0015)
    for dx, dy in ((-0.007, 0.007), (0.007, 0.007), (-0.007, -0.007)):
        cyl(name + '_lens', 0.0045, 0.0018, (Wd / 2 - 0.022 + dx, L / 2 - 0.022 + dy, -0.0018), lens_m, root, 24)
    # side buttons
    for z, l in ((0.025, 0.02), (0.055, 0.012)):
        rbox(name + '_btn', (0.0012, l, 0.003), (Wd / 2 + 0.0004, z, T / 2), 0.0004, body_m, root)
    if scorched:
        # keep the real phone shape (thin slab, rounded corners, camera bump, buttons) so it reads as a
        # phone; only a slight heat warp. Burn marks come from the materials (soot, cracked glass).
        for c in root.children:
            if c.type == 'MESH':
                tex2 = bpy.data.textures.get('warp') or bpy.data.textures.new('warp', 'CLOUDS')
                tex2.noise_scale = 0.08
                dw = c.modifiers.new('warp', 'DISPLACE'); dw.texture = tex2; dw.strength = 0.0015
                dw.texture_coords = 'GLOBAL'; dw.direction = 'Z'
        scr.data.materials[0] = cracked_screen()
        for c in root.children:
            if c.name.startswith(name + '_lens'):
                c.data.materials[0] = pmat('burnt_lens', (0.0, 0.0, 0.0), 0.15, coat=0.5)
    return root


def cracked_screen():
    """black glass: a few thin dark-grey cracks from one impact corner, soot smudges"""
    m = bpy.data.materials.get('cracked_screen')
    if m:
        return m
    m = pmat('cracked_screen', (0.004, 0.004, 0.005), 0.08, coat=1.0)
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    # impact point near one corner: cracks only within ~5 cm of it, thinner further out
    imp = nt.nodes.new('ShaderNodeVectorMath'); imp.operation = 'DISTANCE'
    imp.inputs[1].default_value = (0.022, 0.045, 0.0)
    nt.links.new(tc.outputs['Object'], imp.inputs[0])
    # warped coordinates -> irregular, non-tiled crack lines
    wn = nt.nodes.new('ShaderNodeTexNoise'); wn.inputs['Scale'].default_value = 60; wn.inputs['Detail'].default_value = 3
    nt.links.new(tc.outputs['Object'], wn.inputs['Vector'])
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'VECTOR'; mix.inputs['Factor'].default_value = 0.012
    nt.links.new(tc.outputs['Object'], mix.inputs[4]); nt.links.new(wn.outputs['Color'], mix.inputs[5])
    vo = nt.nodes.new('ShaderNodeTexVoronoi'); vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs['Scale'].default_value = 30
    nt.links.new(mix.outputs[1], vo.inputs['Vector'])
    width = nt.nodes.new('ShaderNodeMapRange')       # crack half-width shrinks with distance from impact
    width.inputs['From Min'].default_value = 0.0; width.inputs['From Max'].default_value = 0.06
    width.inputs['To Min'].default_value = 0.022; width.inputs['To Max'].default_value = 0.0
    nt.links.new(imp.outputs['Value'], width.inputs['Value'])
    lt = nt.nodes.new('ShaderNodeMath'); lt.operation = 'LESS_THAN'
    nt.links.new(vo.outputs['Distance'], lt.inputs[0]); nt.links.new(width.outputs['Result'], lt.inputs[1])
    crack = nt.nodes.new('ShaderNodeMix'); crack.data_type = 'RGBA'
    crack.inputs[6].default_value = (0.004, 0.004, 0.005, 1); crack.inputs[7].default_value = (0.07, 0.07, 0.075, 1)
    nt.links.new(lt.outputs[0], crack.inputs['Factor'])
    # soot smudges
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 40; nz.inputs['Detail'].default_value = 6
    sm = nt.nodes.new('ShaderNodeMix'); sm.data_type = 'RGBA'; sm.blend_type = 'MULTIPLY'
    nt.links.new(nz.outputs['Fac'], sm.inputs['Factor']); nt.links.new(crack.outputs[2], sm.inputs[6])
    sm.inputs[7].default_value = (0.35, 0.3, 0.26, 1)
    nt.links.new(sm.outputs[2], b.inputs['Base Color'])
    rr = nt.nodes.new('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = 0.05; rr.inputs['To Max'].default_value = 0.30
    nt.links.new(nz.outputs['Fac'], rr.inputs['Value']); nt.links.new(rr.outputs['Result'], b.inputs['Roughness'])
    return m


def char_material():
    m = bpy.data.materials.get('scorched')
    if m:
        return m
    m = pmat('scorched', (0.012, 0.010, 0.009), 0.85)
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 90; nz.inputs['Detail'].default_value = 10; nz.inputs['Roughness'].default_value = 0.65
    cr = nt.nodes.new('ShaderNodeValToRGB')
    cr.color_ramp.elements[0].position = 0.40; cr.color_ramp.elements[0].color = (0.005, 0.0045, 0.004, 1)
    cr.color_ramp.elements[1].position = 0.75; cr.color_ramp.elements[1].color = (0.05, 0.035, 0.022, 1)   # brown heat stains
    nt.links.new(nz.outputs['Fac'], cr.inputs[0]); nt.links.new(cr.outputs[0], b.inputs['Base Color'])
    bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.6
    nt.links.new(nz.outputs['Fac'], bump.inputs['Height']); nt.links.new(bump.outputs[0], b.inputs['Normal'])
    rr = nt.nodes.new('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = 0.25; rr.inputs['To Max'].default_value = 0.95
    nt.links.new(nz.outputs['Fac'], rr.inputs['Value']); nt.links.new(rr.outputs['Result'], b.inputs['Roughness'])
    return m


# --------------------------------------------------------------------------
# computer: monitor (screen faces -Y... set by yaw), keyboard, mouse
# --------------------------------------------------------------------------
def build_monitor(loc, yaw=0.0, image=None):
    """27-inch monitor; origin = centre of the stand base on the desk; screen faces -Y before yaw"""
    root = bpy.data.objects.new('Monitor', None); link(root); root.location = loc; root.rotation_euler = (0, 0, yaw)
    plastic = pmat('mon_plastic', (0.025, 0.026, 0.03), 0.4)
    metal = pmat('mon_metal', (0.2, 0.2, 0.22), 0.35, 1.0)
    sw, sh = 0.62, 0.36
    cz = 0.12 + sh / 2 + 0.02
    rbox('Mon_base', (0.24, 0.18, 0.012), (0, 0.02, 0.006), 0.005, metal, root, segs=4)
    rbox('Mon_neck', (0.05, 0.022, 0.28), (0, 0.07, 0.15), 0.006, metal, root, segs=3, rot=(math.radians(-8), 0, 0))
    rbox('Mon_housing', (sw + 0.016, 0.022, sh + 0.016), (0, 0.035, cz), 0.006, plastic, root, segs=3)
    rbox('Mon_back', (0.34, 0.04, 0.22), (0, 0.055, cz - 0.02), 0.03, plastic, root, segs=5)
    scr_m = bpy.data.materials.new('mon_screen'); scr_m.use_nodes = True
    nt = scr_m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0, 0, 0, 1); b.inputs['Roughness'].default_value = 0.08; b.inputs['Coat Weight'].default_value = 0.3
    if image:
        tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = bpy.data.images.load(image)
        nt.links.new(tx.outputs['Color'], b.inputs['Emission Color'])
    b.inputs['Emission Strength'].default_value = 2.2
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5)
    for v in bm.verts:
        v.co = Vector((v.co.x * sw, 0, v.co.y * sh))
    uvl = bm.loops.layers.uv.new()
    for f in bm.faces:
        for l in f.loops:
            l[uvl].uv = (l.vert.co.x / sw + 0.5, l.vert.co.z / sh + 0.5)
    for f in bm.faces:
        f.normal_flip() if f.normal.y > 0 else None
    scr = mesh_obj('Mon_screen', bm, scr_m, root)
    scr.location = (0, 0.023, cz)
    bpy.context.view_layer.update()
    # make sure the screen faces -Y (local)
    if scr.data.polygons[0].normal.y > 0:
        for p in scr.data.polygons:
            p.flip()
    return dict(root=root, screen=scr, center_local=(0, 0.02, cz), size=(sw, sh))


def build_keyboard(loc, yaw=0.0):
    root = bpy.data.objects.new('Keyboard', None); link(root); root.location = loc; root.rotation_euler = (0, 0, yaw)
    case = pmat('kb_case', (0.03, 0.03, 0.035), 0.45)
    capm = pmat('kb_cap', (0.05, 0.05, 0.055), 0.55)
    rbox('KB_case', (0.455, 0.135, 0.016), (0.002, 0, 0.008), 0.004, case, root, segs=3, rot=(math.radians(-3), 0, 0))
    # key caps (joined into one mesh)
    bm = bmesh.new()
    u = 0.019
    # main block (15 units wide) + navigation block + number pad, 5 rows
    main = [[1.0] * 13 + [2.0], [1.5] + [1.0] * 12 + [1.5], [1.75] + [1.0] * 11 + [2.25], [2.25] + [1.0] * 10 + [2.75],
            [1.25, 1.25, 1.25, 6.25, 1.25, 1.25, 1.25, 1.25]]
    nav = [[1, 1, 1], [1, 1, 1], [], [0, 1, 0], [1, 1, 1]]
    pad = [[1, 1, 1, 1], [1, 1, 1, 1], [1, 1, 1, 1], [1, 1, 1, 1], [2, 1, 1]]
    def put(x, y, w):
        ww = w * u - 0.003
        res = bmesh.ops.create_cube(bm, size=1.0)
        for v in res['verts']:
            v.co = Vector((x + ww / 2 + v.co.x * ww, y + v.co.y * (u - 0.003), 0.0185 + v.co.z * 0.007))
    x0 = -0.21
    for r in range(5):
        y = 0.040 - r * u
        x = x0
        for w in main[r]:
            put(x, y, w); x += w * u
        x = x0 + 15.4 * u
        for w in nav[r]:
            if w: put(x, y, 1)
            x += u
        x = x0 + 18.8 * u
        for w in pad[r]:
            put(x, y, w); x += w * u
    caps = mesh_obj('KB_caps', bm, capm, root)
    md = caps.modifiers.new('bev', 'BEVEL'); md.width = 0.0012; md.segments = 2
    return root


def build_mouse(loc, yaw=0.0):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=0.5)
    for v in bm.verts:
        x, y, z = v.co
        z = max(z, -0.15)
        v.co = Vector((x * 0.062, y * 0.112 * (1.0 + 0.08 * y), (z + 0.15) * 0.052))
    o = mesh_obj('Mouse', bm, pmat('mouse', (0.03, 0.03, 0.035), 0.35), None, smooth=True)
    o.location = loc; o.rotation_euler = (0, 0, yaw)
    o.modifiers.new('sub', 'SUBSURF').levels = 1
    return o
