"""Locations of the bullet Short: a Texas farm yard in 1883 (farmhouse with a window, dusty yard,
split-rail fence, THE big tree, pines around the property)."""
import os, sys, math, random
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(REPO, 'shorts_common'))
import bpy, bmesh
from mathutils import Vector, Matrix
from kit import *          # noqa
import kit, lib

# layout (world, metres). The house faces -Y (front door / porch on the south side).
HOUSE = dict(x0=-3.5, x1=3.5, y0=-2.5, y1=2.5, floor=0.3, wall_h=2.75, t=0.12)
WINDOW = dict(wall='east', c=(3.5, -0.6), w=0.9, sill=1.05 + 0.3, h=1.2)   # east wall window (brother looks in)
TREE = Vector((9.0, -9.5, 0.0))      # the big tree
TREE_R = 0.46                        # trunk radius at chest height

# ---------------------------------------------------------------- materials
def dirt_mat():
    m = bpy.data.materials.new('yard_dirt'); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    n1 = nt.nodes.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value = 0.08; n1.inputs['Detail'].default_value = 6
    n2 = nt.nodes.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 2.5; n2.inputs['Detail'].default_value = 8
    n3 = nt.nodes.new('ShaderNodeTexVoronoi'); n3.inputs['Scale'].default_value = 9.0
    for n in (n1, n2, n3): nt.links.new(tc.outputs['Object'], n.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    e = ramp.color_ramp.elements
    e[0].position = 0.35; e[0].color = (0.42, 0.33, 0.22, 1)     # dust
    e[1].position = 0.68; e[1].color = (0.36, 0.34, 0.17, 1)     # dry grass
    e.new(0.52).color = (0.47, 0.37, 0.25, 1)
    nt.links.new(n1.outputs['Fac'], ramp.inputs[0])
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = 0.78; mr.inputs['To Max'].default_value = 1.12
    nt.links.new(n2.outputs['Fac'], mr.inputs[0])
    cc = nt.nodes.new('ShaderNodeCombineColor')
    for i in range(3): nt.links.new(mr.outputs[0], cc.inputs[i])
    nt.links.new(ramp.outputs[0], mx.inputs[6]); nt.links.new(cc.outputs[0], mx.inputs[7])
    nt.links.new(mx.outputs[2], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.97
    try: b.inputs['Specular IOR Level'].default_value = 0.2
    except Exception: pass
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.35; bp.inputs['Distance'].default_value = 0.02
    nt.links.new(n3.outputs['Distance'], bp.inputs['Height']); nt.links.new(bp.outputs[0], b.inputs['Normal'])
    return m

def board_mat(name, col, horizontal=True, board=0.16, rough=0.8):
    """Weathered boards: wood grain + dark gaps between boards (clapboard / plank walls / floors)."""
    m = lib.wood_mat(name, col, scale=4.0, rough=rough)
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = [n for n in nt.nodes if n.type == 'TEX_COORD'][0]
    wv = nt.nodes.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'Z' if horizontal else 'X'
    wv.wave_profile = 'SAW'; wv.inputs['Scale'].default_value = 1.0 / board / 6.283 * 6.283
    wv.inputs['Scale'].default_value = 1.0 / board
    nt.links.new(tc.outputs['Object'], wv.inputs['Vector'])
    gap = nt.nodes.new('ShaderNodeMapRange'); gap.inputs['From Min'].default_value = 0.9; gap.inputs['From Max'].default_value = 0.97
    gap.inputs['To Min'].default_value = 1.0; gap.inputs['To Max'].default_value = 0.35
    nt.links.new(wv.outputs['Fac'], gap.inputs[0])
    src = b.inputs['Base Color'].links[0].from_socket
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1
    cc = nt.nodes.new('ShaderNodeCombineColor')
    for i in range(3): nt.links.new(gap.outputs[0], cc.inputs[i])
    nt.links.new(src, mx.inputs[6]); nt.links.new(cc.outputs[0], mx.inputs[7]); nt.links.new(mx.outputs[2], b.inputs['Base Color'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.5; bp.inputs['Distance'].default_value = 0.01
    nt.links.new(gap.outputs[0], bp.inputs['Height']); nt.links.new(bp.outputs[0], b.inputs['Normal'])
    return m

def bark_mat():
    m = bpy.data.materials.new('bark'); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (6, 6, 1.2)
    nt.links.new(tc.outputs['Object'], mp.inputs[0])
    vo = nt.nodes.new('ShaderNodeTexVoronoi'); vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs['Scale'].default_value = 3.0
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 14; nz.inputs['Detail'].default_value = 8
    nt.links.new(mp.outputs[0], vo.inputs['Vector']); nt.links.new(mp.outputs[0], nz.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeValToRGB'); e = ramp.color_ramp.elements
    e[0].position = 0.0; e[0].color = (0.035, 0.022, 0.015, 1); e[1].position = 0.12; e[1].color = (0.2, 0.13, 0.08, 1)
    nt.links.new(vo.outputs['Distance'], ramp.inputs[0])
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 0.6
    nt.links.new(ramp.outputs[0], mx.inputs[6]); nt.links.new(nz.outputs['Color'], mx.inputs[7])
    nt.links.new(mx.outputs[2], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.95
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.9; bp.inputs['Distance'].default_value = 0.03
    mth = nt.nodes.new('ShaderNodeMath'); mth.operation = 'ADD'
    nt.links.new(vo.outputs['Distance'], mth.inputs[0]); nt.links.new(nz.outputs['Fac'], mth.inputs[1])
    nt.links.new(mth.outputs[0], bp.inputs['Height']); nt.links.new(bp.outputs[0], b.inputs['Normal'])
    return m

def glass_mat():
    m = bpy.data.materials.new('window_glass'); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.85, 0.9, 0.88, 1); b.inputs['Roughness'].default_value = 0.04
    b.inputs['Transmission Weight'].default_value = 1.0; b.inputs['IOR'].default_value = 1.45
    return m

# ---------------------------------------------------------------- ground and sky
def ground(size=400):
    g = lib.plane('ground', size, size, (0, 0, 0), dirt_mat())
    return g

# ---------------------------------------------------------------- farmhouse
def farmhouse(interior=True):
    H = HOUSE; t = H['t']; fz = H['floor']; wh = H['wall_h']
    ext = board_mat('clapboard', (0.42, 0.36, 0.29), horizontal=True, board=0.17)
    intw = board_mat('int_planks', (0.5, 0.36, 0.22), horizontal=False, board=0.2, rough=0.7)
    floorm = lib.wood_mat('floor_planks', (0.32, 0.2, 0.11), planks=True, rough=0.6)
    trim = lib.wood_mat('trim', (0.25, 0.18, 0.12), scale=8)
    roofm = board_mat('shingles', (0.23, 0.2, 0.18), horizontal=True, board=0.14, rough=0.9)
    stone = mat('stone_pier', (0.35, 0.33, 0.3), 0.95)
    objs = []
    x0, x1, y0, y1 = H['x0'], H['x1'], H['y0'], H['y1']
    # stone piers and a skirt board under the floor
    for x in (x0 + 0.2, 0, x1 - 0.2):
        for y in (y0 + 0.2, 0, y1 - 0.2):
            objs.append(box(f'pier_{x}_{y}', (0.3, 0.3, fz - 0.07), (x, y, (fz - 0.07) / 2), stone))
    objs.append(box_mm('floor', (x0, y0, fz - 0.06), (x1, y1, fz), floorm))
    # walls (outer face = clapboard, inner face = planks): built as boxes with openings
    def wall_x(name, y, openings, ins):
        """wall along X at y (thickness t, inside toward `ins` sign); openings: list of (xc, w, z0, z1)."""
        segs = []
        xs = sorted([(o[0] - o[1] / 2, o[0] + o[1] / 2, o[2], o[3]) for o in openings])
        cur = x0
        for a, b, z0, z1 in xs:
            segs.append((cur, a, fz, fz + wh)); segs.append((a, b, fz, z0)); segs.append((a, b, z1, fz + wh)); cur = b
        segs.append((cur, x1, fz, fz + wh))
        for i, (a, b, z0, z1) in enumerate(segs):
            if b - a < 1e-3 or z1 - z0 < 1e-3: continue
            o = box_mm(f'{name}_{i}', (a, y - t / 2, z0), (b, y + t / 2, z1), ext); objs.append(o)
            o.data.materials.append(intw)
            for p in o.data.polygons:
                if p.normal.y * ins > 0.5: p.material_index = 1
    def wall_y(name, x, openings, ins):
        segs = []
        ys = sorted([(o[0] - o[1] / 2, o[0] + o[1] / 2, o[2], o[3]) for o in openings])
        cur = y0 + t / 2
        for a, b, z0, z1 in ys:
            segs.append((cur, a, fz, fz + wh)); segs.append((a, b, fz, z0)); segs.append((a, b, z1, fz + wh)); cur = b
        segs.append((cur, y1 - t / 2, fz, fz + wh))
        for i, (a, b, z0, z1) in enumerate(segs):
            if b - a < 1e-3 or z1 - z0 < 1e-3: continue
            o = box_mm(f'{name}_{i}', (x - t / 2, a, z0), (x + t / 2, b, z1), ext); objs.append(o)
            o.data.materials.append(intw)
            for p in o.data.polygons:
                if p.normal.x * ins > 0.5: p.material_index = 1
    W = WINDOW
    door = (-1.2, 0.95, fz, fz + 2.1)
    wall_x('wall_s', y0, [door, (1.6, 0.9, fz + 1.0, fz + 2.15)], +1)
    wall_x('wall_n', y1, [(0.0, 0.9, fz + 1.0, fz + 2.15)], -1)
    wall_y('wall_w', x0, [(0.4, 0.9, fz + 1.0, fz + 2.15)], +1)
    wall_y('wall_e', x1, [(W['c'][1], W['w'], W['sill'], W['sill'] + W['h'])], -1)
    # gable roof: ridge along X
    ridge = fz + wh + 1.7; ov = 0.45
    for sg in (-1, 1):
        y_out = (y0 - ov) if sg < 0 else (y1 + ov)
        z_out = fz + wh - ov * 1.7 / ((y1 - y0) / 2)
        L = math.hypot((y1 - y0) / 2 + ov, ridge - z_out)
        ang = math.atan2(ridge - z_out, (y1 - y0) / 2 + ov)
        o = box(f'roof_{sg}', (x1 - x0 + 2 * ov, L, 0.07), (0, sg * ((y1 - y0) / 2 + ov) / 2, (ridge + z_out) / 2 + 0.035), roofm,
                rot=(-sg * ang, 0, 0))
        objs.append(o)
    # gable triangles
    for x in (x0, x1):
        bm = bmesh.new()
        vs = [bm.verts.new((x - t / 2, y0, fz + wh)), bm.verts.new((x - t / 2, y1, fz + wh)), bm.verts.new((x - t / 2, 0, ridge)),
              bm.verts.new((x + t / 2, y0, fz + wh)), bm.verts.new((x + t / 2, y1, fz + wh)), bm.verts.new((x + t / 2, 0, ridge))]
        bm.faces.new((vs[0], vs[1], vs[2])); bm.faces.new((vs[5], vs[4], vs[3]))
        bm.faces.new((vs[0], vs[3], vs[4], vs[1])); bm.faces.new((vs[1], vs[4], vs[5], vs[2])); bm.faces.new((vs[2], vs[5], vs[3], vs[0]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        objs.append(mesh_obj(f'gable_{x}', bm, ext))
    # ceiling (inside)
    objs.append(box_mm('ceiling', (x0 + t / 2, y0 + t / 2, fz + wh - 0.04), (x1 - t / 2, y1 - t / 2, fz + wh), intw))
    # porch (south): deck, steps, posts, roof
    deck = box_mm('porch_deck', (x0 - 0.2, y0 - 1.8, fz - 0.06), (x1 + 0.2, y0 - t / 2, fz), floorm); objs.append(deck)
    for i, (z, dy) in enumerate(((0.1, 0.0), (0.2, 0.0))):
        pass
    objs.append(box_mm('porch_step', (-1.9, y0 - 2.2, 0.0), (-0.5, y0 - 1.8, fz / 2), lib.wood_mat('step', (0.3, 0.2, 0.12))))
    for x in (x0 - 0.05, -2.2, 0.2, 2.2, x1 + 0.05):
        objs.append(box(f'porch_post_{x}', (0.12, 0.12, wh - 0.05), (x, y0 - 1.7, fz + (wh - 0.05) / 2), trim))
    objs.append(box_mm('porch_beam', (x0 - 0.2, y0 - 1.78, fz + wh - 0.17), (x1 + 0.2, y0 - 1.62, fz + wh - 0.03), trim))
    pr = box('porch_roof', (x1 - x0 + 0.5, 2.1, 0.06), (0, y0 - 0.95, fz + wh + 0.06), roofm, rot=(math.radians(-8), 0, 0)); objs.append(pr)
    # chimney
    objs.append(box_mm('chimney', (x0 + 0.65, 0.65, fz + wh + 0.02), (x0 + 1.15, 1.15, ridge + 0.8), mat('brick', (0.36, 0.17, 0.11), 0.9)))
    # windows: frame + upper sash with glass; lower sash raised behind it (the east one is open)
    glass = glass_mat()
    def window(name, c, axis, w, z0, h, open_=False):
        fr = []
        if axis == 'x':     # wall along Y at x=c[0], window centred at y=c[1]
            X, Yc = c
            def B(n, mn, mx_): fr.append(box_mm(f'{name}_{n}', mn, mx_, trim))
            B('sill', (X - 0.13, Yc - w / 2 - 0.06, z0 - 0.05), (X + 0.13, Yc + w / 2 + 0.06, z0))
            B('head', (X - 0.08, Yc - w / 2 - 0.06, z0 + h), (X + 0.08, Yc + w / 2 + 0.06, z0 + h + 0.07))
            B('jamb_a', (X - 0.08, Yc - w / 2 - 0.06, z0), (X + 0.08, Yc - w / 2, z0 + h))
            B('jamb_b', (X - 0.08, Yc + w / 2, z0), (X + 0.08, Yc + w / 2 + 0.06, z0 + h))
            # upper sash (fixed), outer track
            zu = z0 + h / 2
            B('us_bot', (X + 0.01, Yc - w / 2, zu - 0.03), (X + 0.05, Yc + w / 2, zu + 0.03))
            B('us_mid', (X + 0.01, Yc - 0.015, zu), (X + 0.05, Yc + 0.015, z0 + h))
            g = box_mm(f'{name}_glass_u', (X + 0.028, Yc - w / 2, zu), (X + 0.032, Yc + w / 2, z0 + h), glass); fr.append(g)
            # lower sash: raised behind the upper one when open
            lz = zu - 0.01 if open_ else z0
            B('ls_bot', (X - 0.05, Yc - w / 2, lz), (X - 0.01, Yc + w / 2, lz + 0.05))
            B('ls_top', (X - 0.05, Yc - w / 2, lz + h / 2 - 0.03), (X - 0.01, Yc + w / 2, lz + h / 2))
            B('ls_mid', (X - 0.05, Yc - 0.015, lz), (X - 0.01, Yc + 0.015, lz + h / 2))
            fr.append(box_mm(f'{name}_glass_l', (X - 0.032, Yc - w / 2, lz + 0.05), (X - 0.028, Yc + w / 2, lz + h / 2 - 0.03), glass))
        else:               # wall along X at y=c[1], window centred at x=c[0]
            Xc, Y = c
            def B(n, mn, mx_): fr.append(box_mm(f'{name}_{n}', mn, mx_, trim))
            B('sill', (Xc - w / 2 - 0.06, Y - 0.13, z0 - 0.05), (Xc + w / 2 + 0.06, Y + 0.13, z0))
            B('head', (Xc - w / 2 - 0.06, Y - 0.08, z0 + h), (Xc + w / 2 + 0.06, Y + 0.08, z0 + h + 0.07))
            B('jamb_a', (Xc - w / 2 - 0.06, Y - 0.08, z0), (Xc - w / 2, Y + 0.08, z0 + h))
            B('jamb_b', (Xc + w / 2, Y - 0.08, z0), (Xc + w / 2 + 0.06, Y + 0.08, z0 + h))
            B('mid', (Xc - w / 2, Y - 0.02, z0 + h / 2 - 0.03), (Xc + w / 2, Y + 0.02, z0 + h / 2 + 0.03))
            fr.append(box_mm(f'{name}_glass', (Xc - w / 2, Y - 0.003, z0), (Xc + w / 2, Y + 0.003, z0 + h), glass))
        objs.extend(fr)
    window('win_e', (x1, WINDOW['c'][1]), 'x', WINDOW['w'], WINDOW['sill'], WINDOW['h'], open_=True)
    window('win_s', (1.6, y0), 'y', 0.9, fz + 1.0, 1.15)
    window('win_n', (0.0, y1), 'y', 0.9, fz + 1.0, 1.15)
    # west window: wall along Y at x0
    window('win_w', (x0, 0.4), 'x', 0.9, fz + 1.0, 1.15)
    # front door (closed) on the south wall
    objs.append(box_mm('door', (door[0] - door[1] / 2, y0 - 0.03, fz), (door[0] + door[1] / 2, y0 + 0.01, fz + 2.1), lib.wood_mat('door', (0.3, 0.19, 0.1), scale=6)))
    objs.append(sphere('door_knob', 0.03, (door[0] + 0.33, y0 - 0.06, fz + 1.0), mat('brass', (0.6, 0.45, 0.2), 0.3, metal=1)))
    if interior: objs += furnish()
    return objs

def furnish():
    """Simple 1880s interior: table, two chairs, iron stove with pipe, cupboard, rag rug, oil lamp."""
    H = HOUSE; fz = H['floor']
    wood = lib.wood_mat('furn_wood', (0.36, 0.22, 0.12), scale=6, rough=0.55)
    iron = mat('iron', (0.04, 0.04, 0.045), 0.5, metal=0.7)
    o = []
    # table (top 0.76) near the north-west
    tx, ty = -1.2, 0.9
    o.append(box('table_top', (1.3, 0.8, 0.045), (tx, ty, fz + 0.76 - 0.022), wood, bevel=0.01))
    for dx in (-0.58, 0.58):
        for dy in (-0.33, 0.33):
            o.append(box(f'table_leg_{dx}_{dy}', (0.06, 0.06, 0.74), (tx + dx, ty + dy, fz + 0.37), wood))
    for i, (cx, cy, yaw) in enumerate(((tx - 0.25, ty - 0.62, 0.0), (tx + 0.35, ty + 0.62, math.pi))):
        seat = box(f'chair{i}_seat', (0.42, 0.42, 0.04), (cx, cy, fz + 0.45), wood)
        o.append(seat)
        for dx in (-0.18, 0.18):
            for dy in (-0.18, 0.18):
                o.append(box(f'chair{i}_leg_{dx}_{dy}', (0.035, 0.035, 0.43), (cx + dx, cy + dy, fz + 0.215), wood))
        by = cy + (0.19 if yaw == 0 else -0.19)
        for dx in (-0.18, 0.18):
            o.append(box(f'chair{i}_post_{dx}', (0.035, 0.035, 0.5), (cx + dx, by, fz + 0.72), wood))
        o.append(box(f'chair{i}_rail', (0.4, 0.03, 0.08), (cx, by, fz + 0.9), wood))
    # stove in the west-north corner with stove pipe to the ceiling
    sx, sy = -2.9, 1.7
    o.append(box('stove_body', (0.7, 0.55, 0.6), (sx, sy, fz + 0.2 + 0.3), iron, bevel=0.02))
    for dx in (-0.3, 0.3):
        for dy in (-0.22, 0.22):
            o.append(cyl(f'stove_leg_{dx}_{dy}', 0.03, 0.2, (sx + dx, sy + dy, fz), iron, seg=10))
    o.append(cyl('stove_pipe', 0.065, H['wall_h'] - 0.8, (sx + 0.15, sy + 0.1, fz + 0.8), iron, seg=16))
    # cupboard against the north wall
    o.append(box('cupboard', (1.0, 0.45, 1.9), (1.8, H['y1'] - 0.3, fz + 0.95), wood, bevel=0.01))
    # rag rug
    o.append(box('rug', (1.8, 1.2, 0.006), (0.3, -0.5, fz + 0.003), kit.fabric('rug', (0.2, 0.09, 0.06), noise=0.35, scale=30)))
    # oil lamp on the table
    o.append(cyl('lamp_base', 0.06, 0.06, (tx + 0.3, ty + 0.1, fz + 0.76), mat('brass2', (0.6, 0.45, 0.2), 0.3, metal=1), seg=16))
    o.append(sphere('lamp_glass', 0.055, (tx + 0.3, ty + 0.1, fz + 0.76 + 0.13), mat('lamp_glow', (1, 0.8, 0.5), 0.2, emit=(1, 0.75, 0.4), estr=3.0), seg=16))
    return o

# ---------------------------------------------------------------- fence
def fence(points, name='fence'):
    wood = lib.wood_mat('fence_wood', (0.33, 0.27, 0.2), scale=6, rough=0.9)
    o = []
    for i, (p, q) in enumerate(zip(points[:-1], points[1:])):
        p, q = Vector(p), Vector(q); d = q - p; L = d.length; n = max(1, int(L / 2.4))
        for k in range(n + 1):
            c = p + d * (k / n)
            if k < n or i == len(points) - 2:
                o.append(box(f'{name}_post_{i}_{k}', (0.1, 0.1, 1.25), (c.x, c.y, 0.625), wood, rot=(0, 0, math.atan2(d.y, d.x))))
        for z in (0.55, 1.0):
            r = box(f'{name}_rail_{i}_{z}', (L, 0.05, 0.09), ((p.x + q.x) / 2, (p.y + q.y) / 2, z), wood, rot=(0, 0, math.atan2(d.y, d.x)))
            o.append(r)
    return o

# ---------------------------------------------------------------- trees
_PINE = None
def _pine_source():
    """Import the pine forest model once; return its single tree meshes (green) as hidden templates."""
    global _PINE
    if _PINE is not None: return _PINE
    objs = lib._import(kit.PINE)
    for o in list(objs):
        if o.type == 'MESH' and o.name.startswith('obj'):
            bpy.data.objects.remove(o); objs.remove(o)
    src = [o for o in objs if o.type == 'MESH'][0]
    me = src.data; me.transform(src.matrix_world)
    for o in objs:
        if o is not src and o.name in bpy.data.objects and o.type != 'MESH': pass
    src.parent = None; src.matrix_world = Matrix()
    # recolour the snowy texture toward pine green
    for m in me.materials:
        if m and m.use_nodes:
            lib.recolor_flat(m, (0.08, 0.16, 0.06), 0.65, rough=0.85)
    # split into separate trees: every connected piece (leaf card) goes to the nearest trunk
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    comps = []; seen = set()
    for v in bm.verts:
        if v.index in seen: continue
        st = [v]; c = []; seen.add(v.index)
        while st:
            x = st.pop(); c.append(x.index)
            for e in x.link_edges:
                y = e.other_vert(x)
                if y.index not in seen: seen.add(y.index); st.append(y)
        comps.append(c)
    info = []
    for c in comps:
        cs = [bm.verts[i].co for i in c]
        info.append((min(p.z for p in cs), max(p.z for p in cs), sum(cs, Vector()) / len(cs), c))
    trunks = [(Vector((ctr.x, ctr.y, 0)), [c]) for lo, hi, ctr, c in info if lo < 0.1 and hi - lo > 4.0]
    for lo, hi, ctr, c in info:
        if lo < 0.1 and hi - lo > 4.0: continue
        q = Vector((ctr.x, ctr.y, 0))
        best = min(trunks, key=lambda tr: (tr[0] - q).length)
        if (best[0] - q).length < 2.2: best[1].append(c)        # stray cards far from any trunk are dropped
    groups = [(tr[0], [i for c in tr[1] for i in c]) for tr in trunks]
    out = []
    for gi, (ctr, c) in enumerate(groups[:12]):
        keep = set(c)
        nb = bm.copy(); nb.verts.ensure_lookup_table()
        bmesh.ops.delete(nb, geom=[nb.verts[i] for i in range(len(nb.verts)) if i not in keep], context='VERTS')
        cs = [v.co for v in nb.verts]
        lo = min(p.z for p in cs)
        base = [p for p in cs if p.z < lo + 0.3]
        bx = sum((p.x for p in base)) / len(base); by = sum((p.y for p in base)) / len(base)
        bmesh.ops.translate(nb, verts=nb.verts, vec=(-bx, -by, -lo))
        t = mesh_obj(f'pine_tpl_{gi}', nb, None)
        for m in me.materials: t.data.materials.append(m)
        ca = t.data.color_attributes
        if len(ca):
            ca.active_color_index = 0; ca.render_color_index = 0
        t.hide_render = True; t.hide_viewport = True
        out.append(t)
    bm.free()
    bpy.data.objects.remove(src)
    _PINE = out
    return out

def pine(pos, scale=1.0, rot=0.0, idx=0, name=None, min_z=None):
    tpl = _pine_source()[idx % len(_pine_source())]
    data = tpl.data
    if min_z is not None:      # drop the low branches (clear trunk)
        data = tpl.data.copy()
        bm = bmesh.new(); bm.from_mesh(data)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < min_z], context='VERTS')
        bm.to_mesh(data); bm.free()
        ca = data.color_attributes
        if len(ca): ca.active_color_index = 0; ca.render_color_index = 0
    o = bpy.data.objects.new(name or f'pine_{pos[0]:.0f}_{pos[1]:.0f}', data)
    lib.link(o); o.location = pos; o.scale = (scale,) * 3; o.rotation_euler = (0, 0, rot)
    return o

def big_tree(pos=TREE):
    """THE big tree: thick bark trunk with root flare built in code, crowned with a scaled pine."""
    bark = bark_mat()
    bm = bmesh.new(); seg = 40; rings = []
    hs = [0.0, 0.08, 0.25, 0.6, 1.2, 1.4, 2.0, 3.0, 4.2, 5.5]
    rng = random.Random(4)
    for h in hs:
        r = TREE_R * (1 + 0.55 * math.exp(-h / 0.25)) * (1 - 0.06 * max(0.0, h - 1.4) / 4.0)
        ring = []
        for i in range(seg):
            a = 2 * math.pi * i / seg
            bump = 1 + 0.035 * math.sin(5 * a + h) + (0.12 * math.exp(-h / 0.2) * max(0, math.sin(3 * a + 0.5)) ** 3)
            ring.append(bm.verts.new((r * bump * math.cos(a), r * bump * math.sin(a), h)))
        rings.append(ring)
    rings[0] = [bm.verts.new((v.co.x * 1.0, v.co.y * 1.0, -0.15)) for v in rings[0]]   # sinks into the ground (rooted)
    for r0, r1 in zip(rings[:-1], rings[1:]):
        for i in range(seg):
            j = (i + 1) % seg
            bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    trunk = mesh_obj('bigtree_trunk', bm, bark, smooth=True)
    trunk.location = pos
    crown = pine(pos + Vector((0, 0, 0.0)), scale=2.1, rot=0.4, idx=3, name='bigtree_crown', min_z=2.4)
    return trunk, crown

def forest(center=Vector((0, 0, 0)), r0=28, r1=70, n=60, seed=2, avoid=()):
    rng = random.Random(seed); o = []
    for i in range(n):
        a = rng.uniform(0, 2 * math.pi); r = rng.uniform(r0, r1)
        p = center + Vector((r * math.cos(a), r * math.sin(a), 0))
        if any((p - Vector(q)).length < rr for q, rr in avoid): continue
        o.append(pine(p, scale=rng.uniform(1.3, 2.2), rot=rng.uniform(0, 6.28), idx=i))
    return o

def interior_lights(strength=1.0):
    H = HOUSE; fz = H['floor']
    out = [light('room_fill', 'AREA', (0.0, 0.0, fz + H['wall_h'] - 0.1), 110 * strength, col=(1.0, 0.9, 0.78), size=3.0),
           light('lamp_pt', 'POINT', (-0.9, 1.0, fz + 0.95), 25 * strength, col=(1.0, 0.7, 0.4), size=0.05)]
    return out

def build_farm(interior=True, trees=True):
    s = bpy.context.scene
    kit.sun_sky(elev=38, rot=35)
    objs = {'ground': ground()}
    objs['house'] = farmhouse(interior)
    if interior: objs['lights'] = interior_lights()
    objs['fence'] = fence([(-14, -16), (16, -16), (16, 14), (-14, 14), (-14, -16)])
    if trees:
        objs['tree'] = big_tree()
        objs['forest'] = forest(avoid=[((0, 0, 0), 20)])
    return objs
