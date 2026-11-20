"""The man's home: 'Modern apartment interior' (Katydid, CC BY) + Japanese touches."""
from lib import *

APT = REPO + '/assets/buildings/modern_apartment_interior/Modern_apartment_interior.usdz'
ZOFF = -0.1388
# key layout (meters, floor z=0)
TATAMI = (-2.06, 0.67, -1.60, 2.04)      # x0,x1,y0,y1
SHOJI_X = 0.70
OSH = dict(x0=-2.96, x1=-2.06, y0=-0.71, y1=1.11, shelf=0.80, top=1.62, ceil=2.18)
FRIDGE = dict(at=(4.18, -0.22), rot=0.0, d=0.66, w=0.68, h=1.80)   # replaces the model's built-in (non-opening) fridge
DOOR = dict(x0=0.25, x1=1.15, y=4.56)
CEIL = 2.37
CORR_CEIL = 2.16   # corridor ceiling is lower

def shell_material():
    m = bpy.data.materials.new('jp_shell'); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links
    b = N['Principled BSDF']
    cf, rf, nf = tex_nodes(nt, 'hinoki_planks', 0.8, 'world', tint=(1.0, 0.92, 0.82), rot90=True)
    cw, rw, nw = tex_nodes(nt, 'japanese_cedar_planks', 1.0, 'world', tint=(1.05, 1.0, 0.92))
    g = N.new('ShaderNodeNewGeometry'); sep = N.new('ShaderNodeSeparateXYZ'); L.new(g.outputs['Normal'], sep.inputs[0])
    up = N.new('ShaderNodeMath'); up.operation = 'GREATER_THAN'; up.inputs[1].default_value = 0.7; L.new(sep.outputs[2], up.inputs[0])
    dn = N.new('ShaderNodeMath'); dn.operation = 'LESS_THAN'; dn.inputs[1].default_value = -0.7; L.new(sep.outputs[2], dn.inputs[0])
    # floor vs wall
    m1 = N.new('ShaderNodeMix'); m1.data_type = 'RGBA'; L.new(up.outputs[0], m1.inputs['Factor']); L.new(cw, m1.inputs[6]); L.new(cf, m1.inputs[7])
    m2 = N.new('ShaderNodeMix'); m2.data_type = 'RGBA'; L.new(dn.outputs[0], m2.inputs['Factor']); L.new(m1.outputs[2], m2.inputs[6])
    m2.inputs[7].default_value = (0.86, 0.84, 0.8, 1)
    L.new(m2.outputs[2], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.55
    if nw: L.new(nw, b.inputs['Normal'])
    return m

def delete_faces(o, test):
    me = o.data; bm = bmesh.new(); bm.from_mesh(me)
    mw = o.matrix_world; dead = [f for f in bm.faces if test(mw @ f.calc_center_median())]
    bmesh.ops.delete(bm, geom=dead, context='FACES'); bm.to_mesh(me); bm.free()
    return len(dead)

def in_box(p, x0, x1, y0, y1, z0, z1):
    return x0 <= p.x <= x1 and y0 <= p.y <= y1 and z0 <= p.z <= z1

def import_apartment(c):
    before = set(bpy.data.objects)
    bpy.ops.wm.usd_import(filepath=APT, scale=0.01)
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        link(o, c)
        if o.parent is None: o.location.z += ZOFF
    bpy.context.view_layer.update()
    O = bpy.data.objects
    for n in ['Material2.001', 'Material3.027', 'Material3.021',      # exterior shell copies
              'Material3.010', 'Material3.020', 'Material3.009',      # sofa, coffee table, rug
              'Material3.001', 'Material3.008', 'Material3.017', 'Material3']:  # left wall shelves, misc living items
        if n in O: O[n].hide_render = True; O[n].hide_viewport = True
    x0, x1, y0, y1 = TATAMI
    # living-room furniture inside the future tatami room / oshiire (all baked into the big mesh)
    for n in [o.name for o in new if o.type == 'MESH' and not o.hide_render]:
        o = O[n]
        k = delete_faces(o, lambda p: in_box(p, x0 + 0.02, SHOJI_X + 0.4, y0 - 0.5, y1 - 0.03, 0.015, 2.05)
                         or in_box(p, OSH['x0'] + 0.03, x0 + 0.02, OSH['y0'] - 0.3, OSH['y1'] + 0.3, 0.015, 2.30))
        if k: print('deleted', k, 'faces from', n)
    # doorway through the model's hallway end wall
    for n in [o.name for o in new if o.type == 'MESH']:
        k = delete_faces(O[n], lambda p: in_box(p, DOOR['x0'] - 0.02, DOOR['x1'] + 0.02, DOOR['y'] - 0.08, DOOR['y'] + 0.4, -0.05, 2.13))
        if k: print('doorway: deleted', k, 'faces from', n)
    # the model's fridge (baked into the back kitchen unit) - replaced by an opening one
    k = delete_faces(O['Material3.012'], lambda p: p.x > FRIDGE['at'][0] - 0.36)
    print('deleted', k, 'fridge faces')
    O['Material3.018'].data.materials.clear()
    O['Material3.018'].data.materials.append(tex('table_wood_w', 'japanese_cedar_planks', 2.0, 'world', tint=(0.55, 0.38, 0.22), rough=0.35))
    O['Material2.002'].data.materials.clear()   # zebra-striped dining chairs -> plain dark wood
    O['Material2.002'].data.materials.append(tex('table_wood_w', 'japanese_cedar_planks', 2.0, 'world', tint=(0.55, 0.38, 0.22), rough=0.35))
    O['Material3.023'].data.materials.clear()
    O['Material3.023'].data.materials.append(tex('table_wood_w', 'japanese_cedar_planks', 2.0, 'world', tint=(0.55, 0.38, 0.22), rough=0.35))
    sm = shell_material()
    for n in ['Material2', 'Material3.007', 'Material3.035', 'Material3.014', 'Material3.038', 'Material3.019', 'Material3.013', 'Material3.034']:
        if n in O:
            O[n].data.materials.clear(); O[n].data.materials.append(sm)
    return new

def tatami(c):
    x0, x1, y0, y1 = TATAMI
    mt = tex('tatami', 'tatami_mat', 1.1, 'world', tint=(1.0, 0.98, 0.85))
    edge = flat('tatami_edge', (0.05, 0.06, 0.05), 0.7)
    base = box('tatami_base', ((x0 + x1) / 2, (y0 + y1) / 2, 0.02), (x1 - x0, y1 - y0, 0.04), flat('tatami_base', (0.3, 0.25, 0.18)), c)
    objs = []
    W, Lm = 0.91, 1.82
    for i in range(3):
        for j in range(2):
            cx = x0 + W * (i + 0.5); cy = y0 + Lm * (j + 0.5)
            objs.append(box(f'tatami_{i}{j}', (cx, cy, 0.055), (W - 0.006, Lm - 0.006, 0.03), mt, c, bevel=0.004))
            for s in (-1, 1):   # black cloth edges along the long sides
                objs.append(box(f'tedge_{i}{j}{s}', (cx + s * (W / 2 - 0.018), cy, 0.056), (0.03, Lm - 0.01, 0.031), edge, c))
    return objs

def plaster_wall(name, x0, x1, y0, y1, z0, z1, c):
    m = tex('plaster', 'white_plaster_02', 0.6, 'world', tint=(0.98, 0.95, 0.88))
    return box(name, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0), m, c)

def wood_mat():
    return tex('wood_frame', 'japanese_cedar_planks', 2.0, 'object', tint=(0.9, 0.75, 0.55), rough=0.5)

def shoji_panel(name, w, h, c, paper=True):
    """panel centred at origin, in the YZ plane (thin along X), bottom at z=0"""
    wm = wood_mat(); parts = []
    t, d = 0.03, 0.03
    parts.append(box(name + '_l', (0, -w / 2 + t / 2, h / 2), (d, t, h), wm))
    parts.append(box(name + '_r', (0, w / 2 - t / 2, h / 2), (d, t, h), wm))
    parts.append(box(name + '_b', (0, 0, 0.06), (d, w, 0.12), wm))
    parts.append(box(name + '_t', (0, 0, h - t / 2), (d, w, t), wm))
    nx, nz = 3, 6
    for i in range(1, nx):
        parts.append(box(name + f'_v{i}', (0, -w / 2 + w * i / nx, h / 2), (0.012, 0.012, h), wm))
    for k in range(1, nz):
        z = 0.12 + (h - 0.12) * k / nz
        parts.append(box(name + f'_h{k}', (0, 0, z), (0.012, w, 0.012), wm))
    if paper:
        parts.append(box(name + '_p', (0.008, 0, (h + 0.12) / 2), (0.002, w - 2 * t, h - 0.12 - t), shoji_paper()))
    o = join(parts, name)
    link(o, c)
    return o

def shoji_wall(c):
    """4 sliding shoji between the tatami room and the kitchen strip (x = SHOJI_X)"""
    x0, x1, y0, y1 = TATAMI
    H = 1.80; W = (y1 - y0) / 4
    panels = []
    for i in range(4):
        p = shoji_panel(f'shoji_{i}', W + 0.02, H, c)
        p.location = (SHOJI_X + (0.035 if i % 2 else 0.0), y0 + W * (i + 0.5), 0.0)
        panels.append(p)
    wm = wood_mat()
    box('shoji_rail_b', (SHOJI_X + 0.018, (y0 + y1) / 2, 0.005), (0.10, y1 - y0, 0.01), wm, c)
    box('shoji_kamoi', (SHOJI_X + 0.018, (y0 + y1) / 2, H + 0.03), (0.10, y1 - y0, 0.06), wm, c)
    plaster_wall('ramma_wall', SHOJI_X - 0.03, SHOJI_X + 0.07, y0, y1, H + 0.06, CEIL + 0.02, c)
    # corridor mouth: wall closing the tatami room top between corridor wall and shoji
    plaster_wall('tatami_top_wall', -0.13, SHOJI_X - 0.03, y1, y1 + 0.06, 0.0, CEIL + 0.02, c)
    return panels

def oshiire(c):
    o = OSH; wm = wood_mat(); parts = {}
    xi0, xi1 = o['x0'], o['x1']; y0, y1 = o['y0'], o['y1']; cy = (y0 + y1) / 2; W = y1 - y0
    inner = tex('osh_inner', 'plywood', 1.0, 'world', tint=(0.85, 0.75, 0.6)) if os.path.exists(PH + '/plywood') else flat('osh_inner', (0.55, 0.45, 0.33), 0.8)
    # partition walls left/right of the closet and the bulkhead above it
    plaster_wall('osh_wall_a', xi1, xi1 + 0.08, TATAMI[2], y0, 0, CEIL + 0.02, c)
    plaster_wall('osh_wall_b', xi1, xi1 + 0.08, y1, TATAMI[3], 0, CEIL + 0.02, c)
    # interior box (back/sides/floor/shelf/upper floor/ceiling)
    box('osh_back', (xi0 + 0.01, cy, CEIL / 2), (0.02, W, CEIL), inner, c)
    box('osh_side_a', ((xi0 + xi1) / 2, y0 + 0.01, CEIL / 2), (xi1 - xi0, 0.02, CEIL), inner, c)
    box('osh_side_b', ((xi0 + xi1) / 2, y1 - 0.01, CEIL / 2), (xi1 - xi0, 0.02, CEIL), inner, c)
    box('osh_floor', ((xi0 + xi1) / 2, cy, 0.03), (xi1 - xi0, W, 0.06), inner, c)
    box('osh_shelf', ((xi0 + xi1) / 2, cy, o['shelf']), (xi1 - xi0, W, 0.03), inner, c)
    box('osh_upper_floor', ((xi0 + xi1) / 2, cy, o['top'] + 0.015), (xi1 - xi0, W, 0.03), inner, c)
    box('osh_ceiling', ((xi0 + xi1) / 2, cy, o['ceil'] + 0.01), (xi1 - xi0, W, 0.02), inner, c)
    # front frame
    box('osh_post_a', (xi1 + 0.02, y0 + 0.02, CEIL / 2), (0.05, 0.05, CEIL), wm, c)
    box('osh_post_b', (xi1 + 0.02, y1 - 0.02, CEIL / 2), (0.05, 0.05, CEIL), wm, c)
    box('osh_kamoi', (xi1 + 0.02, cy, o['top'] - 0.02), (0.06, W, 0.06), wm, c)
    box('osh_sill_top', (xi1 + 0.02, cy, o['top'] + 0.02), (0.06, W, 0.04), wm, c)
    box('osh_rail', (xi1 + 0.02, cy, 0.065), (0.06, W, 0.01), wm, c)
    # doors: 2 big fusuma (lower), 2 small upper doors (the tiny closet high in the wall)
    fus = tex('fusuma', 'white_plaster_02', 1.2, 'object', tint=(0.93, 0.86, 0.7), rough=0.85)
    doors = {}
    hw = W / 2
    for i in range(2):
        d = join([box(f'fus{i}_p', (0, 0, (o['top'] - 0.1) / 2), (0.02, hw, o['top'] - 0.12), fus),
                  box(f'fus{i}_fl', (0, -hw / 2 + 0.012, (o['top'] - 0.1) / 2), (0.028, 0.024, o['top'] - 0.1), wm),
                  box(f'fus{i}_fr', (0, hw / 2 - 0.012, (o['top'] - 0.1) / 2), (0.028, 0.024, o['top'] - 0.1), wm),
                  cyl(f'fus{i}_pull', (0.012, (hw / 2 - 0.1) * (1 if i == 0 else -1), 0.85), 0.03, 0.006, flat('pull', (0.08, 0.07, 0.06), 0.4, 0.6), axis='X')],
                 f'fusuma_{i}')
        link(d, c); d.location = (xi1 + (0.0 if i == 0 else 0.03), y0 + hw * (i + 0.5), 0.07)
        doors[f'fusuma_{i}'] = d
    uh = o['ceil'] - o['top'] - 0.05
    for i in range(2):
        d = join([box(f'up{i}_p', (0, 0, uh / 2), (0.02, hw, uh - 0.02), fus),
                  box(f'up{i}_fl', (0, -hw / 2 + 0.012, uh / 2), (0.028, 0.024, uh), wm),
                  box(f'up{i}_fr', (0, hw / 2 - 0.012, uh / 2), (0.028, 0.024, uh), wm),
                  box(f'up{i}_ft', (0, 0, uh - 0.012), (0.028, hw, 0.024), wm),
                  box(f'up{i}_fb', (0, 0, 0.012), (0.028, hw, 0.024), wm),
                  cyl(f'up{i}_pull', (0.012, (hw / 2 - 0.08) * (1 if i == 0 else -1), 0.14), 0.022, 0.006, flat('pull', (0.08, 0.07, 0.06), 0.4, 0.6), axis='X')],
                 f'updoor_{i}')
        link(d, c); d.location = (xi1 + (0.0 if i == 0 else 0.03), y0 + hw * (i + 0.5), o['top'] + 0.04)
        doors[f'updoor_{i}'] = d
    box('osh_head', (xi1 + 0.04, cy, (o['ceil'] + CEIL) / 2 + 0.01), (0.08, W, CEIL - o['ceil'] + 0.04), wm, c)
    return doors

def fridge(c):
    """built in code (no CC0/CC BY fridge in assets/ or Poly Haven). Local frame: front at -x."""
    f = FRIDGE; d, w, H = f['d'], f['w'], f['h']
    root = bpy.data.objects.new('fridge_root', None); c.objects.link(root)
    root.location = (*f['at'], 0); root.rotation_euler = (0, 0, math.radians(f['rot']))
    white = flat('fridge_white', (0.82, 0.83, 0.82), 0.25, 0.1)
    inner = flat('fridge_inner', (0.9, 0.92, 0.93), 0.35)
    glass = flat('fridge_glass', (0.85, 0.9, 0.92), 0.05, alpha=0.35)
    handle = flat('fridge_handle', (0.6, 0.62, 0.62), 0.25, 0.9)
    t = 0.04; x0, x1, y0, y1 = -d / 2, d / 2, -w / 2, w / 2
    parts = [box('fr_back', (x1 - t / 2, 0, H / 2), (t, w, H), white),
             box('fr_side_a', (0, y0 + t / 2, H / 2), (d, t, H), white),
             box('fr_side_b', (0, y1 - t / 2, H / 2), (d, t, H), white),
             box('fr_bottom', (0, 0, 0.05), (d, w, 0.1), white),
             box('fr_top', (0, 0, H - t / 2), (d, w, t), white),
             box('fr_mid', (0, 0, 1.25), (d, w, 0.05), white),
             box('fr_inner_back', (x1 - t - 0.005, 0, 0.68), (0.01, w - 2 * t, 1.1), inner)]
    body = join(parts, 'fridge_body'); link(body, c); body.parent = root
    for z in (0.52, 0.86):
        sh = box(f'fr_shelf_{z}', (-0.02, 0, z), (d - 2 * t - 0.04, w - 2 * t, 0.012), glass, c); sh.parent = root
    light = box('fr_light', (0, 0, 1.21), (0.25, 0.08, 0.01), flat('fr_lamp', (1, 1, 1), emit=(1, 0.97, 0.9), estr=8), c)
    light.parent = root
    doors = {}
    for nm, z0, z1 in (('fr_door', 0.1, 1.225), ('fz_door', 1.275, H)):
        piv = bpy.data.objects.new(nm, None); c.objects.link(piv); piv.parent = root; piv.location = (x0, y1, 0)
        dd = box(nm + '_mesh', (-0.03, -w / 2, (z0 + z1) / 2), (0.06, w, z1 - z0 - 0.01), white, c, bevel=0.01); dd.parent = piv
        hd = box(nm + '_handle', (-0.075, -w + 0.06, (z0 + z1) / 2 + (0.0 if nm == 'fr_door' else -0.1)),
                 (0.025, 0.03, 0.35 if nm == 'fr_door' else 0.2), handle, c, bevel=0.005); hd.parent = piv
        if nm == 'fr_door':
            for z in (0.35, 0.7, 1.0):
                bn = box(f'{nm}_bin{z}', (0.05, -w / 2, z), (0.08, w - 0.1, 0.06), glass, c); bn.parent = piv
        doors[nm] = piv
    return doors, light, root

def food(c, root):
    """fridge contents, built in code (no CC0/CC BY packs for these), parented to the fridge"""
    f = FRIDGE; x0 = -f['d'] / 2
    items = {}
    cup = flat('yogurt_cup', (0.95, 0.95, 0.92), 0.4); lid = flat('yogurt_lid', (0.75, 0.78, 0.82), 0.3, 0.8)
    for i, y in enumerate([-0.2, -0.11, -0.02, 0.07]):
        o = join([cyl(f'yog{i}', (0, 0, 0.04), 0.035, 0.08, cup), cyl(f'yogl{i}', (0, 0, 0.081), 0.037, 0.003, lid)], f'yogurt_{i}')
        link(o, c); o.parent = root; o.location = (x0 + 0.17, y, 0.866); items[f'yogurt_{i}'] = o
    bot = flat('pet', (0.9, 0.95, 0.97), 0.05, trans=0.9)
    jui = flat('juice', (1.0, 0.45, 0.05), 0.2, trans=0.3)
    b = join([cyl('jb', (0, 0, 0.13), 0.045, 0.26, bot), cyl('jneck', (0, 0, 0.285), 0.018, 0.05, bot),
              cyl('jcap', (0, 0, 0.315), 0.02, 0.02, flat('cap', (0.9, 0.5, 0.05), 0.4)), cyl('jj', (0, 0, 0.022), 0.042, 0.035, jui)], 'juice_bottle')
    link(b, c); b.parent = root; b.location = (x0 + 0.3, 0.15, 0.53); items['juice'] = b
    eg = flat('egg', (0.9, 0.8, 0.65), 0.5); tray = flat('eggtray', (0.75, 0.75, 0.72), 0.7)
    parts = [box('tray', (0, 0, 0.012), (0.1, 0.2, 0.024), tray)]
    for i in range(2):
        for j in range(4):
            e = bpy.data.objects.new('egg', bpy.data.meshes.new('egg')); bm = bmesh.new()
            bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=0.021); bm.to_mesh(e.data); bm.free()
            e.scale = (1, 1, 1.3); e.location = (0.025 * (2 * i - 1), -0.075 + 0.05 * j, 0.048)
            e.data.materials.append(eg); bpy.context.scene.collection.objects.link(e); parts.append(e)
    o = join(parts, 'eggs'); link(o, c); o.parent = root; o.location = (x0 + 0.2, -0.12, 0.53); items['eggs'] = o
    rb = flat('ricebowl', (0.85, 0.82, 0.75), 0.3); wrap = flat('wrap', (0.95, 0.97, 1.0), 0.05, alpha=0.3)
    o = join([cyl('rbowl', (0, 0, 0.035), 0.06, 0.07, rb), cyl('rice', (0, 0, 0.07), 0.055, 0.012, flat('rice', (0.97, 0.97, 0.95), 0.6)),
              cyl('rwrap', (0, 0, 0.076), 0.062, 0.002, wrap)], 'rice')
    link(o, c); o.parent = root; o.location = (x0 + 0.18, 0.15, 0.13); items['rice'] = o
    return items

def front_door(c):
    d = DOOR; wm = flat('door_flat', (0.30, 0.19, 0.11), 0.45)
    frame = flat('door_frame', (0.12, 0.09, 0.07), 0.5)
    w = d['x1'] - d['x0']
    box('door_frame_l', (d['x0'] - 0.03, d['y'], 1.05), (0.06, 0.12, 2.1), frame, c)
    box('door_frame_r', (d['x1'] + 0.03, d['y'], 1.05), (0.06, 0.12, 2.1), frame, c)
    box('door_frame_t', ((d['x0'] + d['x1']) / 2, d['y'], 2.13), (w + 0.12, 0.12, 0.06), frame, c)
    # wall around the doorway (opening x0..x1, h 2.1) - outside is visible when the door opens
    plaster_wall('door_wall_l', -0.13, d['x0'] - 0.06, d['y'] + 0.06, d['y'] + 0.16, 0, CEIL + 0.02, c)
    plaster_wall('door_wall_r', d['x1'] + 0.06, 1.52, d['y'] + 0.06, d['y'] + 0.16, 0, CEIL + 0.02, c)
    plaster_wall('door_wall_t', d['x0'] - 0.06, d['x1'] + 0.06, d['y'] + 0.06, d['y'] + 0.16, 2.16, CEIL + 0.02, c)
    piv = bpy.data.objects.new('front_door', None); c.objects.link(piv); piv.location = (d['x0'], d['y'], 0)
    leaf = box('front_door_leaf', (w / 2, 0, 1.05), (w - 0.01, 0.045, 2.08), wm, c, bevel=0.005); leaf.parent = piv
    for s in (-1, 1):
        h = box(f'door_handle{s}', (w - 0.1, s * 0.045, 1.0), (0.12, 0.02, 0.025), flat('chrome', (0.8, 0.8, 0.8), 0.2, 1.0), c); h.parent = piv
    # genkan: lowered tiled entry and step
    box('genkan', (0.69, d['y'] - 0.45, -0.005), (1.62, 0.9, 0.01), tex('genkan_tile', 'grey_tiles' if os.path.exists(PH + '/grey_tiles') else 'asphalt_02', 2.0, 'world'), c)
    box('agari', (0.69, d['y'] - 0.92, 0.015), (1.62, 0.06, 0.03), wm, c)
    return piv

def low_table(c):
    wm = tex('table_wood', 'japanese_cedar_planks', 2.0, 'object', tint=(0.55, 0.38, 0.22), rough=0.35)
    cx, cy = -0.7, 0.2
    parts = [box('lt_top', (0, 0, 0.36), (0.8, 1.2, 0.04), wm, bevel=0.01)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(box('lt_leg', (sx * 0.33, sy * 0.53, 0.17), (0.06, 0.06, 0.34), wm))
    o = join(parts, 'low_table'); link(o, c); o.location = (cx, cy, 0.07)
    zm = tex('zabuton', 'fabric_pattern_07', 3.0, 'object', tint=(0.5, 0.25, 0.25), rough=0.9)
    for i, (x, y) in enumerate([(-0.7, -0.75), (-0.7, 1.15)]):
        box(f'zabuton_{i}', (x, y, 0.1), (0.55, 0.6, 0.06), zm, c, bevel=0.025)
    return o

def build(c=None, lights=True):
    c = c or coll('house')
    import_apartment(c)
    tatami(c)
    shoji = shoji_wall(c)
    osh = oshiire(c)
    fd, flight, froot = fridge(c)
    items = food(c, froot)
    door = front_door(c)
    # corridor side walls: the model's wall faces there render black -> plaster facing
    box('corr_floor', (0.685, 3.08, 0.004), (1.60, 2.02, 0.008), tex('corr_floor', 'hinoki_planks', 0.8, 'world', tint=(1.0, 0.92, 0.82), rot90=True), c)
    plaster_wall('kit_wall_r', 4.50, 4.516, -2.40, -0.58, 0.0, CEIL + 0.02, c)
    plaster_wall('corr_wall_l', -0.12, -0.10, 2.10, 4.55, 0.0, CORR_CEIL, c)
    plaster_wall('corr_wall_r', 1.49, 1.51, 2.10, 4.55, 0.0, CORR_CEIL, c)
    low_table(c)
    return dict(shoji=shoji, osh=osh, fridge=fd, fridge_light=flight, food=items, door=door)
