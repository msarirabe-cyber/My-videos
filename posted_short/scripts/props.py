"""code-built small props (no models exist for these). Real sizes in meters."""
import bpy, bmesh, math, numpy as np
from mathutils import Vector, Matrix, Euler
from lib import pbr

def fabric(name, color, rough=0.85, bump=0.25, scale=900.0):
    m = bpy.data.materials.get(name)
    if m: return m
    m = pbr(name, color, rough); nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale
    n.inputs['Detail'].default_value = 2.0
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = 0.0005
    nt.links.new(tc.outputs['Object'], n.inputs['Vector']); nt.links.new(n.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m

def _obj(name, verts, faces, mat=None, smooth=True):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts], [], faces); me.update()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    if smooth:
        for p in me.polygons: p.use_smooth = True
    if mat: me.materials.append(mat)
    return o

def grid_surface(name, fn, nu, nv, mat=None, close_u=False):
    """fn(u,v)->xyz with u,v in [0,1]"""
    V = []; F = []
    us = nu if close_u else nu + 1
    for j in range(nv + 1):
        for i in range(us):
            V.append(fn(i / nu, j / nv))
    for j in range(nv):
        for i in range(nu):
            a = j * us + i; b = j * us + (i + 1) % us if close_u else j * us + i + 1
            F.append((a, b, b + us, a + us))
    return _obj(name, V, F, mat)

def mod_sub(o, lv=2):
    m = o.modifiers.new('sub', 'SUBSURF'); m.levels = lv; m.render_levels = lv; return o

def mod_bevel(o, w=0.003, seg=3):
    m = o.modifiers.new('bev', 'BEVEL'); m.width = w; m.segments = seg; m.limit_method = 'ANGLE'; return o

def mod_solid(o, t=0.002):
    m = o.modifiers.new('sol', 'SOLIDIFY'); m.thickness = t; return o

def rounded_box(name, size, r=0.01, mat=None, seg=4):
    bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.object; o.name = name
    o.scale = size; bpy.ops.object.transform_apply(scale=True)
    mod_bevel(o, r, seg); o.data.polygons.foreach_set('use_smooth', [True] * len(o.data.polygons))
    o.data.shade_smooth() if hasattr(o.data, 'shade_smooth') else None
    if mat: o.data.materials.append(mat)
    return o

def lathe(name, profile, seg=48, mat=None):
    """profile: list of (r, z) bottom->top; revolved around Z"""
    def fn(u, v):
        k = v * (len(profile) - 1); i = min(int(k), len(profile) - 2); t = k - i
        r = profile[i][0] * (1 - t) + profile[i + 1][0] * t; z = profile[i][1] * (1 - t) + profile[i + 1][1] * t
        a = u * 2 * math.pi; return (r * math.cos(a), r * math.sin(a), z)
    o = grid_surface(name, fn, seg, len(profile) - 1, mat, close_u=True)
    return o

def curve_tube(name, pts, radius, mat=None, res=12):
    cd = bpy.data.curves.new(name, 'CURVE'); cd.dimensions = '3D'; cd.bevel_depth = radius; cd.bevel_resolution = 4
    cd.use_fill_caps = True
    sp = cd.splines.new('BEZIER'); sp.bezier_points.add(len(pts) - 1)
    for bp, p in zip(sp.bezier_points, pts):
        bp.co = p; bp.handle_left_type = bp.handle_right_type = 'AUTO'
    o = bpy.data.objects.new(name, cd); bpy.context.scene.collection.objects.link(o)
    if mat: cd.materials.append(mat)
    return o

def band_mat(name, c1, c2, metal=0.6, rough=0.3, lo=0.35, hi=0.6, axis=2):
    """two-tone material: c2 band between lo..hi of the object's generated coord"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    ramp = nt.nodes.new('ShaderNodeValToRGB'); cr = ramp.color_ramp; cr.interpolation = 'CONSTANT'
    cr.elements[0].color = (*c1, 1); cr.elements[1].position = lo; cr.elements[1].color = (*c2, 1)
    e = cr.elements.new(hi); e.color = (*c1, 1)
    nt.links.new(sep.outputs[axis], ramp.inputs[0]); nt.links.new(ramp.outputs[0], b.inputs['Base Color'])
    b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rough
    return m

# ------------------------------------------------------------------ snacks
SNACK_COLORS = [((0.75, 0.08, 0.05), (0.95, 0.75, 0.1)), ((0.05, 0.25, 0.7), (0.9, 0.9, 0.95)),
                ((0.1, 0.5, 0.12), (0.95, 0.85, 0.3)), ((0.85, 0.4, 0.03), (0.6, 0.1, 0.05)),
                ((0.45, 0.1, 0.5), (0.95, 0.6, 0.1))]
def snack_bag(name, kind=0, w=0.16, h=0.24, t=0.035):
    c1, c2 = SNACK_COLORS[kind % len(SNACK_COLORS)]
    m = bpy.data.materials.get(f'snack{kind}') or band_mat(f'snack{kind}', c1, c2, 0.55, 0.28, 0.42, 0.62)
    def fn(u, v):
        # u around the bag (0..1 -> front/back), v bottom->top
        a = u * 2 * math.pi
        x = 0.5 * w * math.cos(a) * 1.0
        side = math.sin(a)
        zz = (v - 0.5) * h
        pinch = max(0.0, 1 - abs(2 * v - 1) ** 6)
        xn = abs(2 * x / w)
        thick = t * pinch * max(0.0, 1 - xn ** 4) ** 0.6
        crinkle = 0.002 * math.sin(37 * v + 11 * u) * pinch
        return (x * (1 + 0.04 * pinch), side * (thick + crinkle) * 0.5 * 2, zz + h / 2)
    o = grid_surface(name, fn, 40, 24, m, close_u=True); mod_sub(o, 1)
    return o

# ------------------------------------------------------------------ energy drink can (500 ml slim)
CAN_COLORS = [((0.05, 0.05, 0.06), (0.3, 0.85, 0.1)), ((0.1, 0.2, 0.75), (0.85, 0.85, 0.9)),
              ((0.8, 0.05, 0.1), (0.95, 0.95, 0.95)), ((0.95, 0.6, 0.05), (0.1, 0.1, 0.1))]
def can(name, kind=0):
    c1, c2 = CAN_COLORS[kind % len(CAN_COLORS)]
    m = bpy.data.materials.get(f'can{kind}') or band_mat(f'can{kind}', c1, c2, 0.85, 0.25, 0.3, 0.55)
    R = 0.0285; H = 0.168
    prof = [(0.0, 0.0), (0.019, 0.0), (0.024, 0.003), (R, 0.012), (R, H - 0.020), (0.024, H - 0.008),
            (0.0235, H - 0.004), (0.0245, H - 0.001), (0.0235, H), (0.020, H - 0.002), (0.0, H - 0.003)]
    o = lathe(name, prof, 40, m)
    lid = pbr('can_lid', (0.8, 0.8, 0.82), 0.25, 1.0)
    o.data.materials.append(lid)
    for p in o.data.polygons:
        if p.center.z > H - 0.009 or p.center.z < 0.004: p.material_index = 1
    return o

# ------------------------------------------------------------------ headphones (over-ear)
def headphones(name):
    blk = pbr('hp_plastic', (0.04, 0.04, 0.045), 0.35); pad = pbr('hp_pad', (0.02, 0.02, 0.02), 0.8)
    acc = pbr('hp_metal', (0.75, 0.1, 0.1), 0.3, 0.8)
    root = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(root)
    pts = [(-0.085 * math.cos(a), 0, 0.10 * math.sin(a) + 0.0) for a in np.linspace(0.05, math.pi - 0.05, 7)]
    band = curve_tube(name + '_band', pts, 0.008, blk); band.data.bevel_resolution = 2
    band.scale = (1, 2.2, 1); band.parent = root
    for s in (-1, 1):
        cup = lathe(name + f'_cup{s}', [(0, 0), (0.034, 0), (0.042, 0.006), (0.044, 0.02), (0.04, 0.03), (0, 0.032)], 36, blk)
        cup.rotation_euler = (0, s * math.pi / 2, 0); cup.location = (s * 0.064, 0, -0.005); cup.parent = root
        cushion = lathe(name + f'_pad{s}', [(0.02, 0), (0.036, -0.002), (0.044, 0.006), (0.04, 0.016), (0.02, 0.014)], 36, pad)
        cushion.rotation_euler = (0, -s * math.pi / 2, 0); cushion.location = (s * 0.064, 0, -0.005); cushion.parent = root
        ring = lathe(name + f'_ring{s}', [(0.036, 0), (0.038, 0), (0.038, 0.003), (0.036, 0.003)], 36, acc)
        ring.rotation_euler = (0, s * math.pi / 2, 0); ring.location = (s * 0.0935, 0, -0.005); ring.parent = root
        yoke = curve_tube(name + f'_yoke{s}', [(s * 0.075, 0, 0.035), (s * 0.08, 0, 0.012)], 0.005, blk); yoke.parent = root
    return root

# ------------------------------------------------------------------ baseball cap
def ball_cap(name, color=(0.75, 0.1, 0.08)):
    fab = pbr(name + '_fab', color, 0.85)
    root = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(root)
    def dome(u, v):
        a = u * 2 * math.pi; el = v * math.pi / 2 * 0.98
        r = 0.095 * math.cos(el); return (r * math.cos(a) * 0.95, r * math.sin(a) * 1.08, 0.085 * math.sin(el))
    d = grid_surface(name + '_dome', dome, 48, 16, fab, close_u=True); mod_solid(d, 0.003); mod_sub(d, 1); d.parent = root
    def brim(u, v):
        a = -math.pi / 2 + (u - 0.5) * math.pi * 0.95
        r = 0.088 + v * 0.075 * math.cos((u - 0.5) * math.pi * 0.95) ** 0.5
        return (r * math.cos(a), r * math.sin(a) * 1.08, 0.003 - 0.012 * v ** 2 + 0.004 * math.sin(u * math.pi))
    b = grid_surface(name + '_brim', brim, 32, 8, fab); mod_solid(b, 0.004); mod_sub(b, 1); b.parent = root
    btn = lathe(name + '_btn', [(0, 0), (0.007, 0), (0.007, 0.003), (0, 0.005)], 16, fab); btn.location = (0, 0, 0.084); btn.parent = root
    return root

# ------------------------------------------------------------------ backpack
def backpack(name, open_top=False, color=(0.025, 0.027, 0.03)):
    ny = fabric('bag_nylon', color, 0.8, 0.3)
    trim = fabric('backpack_trim', (0.012, 0.012, 0.012), 0.7, 0.2, 1500)
    zipm = pbr('zip_metal', (0.6, 0.6, 0.62), 0.3, 1.0)
    root = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(root)
    W, D, H = 0.30, 0.16, 0.44
    def shell(u, v):
        ang = u * 2 * math.pi; cx, cy = math.cos(ang), math.sin(ang); p = 0.5
        sx = math.copysign(abs(cx) ** p, cx); sy = math.copysign(abs(cy) ** p, cy)
        t = 2 * v - 1
        close = max(0.0, 1 - abs(t) ** 6) ** 0.5           # pinch to a rounded seam at top/bottom
        wx = W / 2 * (0.86 + 0.14 * close) * (1 - 0.12 * max(0, t))
        dy = D / 2 * (0.25 + 0.75 * close) * (1 + 0.08 * math.sin(math.pi * v))
        z = v * H if t < 0.85 else H * (0.925 + 0.075 * math.sin((t - 0.85) / 0.15 * math.pi / 2))
        return (sx * wx, sy * dy, z if v > 0.04 else 0.04 * H * (v / 0.04) ** 0.5)
    pk = rounded_box(name + '_pocket', (W * 0.74, 0.05, H * 0.4), 0.022, ny, 5); pk.location = (0, -D / 2 - 0.006, H * 0.27); pk.parent = root
    pks = pk.modifiers.new('sub', 'SUBSURF'); pks.levels = 1; pks.render_levels = 2
    if open_top:
        CUT = 0.78
        lin = fabric('bag_lining', (0.35, 0.06, 0.05), 0.85, 0.2)
        body = grid_surface(name + '_body', lambda u, v: shell(u, v * CUT), 48, 20, ny, close_u=True)
        body.data.materials.append(lin); mod_solid(body, 0.007); sol = body.modifiers['sol']; sol.material_offset = 1; sol.offset = -1
        sub = body.modifiers.new('sub', 'SUBSURF'); sub.levels = 1; sub.render_levels = 2; body.parent = root
        bot = rounded_box(name + '_floor', (W * 0.8, D * 0.7, 0.02), 0.008, lin); bot.location = (0, 0, 0.05); bot.parent = root
        ring = [shell(a, CUT) for a in np.linspace(0, 1, 49)[:-1]]
        rim = curve_tube(name + '_rim', ring, 0.0055, trim); rim.data.splines[0].use_cyclic_u = True; rim.parent = root
        teeth = curve_tube(name + '_teeth', [(p[0], p[1], p[2] + 0.005) for p in ring], 0.0022, zipm); teeth.data.splines[0].use_cyclic_u = True; teeth.parent = root
        # lid = the top of the shell, flipped open over the back (+Y) hinge
        lid = grid_surface(name + '_lid', lambda u, v: shell(u, CUT + (1 - CUT) * v), 48, 8, ny, close_u=True)
        lid.data.materials.append(lin); mod_solid(lid, 0.006); lid.modifiers['sol'].material_offset = 1
        lsub = lid.modifiers.new('sub', 'SUBSURF'); lsub.levels = 1; lsub.render_levels = 2
        zc = shell(0, CUT)[2]; yh = D / 2 * 0.95
        piv = bpy.data.objects.new(name + '_hinge', None); bpy.context.scene.collection.objects.link(piv)
        piv.location = (0, yh, zc); piv.parent = root
        lid.location = (0, -yh, -zc); lid.parent = piv
        piv.rotation_euler = (math.radians(-150), 0, 0)
        root['opening'] = (W * 0.8, D * 0.9, zc)
        return root
    if True:
        body = grid_surface(name + '_body', shell, 48, 24, ny, close_u=True)
        sub = body.modifiers.new('sub', 'SUBSURF'); sub.levels = 1; sub.render_levels = 2
        body.parent = root
        zp = curve_tube(name + '_zip', [(-W * 0.33, -D / 2 - 0.033, H * 0.455), (0, -D / 2 - 0.034, H * 0.47), (W * 0.33, -D / 2 - 0.033, H * 0.455)], 0.003, trim); zp.parent = root
        zt = curve_tube(name + '_zip2', [(-W * 0.42, -D * 0.25, H * 0.88), (0, -D * 0.3, H * 0.985), (W * 0.42, -D * 0.25, H * 0.88)], 0.003, trim); zt.parent = root
        pull = rounded_box(name + '_pull', (0.008, 0.004, 0.025), 0.0015, zipm); pull.location = (W * 0.2, -D / 2 - 0.037, H * 0.46 - 0.014); pull.parent = root
        handle = curve_tube(name + '_handle', [(-0.04, D * 0.12, H * 0.985), (-0.02, D * 0.12, H + 0.03), (0.02, D * 0.12, H + 0.03), (0.04, D * 0.12, H * 0.985)], 0.006, trim); handle.parent = root
        for s in (-1, 1):   # shoulder straps on the back side (+Y)
            st = curve_tube(name + f'_strap{s}', [(s * 0.07, D / 2 + 0.002, H - 0.03), (s * 0.085, D / 2 + 0.045, H - 0.12),
                                                   (s * 0.095, D / 2 + 0.05, H * 0.4), (s * 0.11, D / 2 + 0.02, 0.05)], 0.006, trim)
            st.data.bevel_depth = 0; st.data.extrude = 0.022; st.data.offset = 0
            st.scale = (1, 1, 1); st.parent = root
            sol = st.modifiers.new('sol', 'SOLIDIFY'); sol.thickness = 0.01
    return root

# ------------------------------------------------------------------ phone
def phone(name, screen_img=None):
    body = pbr('phone_body', (0.08, 0.085, 0.09), 0.3, 0.6)
    root = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(root)
    W, H, T = 0.074, 0.155, 0.0085
    b = rounded_box(name + '_body', (W, T, H), 0.0035, body, 4); b.parent = root
    # screen (front = -Y)
    scr = bpy.data.materials.new(name + '_screen'); scr.use_nodes = True; nt = scr.node_tree; bs = nt.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value = (0, 0, 0, 1); bs.inputs['Roughness'].default_value = 0.08
    if screen_img:
        ti = nt.nodes.new('ShaderNodeTexImage'); ti.image = bpy.data.images.load(screen_img, check_existing=True)
        nt.links.new(ti.outputs['Color'], bs.inputs['Emission Color']); bs.inputs['Emission Strength'].default_value = 1.0
    bpy.ops.mesh.primitive_plane_add(size=1); s = bpy.context.object; s.name = name + '_screen'
    s.scale = (W - 0.005, H - 0.006, 1); s.rotation_euler = (math.pi / 2, 0, 0); bpy.ops.object.transform_apply(scale=True, rotation=True)
    s.location = (0, -T / 2 - 0.0004, 0); s.data.materials.append(scr); s.parent = root
    # camera bump on back
    cb = rounded_box(name + '_cam', (0.026, 0.0016, 0.026), 0.004, body); cb.location = (-W / 2 + 0.02, T / 2 + 0.0008, H / 2 - 0.02); cb.parent = root
    lensm = pbr('lens', (0.01, 0.01, 0.015), 0.05, 0.2)
    for dx, dz in ((-0.006, 0.006), (0.006, -0.006)):
        l = lathe(name + '_lens', [(0, 0), (0.0045, 0), (0.0045, 0.0015), (0, 0.0018)], 20, lensm)
        l.rotation_euler = (-math.pi / 2, 0, 0); l.location = (-W / 2 + 0.02 + dx, T / 2 + 0.0016, H / 2 - 0.02 + dz); l.parent = root
    return root, s

# ------------------------------------------------------------------ handcuffs
def handcuffs(name, open_=False):
    st = pbr('steel', (0.72, 0.72, 0.74), 0.22, 1.0)
    root = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(root)
    def cuff(px):
        # flat ring (rectangular section) made by lathe then rotated to stand vertically
        r = lathe(name + '_ring', [(0.033, -0.005), (0.04, -0.005), (0.04, 0.005), (0.033, 0.005), (0.033, -0.005)], 40, st)
        r.rotation_euler = (0, math.pi / 2, 0); r.location = (px, 0, 0); r.parent = root
        lock = rounded_box(name + '_lock', (0.014, 0.03, 0.022), 0.003, st); lock.location = (px, 0.046, 0); lock.parent = root
        return r
    cuff(-0.05); cuff(0.05)
    xs = np.linspace(-0.036, 0.036, 5)
    for i, x in enumerate(xs):
        l = lathe(name + f'_link{i}', [(0.0055, -0.0016), (0.0088, -0.0016), (0.0088, 0.0016), (0.0055, 0.0016), (0.0055, -0.0016)], 16, st)
        l.scale = (1.45, 1, 1); l.rotation_euler = (0 if i % 2 else math.pi / 2, 0, 0); l.location = (x, 0.046, 0); l.parent = root
    for s_ in (-1, 1):   # swivels joining chain to the lock blocks
        sw = lathe(name + f'_swivel{s_}', [(0, -0.004), (0.004, -0.004), (0.004, 0.004), (0, 0.004)], 12, st)
        sw.rotation_euler = (0, math.pi / 2, 0); sw.location = (s_ * 0.044, 0.046, 0); sw.parent = root
    return root

# ------------------------------------------------------------------ police peaked cap (no badge text)
def police_cap(name):
    navy = pbr('cap_navy', (0.018, 0.028, 0.07), 0.8); blk = pbr('cap_visor', (0.01, 0.01, 0.01), 0.15)
    silver = pbr('cap_badge', (0.8, 0.75, 0.55), 0.25, 1.0)
    root = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(root)
    crown = lathe(name + '_crown', [(0.0, 0.09), (0.11, 0.088), (0.125, 0.082), (0.118, 0.072), (0.096, 0.045), (0.094, 0.0), (0.09, 0.0)], 48, navy)
    crown.scale = (0.95, 1.1, 1); crown.parent = root; mod_solid(crown, 0.003)
    band = lathe(name + '_band', [(0.0955, 0.0), (0.0965, 0.002), (0.0965, 0.038), (0.0955, 0.04)], 48, blk); band.scale = (0.95, 1.1, 1); band.parent = root
    def visor(u, v):
        a = -math.pi / 2 + (u - 0.5) * math.pi * 0.8
        r = 0.092 + v * 0.06 * math.cos((u - 0.5) * math.pi * 0.8) ** 0.5
        return (r * math.cos(a) * 0.95, r * math.sin(a) * 1.1, 0.002 - 0.03 * v)
    vz = grid_surface(name + '_visor', visor, 24, 6, blk); mod_solid(vz, 0.003); vz.parent = root
    badge = lathe(name + '_badge', [(0, 0), (0.014, 0), (0.014, 0.002), (0, 0.004)], 6, silver)
    badge.rotation_euler = (math.pi / 2, 0, 0); badge.location = (0, -0.104, 0.055); badge.parent = root
    return root

# ------------------------------------------------------------------ computer
def computer(name, screen_img=None):
    blk = pbr('pc_black', (0.025, 0.025, 0.028), 0.4)
    key = pbr('pc_key', (0.05, 0.05, 0.055), 0.55)
    root = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(root)
    # monitor 24" ~ 0.54 x 0.32 panel
    W, H = 0.54, 0.32
    base = rounded_box(name + '_base', (0.22, 0.16, 0.012), 0.004, blk); base.location = (0, 0.05, 0.006); base.parent = root
    neck = rounded_box(name + '_neck', (0.05, 0.025, 0.2), 0.008, blk); neck.location = (0, 0.07, 0.11); neck.parent = root
    panel = rounded_box(name + '_panel', (W, 0.022, H), 0.006, blk); panel.location = (0, 0.05, 0.08 + H / 2 + 0.02); panel.parent = root
    scr = bpy.data.materials.new(name + '_screen'); scr.use_nodes = True; nt = scr.node_tree; bs = nt.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value = (0, 0, 0, 1); bs.inputs['Roughness'].default_value = 0.1
    if screen_img:
        ti = nt.nodes.new('ShaderNodeTexImage'); ti.image = bpy.data.images.load(screen_img, check_existing=True)
        nt.links.new(ti.outputs['Color'], bs.inputs['Emission Color']); bs.inputs['Emission Strength'].default_value = 1.0
    bpy.ops.mesh.primitive_plane_add(size=1); s = bpy.context.object; s.name = name + '_screen'
    s.scale = (W - 0.02, H - 0.02, 1); s.rotation_euler = (math.pi / 2, 0, 0); bpy.ops.object.transform_apply(scale=True, rotation=True)
    s.location = (0, 0.05 - 0.0115, 0.08 + H / 2 + 0.02); s.data.materials.append(scr); s.parent = root
    # keyboard
    kb = rounded_box(name + '_kb', (0.44, 0.14, 0.018), 0.005, blk); kb.location = (0, -0.22, 0.009); kb.parent = root
    bpy.ops.mesh.primitive_cube_add(size=1); k = bpy.context.object; k.name = name + '_keys'
    k.scale = (0.016, 0.016, 0.008); bpy.ops.object.transform_apply(scale=True); mod_bevel(k, 0.0025, 2)
    k.data.materials.append(key)
    a1 = k.modifiers.new('ax', 'ARRAY'); a1.count = 22; a1.relative_offset_displace = (1.18, 0, 0)
    a2 = k.modifiers.new('ay', 'ARRAY'); a2.count = 6; a2.relative_offset_displace = (0, 1.18, 0)
    k.location = (-0.205, -0.275, 0.021); k.parent = root
    # mouse
    ms = lathe(name + '_mouse', [(0, 0), (0.028, 0), (0.03, 0.01), (0.022, 0.03), (0, 0.036)], 24, blk)
    ms.scale = (0.75, 1.3, 1); ms.location = (0.3, -0.22, 0); ms.parent = root
    return root, s


def fill_bag(bag, seed=3):
    """loot pile in the open backpack: snacks, energy drinks, headphones, a cap (sticking out of the opening)"""
    rng = np.random.default_rng(seed)
    W, D, Hh = bag['opening']
    items = []
    M = bag.matrix_world
    def put(o, x, y, z, rx=0, ry=0, rz=0):
        o.matrix_world = M @ Matrix.Translation((x, y, z)) @ Euler((rx, ry, rz)).to_matrix().to_4x4(); items.append(o)
    # bottom layer: standing cans and bags
    for i in range(6):
        put(can(f'loot_can{i}', i % 4), -0.1 + 0.04 * i, rng.uniform(-0.03, 0.03), Hh - 0.17 + rng.uniform(-0.01, 0.02), math.radians(rng.uniform(-25, 25)), math.radians(rng.uniform(-20, 20)))
    for i in range(3):
        put(snack_bag(f'loot_snack{i}', i + 1, w=0.14, h=0.2), -0.085 + 0.085 * i, 0.0 + 0.01 * i, Hh - 0.14, math.radians(-55 + rng.uniform(-6, 6)), math.radians(rng.uniform(-10, 10)), math.radians(rng.uniform(-15, 15)))
    hp = headphones('loot_headphones'); put(hp, 0.05, -0.0, Hh + 0.0, math.radians(70), 0, math.radians(15))
    cp = ball_cap('loot_cap', (0.08, 0.12, 0.3)); put(cp, -0.07, 0.0, Hh - 0.04, math.radians(-35), math.radians(20), math.radians(40))
    for i in range(2):
        put(can(f'loot_can_t{i}', i + 2), -0.01 + 0.05 * i, 0.02 - 0.04 * i, Hh - 0.005, math.radians(80), 0, math.radians(30 + 50 * i))
    return items
