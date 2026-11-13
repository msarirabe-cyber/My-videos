"""Mary Reeser Short: apartment (Living_Room.usdz made 1951 + burned chair corner), ash figure, slipper, door/doorknob,
hallway, telegram, candle, building exterior."""
import bpy, bmesh, math, os, random
import numpy as np
from mathutils import Vector, Matrix
from chars import mat
from keith_chars import _new_objs

RA = os.environ.get('REESER_ASSETS', '')
RW = os.environ.get('REESER_WORK', '')
SA = os.environ.get('SOLDIER_ASSETS', '')

# room interior extents (floor of Living_Room.usdz)
RX0, RX1, RY0, RY1, RH = -3.69, 4.47, -5.17, 0.09, 2.9
BSCALE = 5.0                                           # Old_Apartment_Building scale (its windows are 0.203 x 0.427 model units)
WIN = dict(y=-2.45, w=0.203 * BSCALE, z0=0.55, z1=0.55 + 0.427 * BSCALE)   # window in the west wall (x = RX0), = one of the building's windows
DOOR = dict(y=-3.05, w=0.9, h=2.08)                    # front door in the east wall (x = RX1)
WT = 0.16                                              # wall thickness
HALL_W = 1.8                                           # hallway east of the apartment


def ensure_dir(p): os.makedirs(p, exist_ok=True); return p


def support_z(x, y, z_from=1.0, ignore=()):
    """height of the first surface below (x, y, z_from) -> things rest on the rug/floor/table, never under it"""
    hid = [bpy.data.objects[n] for n in ignore if n in bpy.data.objects]
    state = [(h, h.hide_viewport) for h in hid]
    for h in hid: h.hide_viewport = True
    if hid: bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get(); sc = bpy.context.scene; o = Vector((x, y, z_from)); res = 0.0
    for _ in range(8):
        hit, loc, nrm, idx, ob, M = sc.ray_cast(dg, o, Vector((0, 0, -1)))
        if not hit: break
        if ob.name.startswith(('Ash', 'Slipper', 'Scorch', 'Spring', 'Flake')): o = loc - Vector((0, 0, 1e-4)); continue
        res = loc.z; break
    for h, v in state: h.hide_viewport = v
    if hid: bpy.context.view_layer.update()
    return res


# ------------------------------------------------------------------ materials
def noise_mat(name, c1, c2, scale=8.0, rough=0.7, bump=0.15, detail=6, coords='Object', metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); n = nt.nodes.new('ShaderNodeTexNoise')
    n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail
    nt.links.new(tc.outputs[coords], n.inputs['Vector'])
    cr = nt.nodes.new('ShaderNodeValToRGB'); e = cr.color_ramp.elements
    e[0].position = 0.3; e[0].color = (*c1, 1); e[1].position = 0.7; e[1].color = (*c2, 1)
    nt.links.new(n.outputs['Fac'], cr.inputs[0]); nt.links.new(cr.outputs[0], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if bump:
        bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump
        nt.links.new(n.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m


def char_mat(name='Charred'):
    """burnt/charred surface: near-black with alligator cracks, a few greyish ash patches"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    vor = nt.nodes.new('ShaderNodeTexVoronoi'); vor.feature = 'DISTANCE_TO_EDGE'; vor.inputs['Scale'].default_value = 28
    nt.links.new(tc.outputs['Object'], vor.inputs['Vector'])
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 6; n.inputs['Detail'].default_value = 8
    nt.links.new(tc.outputs['Object'], n.inputs['Vector'])
    cr = nt.nodes.new('ShaderNodeValToRGB'); e = cr.color_ramp.elements
    e[0].position = 0.5; e[0].color = (0.008, 0.007, 0.006, 1); e[1].position = 0.8; e[1].color = (0.06, 0.055, 0.05, 1)
    nt.links.new(n.outputs['Fac'], cr.inputs[0])
    crk = nt.nodes.new('ShaderNodeMapRange'); crk.inputs[1].default_value = 0.0; crk.inputs[2].default_value = 0.06
    nt.links.new(vor.outputs['Distance'], crk.inputs[0])
    mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs[0].default_value = 0.85
    nt.links.new(cr.outputs[0], mul.inputs[6]); nt.links.new(crk.outputs[0], mul.inputs[7])
    # grey ash dust settled on upward faces
    geo = nt.nodes.new('ShaderNodeNewGeometry'); sepn = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(geo.outputs['Normal'], sepn.inputs[0])
    dn = nt.nodes.new('ShaderNodeTexNoise'); dn.inputs['Scale'].default_value = 9; nt.links.new(tc.outputs['Object'], dn.inputs['Vector'])
    up = nt.nodes.new('ShaderNodeMath'); up.operation = 'MULTIPLY'; nt.links.new(sepn.outputs['Z'], up.inputs[0]); nt.links.new(dn.outputs['Fac'], up.inputs[1])
    dmr = nt.nodes.new('ShaderNodeMapRange'); dmr.inputs[1].default_value = 0.55; dmr.inputs[2].default_value = 0.7; nt.links.new(up.outputs[0], dmr.inputs[0])
    dmix = nt.nodes.new('ShaderNodeMix'); dmix.data_type = 'RGBA'; nt.links.new(dmr.outputs[0], dmix.inputs[0])
    nt.links.new(mul.outputs[2], dmix.inputs[6]); dmix.inputs[7].default_value = (0.17, 0.165, 0.16, 1)
    nt.links.new(dmix.outputs[2], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.95
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.6; bp.inputs['Distance'].default_value = 0.01
    nt.links.new(crk.outputs[0], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m


def ash_mat(name='Ash', seat_z=None):
    """soft grey dusty ash: light/dark mottling, powdery, very rough; blackened where it meets the burned seat"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 14; n.inputs['Detail'].default_value = 10; n.inputs['Roughness'].default_value = 0.7
    nt.links.new(tc.outputs['Object'], n.inputs['Vector'])
    cr = nt.nodes.new('ShaderNodeValToRGB'); e = cr.color_ramp.elements
    e[0].position = 0.3; e[0].color = (0.13, 0.125, 0.12, 1); e[1].position = 0.7; e[1].color = (0.5, 0.48, 0.46, 1)
    nt.links.new(n.outputs['Fac'], cr.inputs[0])
    col = cr.outputs[0]
    if seat_z is not None:
        sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sep.inputs[0])
        mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs[1].default_value = seat_z + 0.02; mr.inputs[2].default_value = seat_z + 0.2
        nt.links.new(sep.outputs['Z'], mr.inputs[0])
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; nt.links.new(mr.outputs[0], mx.inputs[0])
        mx.inputs[6].default_value = (0.03, 0.028, 0.026, 1); nt.links.new(col, mx.inputs[7]); col = mx.outputs[2]
    nt.links.new(col, b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 1.0
    fine = nt.nodes.new('ShaderNodeTexNoise'); fine.inputs['Scale'].default_value = 160; nt.links.new(tc.outputs['Object'], fine.inputs['Vector'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.5; bp.inputs['Distance'].default_value = 0.004
    nt.links.new(fine.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m


def wood_floor_mat():
    m = bpy.data.materials.new('OakFloor'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    br = nt.nodes.new('ShaderNodeTexBrick'); br.inputs['Scale'].default_value = 1.0
    br.inputs['Brick Width'].default_value = 1.1; br.inputs['Row Height'].default_value = 0.09; br.inputs['Mortar Size'].default_value = 0.0015
    br.offset = 0.37; br.squash = 1.0
    br.inputs['Color1'].default_value = (0.36, 0.2, 0.09, 1); br.inputs['Color2'].default_value = (0.27, 0.14, 0.06, 1); br.inputs['Mortar'].default_value = (0.06, 0.035, 0.02, 1)
    nt.links.new(tc.outputs['Object'], br.inputs['Vector'])
    wv = nt.nodes.new('ShaderNodeTexWave'); wv.inputs['Scale'].default_value = 3; wv.inputs['Distortion'].default_value = 6; wv.inputs['Detail'].default_value = 4
    nt.links.new(tc.outputs['Object'], wv.inputs['Vector'])
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'; mix.inputs[0].default_value = 0.35
    nt.links.new(br.outputs['Color'], mix.inputs[6]); nt.links.new(wv.outputs['Color'], mix.inputs[7])
    nt.links.new(mix.outputs[2], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.45
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.2
    nt.links.new(br.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m


def plaster_mat(color=(0.62, 0.66, 0.55), name='Plaster'):
    return noise_mat(name, tuple(c * 0.93 for c in color), color, scale=3.0, rough=0.85, bump=0.03)


# ------------------------------------------------------------------ mesh helpers
def box_obj(name, c, s, m=None, bevel=0.0):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts: v.co = Vector((v.co.x * s[0], v.co.y * s[1], v.co.z * s[2])) + Vector(c)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    if m: me.materials.append(m)
    if bevel:
        bv = o.modifiers.new('Bevel', 'BEVEL'); bv.width = bevel; bv.segments = 2
    return o


def link(o): bpy.context.scene.collection.objects.link(o); return o


def obj_bounds(o):
    bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return Vector((min(p.x for p in bb), min(p.y for p in bb), min(p.z for p in bb))), Vector((max(p.x for p in bb), max(p.y for p in bb), max(p.z for p in bb)))


def wall_x(x, y0, y1, h, holes, m, name, outward=1):
    """wall in the plane x (thickness outward), with rectangular holes [(yc, w, z0, z1)]"""
    parts = []; xc = x + outward * WT / 2
    cuts = sorted(holes, key=lambda hh: hh[0]); ya = y0
    for (yc, w, z0, z1) in cuts:
        a, b = yc - w / 2, yc + w / 2
        if a > ya: parts.append(((xc, (ya + a) / 2, h / 2), (WT, a - ya, h)))
        if z0 > 0: parts.append(((xc, yc, z0 / 2), (WT, w, z0)))
        if z1 < h: parts.append(((xc, yc, (z1 + h) / 2), (WT, w, h - z1)))
        ya = b
    if ya < y1: parts.append(((xc, (ya + y1) / 2, h / 2), (WT, y1 - ya, h)))
    return [box_obj(f'{name}{i}', c, s, m) for i, (c, s) in enumerate(parts)]


def wall_y(y, x0, x1, h, m, name, outward=1):
    return [box_obj(name, ((x0 + x1) / 2, y + outward * WT / 2, h / 2), (x1 - x0 + 2 * WT, WT, h), m)]


# ------------------------------------------------------------------ painted pictures (generated, fictional)
def painting_png(path, kind, w=600, h=450, seed=1):
    from PIL import Image, ImageDraw, ImageFilter
    rng = np.random.default_rng(seed)
    if kind == 'sea':
        im = Image.new('RGB', (w, h)); d = ImageDraw.Draw(im)
        for y in range(h):
            t = y / h
            col = (int(250 - 60 * t), int(200 - 40 * t), int(150 + 60 * t)) if t < 0.5 else (int(40 + 30 * t), int(90 + 40 * t), int(140 + 30 * t))
            d.line((0, y, w, y), fill=col)
        d.ellipse((w * 0.6, h * 0.25, w * 0.75, h * 0.45), fill=(255, 225, 160))
        for k in range(14):
            x = rng.uniform(0, w); yy = h * rng.uniform(0.55, 0.95); d.line((x, yy, x + rng.uniform(30, 90), yy), fill=(220, 230, 240), width=2)
        d.polygon([(w * 0.08, h * 0.95), (w * 0.12, h * 0.55), (w * 0.2, h * 0.95)], fill=(60, 50, 40))
    elif kind == 'flowers':
        im = Image.new('RGB', (w, h), (230, 220, 190)); d = ImageDraw.Draw(im)
        d.rectangle((0, h * 0.75, w, h), fill=(150, 110, 70))
        d.polygon([(w * 0.4, h * 0.78), (w * 0.6, h * 0.78), (w * 0.56, h * 0.5), (w * 0.44, h * 0.5)], fill=(70, 100, 140))
        for k in range(26):
            cx, cy = w * 0.5 + rng.normal(0, w * 0.12), h * 0.32 + rng.normal(0, h * 0.1); r = rng.uniform(12, 26)
            c = [(200, 60, 70), (240, 200, 80), (250, 250, 240), (180, 90, 160)][k % 4]
            d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=c)
            d.line((cx, cy, w * 0.5, h * 0.52), fill=(60, 110, 50), width=3)
    else:   # 'field': rolling hills and a barn
        im = Image.new('RGB', (w, h)); d = ImageDraw.Draw(im)
        for y in range(h):
            t = y / h; d.line((0, y, w, y), fill=(int(170 + 60 * t), int(200 + 30 * t), 235) if t < 0.45 else (int(90 + 40 * t), int(130 + 20 * t), 60))
        d.ellipse((-w * 0.2, h * 0.38, w * 0.7, h * 0.8), fill=(110, 150, 70)); d.ellipse((w * 0.3, h * 0.42, w * 1.2, h * 0.9), fill=(95, 135, 60))
        d.rectangle((w * 0.62, h * 0.4, w * 0.76, h * 0.52), fill=(150, 40, 35)); d.polygon([(w * 0.6, h * 0.4), (w * 0.69, h * 0.32), (w * 0.78, h * 0.4)], fill=(90, 30, 25))
    im = im.filter(ImageFilter.GaussianBlur(1.6))
    a = np.asarray(im).astype(np.float32); a += rng.normal(0, 6, a.shape)     # brush/canvas grain
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(path)


def picture(name, png, c, normal_axis, size, frame_col=(0.32, 0.2, 0.08)):
    """framed picture hanging on a wall; normal_axis: '+x','-x','+y','-y' (direction the picture faces)"""
    w, h = size; fd = 0.03; fw = 0.05
    fr = bpy.data.materials.new(name + 'Frame'); fr.use_nodes = True; fr.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*frame_col, 1)
    fr.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.4
    pm = bpy.data.materials.new(name + 'Paint'); pm.use_nodes = True; nt = pm.node_tree
    tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = bpy.data.images.load(png)
    nt.links.new(tx.outputs[0], nt.nodes['Principled BSDF'].inputs['Base Color']); nt.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.6
    bm = bmesh.new()
    # canvas (unit plane in XZ facing -Y) + frame bars
    v = [bm.verts.new(p) for p in ((-w / 2, -fd, -h / 2), (w / 2, -fd, -h / 2), (w / 2, -fd, h / 2), (-w / 2, -fd, h / 2))]
    f = bm.faces.new(v); uvl = bm.loops.layers.uv.new()
    for l, uv in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): l[uvl].uv = uv
    f.material_index = 1
    for (cx, cz, sx, sz) in ((0, h / 2 + fw / 2, w + 2 * fw, fw), (0, -h / 2 - fw / 2, w + 2 * fw, fw), (-w / 2 - fw / 2, 0, fw, h), (w / 2 + fw / 2, 0, fw, h)):
        r = bmesh.ops.create_cube(bm, size=1.0)['verts']
        for vv in r: vv.co = Vector((vv.co.x * sx + cx, vv.co.y * (fd + 0.012) - (fd + 0.012) / 2, vv.co.z * sz + cz))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(fr); me.materials.append(pm)
    o = bpy.data.objects.new(name, me); link(o)
    rot = {'-y': 0, '+y': math.pi, '+x': math.pi / 2, '-x': -math.pi / 2}[normal_axis]
    o.matrix_world = Matrix.Translation(c) @ Matrix.Rotation(rot, 4, 'Z')
    return o


# ------------------------------------------------------------------ window, curtains, door
def window_west(m_frame):
    """double-hung window with the lower sash raised (open) in the west wall"""
    x = RX0; yc, w, z0, z1 = WIN['y'], WIN['w'], WIN['z0'], WIN['z1']
    objs = []
    t = 0.06; d = WT
    for (c, s) in (((x - d / 2, yc, z0 + t / 2), (d + 0.06, w + 0.14, t)), ((x - d / 2, yc, z1 - t / 2), (d, w, t)),
                   ((x - d / 2, yc - w / 2 + t / 2, (z0 + z1) / 2), (d, t, z1 - z0)), ((x - d / 2, yc + w / 2 - t / 2, (z0 + z1) / 2), (d, t, z1 - z0))):
        objs.append(box_obj('WinFrame', c, s, m_frame))
    glass = bpy.data.materials.new('Glass'); glass.use_nodes = True; gb = glass.node_tree.nodes['Principled BSDF']
    gb.inputs['Transmission Weight'].default_value = 1.0; gb.inputs['Roughness'].default_value = 0.02; gb.inputs['IOR'].default_value = 1.1
    mid = (z0 + z1) / 2
    # both sashes in the upper half (lower one slid up behind the upper one) -> lower half is open air
    for k, dx in ((0, -0.045), (1, -0.11)):
        sz0, sz1 = mid, z1 - t
        objs.append(box_obj('Sash', (x + dx, yc, sz1 - 0.02), (0.035, w - 2 * t, 0.04), m_frame))
        objs.append(box_obj('Sash', (x + dx, yc, sz0 + 0.02), (0.035, w - 2 * t, 0.04), m_frame))
        objs.append(box_obj('Glass', (x + dx, yc, (sz0 + sz1) / 2), (0.006, w - 2 * t - 0.02, sz1 - sz0 - 0.06), glass))
    # sill inside
    objs.append(box_obj('Sill', (x + 0.06, yc, z0 - 0.015), (0.14, w + 0.2, 0.03), m_frame))
    return objs


def curtains(seed=2):
    """two gathered cotton curtain panels on a rod, pulled to the sides of the window"""
    x = RX0 + 0.14; yc, w, z1 = WIN['y'], WIN['w'], WIN['z1'] + 0.12
    m = bpy.data.materials.new('Curtain'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); wv = nt.nodes.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.inputs['Scale'].default_value = 9
    nt.links.new(tc.outputs['Object'], wv.inputs['Vector'])
    cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (0.75, 0.62, 0.42, 1); cr.color_ramp.elements[1].color = (0.82, 0.72, 0.52, 1)
    nt.links.new(wv.outputs['Fac'], cr.inputs[0]); nt.links.new(cr.outputs[0], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.9
    try: b.inputs['Transmission Weight'].default_value = 0.2
    except Exception: pass
    objs = []
    for side in (-1, 1):
        bm = bmesh.new(); nu, nv = 28, 20; pw = 0.42; hgt = z1 - 0.05
        grid = []
        for j in range(nv + 1):
            row = []
            for i in range(nu + 1):
                u = i / nu; v = j / nv
                y = yc + side * (w / 2 + 0.08 - pw * u * (0.85 + 0.15 * v)) ; z = z1 - hgt * v
                xx = x + 0.035 * math.sin(u * math.pi * 9) * (0.7 + 0.3 * v)
                row.append(bm.verts.new((xx, y, z)))
            grid.append(row)
        for j in range(nv):
            for i in range(nu):
                bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
        me = bpy.data.meshes.new('Curtain'); bm.to_mesh(me); bm.free(); me.materials.append(m)
        for f in me.polygons: f.use_smooth = True
        o = bpy.data.objects.new('Curtain', me); link(o)
        so = o.modifiers.new('S', 'SOLIDIFY'); so.thickness = 0.004
        objs.append(o)
    brass = mat('Brass', (0.55, 0.4, 0.15), 0.3, 1.0)
    rod = bpy.data.meshes.new('Rod'); bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=0.012, radius2=0.012, depth=w + 0.6)
    bm.to_mesh(rod); bm.free(); ro = bpy.data.objects.new('CurtainRod', rod); link(ro); rod.materials.append(brass)
    ro.matrix_world = Matrix.Translation((x, yc, z1 + 0.02)) @ Matrix.Rotation(math.pi / 2, 4, 'X')
    objs.append(ro)
    return objs


def doorknob_mesh(name, r=0.03):
    """round metal (brass) doorknob: rose plate + neck + ball, axis +X (local), base at x=0"""
    bm = bmesh.new()
    prof = [(0.0, 0.032), (0.008, 0.032), (0.01, 0.012), (0.03, 0.01), (0.036, 0.022), (0.05, r), (0.068, r * 0.9), (0.078, r * 0.5), (0.082, 0.0)]
    seg = 32; rings = []
    for (xx, rr) in prof:
        rings.append([bm.verts.new((xx, rr * math.cos(2 * math.pi * k / seg), rr * math.sin(2 * math.pi * k / seg))) for k in range(seg)])
    for a, b in zip(rings[:-1], rings[1:]):
        for k in range(seg): bm.faces.new((a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k]))
    bm.faces.new(list(reversed(rings[0])))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for f in me.polygons: f.use_smooth = True
    o = bpy.data.objects.new(name, me); link(o)
    o.data.materials.append(mat('KnobBrass', (0.62, 0.47, 0.22), 0.22, 1.0))
    return o


def front_door():
    """panel door in the east wall, hinged at its south edge, opening inward (into the room). Returns (door_root, knob_out, knob_in)."""
    yc, w, h = DOOR['y'], DOOR['w'], DOOR['h']; x = RX1
    paint = noise_mat('DoorPaint', (0.42, 0.24, 0.14), (0.46, 0.27, 0.16), scale=4, rough=0.45, bump=0.02)
    trim = noise_mat('Trim', (0.86, 0.84, 0.78), (0.9, 0.88, 0.82), scale=3, rough=0.5, bump=0.01)
    # casing on both faces
    for sx in (-1, 1):
        xf = x + (WT if sx > 0 else 0) + sx * 0.012
        for (c, s) in (((xf, yc - w / 2 - 0.045, h / 2), (0.024, 0.09, h + 0.09)), ((xf, yc + w / 2 + 0.045, h / 2), (0.024, 0.09, h + 0.09)),
                       ((xf, yc, h + 0.045), (0.024, w + 0.18, 0.09))):
            box_obj('Casing', c, s, trim)
    DX = 0.07                                         # leaf sits in the middle of the wall thickness
    hinge = bpy.data.objects.new('DoorHinge', None); link(hinge)
    hinge.location = (x + DX, yc - w / 2, 0.0); bpy.context.view_layer.update()
    th = 0.045
    leaf = box_obj('DoorLeaf', (x + DX + th / 2, yc, h / 2 + 0.005), (th, w - 0.01, h - 0.01), paint, bevel=0.004)
    # raised panels both faces
    for sx in (-1, 1):
        for (zc, ph) in ((0.55, 0.75), (1.48, 0.85)):
            p = box_obj('DoorPanel', (x + DX + th / 2 + sx * (th / 2 + 0.006), yc, zc), (0.012, w - 0.22, ph), paint, bevel=0.004)
            p.parent = hinge; p.matrix_parent_inverse = hinge.matrix_world.inverted()
    leaf.parent = hinge; leaf.matrix_parent_inverse = hinge.matrix_world.inverted()
    ky = yc + w / 2 - 0.07; kz = 1.08
    ko = doorknob_mesh('KnobOut'); ko.matrix_world = Matrix.Translation((x + DX + th, ky, kz))
    ki = doorknob_mesh('KnobIn'); ki.matrix_world = Matrix.Translation((x + DX, ky, kz)) @ Matrix.Rotation(math.pi, 4, 'Z')
    for k in (ko, ki): k.parent = hinge; k.matrix_parent_inverse = hinge.matrix_world.inverted()
    return hinge, ko, ki


# ------------------------------------------------------------------ the room
def build_room():
    objs = _new_objs(lambda: bpy.ops.wm.usd_import(filepath=os.path.join(RA, 'Living_Room.usdz')))
    O = {o.name: o for o in objs if o.type == 'MESH'}
    gone = ['Object_3', 'Object_24', 'Object_18', 'Object_14', 'Object_25', 'Object_11', 'Object_9', 'Object_15',
            'Object_26', 'Object_27', 'Object_28', 'Object_29', 'Object_17', 'Object_10']
    for n in gone:
        if n in O: bpy.data.objects.remove(O.pop(n))
    O['Object_5'].data.materials[0] = wood_floor_mat()
    wallm = plaster_mat((0.6, 0.66, 0.56), 'WallPlaster')          # 1950s sage green
    ceilm = plaster_mat((0.86, 0.85, 0.8), 'Ceiling')
    trim = noise_mat('Trim', (0.86, 0.84, 0.78), (0.9, 0.88, 0.82), scale=3, rough=0.5, bump=0.01)
    walls = []
    walls += wall_x(RX0, RY0 - WT, RY1 + WT, RH, [(WIN['y'], WIN['w'], WIN['z0'], WIN['z1'])], wallm, 'WallW', outward=-1)
    walls += wall_x(RX1, RY0 - WT, RY1 + WT, RH, [(DOOR['y'], DOOR['w'], 0.0, DOOR['h'])], wallm, 'WallE', outward=1)
    walls += wall_y(RY0, RX0, RX1, RH, wallm, 'WallS', outward=-1)
    walls += wall_y(RY1, RX0, RX1, RH, wallm, 'WallN', outward=1)
    ceil = box_obj('Ceiling', ((RX0 + RX1) / 2, (RY0 + RY1) / 2, RH + 0.05), (RX1 - RX0 + 2 * WT, RY1 - RY0 + 2 * WT, 0.1), ceilm)
    # baseboards + crown
    for (c, s) in (((RX0 + 0.01, (RY0 + RY1) / 2, 0.06), (0.02, RY1 - RY0, 0.12)), (((RX0 + RX1) / 2, RY0 + 0.01, 0.06), (RX1 - RX0, 0.02, 0.12)),
                   (((RX0 + RX1) / 2, RY1 - 0.01, 0.06), (RX1 - RX0, 0.02, 0.12))):
        box_obj('Baseboard', c, s, trim)
    for (a, b) in ((RY0, DOOR['y'] - DOOR['w'] / 2 - 0.1), (DOOR['y'] + DOOR['w'] / 2 + 0.1, RY1)):
        box_obj('Baseboard', (RX1 - 0.01, (a + b) / 2, 0.06), (0.02, b - a, 0.12), trim)
    wf = noise_mat('WinWood', (0.85, 0.83, 0.77), (0.9, 0.88, 0.82), scale=3, rough=0.5, bump=0.01)
    win = window_west(wf)
    cur = curtains()
    door, ko, ki = front_door()
    # pictures (fictional paintings)
    pics = []
    for k, (kind, c, ax, size) in enumerate((('sea', (1.9, RY1 - 0.02, 1.75), '-y', (1.1, 0.75)),
                                             ('flowers', (2.0, RY0 + 0.02, 1.7), '+y', (0.6, 0.75)),
                                             ('field', (RX0 + 0.02, -0.75, 1.65), '+x', (0.7, 0.5)))):
        png = os.path.join(ensure_dir(RW), f'paint_{kind}.png')
        if not os.path.exists(png): painting_png(png, kind, seed=k + 3)
        pics.append(picture(f'Picture_{kind}', png, c, ax, size))
    return dict(O=O, walls=walls, ceiling=ceil, window=win, curtains=cur, door=door, knob_out=ko, knob_in=ki, pictures=pics, wall_mat=wallm)


# ------------------------------------------------------------------ burned corner: armchair, side table, lamp
CHAIR, TABLE, LAMP, PILLOWS = 'Object_13', 'Object_20', ('Object_0', 'Object_1', 'Object_8', 'Object_6'), 'Object_19'


def chair_frame(O):
    """chair centre, facing direction (unit, XY) and seat height from the armchair mesh"""
    o = O[CHAIR]; M = o.matrix_world
    P = np.array([M @ v.co for v in o.data.vertices])
    lo, hi = P.min(0), P.max(0); c = (lo + hi) / 2
    high = P[P[:, 2] > lo[2] + 0.8 * (hi[2] - lo[2])]                       # backrest top
    back = high[:, :2].mean(0) - c[:2]; fwd = -back / (np.linalg.norm(back) + 1e-9)
    # seat height: highest surface near the centre column that is well below the armrests
    near = P[np.linalg.norm(P[:, :2] - (c[:2] + fwd * 0.1), axis=1) < 0.18]
    seat = float(np.percentile(near[:, 2], 60)) if len(near) else lo[2] + 0.45
    return Vector((c[0], c[1], 0.0)), Vector((fwd[0], fwd[1], 0.0)).normalized(), seat, (Vector(lo), Vector(hi))


def remove_island_near(o, pt, radius=0.6):
    """delete loose parts of o whose centre is within radius of pt (XY) -> e.g. the armchair's cushion from the pillow mesh"""
    bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table(); M = o.matrix_world; seen = set(); kill = []
    for v in bm.verts:
        if v.index in seen: continue
        st = [v]; isl = []; seen.add(v.index)
        while st:
            x = st.pop(); isl.append(x)
            for e in x.link_edges:
                y = e.other_vert(x)
                if y.index not in seen: seen.add(y.index); st.append(y)
        c = sum((M @ x.co for x in isl), Vector()) / len(isl)
        if (Vector((c.x, c.y)) - Vector((pt.x, pt.y))).length < radius: kill.extend(isl)
    if kill: bmesh.ops.delete(bm, geom=kill, context='VERTS')
    bm.to_mesh(o.data); bm.free(); return len(kill)


def burn(o, strength=0.025, voxel=0.018, shrink=None, sag=0.0, seed=1):
    """char an object: remesh -> lumpy displacement -> charred material (geometry applied)"""
    sc = bpy.context.scene
    sub = o.modifiers.new('Sub', 'SUBSURF'); sub.subdivision_type = 'SIMPLE'; sub.levels = 3 if len(o.data.vertices) < 2000 else 1
    tex = bpy.data.textures.new(o.name + 'Burn', 'CLOUDS'); tex.noise_scale = 0.08; tex.noise_depth = 2
    dp = o.modifiers.new('Displace', 'DISPLACE'); dp.texture = tex; dp.strength = strength; dp.mid_level = 0.6; dp.texture_coords = 'GLOBAL'
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    o.modifiers.clear(); old = o.data; o.data = me; bpy.data.meshes.remove(old)
    if sag:
        M = o.matrix_world; Mi = M.inverted(); lo, hi = obj_bounds(o)
        for v in me.vertices:
            w = M @ v.co; t = (w.z - lo.z) / max(1e-6, hi.z - lo.z)
            w.z -= sag * t * t; v.co = Mi @ w
    if shrink:                                   # (z_from, factor): everything above z_from collapses towards it
        zc, k = shrink; M = o.matrix_world; Mi = M.inverted()
        for v in me.vertices:
            w = M @ v.co
            if w.z > zc: w.z = zc + (w.z - zc) * k; v.co = Mi @ w
    me.materials.clear(); me.materials.append(char_mat(o.name + 'Char'))
    for f in me.polygons: f.use_smooth = True
    return o


def springs(center, fwd, seat_z, n=7, seed=4):
    """blackened coil springs left standing in the burned seat/back"""
    rng = random.Random(seed); m = char_mat('SpringChar'); m.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value = 0.6
    side = Vector((-fwd.y, fwd.x, 0)); out = []
    for k in range(n):
        base = center + fwd * rng.uniform(-0.15, 0.22) + side * rng.uniform(-0.2, 0.2) + Vector((0, 0, seat_z - 0.06))
        cu = bpy.data.curves.new('Spring', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.0028; cu.bevel_resolution = 2
        sp = cu.splines.new('POLY'); turns = rng.uniform(3.5, 5.5); hgt = rng.uniform(0.09, 0.16); r = rng.uniform(0.025, 0.035); N = 90
        sp.points.add(N - 1)
        tilt = Vector((rng.uniform(-0.25, 0.25), rng.uniform(-0.25, 0.25), 1)).normalized()
        R = tilt.to_track_quat('Z', 'Y').to_matrix()
        for i in range(N):
            a = 2 * math.pi * turns * i / (N - 1); p = R @ Vector((r * math.cos(a), r * math.sin(a), hgt * i / (N - 1)))
            sp.points[i].co = (*(base + p), 1)
        o = bpy.data.objects.new('Spring', cu); link(o); cu.materials.append(m); out.append(o)
    return out


def scorch_decal(center, radius=1.1, name='Scorch'):
    """soot/scorch stain on the floor around the chair (radial, irregular)"""
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=70, y_subdivisions=70, size=2 * radius, location=(center.x, center.y, 0.0))
    o = bpy.context.object; o.name = name
    for v in o.data.vertices:                       # conform to floor / rug (stays on top of whatever is there)
        w = o.matrix_world @ v.co; v.co.z = support_z(w.x, w.y, 0.4, ignore=(name,)) + 0.0015
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); gr = nt.nodes.new('ShaderNodeTexGradient'); gr.gradient_type = 'SPHERICAL'
    mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / radius, 1 / radius, 1)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], gr.inputs['Vector'])
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 3; n.inputs['Detail'].default_value = 6
    nt.links.new(tc.outputs['Object'], n.inputs['Vector'])
    mx = nt.nodes.new('ShaderNodeMath'); mx.operation = 'MULTIPLY'; nt.links.new(gr.outputs['Fac'], mx.inputs[0]); nt.links.new(n.outputs['Fac'], mx.inputs[1])
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs[1].default_value = 0.08; mr.inputs[2].default_value = 0.4
    nt.links.new(mx.outputs[0], mr.inputs[0])
    b.inputs['Base Color'].default_value = (0.012, 0.01, 0.009, 1); b.inputs['Roughness'].default_value = 0.95
    nt.links.new(mr.outputs[0], b.inputs['Alpha'])
    o.data.materials.append(m)
    return o


def melted_plastic(loc, name='MeltedPlastic'):
    """pink plastic tumbler on a shelf, slumped and bent by the heat"""
    bm = bmesh.new(); seg, rings = 28, 14; H = 0.15; r0 = 0.035
    rs = []
    for j in range(rings + 1):
        t = j / rings; z = H * t
        rr = r0 * (0.85 + 0.25 * t)
        bend = 0.05 * t ** 2.2; droop = -0.035 * max(0, t - 0.55) ** 1.5 / 0.45 ** 1.5
        ring = []
        for k in range(seg):
            a = 2 * math.pi * k / seg; wob = 1 + 0.12 * t * math.sin(3 * a + 1.3) + 0.08 * t * math.sin(5 * a)
            ring.append(bm.verts.new((rr * wob * math.cos(a) + bend, rr * wob * math.sin(a), z + droop * (0.5 + 0.5 * math.cos(a)))))
        rs.append(ring)
    for a, b in zip(rs[:-1], rs[1:]):
        for k in range(seg): bm.faces.new((a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k]))
    bm.faces.new(list(reversed(rs[0])))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for f in me.polygons: f.use_smooth = True
    o = bpy.data.objects.new(name, me); link(o); o.location = loc
    so = o.modifiers.new('S', 'SOLIDIFY'); so.thickness = 0.003
    m = bpy.data.materials.new('PinkPlastic'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.85, 0.35, 0.45, 1); b.inputs['Roughness'].default_value = 0.25
    try: b.inputs['Subsurface Weight'].default_value = 0.3
    except Exception: pass
    me.materials.append(m)
    return o


def shelf_with_items():
    """wall shelf on the south wall (above the radio cabinet) with ornaments; the pink plastic tumbler is melted"""
    x0, z = 0.0, 1.62; y = RY0 + 0.11
    wood = noise_mat('ShelfWood', (0.3, 0.17, 0.08), (0.36, 0.21, 0.1), scale=20, rough=0.45, bump=0.05)
    shelf = box_obj('Shelf', (x0, y, z - 0.015), (0.9, 0.2, 0.03), wood, bevel=0.003)
    items = [shelf]
    for dx in (-0.36, 0.36):
        items.append(box_obj('ShelfBracket', (x0 + dx, RY0 + 0.03, z - 0.09), (0.02, 0.05, 0.12), wood))
    china = mat('China', (0.9, 0.9, 0.86), 0.15)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.055, location=(x0 - 0.25, y, z + 0.055)); v = bpy.context.object; v.name = 'Vase'; v.scale = (1, 1, 1.5); v.data.materials.append(china)
    v.location.z = z + 0.055 * 1.5; items.append(v)
    clk = box_obj('Clock', (x0 + 0.02, y, z + 0.09), (0.16, 0.08, 0.18), wood, bevel=0.01); items.append(clk)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.055, depth=0.006, location=(x0 + 0.02, y - 0.043, z + 0.1), rotation=(math.pi / 2, 0, 0))
    face = bpy.context.object; face.name = 'ClockFace'; face.data.materials.append(china); items.append(face)
    items.append(melted_plastic((x0 + 0.27, y, z)))
    return items


# ------------------------------------------------------------------ ash figure, slipper, flakes
def ash_figure(seat_pose_fn, chair_c, fwd, seat_z, voxel=0.03):
    """soft grey ash in the silhouette of a seated woman (no face, no limbs below the knee): built from the
    landlady body posed seated, voxel-remeshed (all features vanish) and crumbled; plus ash spilled on the seat front."""
    from reeser_chars import load_landlady
    arm, meshes, P, sk, dims = load_landlady()
    seat_pose_fn(arm, P)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    bpy.data.objects.remove(sk)                       # the silhouette is the body only (no skirt)
    hd = arm.matrix_world @ arm.pose.bones['Head'].head; ht = arm.matrix_world @ arm.pose.bones['Head'].tail
    hc = (hd + ht) / 2
    parts = []
    for o in meshes:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); t = bpy.data.objects.new('AshPart', me); link(t)
        t.matrix_world = o.matrix_world.copy(); parts.append(t)
        # drop the long hair (it would read as a hood/column): head-skinned verts below the jaw or far from the skull
        gi = {g.name: g.index for g in o.vertex_groups}; h_i = gi.get('Head')
        M = t.matrix_world; bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); kill = []
        for v, v0 in zip(bm.verts, o.data.vertices):
            wh = sum(g.weight for g in v0.groups if g.group == h_i)
            if wh > 0.5:
                w = M @ v.co
                if w.z < hd.z - 0.01: kill.append(v)
        bmesh.ops.delete(bm, geom=kill, context='VERTS'); bm.to_mesh(me); bm.free()
    for o in meshes: bpy.data.objects.remove(o)
    bpy.data.objects.remove(arm)
    for t in parts: t.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.join(); fig = parts[0]; fig.name = 'AshFigure'
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    # remove everything below the knees (the lower legs are gone; only the slipper remains elsewhere)
    me = fig.data; bm = bmesh.new(); bm.from_mesh(me)
    knee_z = seat_z + 0.1                              # cut the lower legs off cleanly above the seat front
    kill = [v for v in bm.verts if v.co.z < knee_z and (Vector((v.co.x, v.co.y)) - Vector((chair_c.x, chair_c.y))).dot(Vector((fwd.x, fwd.y))) > 0.18]
    for v in bm.verts:                                 # settle: ash slumps a little towards the seat
        if v.co.z > seat_z: v.co.z = seat_z + (v.co.z - seat_z) * 0.9
    bmesh.ops.delete(bm, geom=kill, context='VERTS'); bm.to_mesh(me); bm.free()
    rm = fig.modifiers.new('Remesh', 'REMESH'); rm.mode = 'VOXEL'; rm.voxel_size = voxel; rm.adaptivity = 0
    sub = fig.modifiers.new('Sub', 'SUBSURF'); sub.levels = 1; sub.render_levels = 1
    sm = fig.modifiers.new('Smooth', 'SMOOTH'); sm.iterations = 5; sm.factor = 0.8
    tex2 = bpy.data.textures.new('AshSlump', 'CLOUDS'); tex2.noise_scale = 0.18
    dp2 = fig.modifiers.new('Slump', 'DISPLACE'); dp2.texture = tex2; dp2.strength = 0.035; dp2.mid_level = 0.55; dp2.texture_coords = 'GLOBAL'
    tv = bpy.data.textures.new('AshChunks', 'VORONOI'); tv.noise_scale = 0.03; tv.distance_metric = 'DISTANCE'
    dpv = fig.modifiers.new('Chunks', 'DISPLACE'); dpv.texture = tv; dpv.strength = 0.03; dpv.mid_level = 0.5; dpv.texture_coords = 'GLOBAL'
    tex = bpy.data.textures.new('AshCrumble', 'CLOUDS'); tex.noise_scale = 0.012; tex.noise_depth = 2
    dp = fig.modifiers.new('Crumble', 'DISPLACE'); dp.texture = tex; dp.strength = 0.012; dp.mid_level = 0.5; dp.texture_coords = 'GLOBAL'
    fig.data.materials.clear(); fig.data.materials.append(ash_mat(seat_z=seat_z))
    for f in fig.data.polygons: f.use_smooth = True
    # spilled ash mound on the seat front and a little on the floor
    piles = []
    for k, (off, r, h) in enumerate(()):
        c = chair_c + fwd * off
        z0 = support_z(c.x, c.y, 0.45)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=1, location=(c.x, c.y, z0))
        p = bpy.context.object; p.name = f'AshPile{k}'; p.scale = (r, r * 1.3, h)
        bm = bmesh.new(); bm.from_mesh(p.data); bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.01], context='VERTS'); bm.to_mesh(p.data); bm.free()
        d = p.modifiers.new('C', 'DISPLACE'); d.texture = tex; d.strength = 0.012; d.texture_coords = 'GLOBAL'
        p.data.materials.append(fig.data.materials[0]); piles.append(p)
        for f in p.data.polygons: f.use_smooth = True
    return fig, piles


def slipper(loc, yaw, name='Slipper'):
    """black satin slipper (open-back mule): foot-shaped sole, low rounded vamp over the toes with piping and a small bow"""
    L, Wd, T = 0.245, 0.086, 0.011
    def half_w(x):                                  # sole half width at x (x from -L/2 heel to +L/2 toe)
        u = x / (0.5 * L)
        if u > 1 or u < -1: return 0.0
        return 0.5 * Wd * math.sqrt(max(0.0, 1 - u * u)) ** 0.75 * (1.0 + 0.16 * u)
    bm = bmesh.new(); n = 48
    xs = [0.5 * L * math.cos(math.pi * (1 - k / n)) for k in range(n + 1)]
    ring_b, ring_t = [], []
    pts = [(x, half_w(x)) for x in xs] + [(x, -half_w(x)) for x in reversed(xs[1:-1])]
    for (x, y) in pts:
        heel = 0.012 * max(0.0, (-x / (0.5 * L) - 0.3) / 0.7)
        ring_b.append(bm.verts.new((x, y, 0.0))); ring_t.append(bm.verts.new((x, y, T + heel)))
    m = len(pts)
    bm.faces.new(list(reversed(ring_b))); bm.faces.new(ring_t)
    for k in range(m): bm.faces.new((ring_b[k], ring_b[(k + 1) % m], ring_t[(k + 1) % m], ring_t[k]))
    # vamp: from the toe back to x_open, half-elliptic cross sections
    x_open = -0.02; nu, nv = 24, 18; grid = []
    for j in range(nv + 1):
        x = 0.5 * L - 0.004 - (0.5 * L - 0.004 - x_open) * (j / nv)
        hw = half_w(x) + 0.003; tip = (0.5 * L - x) / 0.07
        h = 0.04 * math.sin(0.5 * math.pi * min(1.0, tip)) ** 0.8
        row = [bm.verts.new((x, -hw * math.cos(math.pi * i / nu), T + h * math.sin(math.pi * i / nu))) for i in range(nu + 1)]
        grid.append(row)
    for j in range(nv):
        for i in range(nu): bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for f in me.polygons: f.use_smooth = True
    o = bpy.data.objects.new(name, me); link(o)
    so = o.modifiers.new('S', 'SOLIDIFY'); so.thickness = 0.0035; so.offset = 1.0
    sub = o.modifiers.new('Sub', 'SUBSURF'); sub.levels = 1; sub.render_levels = 2
    sat = bpy.data.materials.new('BlackSatin'); sat.use_nodes = True; b = sat.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.014, 0.014, 0.017, 1); b.inputs['Roughness'].default_value = 0.22
    try:
        b.inputs['Anisotropic'].default_value = 0.8; b.inputs['Sheen Weight'].default_value = 0.8; b.inputs['Sheen Tint'].default_value = (0.6, 0.6, 0.66, 1)
        b.inputs['Coat Weight'].default_value = 0.25
    except Exception: pass
    sole = mat('SoleLeather', (0.05, 0.035, 0.03), 0.55)
    me.materials.append(sat); me.materials.append(sole)
    for f in me.polygons:
        if f.center.z < T * 0.5 and abs(f.normal.z) > 0.7: f.material_index = 1
    parts = [o]
    # piping along the opening edge + bow
    hw = half_w(x_open) + 0.003; h = 0.04
    cu = bpy.data.curves.new('Piping', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.0025; cu.bevel_resolution = 3
    sp = cu.splines.new('POLY'); sp.points.add(24)
    for i in range(25):
        a = math.pi * i / 24; sp.points[i].co = (x_open, -hw * math.cos(a), T + h * math.sin(a), 1)
    pip = bpy.data.objects.new('SlipperPiping', cu); link(pip); cu.materials.append(sat); parts.append(pip)
    for k, (dy, sx) in enumerate(((-0.014, 1.0), (0.014, 1.0), (0.0, 0.45))):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=1.0, location=(x_open + 0.012, dy, T + h + 0.004))
        bw = bpy.context.object; bw.name = 'SlipperBow'; bw.scale = (0.008, 0.012 * sx, 0.004); bw.data.materials.append(sat); parts.append(bw)
        for f in bw.data.polygons: f.use_smooth = True
    root = bpy.data.objects.new(name + 'Root', None); link(root)
    for p in parts: p.parent = root
    root.matrix_world = Matrix.Translation(loc) @ Matrix.Rotation(yaw, 4, 'Z')
    o.name = name
    return root


def ash_flakes(emitter, first, last, count=900, name='AshFlakes', rise=0.012):
    """flakes of ash drifting up/off the figure from frame 1 (pre-simulated)"""
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.004)
    me = bpy.data.meshes.new('Flake'); bm.to_mesh(me); bm.free()
    fl = bpy.data.objects.new('Flake', me); link(fl); fl.location = (0, 0, -30); fl.hide_render = True
    fm = bpy.data.materials.new('FlakeMat'); fm.use_nodes = True; b = fm.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.45, 0.43, 0.41, 1); b.inputs['Roughness'].default_value = 1.0
    me.materials.append(fm)
    ps_mod = emitter.modifiers.new(name, 'PARTICLE_SYSTEM'); ps = ps_mod.particle_system; s = ps.settings
    s.count = count; s.frame_start = first - 240; s.frame_end = last; s.lifetime = 260; s.lifetime_random = 0.4
    s.emit_from = 'FACE'; s.use_emit_random = True; s.normal_factor = 0.004; s.factor_random = 0.01
    s.effector_weights.gravity = -0.012 * rise / 0.012                 # gentle rise (warm air)
    s.brownian_factor = 0.05; s.damping = 0.02
    s.render_type = 'OBJECT'; s.instance_object = fl; s.particle_size = 1.0; s.size_random = 0.7
    s.use_rotations = True; s.rotation_mode = 'NONE'; s.phase_factor_random = 2.0; s.angular_velocity_mode = 'RAND'; s.angular_velocity_factor = 2.0
    emitter.show_instancer_for_render = True
    return ps


# ------------------------------------------------------------------ candle
def candle(loc, first, last, t_burn=(31.0, 42.2), h0=0.16, h1=0.1, fps=30, name='Candle'):
    """white candle that burns down (height h0->h1 over t_burn), drips, flickering flame + point light"""
    objs = []
    wax = bpy.data.materials.new('Wax'); wax.use_nodes = True; b = wax.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.92, 0.88, 0.78, 1); b.inputs['Roughness'].default_value = 0.35
    try: b.inputs['Subsurface Weight'].default_value = 0.25; b.inputs['Subsurface Radius'].default_value = (0.9, 0.6, 0.35); b.inputs['Subsurface Scale'].default_value = 0.01
    except Exception: pass
    root = bpy.data.objects.new(name, None); link(root); root.location = loc
    bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=0.022, depth=1.0, location=(0, 0, 0.5)); body = bpy.context.object; body.name = 'CandleBody'
    body.data.materials.append(wax)
    # pivot at the base so scaling Z shortens it
    me = body.data
    for v in me.vertices: v.co.z += 0.0
    body.location = (0, 0, 0); body.data.transform(Matrix.Translation((0, 0, 0.5)))
    body.parent = root
    # saucer
    bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=0.055, depth=0.01, location=(0, 0, 0.005)); sau = bpy.context.object; sau.name = 'CandleSaucer'
    sau.data.materials.append(mat('SaucerBrass', (0.55, 0.42, 0.18), 0.3, 1.0)); sau.parent = root
    # wick + flame + light (follow the top)
    top = bpy.data.objects.new('CandleTop', None); link(top); top.parent = root
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.0012, depth=0.012, location=(0, 0, 0.006)); wick = bpy.context.object; wick.name = 'Wick'
    wick.data.materials.append(mat('WickBlack', (0.02, 0.02, 0.02), 0.9)); wick.parent = top
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=1.0, location=(0, 0, 0.022)); fl = bpy.context.object; fl.name = 'Flame'
    fl.scale = (0.0065, 0.0065, 0.017); fl.parent = top
    fm = bpy.data.materials.new('Flame'); fm.use_nodes = True; nt = fm.node_tree; nt.nodes.remove(nt.nodes['Principled BSDF'])
    # warm flame: dim blue base, bright yellow-white core, orange tip, soft edges (transparent at grazing angles)
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    cr = nt.nodes.new('ShaderNodeValToRGB'); e = cr.color_ramp.elements
    e[0].position = 0.0; e[0].color = (0.1, 0.2, 0.9, 1); e[1].position = 1.0; e[1].color = (0.9, 0.22, 0.03, 1)
    e2 = cr.color_ramp.elements.new(0.2); e2.color = (1.0, 0.78, 0.4, 1)
    e3 = cr.color_ramp.elements.new(0.6); e3.color = (1.0, 0.5, 0.12, 1)
    nt.links.new(sep.outputs['Z'], cr.inputs[0])
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Strength'].default_value = 2.2; nt.links.new(cr.outputs[0], em.inputs['Color'])
    lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.55
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mx = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(lw.outputs['Facing'], mx.inputs[0]); nt.links.new(em.outputs[0], mx.inputs[1]); nt.links.new(tr.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], nt.nodes['Material Output'].inputs['Surface']); fl.data.materials.append(fm)
    fl.scale = (0.006, 0.006, 0.019)
    ld = bpy.data.lights.new('CandleLight', 'POINT'); ld.energy = 6; ld.color = (1.0, 0.66, 0.32); ld.shadow_soft_size = 0.01
    lo = bpy.data.objects.new('CandleLight', ld); link(lo); lo.parent = top; lo.location = (0, 0, 0.03)
    rng = random.Random(9)
    for g in range(first, last + 1):
        t = (g - 1) / fps; u = min(1, max(0, (t - t_burn[0]) / (t_burn[1] - t_burn[0])))
        hcur = h0 + (h1 - h0) * u
        body.scale = (1, 1, hcur); body.keyframe_insert('scale', frame=g)
        top.location = (0, 0, hcur); top.keyframe_insert('location', frame=g)
        fz = 1.0 + 0.12 * math.sin(t * 23) + 0.08 * math.sin(t * 37 + 1) + 0.05 * rng.uniform(-1, 1)
        fl.scale = (0.0065 * (1 + 0.05 * math.sin(t * 31)), 0.0065, 0.017 * fz); fl.keyframe_insert('scale', frame=g)
        fl.rotation_euler = (0.06 * math.sin(t * 7), 0.06 * math.sin(t * 5 + 2), 0); fl.keyframe_insert('rotation_euler', frame=g)
        ld.energy = 6 * (0.85 + 0.15 * fz); ld.keyframe_insert('energy', frame=g)
    # wax drips (static beads down the side, revealed as it melts: they sit near the top region)
    drips = []
    for k in range(5):
        a = rng.uniform(0, 2 * math.pi); zz = rng.uniform(0.3, 0.9)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=1.0, location=(0.022 * math.cos(a), 0.022 * math.sin(a), zz))
        d = bpy.context.object; d.name = 'Drip'; d.scale = (0.005, 0.005, 0.016); d.data.materials.append(wax); d.parent = body; drips.append(d)
    # pool of melted wax on the saucer
    bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=0.034, depth=0.004, location=(0, 0, 0.011)); pool = bpy.context.object; pool.name = 'WaxPool'
    pool.data.materials.append(wax); pool.parent = root
    for g in (first, last):
        t = (g - 1) / fps; u = min(1, max(0, (t - t_burn[0]) / (t_burn[1] - t_burn[0])))
        pool.scale = (0.7 + 0.5 * u, 0.7 + 0.5 * u, 1); pool.keyframe_insert('scale', frame=g)
    return dict(root=root, body=body, top=top, flame=fl, light=lo, saucer=sau)


# ------------------------------------------------------------------ hallway outside the front door
def hallway(y0=-11.0, y1=5.0):
    x0 = RX1 + WT; x1 = x0 + HALL_W; h = 2.75
    floor = noise_mat('HallFloor', (0.28, 0.16, 0.08), (0.34, 0.2, 0.1), scale=12, rough=0.4, bump=0.05)
    paper = noise_mat('HallPaper', (0.72, 0.64, 0.48), (0.76, 0.68, 0.52), scale=40, rough=0.8, bump=0.02)
    wains = noise_mat('Wainscot', (0.3, 0.18, 0.09), (0.34, 0.2, 0.1), scale=10, rough=0.45, bump=0.03)
    ceil = plaster_mat((0.85, 0.83, 0.78), 'HallCeiling')
    objs = [box_obj('HallFloor', ((x0 + x1) / 2, (y0 + y1) / 2, -0.05), (HALL_W, y1 - y0, 0.1), floor),
            box_obj('HallCeil', ((x0 + x1) / 2, (y0 + y1) / 2, h + 0.05), (HALL_W, y1 - y0, 0.1), ceil),
            box_obj('HallWallE', (x1 + 0.08, (y0 + y1) / 2, h / 2), (0.16, y1 - y0, h), paper),
            box_obj('HallEndS', ((x0 + x1) / 2, y0 - 0.08, h / 2), (HALL_W + 0.4, 0.16, h), paper),
            box_obj('HallEndN', ((x0 + x1) / 2, y1 + 0.08, h / 2), (HALL_W + 0.4, 0.16, h), paper)]
    # runner rug
    rug = noise_mat('Runner', (0.42, 0.08, 0.07), (0.5, 0.12, 0.09), scale=30, rough=0.95, bump=0.05)
    objs.append(box_obj('Runner', ((x0 + x1) / 2, (y0 + y1) / 2, 0.001), (0.85, y1 - y0 - 0.6, 0.002), rug))
    # wainscot on both sides, papered wall on the apartment side (the room wall's outer face is plaster: cover it)
    gap = (DOOR['y'] - DOOR['w'] / 2 - 0.1, DOOR['y'] + DOOR['w'] / 2 + 0.1)          # no wainscot across Mary's doorway
    for (xx, sx) in ((x0 + 0.01, 1), (x1 - 0.01, -1)):
        spans = [(y0, gap[0]), (gap[1], y1)] if sx > 0 else [(y0, y1)]
        for (a, b) in spans:
            objs.append(box_obj('Wainscot', (xx, (a + b) / 2, 0.45), (0.02, b - a, 0.9), wains))
            objs.append(box_obj('ChairRail', (xx + sx * 0.012, (a + b) / 2, 0.91), (0.035, b - a, 0.04), wains))
    # paper on the apartment side above the wainscot, with the door gap
    for (a, b) in ((y0, DOOR['y'] - DOOR['w'] / 2 - 0.1), (DOOR['y'] + DOOR['w'] / 2 + 0.1, y1)):
        objs.append(box_obj('HallPaperW', (x0 + 0.004, (a + b) / 2, h / 2), (0.008, b - a, h), paper))
    objs.append(box_obj('HallPaperW', (x0 + 0.004, DOOR['y'], (DOOR['h'] + 0.1 + h) / 2), (0.008, DOOR['w'] + 0.2, h - DOOR['h'] - 0.1), paper))
    # gaps in the wainscot for the front door
    # other doors along the hall (closed), with numbers
    others = []
    for k, yy in enumerate((-8.2, 1.6)):
        others.append(box_obj(f'HallDoor{k}', (x0 + 0.03, yy, 1.04), (0.05, 0.88, 2.06), noise_mat('DoorPaint2', (0.42, 0.24, 0.14), (0.46, 0.27, 0.16), scale=4, rough=0.45, bump=0.02)))
        kn = doorknob_mesh(f'HallKnob{k}'); kn.matrix_world = Matrix.Translation((x0 + 0.055, yy + 0.37, 0.98))
    for k, yy in enumerate((-5.0, -0.8, 3.4)):
        others.append(box_obj(f'HallDoorE{k}', (x1 - 0.03, yy, 1.04), (0.05, 0.88, 2.06), noise_mat('DoorPaint3', (0.4, 0.23, 0.13), (0.45, 0.26, 0.15), scale=4, rough=0.45, bump=0.02)))
        kn = doorknob_mesh(f'HallKnobE{k}'); kn.matrix_world = Matrix.Translation((x1 - 0.055, yy - 0.37, 0.98)) @ Matrix.Rotation(math.pi, 4, 'Z')
    # ceiling lamps (warm glass globes)
    lamps = []
    for yy in (-7.0, -3.0, 1.0):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.12, location=((x0 + x1) / 2, yy, h - 0.16)); g = bpy.context.object; g.name = 'HallGlobe'
        gm = bpy.data.materials.new('Globe'); gm.use_nodes = True; nt = gm.node_tree
        em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (1.0, 0.82, 0.6, 1); em.inputs['Strength'].default_value = 6
        nt.links.new(em.outputs[0], nt.nodes['Material Output'].inputs['Surface']); g.data.materials.append(gm)
        ld = bpy.data.lights.new('HallLamp', 'POINT'); ld.energy = 70; ld.color = (1.0, 0.8, 0.58); ld.shadow_soft_size = 0.15
        lo = bpy.data.objects.new('HallLamp', ld); link(lo); lo.location = ((x0 + x1) / 2, yy, h - 0.35); lamps.append(lo)
    return dict(x0=x0, x1=x1, h=h, objs=objs, lamps=lamps)


# ------------------------------------------------------------------ telegram envelope + newspaper
def telegram_tex(path):
    from PIL import Image, ImageDraw, ImageFont
    W, H = 900, 460; im = Image.new('RGB', (W, H), (226, 214, 176)); d = ImageDraw.Draw(im)
    F = '/usr/share/fonts/truetype/dejavu/'
    d.rectangle((24, 24, W - 24, H - 24), outline=(150, 120, 60), width=4)
    d.text((60, 50), 'TELEGRAM', font=ImageFont.truetype(F + 'DejaVuSerifCondensed-Bold.ttf', 78), fill=(120, 40, 30))
    f2 = ImageFont.truetype(F + 'DejaVuSans.ttf', 30)
    d.text((60, 170), 'DELIVER AT ONCE', font=f2, fill=(60, 50, 40))
    d.rectangle((500, 230, 860, 410), outline=(120, 100, 70), width=2)
    for k, ln in enumerate(('MRS. M. REESER', 'APT. 2', 'ST. PETERSBURG, FLA.')):
        d.text((520, 250 + k * 50), ln, font=ImageFont.truetype(F + 'DejaVuSansMono.ttf', 28), fill=(40, 35, 30))
    im.save(path)


def telegram(name='Telegram'):
    """flat envelope, 0.19 x 0.1 m, local X = long side, Y = short side, Z = normal (front +Z), origin at centre"""
    png = os.path.join(ensure_dir(RW), 'telegram.png')
    if not os.path.exists(png): telegram_tex(png)
    bm = bmesh.new(); w, h, t = 0.19, 0.1, 0.003
    r = bmesh.ops.create_cube(bm, size=1.0)['verts']
    for v in r: v.co = Vector((v.co.x * w, v.co.y * h, v.co.z * t))
    uvl = bm.loops.layers.uv.new()
    for f in bm.faces:
        for l in f.loops:
            l[uvl].uv = (l.vert.co.x / w + 0.5, l.vert.co.y / h + 0.5)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    m = bpy.data.materials.new('TelegramPaper'); m.use_nodes = True; nt = m.node_tree
    tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = bpy.data.images.load(png)
    nt.links.new(tx.outputs[0], nt.nodes['Principled BSDF'].inputs['Base Color']); nt.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.8
    me.materials.append(m)
    o = bpy.data.objects.new(name, me); link(o)
    return o


# ------------------------------------------------------------------ exterior
def world_hdr(hdr, strength, rot=0.0):
    sc = bpy.context.scene; w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True; nt = w.node_tree
    env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(os.path.join(SA, hdr))
    mp = nt.nodes.new('ShaderNodeMapping'); tc = nt.nodes.new('ShaderNodeTexCoord'); mp.inputs['Rotation'].default_value = (0, 0, rot)
    nt.links.new(tc.outputs['Generated'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], env.inputs['Vector'])
    nt.links.new(env.outputs['Color'], nt.nodes['Background'].inputs['Color']); nt.nodes['Background'].inputs['Strength'].default_value = strength
    return w


def sun(energy, rot, color=(1, 1, 1), angle=3.0):
    ld = bpy.data.lights.new('Sun', 'SUN'); ld.energy = energy; ld.color = color; ld.angle = math.radians(angle)
    o = bpy.data.objects.new('Sun', ld); link(o); o.rotation_euler = [math.radians(a) for a in rot]
    return o


def building(scale=4.5):
    """Old_Apartment_Building.usdz scaled up; returns objects + the world-space centres of its window panes"""
    objs = _new_objs(lambda: bpy.ops.wm.usd_import(filepath=os.path.join(RA, 'Old_Apartment_Building.usdz')))
    for o in objs:
        if o.parent is None: o.matrix_world = Matrix.Scale(scale, 4) @ o.matrix_world
    bpy.context.view_layer.update()
    # the model carries back-facing duplicates of its faces (Sketchfab double-siding): keep only the outward one
    allc = [o.matrix_world @ Vector(c) for o in objs if o.type == 'MESH' for c in o.bound_box]
    bc = sum(allc, Vector()) / len(allc)
    for o in objs:
        if o.type != 'MESH': continue
        bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        M = o.matrix_world; R = M.to_3x3(); groups = {}
        for f in bm.faces: groups.setdefault(frozenset(v.index for v in f.verts), []).append(f)
        kill = []
        for fs in groups.values():
            if len(fs) < 2: continue
            def outward(f):
                n = (R @ f.normal).normalized(); c = M @ f.calc_center_median()
                if abs(n.z) > 0.9 and c.z < bc.z * 0.2: return n.z                 # ground / floors: up
                d = c - bc; d.z *= 0.3; return n.dot(d.normalized()) if d.length > 1e-6 else n.z
            fs.sort(key=outward, reverse=True); kill += fs[1:]
        bmesh.ops.delete(bm, geom=kill, context='FACES'); bm.to_mesh(o.data); bm.free()
        print('BUILDING dedup', o.name, len(kill))
    glass = [o for o in objs if o.type == 'MESH' and any('glass' in (m.name.lower() if m else '') for m in o.data.materials)]
    wins = []
    for g in glass:
        bm = bmesh.new(); bm.from_mesh(g.data); bm.verts.ensure_lookup_table(); seen = set(); M = g.matrix_world
        for v in bm.verts:
            if v.index in seen: continue
            st = [v]; isl = []; seen.add(v.index)
            while st:
                x = st.pop(); isl.append(x)
                for e in x.link_edges:
                    y = e.other_vert(x)
                    if y.index not in seen: seen.add(y.index); st.append(y)
            P = [M @ x.co for x in isl]
            lo = Vector((min(p.x for p in P), min(p.y for p in P), min(p.z for p in P))); hi = Vector((max(p.x for p in P), max(p.y for p in P), max(p.z for p in P)))
            wins.append((lo, hi))
        bm.free()
    return objs, wins


# ------------------------------------------------------------------ outside: the building around Mary's window, ground, palms, neighbours
def flake_gn(fig, density=260.0, life=7.0, rise=0.55, name='AshFlakesGN'):
    """deterministic drifting ash flakes (no simulation): points on the ash figure, each flake rises and drifts on a loop
    u = fract(t/life + rand); visible from frame 1."""
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.0035)
    me = bpy.data.meshes.new('Flake'); bm.to_mesh(me); bm.free()
    fl = bpy.data.objects.new('Flake', me); link(fl); fl.hide_render = True; fl.hide_viewport = True
    fm = bpy.data.materials.new('FlakeMat'); fm.use_nodes = True; b = fm.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.42, 0.4, 0.38, 1); b.inputs['Roughness'].default_value = 1.0
    me.materials.append(fm)
    holder = bpy.data.objects.new(name, bpy.data.meshes.new(name + 'Mesh')); link(holder)
    mod = holder.modifiers.new('GN', 'NODES'); ng = bpy.data.node_groups.new(name, 'GeometryNodeTree'); mod.node_group = ng
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N = ng.nodes; Lk = ng.links
    go = N.new('NodeGroupOutput')
    oi = N.new('GeometryNodeObjectInfo'); oi.inputs['Object'].default_value = fig; oi.transform_space = 'RELATIVE'
    dist = N.new('GeometryNodeDistributePointsOnFaces'); dist.distribute_method = 'RANDOM'; dist.inputs['Density'].default_value = density; dist.inputs['Seed'].default_value = 7
    Lk.new(oi.outputs['Geometry'], dist.inputs['Mesh'])
    tm = N.new('GeometryNodeInputSceneTime')
    def math(op, a=None, b=None, va=None, vb=None):
        n = N.new('ShaderNodeMath'); n.operation = op
        if a is not None: Lk.new(a, n.inputs[0])
        elif va is not None: n.inputs[0].default_value = va
        if b is not None: Lk.new(b, n.inputs[1])
        elif vb is not None: n.inputs[1].default_value = vb
        return n.outputs[0]
    def rnd(seed, lo=0.0, hi=1.0):
        r = N.new('FunctionNodeRandomValue'); r.data_type = 'FLOAT'; r.inputs[0].default_value = lo; r.inputs[1].default_value = hi
        r.inputs['Seed'].default_value = seed; return r.outputs[0]
    u = math('FRACT', math('ADD', math('DIVIDE', tm.outputs['Seconds'], None, vb=life), rnd(1)))
    ph = math('MULTIPLY', rnd(2, 0, 6.283), None, vb=1.0)
    wob = math('MULTIPLY', u, None, vb=6.0)
    dx = math('MULTIPLY', math('SINE', math('ADD', wob, ph)), math('MULTIPLY', u, None, vb=0.09))
    dy = math('MULTIPLY', math('COSINE', math('ADD', math('MULTIPLY', wob, None, vb=0.8), ph)), math('MULTIPLY', u, None, vb=0.09))
    dz = math('MULTIPLY', math('POWER', u, None, vb=0.8), rnd(3, 0.5 * rise, rise))
    cx = N.new('ShaderNodeCombineXYZ'); Lk.new(dx, cx.inputs[0]); Lk.new(dy, cx.inputs[1]); Lk.new(dz, cx.inputs[2])
    sp = N.new('GeometryNodeSetPosition'); Lk.new(dist.outputs['Points'], sp.inputs['Geometry']); Lk.new(cx.outputs[0], sp.inputs['Offset'])
    # fade: scale = sin(pi*u) (grows in, shrinks out)
    sc = math('MULTIPLY', math('SINE', math('MULTIPLY', u, None, vb=3.14159)), rnd(4, 0.5, 1.6))
    rr = N.new('FunctionNodeRandomValue'); rr.data_type = 'FLOAT_VECTOR'; rr.inputs[0].default_value = (0, 0, 0); rr.inputs[1].default_value = (6.28, 6.28, 6.28); rr.inputs['Seed'].default_value = 5
    spin = N.new('ShaderNodeVectorMath'); spin.operation = 'ADD'; Lk.new(rr.outputs[0], spin.inputs[0])
    cs = N.new('ShaderNodeCombineXYZ'); Lk.new(math('MULTIPLY', u, None, vb=9.0), cs.inputs[0]); Lk.new(math('MULTIPLY', u, None, vb=7.0), cs.inputs[1]); Lk.new(spin.outputs[0], N.new('NodeReroute').inputs[0])
    Lk.new(cs.outputs[0], spin.inputs[1])
    ins = N.new('GeometryNodeInstanceOnPoints'); fo = N.new('GeometryNodeObjectInfo'); fo.inputs['Object'].default_value = fl
    Lk.new(sp.outputs['Geometry'], ins.inputs['Points']); Lk.new(fo.outputs['Geometry'], ins.inputs['Instance'])
    Lk.new(spin.outputs[0], ins.inputs['Rotation']); Lk.new(sc, ins.inputs['Scale'])
    Lk.new(ins.outputs[0], go.inputs[0])
    return holder


def palm(loc, h=7.0, seed=1, name='Palm'):
    rng = random.Random(seed); objs = []
    bark = noise_mat('PalmBark', (0.3, 0.24, 0.17), (0.42, 0.35, 0.26), scale=30, rough=0.9, bump=0.3)
    leaf = noise_mat('PalmLeaf', (0.12, 0.22, 0.06), (0.2, 0.32, 0.09), scale=5, rough=0.6, bump=0.05)
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.16; cu.bevel_resolution = 3
    sp = cu.splines.new('BEZIER'); sp.bezier_points.add(2); lean = Vector((rng.uniform(-0.6, 0.6), rng.uniform(-0.6, 0.6), 0))
    for i, p in enumerate(sp.bezier_points):
        t = i / 2; p.co = Vector(loc) + lean * t * t + Vector((0, 0, h * t)); p.handle_left_type = p.handle_right_type = 'AUTO'
    tr = bpy.data.objects.new(name, cu); link(tr); cu.materials.append(bark); objs.append(tr)
    top = Vector(loc) + lean + Vector((0, 0, h))
    for k in range(9):
        a = 2 * math.pi * k / 9 + rng.uniform(-0.2, 0.2); L = rng.uniform(2.2, 3.0)
        bm = bmesh.new(); prev = None
        for j in range(9):
            u = j / 8; d = Vector((math.cos(a), math.sin(a), 0)); side = Vector((-d.y, d.x, 0))
            c = top + d * (L * u) + Vector((0, 0, 0.6 * u - 1.6 * u * u)); w = 0.35 * math.sin(math.pi * min(1, u * 1.1 + 0.05))
            pair = (bm.verts.new(c - side * w), bm.verts.new(c + side * w))
            if prev: bm.faces.new((prev[0], prev[1], pair[1], pair[0]))
            prev = pair
        me = bpy.data.meshes.new('Frond'); bm.to_mesh(me); bm.free(); me.materials.append(leaf)
        o = bpy.data.objects.new('Frond', me); link(o); objs.append(o)
    return objs


def exterior():
    """building placed so that its 2nd-floor window #4 (front facade, rotated to face -X) is Mary's window"""
    objs, wins = building(BSCALE)
    roots = [o for o in objs if o.parent is None]
    rot = Matrix.Rotation(-math.pi / 2, 4, 'Z')
    # target pane (model units, before rotation): front facade y=-0.693, x 0.52..0.722, z 0.904..1.331 (2nd floor)
    cx_m, z0_m = 0.621 * BSCALE, 0.904 * BSCALE
    off = Vector((RX0 - WT - 0.012 - (-0.693 * BSCALE), WIN['y'] - (-cx_m), WIN['z0'] - z0_m))   # facade just outside our wall
    for o in roots: o.matrix_world = Matrix.Translation(off) @ rot @ o.matrix_world
    bpy.context.view_layer.update()
    # remove Mary's pane (the window is open) and any building geometry that would show inside the room
    for o in objs:
        if o.type != 'MESH': continue
        bm = bmesh.new(); bm.from_mesh(o.data); M = o.matrix_world; kill = []
        for f in bm.faces:
            c = M @ f.calc_center_median()
            inside = (RX0 - WT < c.x < RX1 + WT + 0.1) and (RY0 - WT - 0.05 < c.y < RY1 + WT + 0.05) and (-0.3 < c.z < RH + 0.4)
            pane = abs(c.y - WIN['y']) < WIN['w'] * 0.6 and WIN['z0'] - 0.05 < c.z < WIN['z1'] + 0.05 and RX0 - 0.6 < c.x < RX0 + 0.2
            if inside or (pane and any('glass' in (m.name.lower() if m else '') for m in o.data.materials)): kill.append(f)
        bmesh.ops.delete(bm, geom=kill, context='FACES'); bm.to_mesh(o.data); bm.free()
    gz = off.z
    ground = noise_mat('Lawn', (0.16, 0.22, 0.07), (0.24, 0.3, 0.1), scale=0.4, rough=0.9, bump=0.1)
    box_obj('Ground', (0, 0, gz - 0.06), (220, 220, 0.1), ground)
    road = noise_mat('Asphalt', (0.07, 0.07, 0.07), (0.11, 0.11, 0.1), scale=5, rough=0.85, bump=0.1)
    box_obj('Road', (off.x - 22.0, 0, gz - 0.005), (9.0, 220, 0.02), road)
    walk = noise_mat('Sidewalk', (0.5, 0.48, 0.44), (0.58, 0.56, 0.52), scale=6, rough=0.8, bump=0.05)
    box_obj('Sidewalk', (off.x - 15.5, 0, gz + 0.005), (2.4, 220, 0.04), walk)
    bb = [o.matrix_world @ Vector(c) for o in objs if o.type == 'MESH' for c in o.bound_box]
    bbox = (min(p.x for p in bb), max(p.x for p in bb), min(p.y for p in bb), max(p.y for p in bb))
    neigh = neighbourhood(off, gz, bbox)
    palms = []
    for k, (dy, dx) in enumerate(((-12, -14), (-3, -14.5), (8, -13.8), (17, -14.2), (-22, -13.5), (26, -14))):
        palms += palm((off.x + dx, WIN['y'] + dy, gz), h=6.0 + (k % 3), seed=k)
    return dict(objs=objs, off=off, ground_z=gz, neighbours=neigh, palms=palms)


def settle(o, ignore=()):
    """drop/raise an object so its lowest point rests exactly on the surface below it"""
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    e = o.evaluated_get(dg); me = e.to_mesh(); M = o.matrix_world
    V = [M @ v.co for v in me.vertices]; e.to_mesh_clear()
    if not V: return 0.0
    lo = min(V, key=lambda p: p.z)
    root = o
    while root.parent is not None: root = root.parent
    fam = [root] + list(root.children_recursive)
    z = support_z(lo.x, lo.y, lo.z + 0.2, ignore=tuple(ignore) + tuple(f.name for f in fam))
    d = z - lo.z
    root = o
    while root.parent is not None: root = root.parent
    root.location.z += d; bpy.context.view_layer.update()
    return d


# ------------------------------------------------------------------ neighbourhood around the building (1950s Florida town)
def facade_mat(name, wall, seed=0):
    """stucco wall with a grid of dark windows (brick texture used as a window pattern)"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sep.inputs[0])
    # use (x+y, z) so windows appear on all four sides
    add = nt.nodes.new('ShaderNodeMath'); add.operation = 'ADD'; nt.links.new(sep.outputs['X'], add.inputs[0]); nt.links.new(sep.outputs['Y'], add.inputs[1])
    cmb = nt.nodes.new('ShaderNodeCombineXYZ'); nt.links.new(add.outputs[0], cmb.inputs[0]); nt.links.new(sep.outputs['Z'], cmb.inputs[1])
    br = nt.nodes.new('ShaderNodeTexBrick'); br.inputs['Scale'].default_value = 1.0; br.offset = 0.0
    br.inputs['Brick Width'].default_value = 2.4; br.inputs['Row Height'].default_value = 2.9; br.inputs['Mortar Size'].default_value = 0.75
    br.inputs['Color1'].default_value = (0.06, 0.07, 0.08, 1); br.inputs['Color2'].default_value = (0.1, 0.11, 0.12, 1); br.inputs['Mortar'].default_value = (*wall, 1)
    nt.links.new(cmb.outputs[0], br.inputs['Vector'])
    nt.links.new(br.outputs['Color'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.85
    return m


def hip_roof(c, sx, sy, h, z0, m, name='Roof'):
    bm = bmesh.new(); o = 0.35
    a = [bm.verts.new((c.x + dx * (sx / 2 + o), c.y + dy * (sy / 2 + o), z0)) for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    r = min(sx, sy) * 0.5
    t = [bm.verts.new((c.x - max(0, sx / 2 - r) * (sx >= sy), c.y - max(0, sy / 2 - r) * (sy > sx), z0 + h)),
         bm.verts.new((c.x + max(0, sx / 2 - r) * (sx >= sy), c.y + max(0, sy / 2 - r) * (sy > sx), z0 + h))]
    if sx >= sy:
        bm.faces.new((a[0], a[1], t[1], t[0])); bm.faces.new((a[2], a[3], t[0], t[1])); bm.faces.new((a[1], a[2], t[1])); bm.faces.new((a[3], a[0], t[0]))
    else:
        bm.faces.new((a[1], a[2], t[1], t[0])); bm.faces.new((a[3], a[0], t[0], t[1])); bm.faces.new((a[0], a[1], t[0])); bm.faces.new((a[2], a[3], t[1]))
    bm.faces.new(list(reversed(a)))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(m)
    ob = bpy.data.objects.new(name, me); link(ob); return ob


def neighbourhood(off, gz, building_box, seed=11):
    """street grid, low stucco houses with tile roofs, a few 3-4 storey blocks, palms - so the building sits in a town"""
    rng = random.Random(seed)
    road = noise_mat('Asphalt2', (0.07, 0.07, 0.07), (0.11, 0.11, 0.1), scale=5, rough=0.85, bump=0.1)
    walk = noise_mat('Sidewalk2', (0.5, 0.48, 0.44), (0.58, 0.56, 0.52), scale=6, rough=0.8, bump=0.05)
    cx0 = off.x; cy0 = off.y
    xs_roads = [cx0 - 22.0, cx0 + 24.0, cx0 - 68.0, cx0 + 70.0]
    ys_roads = [cy0 - 30.0, cy0 + 34.0, cy0 - 76.0, cy0 + 80.0]
    for x in xs_roads[1:]:
        box_obj('Road', (x, cy0, gz - 0.005), (9.0, 220, 0.02), road); box_obj('Sidewalk', (x + 6.0, cy0, gz + 0.005), (2.4, 220, 0.04), walk); box_obj('Sidewalk', (x - 6.0, cy0, gz + 0.005), (2.4, 220, 0.04), walk)
    for y in ys_roads:
        box_obj('RoadX', (cx0, y, gz - 0.004), (220, 9.0, 0.022), road); box_obj('SidewalkX', (cx0, y + 6.0, gz + 0.006), (220, 2.4, 0.042), walk); box_obj('SidewalkX', (cx0, y - 6.0, gz + 0.006), (220, 2.4, 0.042), walk)
    box_obj('Sidewalk', (xs_roads[0] + 6.0, cy0, gz + 0.005), (2.4, 220, 0.04), walk)
    walls = [(0.93, 0.86, 0.72), (0.86, 0.72, 0.62), (0.74, 0.84, 0.8), (0.95, 0.92, 0.85), (0.9, 0.78, 0.8), (0.82, 0.86, 0.7)]
    roofs = [noise_mat('RoofTile', (0.55, 0.22, 0.12), (0.65, 0.3, 0.16), scale=12, rough=0.8, bump=0.2),
             noise_mat('RoofTile2', (0.6, 0.6, 0.58), (0.7, 0.7, 0.68), scale=12, rough=0.8, bump=0.1)]
    fmats = [facade_mat(f'Facade{i}', w) for i, w in enumerate(walls)]
    plain = [noise_mat(f'Stucco_{i}', tuple(c * 0.93 for c in w), w, scale=2, rough=0.9, bump=0.03) for i, w in enumerate(walls)]
    bx0, bx1, by0, by1 = building_box
    blocks = []
    xe = sorted(xs_roads); ye = sorted(ys_roads)
    for xa, xb in zip(xe[:-1], xe[1:]):
        for ya, yb in zip(ye[:-1], ye[1:]):
            x0, x1 = xa + 8.5, xb - 8.5; y0, y1 = ya + 8.5, yb - 8.5
            nx = max(1, int((x1 - x0) // 13)); ny = max(1, int((y1 - y0) // 13))
            for i in range(nx):
                for j in range(ny):
                    if 0 < i < nx - 1 and 0 < j < ny - 1: continue                 # back gardens in the middle of the block
                    cx = x0 + (i + 0.5) * (x1 - x0) / nx + rng.uniform(-1, 1); cy = y0 + (j + 0.5) * (y1 - y0) / ny + rng.uniform(-1, 1)
                    if bx0 - 6 < cx < bx1 + 6 and by0 - 6 < cy < by1 + 6: continue    # Mary's building + its yard
                    tall = rng.random() < 0.18
                    sx_, sy_ = rng.uniform(8, 11), rng.uniform(8, 11)
                    h = rng.uniform(9, 13) if tall else rng.uniform(3.2, 6.5)
                    k = rng.randrange(len(walls))
                    b = box_obj('House', (cx, cy, gz + h / 2), (sx_, sy_, h), fmats[k] if (tall or h > 5) else plain[k])
                    blocks.append(b)
                    if not tall: blocks.append(hip_roof(Vector((cx, cy, 0)), sx_, sy_, rng.uniform(1.6, 2.6), gz + h, roofs[rng.random() < 0.3]))
                    else: box_obj('Parapet', (cx, cy, gz + h + 0.3), (sx_ + 0.3, sy_ + 0.3, 0.6), plain[k])
                    if rng.random() < 0.45:
                        palm((cx + rng.choice((-1, 1)) * (sx_ / 2 + 2.0), cy + rng.uniform(-3, 3), gz), h=rng.uniform(6, 9), seed=rng.randrange(1000))
    return blocks


def slipper_foot(root, name='SlipperFoot'):
    """a foot resting in the slipper (blurred out in the compositor). Built in the slipper's local frame:
    sole on the slipper's footbed, toes under the vamp, ankle ending a little above the joint in grey ash."""
    L, Wd, T = 0.245, 0.086, 0.011; x_open = -0.02
    def half_w(x):
        u = x / (0.5 * L)
        if u > 1 or u < -1: return 0.0
        return 0.5 * Wd * math.sqrt(max(0.0, 1 - u * u)) ** 0.75 * (1.0 + 0.16 * u)
    def bed(x): return T + 0.012 * max(0.0, (-x / (0.5 * L) - 0.3) / 0.7) + 0.0012
    def vamp_h(x): return 0.04 * math.sin(0.5 * math.pi * min(1.0, (0.5 * L - x) / 0.07)) ** 0.8
    def height(x):
        if x >= x_open: return 0.8 * vamp_h(x) - 0.002
        u = (x_open - x) / (x_open + 0.072)                       # 0 at the opening .. 1 at the ankle
        hb = 0.8 * vamp_h(x_open) - 0.002
        return hb + (0.07 - hb) * math.sin(0.5 * math.pi * min(1.0, u)) if x > -0.072 else 0.07 - 0.25 * (-0.072 - x)
    x0, x1 = -0.5 * L + 0.016, 0.5 * L - 0.02
    bm = bmesh.new(); nx, nu = 30, 20; rings = []
    for j in range(nx + 1):
        x = x0 + (x1 - x0) * (1 - math.cos(math.pi * j / nx)) / 2
        hw = 0.82 * half_w(x); z0 = bed(x); h = height(x)
        tip = min(1.0, (x1 - x) / 0.025, (x - x0) / 0.02) ** 0.5           # round the toe and heel ends
        hw *= max(0.25, tip); h *= max(0.35, tip)
        ring = []
        for i in range(nu):
            a = 2 * math.pi * i / nu; ca, sa = math.cos(a), math.sin(a)
            z = z0 + h * max(0.0, sa) + 0.004 * min(0.0, sa)         # flat-ish sole
            ring.append(bm.verts.new((x, hw * ca, z)))
        rings.append(ring)
    for j in range(nx):
        for i in range(nu): bm.faces.new((rings[j][i], rings[j][(i + 1) % nu], rings[j + 1][(i + 1) % nu], rings[j + 1][i]))
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
    # ankle column rising from the back of the foot, ending in an uneven ash cap
    ax, ay = -0.07, 0.0; nz, na = 10, 20; cols = []
    for k in range(nz + 1):
        z = bed(ax) + 0.03 + 0.075 * k / nz; rx = 0.031 - 0.005 * k / nz; ry = 0.027 - 0.004 * k / nz
        col = []
        for i in range(na):
            a = 2 * math.pi * i / na
            dz = 0.008 * math.sin(3 * a + 1.3) + 0.005 * math.cos(5 * a) if k == nz else 0.0
            col.append(bm.verts.new((ax + rx * math.cos(a), ay + ry * math.sin(a), z + dz)))
        cols.append(col)
    for k in range(nz):
        for i in range(na): bm.faces.new((cols[k][i], cols[k][(i + 1) % na], cols[k + 1][(i + 1) % na], cols[k + 1][i]))
    bm.faces.new(list(reversed(cols[0])))
    top = bm.faces.new(cols[-1]); top.material_index = 1
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for f in me.polygons: f.use_smooth = True
    o = bpy.data.objects.new(name, me); link(o)
    sub = o.modifiers.new('Sub', 'SUBSURF'); sub.levels = 1; sub.render_levels = 2
    skin = bpy.data.materials.new('FootSkin'); skin.use_nodes = True; b = skin.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.62, 0.45, 0.36, 1); b.inputs['Roughness'].default_value = 0.5
    try: b.inputs['Subsurface Weight'].default_value = 0.15
    except Exception: pass
    me.materials.append(skin); me.materials.append(mat('FootAsh', (0.22, 0.21, 0.2), 0.95))
    o.parent = root; o.matrix_parent_inverse = Matrix.Identity(4); o.matrix_basis = Matrix.Identity(4)
    o['exposed_x'] = x_open + 0.004
    return o
