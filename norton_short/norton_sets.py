"""Locations of the Norton Short. The street climbs along +Y (6 % grade): ground height z = GRADE * y."""
import os, sys, math, random
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(REPO, 'shorts_common')); sys.path.insert(0, os.path.join(REPO, 'bullet_short'))
import bpy, bmesh
from mathutils import Vector, Matrix
import kit, lib
from lib import mat, box, box_mm, cyl, sphere, mesh_obj, empty
import bullet_sets as bsets

GRADE = 0.06
ROAD_W = 9.0                    # road width (x from -4.5 to 4.5)
WALK_W = 2.2                    # boardwalk width on each side
FONT_SERIF = None
for c in ('/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf', '/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf'):
    if os.path.exists(c): FONT_SERIF = c; break
FONT = '/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf'

def gz(y): return GRADE * y

def sloped_box(name, x0, x1, y0, y1, z_top_off, thick, m):
    """Slab following the grade: top surface at gz(y) + z_top_off."""
    bm = bmesh.new()
    vs = []
    for x in (x0, x1):
        for y in (y0, y1):
            for dz in (0.0, -thick):
                vs.append(bm.verts.new((x, y, gz(y) + z_top_off + dz)))
    import itertools
    bmesh.ops.convex_hull(bm, input=bm.verts)
    return mesh_obj(name, bm, m)

def cobbles():
    m = bpy.data.materials.new('cobbles'); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); vo = nt.nodes.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 16.0
    vo.feature = 'DISTANCE_TO_EDGE'
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3.0
    nt.links.new(tc.outputs['Object'], vo.inputs['Vector']); nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeValToRGB'); e = ramp.color_ramp.elements
    e[0].position = 0.0; e[0].color = (0.06, 0.05, 0.045, 1); e[1].position = 0.1; e[1].color = (0.3, 0.27, 0.23, 1)
    nt.links.new(vo.outputs['Distance'], ramp.inputs[0])
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 0.4
    nt.links.new(ramp.outputs[0], mx.inputs[6]); nt.links.new(nz.outputs['Color'], mx.inputs[7]); nt.links.new(mx.outputs[2], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.85
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.6; bp.inputs['Distance'].default_value = 0.02
    nt.links.new(vo.outputs['Distance'], bp.inputs['Height']); nt.links.new(bp.outputs[0], b.inputs['Normal'])
    return m

def sign_texture(text, path, bg=(40, 28, 18), fg=(235, 210, 150)):
    from PIL import Image, ImageDraw, ImageFont
    if os.path.exists(path): return path
    os.makedirs(os.path.dirname(path), exist_ok=True)
    im = Image.new('RGB', (1024, 192), bg); d = ImageDraw.Draw(im)
    f = ImageFont.truetype(FONT_SERIF or FONT, 110)
    bb = d.textbbox((0, 0), text, font=f)
    if bb[2] - bb[0] > 960: f = ImageFont.truetype(FONT_SERIF or FONT, int(110 * 960 / (bb[2] - bb[0])))
    d.rectangle((8, 8, 1015, 183), outline=fg, width=6)
    d.text((512, 96), text, font=f, fill=fg, anchor='mm')
    im.save(path); return path

def img_mat(name, path, rough=0.7, emit=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    ti = nt.nodes.new('ShaderNodeTexImage'); ti.image = bpy.data.images.load(path, check_existing=True)
    nt.links.new(ti.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = rough
    if emit:
        nt.links.new(ti.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = emit
    return m

def uv_quad(name, w, h, loc, m, rot=(math.pi / 2, 0, 0)):
    bm = bmesh.new(); bm.loops.layers.uv.new('UVMap')
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5, calc_uvs=True)
    for v in bm.verts: v.co.x *= w; v.co.y *= h
    o = mesh_obj(name, bm, m); o.location = loc; o.rotation_euler = rot
    return o

SHOP_NAMES = ['MERCANTILE', 'BANK OF CALIFORNIA', 'HOTEL', 'DRY GOODS', 'SALOON', 'BARBER', 'TOBACCO', 'HARDWARE',
              'GENERAL STORE', 'BAKERY', 'DRUGGIST', 'TELEGRAPH', 'TAILOR', 'BOOTS & SHOES', 'GROCERY', 'ASSAY OFFICE']
WOOD_COLS = [(0.42, 0.33, 0.24), (0.32, 0.36, 0.33), (0.45, 0.4, 0.3), (0.36, 0.26, 0.2), (0.3, 0.3, 0.34), (0.5, 0.42, 0.32)]

def storefront(name, x_face, y0, width, side, idx, rng):
    """Two-storey wooden false-front building; facade plane at x = x_face facing the road (side=+1: road at -x)."""
    out = []
    depth = 7.0; h = rng.uniform(6.0, 7.6)
    z0 = gz(y0) - 0.4                                      # foundation sinks into the slope
    col = WOOD_COLS[idx % len(WOOD_COLS)]
    clap = bsets.board_mat(f'{name}_clap', col, horizontal=True, board=0.16, rough=0.8)
    trim = lib.wood_mat(f'{name}_trim', (0.85, 0.82, 0.74), scale=8, rough=0.6)
    x_back = x_face + side * depth
    body = box_mm(f'{name}_body', (min(x_face, x_back), y0 + 0.05, z0), (max(x_face, x_back), y0 + width - 0.05, gz(y0 + width) + h), clap)
    out.append(body)
    # false front parapet with a sign
    zt = gz(y0 + width) + h
    out.append(box_mm(f'{name}_cornice', (x_face - side * 0.25 if side > 0 else x_face, y0 + 0.02, zt - 0.25),
                      (x_face if side > 0 else x_face + 0.25, y0 + width - 0.02, zt), trim))
    sp = sign_texture(SHOP_NAMES[idx % len(SHOP_NAMES)], os.path.join(REPO, 'build', 'norton', 'signs', f'sign_{idx % len(SHOP_NAMES)}.png'))
    sg = uv_quad(f'{name}_sign', width * 0.8, 0.75, (x_face - side * 0.02, y0 + width / 2, gz(y0 + width / 2) + 4.2), img_mat(f'{name}_signm', sp),
                 rot=(math.pi / 2, 0, -side * math.pi / 2))
    out.append(sg)
    # ground floor: shop window + door
    glass = mat('shop_glass', (0.12, 0.13, 0.12), 0.05, metal=0.2)
    glow = mat('shop_glow', (0.05, 0.045, 0.04), 0.1, metal=0.3, emit=(1.0, 0.72, 0.4), estr=0.12)
    zg = gz(y0 + width / 2)
    out.append(box(f'{name}_window', (0.04, width * 0.45, 1.6), (x_face - side * 0.03, y0 + width * 0.32, zg + 1.65), glow))
    out.append(box(f'{name}_door', (0.04, 1.0, 2.2), (x_face - side * 0.03, y0 + width * 0.78, zg + 1.15), lib.wood_mat(f'{name}_doorm', (0.22, 0.14, 0.08))))
    # window frames + pilasters
    for yy in (y0 + width * 0.32 - width * 0.235, y0 + width * 0.32 + width * 0.235):
        out.append(box(f'{name}_wf{yy:.2f}', (0.08, 0.1, 1.8), (x_face - side * 0.05, yy, zg + 1.65), trim))
    out.append(box(f'{name}_wfb', (0.08, width * 0.5, 0.1), (x_face - side * 0.05, y0 + width * 0.32, zg + 0.82), trim))
    for yy in (y0 + 0.12, y0 + width - 0.12):
        out.append(box(f'{name}_pil{yy:.2f}', (0.1, 0.2, h - 0.3), (x_face - side * 0.05, yy, zg + (h - 0.3) / 2), trim))
    # upper windows
    for k in range(2):
        out.append(box(f'{name}_uw{k}', (0.04, 0.9, 1.3), (x_face - side * 0.03, y0 + width * (0.3 + 0.4 * k), zg + 3.6 - 0.0), glass))
    # awning on posts over the boardwalk
    xa = x_face - side * WALK_W
    aw = box_mm(f'{name}_awning', (min(x_face, xa), y0 + 0.02, zg + 3.05), (max(x_face, xa), y0 + width - 0.02, zg + 3.13), trim)
    out.append(aw)
    for yy in (y0 + 0.15, y0 + width - 0.15):
        out.append(box(f'{name}_post{yy:.1f}', (0.12, 0.12, 3.05), (xa + side * 0.1, yy, gz(yy) + 0.15 + 1.45), trim))
    return out

def gas_lamp(name, x, y):
    iron = mat('lamp_iron', (0.05, 0.06, 0.05), 0.4, metal=0.7)
    z = gz(y) + 0.15
    o = [cyl(name + '_post', 0.06, 3.1, (x, y, z), iron, seg=12),
         box(name + '_cage', (0.32, 0.32, 0.42), (x, y, z + 3.3), mat('lamp_glass', (0.9, 0.8, 0.6), 0.1, emit=(1.0, 0.8, 0.5), estr=2.0)),
         cyl(name + '_cap', 0.24, 0.12, (x, y, z + 3.51), iron, seg=4, r2=0.02)]
    return o

def horse_cart(name, at, yaw=0.0):
    """Two-wheeled cart and a horse built from rounded primitives (metaballs), standing on the street."""
    out = []; root = empty(name, at)
    wood = lib.wood_mat(name + '_wood', (0.4, 0.28, 0.16), scale=8)
    iron = mat('cart_iron', (0.08, 0.08, 0.08), 0.5, metal=0.6)
    # cart bed + wheels (wheel radius 0.6: bottom touches the ground)
    out.append(box(name + '_bed', (1.6, 2.4, 0.12), (0, 0.6, 0.95), wood))
    for sx in (-0.8, 0.8):
        out.append(box(name + f'_side{sx}', (0.06, 2.4, 0.45), (sx, 0.6, 1.23), wood))
        w = cyl(name + f'_wheel{sx}', 0.6, 0.07, (sx * 1.13, 0.6, 0.6), iron, seg=32, rot=(0, math.pi / 2, 0)); w.location.x -= 0.035
        out.append(w)
    for sx in (-0.45, 0.45):
        out.append(box(name + f'_shaft{sx}', (0.06, 2.6, 0.06), (sx, -1.7, 0.95), wood))
    # horse (metaballs): body, neck, head, legs
    mb = bpy.data.metaballs.new(name + '_horse'); mb.resolution = 0.05; mb.render_resolution = 0.04
    def capsule(p, q, r):
        e = mb.elements.new(); e.type = 'CAPSULE'; p, q = Vector(p), Vector(q); d = q - p
        e.co = (p + q) / 2; e.radius = r; e.size_x = d.length / 2; e.rotation = Vector((1, 0, 0)).rotation_difference(d.normalized())
    hy = -2.6
    capsule((0, hy + 0.55, 1.25), (0, hy - 0.55, 1.3), 0.44)                # body
    capsule((0, hy - 0.65, 1.45), (0, hy - 1.05, 1.85), 0.22)               # neck
    capsule((0, hy - 1.05, 1.88), (0, hy - 1.5, 1.6), 0.16)                 # head
    for sx in (-0.18, 0.18):
        for sy in (hy + 0.55, hy - 0.5):
            capsule((sx, sy, 1.05), (sx, sy, 0.07), 0.11)
    capsule((0, hy + 0.85, 1.4), (0, hy + 1.05, 0.95), 0.06)                # tail
    ob = bpy.data.objects.new(name + '_horse', mb); lib.link(ob)
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg)); bpy.data.objects.remove(ob)
    horse = bpy.data.objects.new(name + '_horse', me); lib.link(horse)
    vs = [v.co for v in me.vertices]; low = min(v.z for v in vs)
    me.transform(Matrix.Translation((0, 0, -low)))
    me.materials.append(kit.fabric(name + '_coat', (0.28, 0.17, 0.09), rough=0.6, noise=0.1, scale=60))
    for p in me.polygons: p.use_smooth = True
    out.append(horse)
    for o in out: o.parent = root
    root.rotation_euler = (0, 0, yaw)
    return root, out

def brick_blocks(positions):
    """Background masonry blocks: the Old Apartment Building model merged into one mesh (base at z=0,
    centred), repainted brick, placed as linked copies."""
    sys.path.insert(0, os.path.join(REPO, 'chaim_short'))
    import sets as csets
    objs = csets._import_building()
    bpy.context.view_layer.update()
    brick = mat('brick_wall', (0.42, 0.22, 0.15), 0.85)
    win = mat('bld_window', (0.08, 0.09, 0.1), 0.15, metal=0.3)
    bm = bmesh.new(); mats = []
    for o in objs:
        if o.type != 'MESH': continue
        me = o.data.copy(); me.transform(o.matrix_world)
        isglass = bool(o.data.materials) and o.data.materials[0] and o.data.materials[0].name.startswith('glass')
        for pl in me.polygons: pl.material_index = 1 if isglass else 0
        bm.from_mesh(me); bpy.data.meshes.remove(me)
    for o in list(objs):
        if o.name in bpy.data.objects: bpy.data.objects.remove(o)
    for o in [o for o in bpy.data.objects if o.name.startswith('building_root')]: bpy.data.objects.remove(o)
    vs = [v.co for v in bm.verts]
    lo = Vector([min(v[i] for v in vs) for i in range(3)]); hi = Vector([max(v[i] for v in vs) for i in range(3)])
    bmesh.ops.translate(bm, verts=bm.verts, vec=Vector((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z)))
    me = bpy.data.meshes.new('brick_block'); bm.to_mesh(me); bm.free()
    me.materials.append(brick); me.materials.append(win)
    out = []
    for (x, y, yaw) in positions:
        o = bpy.data.objects.new(f'brick_block_{x:.0f}_{y:.0f}', me); lib.link(o)
        o.location = (x, y, gz(y) - 0.5); o.rotation_euler = (0, 0, yaw); out.append(o)
    print('brick block size', [round(hi[i] - lo[i], 1) for i in range(3)])
    return out

def hills(rng):
    """San Francisco hills behind the street: big grassy mounds dotted with little houses."""
    out = []
    grass = mat('hill_grass', (0.32, 0.33, 0.18), 0.95)
    houses = [mat(f'hill_house{i}', c, 0.8) for i, c in enumerate(((0.75, 0.7, 0.62), (0.55, 0.42, 0.32), (0.65, 0.6, 0.52)))]
    for i, (x, y, r, h) in enumerate(((-260, 420, 260, 60), (240, 480, 300, 80), (0, 650, 380, 110), (-520, 150, 260, 50), (520, 220, 280, 60))):
        o = sphere(f'hill{i}', 1.0, (x, y, -10), grass, seg=48); o.scale = (r, r * 0.8, h); out.append(o)
        for k in range(0):
            a = rng.uniform(0, 2 * math.pi); rr = rng.uniform(0.1, 0.8)
            px, py = x + math.cos(a) * r * rr, y + math.sin(a) * r * 0.8 * rr
            pz = -10 + h * math.sqrt(max(0.0, 1 - rr * rr))
            if (px - 0) ** 2 + (py - 30) ** 2 < 60 ** 2: continue
            out.append(box(f'hh{i}_{k}', (6, 5, 5), (px, py, pz + 1.5), houses[k % 3]))
    return out

def street(y0=-30.0, y1=60.0, seed=3, cart=False, with_bricks=True):
    """The 1860s San Francisco street: cobbled road on a 6 % grade, wooden boardwalks, false-front storefronts
    both sides, gas lamps, a horse cart; brick blocks and hills behind."""
    rng = random.Random(seed)
    objs = []
    objs.append(sloped_box('road', -ROAD_W / 2, ROAD_W / 2, y0, y1, 0.0, 0.3, cobbles()))
    walk = bsets.board_mat('boardwalk', (0.42, 0.32, 0.22), horizontal=False, board=0.14, rough=0.8)
    for sg in (-1, 1):
        xa, xb = sg * ROAD_W / 2, sg * (ROAD_W / 2 + WALK_W)
        objs.append(sloped_box(f'walk{sg}', min(xa, xb), max(xa, xb), y0, y1, 0.15, 0.4, walk))
    idx = 0
    for sg in (-1, 1):
        y = y0
        while y < y1 - 4:
            w = rng.uniform(6.0, 9.0)
            objs += storefront(f'shop{sg}_{idx}', sg * (ROAD_W / 2 + WALK_W), y, w, sg, idx, rng)
            idx += 1; y += w
    for sg in (-1, 1):
        for y in range(int(y0) + 6, int(y1), 14):
            objs += gas_lamp(f'lamp{sg}_{y}', sg * (ROAD_W / 2 + 0.35), y + (7 if sg > 0 else 0))
    if cart:
        root, parts = horse_cart('cart', Vector((2.6, 22.0, gz(22.0))), yaw=0.0)
        objs += parts
    ground = lib.plane('far_ground', 2000, 2000, (0, 0, -6), mat('far_ground', (0.32, 0.3, 0.22), 0.95))
    objs.append(ground)
    objs += hills(rng)
    if with_bricks:
        try:
            objs += brick_blocks([(-26, 15, 0), (26, 30, math.pi), (-26, 50, 0), (26, 0, math.pi)])
        except Exception as e:
            print('brick blocks skipped:', e)
    return objs

def daylight(warm=1.0):
    kit.sun_sky(elev=42, rot=-30, strength=0.1, sun_energy=4.0 * warm, warm=(1.0, 0.88, 0.7))

# ======================================================================= other locations
def water(name='bay', size=3000, z=0.0, col=(0.03, 0.12, 0.16)):
    o = lib.plane(name, size, size, (0, 0, z), None)
    m = bpy.data.materials.new(name + '_m'); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = 0.06
    tc = nt.nodes.new('ShaderNodeTexCoord'); wv = nt.nodes.new('ShaderNodeTexWave'); wv.inputs['Scale'].default_value = 0.6
    wv.inputs['Distortion'].default_value = 7; wv.inputs['Detail'].default_value = 6
    nt.links.new(tc.outputs['Object'], wv.inputs['Vector'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.25
    nt.links.new(wv.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs[0], b.inputs['Normal'])
    o.data.materials.append(m)
    return o

def sack_mat():
    return kit.fabric('burlap', (0.62, 0.52, 0.36), rough=0.95, noise=0.3, scale=90)

def rice_sacks(origin, nx=6, ny=3, nz=5, name='sacks'):
    """A big stack of rice sacks (pillow-shaped boxes) resting on each other, on a wharf at origin (top surface)."""
    m = sack_mat(); out = []
    rng = random.Random(4)
    sx, sy, sz = 0.85, 0.5, 0.32
    for k in range(nz):
        for i in range(nx - k // 2):
            for j in range(ny):
                p = Vector(origin) + Vector((i * sx + (k % 2) * sx / 2 + rng.uniform(-0.03, 0.03), j * sy, k * sz + sz / 2))
                o = box(f'{name}_{k}_{i}_{j}', (sx * 0.96, sy * 0.96, sz), p, m, bevel=0.09)
                o.rotation_euler = (0, 0, rng.uniform(-0.04, 0.04)); out.append(o)
    return out

def price_board(name, at, yaw=0.0):
    """Wooden market board 'RICE  $ per lb'; the price is a separate text object so it can change."""
    wood = lib.wood_mat(name + '_wood', (0.18, 0.12, 0.07), scale=6)
    root = empty(name, at); root.rotation_euler = (0, 0, yaw)
    out = [box(name + '_board', (2.4, 0.08, 1.5), (0, 0, 2.2), wood), box(name + '_postL', (0.1, 0.1, 2.2), (-1.0, 0, 1.1), wood),
           box(name + '_postR', (0.1, 0.1, 2.2), (1.0, 0, 1.1), wood)]
    chalk = mat('chalk', (0.92, 0.9, 0.85), 0.8)
    t1 = lib.text_obj(name + '_title', 'RICE  per lb', 0.28, (0, -0.05, 2.65), chalk, font=FONT_SERIF or FONT)
    out.append(t1)
    for o in out: o.parent = root
    return root, out

def price_text(name, root, text, col=(0.95, 0.95, 0.9)):
    m = mat(name + '_m', col, 0.8, emit=col, estr=0.15)
    o = lib.text_obj(name, text, 0.6, (0, -0.06, 1.95), m, font=FONT_SERIF or FONT)
    o.parent = root
    return o

def ship(name, at, yaw=0.0):
    """Three-masted sailing ship (hull, deck, masts, yards, furled sails) floating at the wharf."""
    wood = lib.wood_mat(name + '_hull', (0.18, 0.11, 0.06), scale=4); deck = lib.wood_mat(name + '_deck', (0.45, 0.34, 0.22), planks=True)
    sail = kit.fabric(name + '_sail', (0.85, 0.82, 0.74), rough=0.9, noise=0.15, scale=40)
    root = empty(name, at); root.rotation_euler = (0, 0, yaw)
    bm = bmesh.new(); L, W, H = 34.0, 8.0, 4.5
    rings = []
    for k in range(13):
        u = k / 12; y = -L / 2 + L * u
        taper = math.sin(math.pi * min(1.0, 0.15 + u * 0.85)) ** 0.6
        w = W / 2 * max(0.08, taper); hb = H * (0.55 + 0.45 * taper)
        rings.append([bm.verts.new((-w, y, H - 0.2)), bm.verts.new((-w * 0.8, y, H - hb)), bm.verts.new((0, y, -0.4)),
                      bm.verts.new((w * 0.8, y, H - hb)), bm.verts.new((w, y, H - 0.2))])
    for r0, r1 in zip(rings[:-1], rings[1:]):
        for i in range(4): bm.faces.new((r0[i], r0[i + 1], r1[i + 1], r1[i]))
    hull = mesh_obj(name + '_hull', bm, wood, smooth=True); hull.parent = root
    out = [hull, box(name + '_deck', (W * 0.85, L * 0.82, 0.15), (0, 0, H - 0.3), deck)]
    out[-1].parent = root
    for i, y in enumerate((-9, 0, 9)):
        mast = cyl(f'{name}_mast{i}', 0.25, 26 - abs(y) * 0.4, (0, y, H - 0.3), wood, seg=12); mast.parent = root; out.append(mast)
        for k, z in enumerate((10, 16, 21)):
            yard = cyl(f'{name}_yard{i}{k}', 0.12, 9 - k * 2, (-(9 - k * 2) / 2, y, H + z), wood, seg=8, rot=(0, math.pi / 2, 0)); yard.parent = root; out.append(yard)
            fs = cyl(f'{name}_sail{i}{k}', 0.32, 8.4 - k * 2, (-(8.4 - k * 2) / 2, y, H + z - 0.3), sail, seg=10, rot=(0, math.pi / 2, 0)); fs.parent = root; out.append(fs)
    return root, out

def waterfront():
    """1859 waterfront: plank wharf over the bay, a ship, a giant rice stack and the market price board."""
    out = [water(z=-1.5)]
    plank = bsets.board_mat('wharf', (0.4, 0.31, 0.21), horizontal=False, board=0.22, rough=0.85)
    out.append(box_mm('wharf', (-12, -8, -0.3), (12, 14, 0.0), plank))
    for x in range(-12, 13, 3):
        for y in (-8, 14):
            out.append(cyl(f'pile{x}_{y}', 0.18, 2.4, (x, y, -2.2), lib.wood_mat('pile', (0.2, 0.14, 0.09)), seg=10))
    sroot, sparts = ship('ship', Vector((-2.0, 24.0, -1.6)), yaw=math.pi / 2); out += sparts
    out += rice_sacks(Vector((1.5, 3.0, 0.0)), nx=7, ny=3, nz=6)
    broot, bparts = price_board('board', Vector((-3.5, 4.5, 0.0)), yaw=0.0); out += bparts
    return out, broot

def mirror_room():
    """Small rented room: plank walls, a cot, a washstand and a tall standing mirror (real reflection)."""
    out = []
    wall = bsets.board_mat('room_wall', (0.5, 0.42, 0.32), horizontal=False, board=0.2, rough=0.8)
    floor = lib.wood_mat('room_floor', (0.3, 0.2, 0.12), planks=True)
    out.append(box_mm('room_floor', (-2.5, -2.5, -0.05), (2.5, 2.5, 0.0), floor))
    for nm, mn, mx_ in (('w_back', (-2.5, 2.5, 0), (2.5, 2.62, 2.8)), ('w_left', (-2.62, -2.5, 0), (-2.5, 2.5, 2.8)),
                        ('w_right', (2.5, -2.5, 0), (2.62, 2.5, 2.8)), ('w_front', (-2.5, -2.62, 0), (2.5, -2.5, 2.8)),
                        ('ceil', (-2.6, -2.6, 2.8), (2.6, 2.6, 2.9))):
        out.append(box_mm(nm, mn, mx_, wall))
    frame = lib.wood_mat('mirror_frame', (0.32, 0.18, 0.08), scale=10)
    mm = bpy.data.materials.new('mirror_glass'); mm.use_nodes = True
    b = mm.node_tree.nodes['Principled BSDF']; b.inputs['Metallic'].default_value = 1.0; b.inputs['Roughness'].default_value = 0.02
    b.inputs['Base Color'].default_value = (0.92, 0.92, 0.9, 1)
    # mirror on the back wall, centre at x=0
    out.append(box_mm('mirror_frame', (-0.55, 2.42, 0.25), (0.55, 2.5, 2.25), frame))
    out.append(box_mm('mirror', (-0.47, 2.41, 0.33), (0.47, 2.42, 2.17), mm))
    out.append(box_mm('cot', (-2.4, -1.5, 0.0), (-1.6, 0.6, 0.45), kit.fabric('cot', (0.5, 0.45, 0.38))))
    out.append(box_mm('washstand', (1.6, 1.6, 0.0), (2.4, 2.4, 0.85), lib.wood_mat('stand', (0.35, 0.22, 0.12))))
    lamp = lib.light('room_lamp', 'AREA', (0.6, -0.6, 2.6), 160, col=(1.0, 0.82, 0.6), size=1.6)
    win = lib.light('room_window', 'AREA', (-2.4, 0.0, 1.7), 220, col=(1.0, 0.92, 0.8), size=1.2); win.rotation_euler = (0, math.radians(-90), 0)
    return out

def proclamation_texture(path):
    from PIL import Image, ImageDraw, ImageFont
    if os.path.exists(path): return path
    os.makedirs(os.path.dirname(path), exist_ok=True)
    im = Image.new('RGB', (1000, 1300), (236, 226, 200)); d = ImageDraw.Draw(im)
    f = ImageFont.truetype(FONT_SERIF or FONT, 52); fs = ImageFont.truetype(FONT_SERIF or FONT, 34)
    lines = ['PROCLAMATION', '', 'At the peremptory request', 'of a large majority of', 'the citizens of these', 'United States, I,', 'JOSHUA NORTON,', 'declare and proclaim', 'myself Emperor of', 'these United States.']
    y = 90
    for i, l in enumerate(lines):
        d.text((500, y), l, font=f if i in (0, 6) else fs, fill=(40, 30, 25), anchor='mm'); y += 90 if i == 0 else 70
    im.save(path); return path

def newspaper_1859(path):
    from PIL import Image, ImageDraw, ImageFont
    if os.path.exists(path): return path
    os.makedirs(os.path.dirname(path), exist_ok=True)
    im = Image.new('RGB', (1200, 1600), (228, 220, 198)); d = ImageDraw.Draw(im)
    fm = ImageFont.truetype(FONT_SERIF or FONT, 96); fh = ImageFont.truetype(FONT_SERIF or FONT, 64); fb = ImageFont.truetype(FONT_SERIF or FONT, 30)
    d.text((600, 100), 'SAN FRANCISCO BULLETIN', font=fm, fill=(20, 20, 20), anchor='mm')
    d.text((600, 175), 'SEPTEMBER 17, 1859', font=fb, fill=(40, 40, 40), anchor='mm')
    d.line((40, 210, 1160, 210), fill=(20, 20, 20), width=5)
    for i, l in enumerate(('I, NORTON I,', 'EMPEROR OF THE', 'UNITED STATES')):
        d.text((600, 300 + i * 90), l, font=fh, fill=(15, 15, 15), anchor='mm')
    rng = random.Random(2)
    for c in range(3):
        y = 600
        while y < 1550:
            d.rectangle((60 + c * 370, y, 60 + c * 370 + (330 if rng.random() > 0.12 else 200), y + 10), fill=(90, 85, 78)); y += 24
    im.save(path); return path

def banknote_texture(path, face_path=None):
    from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageFilter
    if os.path.exists(path): return path
    os.makedirs(os.path.dirname(path), exist_ok=True)
    W, H = 1400, 640
    im = Image.new('RGB', (W, H), (214, 222, 196)); d = ImageDraw.Draw(im)
    for k in range(0, W, 14): d.line((k, 0, k - 200, H), fill=(200, 210, 182), width=2)
    d.rectangle((14, 14, W - 14, H - 14), outline=(40, 70, 50), width=10); d.rectangle((36, 36, W - 36, H - 36), outline=(40, 70, 50), width=3)
    fb = ImageFont.truetype(FONT_SERIF or FONT, 74); fs = ImageFont.truetype(FONT_SERIF or FONT, 40); fbig = ImageFont.truetype(FONT_SERIF or FONT, 150)
    d.text((W * 0.62, 120), 'THE IMPERIAL GOVERNMENT', font=fs, fill=(30, 55, 40), anchor='mm')
    d.text((W * 0.62, 250), 'FIFTY CENTS', font=fb, fill=(30, 55, 40), anchor='mm')
    d.text((W * 0.62, 400), '50 CENTS - EMPEROR NORTON', font=fs, fill=(30, 55, 40), anchor='mm')
    d.text((W * 0.62, 520), 'Norton I', font=fs, fill=(30, 55, 40), anchor='mm')
    for x in (120, W - 120): d.text((x, H - 110), '50', font=fs, fill=(30, 55, 40), anchor='mm')
    # oval portrait (engraved look): from a render of Norton's face if given
    ox, oy, rw, rh = 300, 320, 200, 250
    if face_path and os.path.exists(face_path):
        f = Image.open(face_path).convert('L').resize((rw * 2, rh * 2))
        f = ImageOps.autocontrast(f); f = f.point(lambda v: 255 if v > 150 else (140 if v > 80 else 40))
        tint = Image.merge('RGB', [f.point(lambda v: int(30 + v * 0.72)), f.point(lambda v: int(55 + v * 0.65)), f.point(lambda v: int(40 + v * 0.62))])
        mask = Image.new('L', (rw * 2, rh * 2), 0); ImageDraw.Draw(mask).ellipse((0, 0, rw * 2, rh * 2), fill=255)
        im.paste(tint, (ox - rw, oy - rh), mask)
    d.ellipse((ox - rw, oy - rh, ox + rw, oy + rh), outline=(40, 70, 50), width=8)
    im.save(path); return path

def shop_counter():
    """Small general-store interior: counter, shelves with jars and tins, a brass cash register."""
    out = []
    wall = bsets.board_mat('shop_wall', (0.55, 0.45, 0.32), horizontal=True, board=0.15, rough=0.8)
    floor = lib.wood_mat('shop_floor', (0.32, 0.21, 0.12), planks=True)
    wood = lib.wood_mat('counter_wood', (0.38, 0.22, 0.11), scale=6, rough=0.45)
    out.append(box_mm('shop_floor', (-4, -4, -0.05), (4, 4, 0.0), floor))
    out.append(box_mm('shop_back', (-4, 2.2, 0), (4, 2.32, 3.2), wall))
    out.append(box_mm('shop_left', (-4.1, -4, 0), (-4, 2.3, 3.2), wall))
    out.append(box_mm('counter', (-1.6, 0.0, 0.0), (1.6, 0.7, 1.0), wood))
    out.append(box_mm('counter_top', (-1.7, -0.05, 1.0), (1.7, 0.75, 1.05), lib.wood_mat('ctop', (0.25, 0.14, 0.07), scale=6, rough=0.3)))
    brass = mat('register_brass', (0.75, 0.55, 0.2), 0.3, metal=1.0)
    out.append(box_mm('register', (-1.55, 0.2, 1.05), (-1.0, 0.65, 1.4), brass, bevel=0.02))
    out.append(box_mm('register_top', (-1.5, 0.35, 1.4), (-1.05, 0.6, 1.55), brass, bevel=0.02))
    rng = random.Random(6)
    for k, z in enumerate((0.9, 1.45, 2.0, 2.55)):
        out.append(box_mm(f'shelf{k}', (-3.5, 1.85, z), (3.5, 2.2, z + 0.04), wood))
        x = -3.4
        while x < 3.3:
            h = rng.uniform(0.18, 0.4); r = rng.uniform(0.06, 0.1)
            c = rng.choice(((0.6, 0.15, 0.1), (0.2, 0.35, 0.5), (0.8, 0.7, 0.4), (0.3, 0.5, 0.25), (0.85, 0.85, 0.8)))
            out.append(cyl(f'jar{k}_{x:.2f}', r, h, (x + r, 2.03, z + 0.04), mat(f'jar{len(out) % 5}', c, 0.4), seg=12)); x += 2 * r + 0.05
    out.append(lib.light('shop_light', 'AREA', (0, -0.5, 3.0), 260, col=(1.0, 0.86, 0.66), size=2.5))
    return out

def police_station():
    """Police station room: plank walls, the chief's desk, a lamp, jail-cell bars behind."""
    out = []
    wall = bsets.board_mat('ps_wall', (0.45, 0.4, 0.33), horizontal=True, board=0.17, rough=0.8)
    floor = lib.wood_mat('ps_floor', (0.28, 0.2, 0.13), planks=True)
    iron = mat('bars', (0.07, 0.07, 0.08), 0.4, metal=0.8)
    out.append(box_mm('ps_floor', (-5, -5, -0.05), (5, 5, 0.0), floor))
    out.append(box_mm('ps_back', (-5, 3.0, 0), (5, 3.12, 3.4), wall))
    out.append(box_mm('ps_left', (-5.1, -5, 0), (-5, 3.1, 3.4), wall))
    out.append(box_mm('desk', (1.5, 0.6, 0.0), (3.3, 1.5, 0.78), lib.wood_mat('desk', (0.3, 0.18, 0.09))))
    for k in range(14):
        out.append(cyl(f'bar{k}', 0.025, 3.0, (-4.5 + k * 0.2, 2.2, 0.0), iron, seg=8))
    out.append(box_mm('bar_top', (-4.6, 2.17, 2.95), (-1.8, 2.23, 3.02), iron))
    out.append(lib.light('ps_light', 'AREA', (0, 0, 3.2), 280, col=(1.0, 0.86, 0.66), size=3.0))
    return out

def handcuffs(name, center, axis=Vector((1, 0, 0))):
    """Pair of iron cuffs (two torus rings) joined by a short chain; ring centre-to-centre 0.17 m along axis."""
    iron = mat('cuff_iron', (0.25, 0.25, 0.27), 0.3, metal=0.9)
    out = []
    for k, sg in enumerate((-1, 1)):
        bm = bmesh.new(); seg = 24; rr = 0.045; tr = 0.007
        rings = []
        for i in range(seg):
            a = 2 * math.pi * i / seg; c = Vector((rr * math.cos(a), 0, rr * math.sin(a)))
            rings.append([bm.verts.new(c + (c.normalized() * math.cos(2 * math.pi * j / 8) + Vector((0, 1, 0)) * math.sin(2 * math.pi * j / 8)) * tr) for j in range(8)])
        for i in range(seg):
            for j in range(8):
                bm.faces.new((rings[i][j], rings[i][(j + 1) % 8], rings[(i + 1) % seg][(j + 1) % 8], rings[(i + 1) % seg][j]))
        o = mesh_obj(f'{name}_{k}', bm, iron, smooth=True); out.append(o)
    chain = cyl(name + '_chain', 0.006, 0.08, (0, 0, 0), iron, seg=6, rot=(0, math.pi / 2, 0)); out.append(chain)
    return out

def bay_hill():
    """Grassy hill above the empty bay (1870s): the viewpoint for the bridge order."""
    out = [water(z=0.0, col=(0.04, 0.16, 0.22))]
    grass = mat('hill_grass2', (0.33, 0.36, 0.18), 0.95)
    h = sphere('viewpoint_hill', 1.0, (0, 0, -40), grass, seg=64); h.scale = (80, 60, 70); out.append(h)       # top at z=30
    for i, (x, y, r, hh) in enumerate(((-900, 1800, 500, 120), (700, 2100, 600, 160), (2200, 1400, 500, 110))):
        o = sphere(f'far_hill{i}', 1.0, (x, y, -20), grass, seg=40); o.scale = (r, r * 0.6, hh); out.append(o)
    return out

def modern_bridge(y_span=(80.0, 2200.0)):
    """A modern suspension bridge across the bay (generic): two towers, main cables, hangers, deck."""
    steel = mat('bridge_steel', (0.55, 0.58, 0.6), 0.45, metal=0.6)
    out = []
    y0, y1 = y_span; L = y1 - y0; zd = 60.0
    out.append(box_mm('bridge_deck', (-14, y0, zd - 3), (14, y1, zd), steel))
    towers = (y0 + L * 0.28, y0 + L * 0.72)
    for k, ty in enumerate(towers):
        for sx in (-12, 12):
            out.append(box_mm(f'tower{k}_{sx}', (sx - 2.5, ty - 3, 0), (sx + 2.5, ty + 3, 210), steel))
        for z in (zd + 30, zd + 90, zd + 140, 205):
            out.append(box_mm(f'tower{k}_beam{z}', (-12, ty - 2, z - 3), (12, ty + 2, z), steel))
    for sx in (-12, 12):
        pts = []
        anchors = [y0, towers[0], (towers[0] + towers[1]) / 2, towers[1], y1]
        def cable_z(y):
            if y < towers[0]: u = (y - y0) / (towers[0] - y0); return zd + 2 + (205 - zd - 2) * u * u
            if y > towers[1]: u = (y1 - y) / (y1 - towers[1]); return zd + 2 + (205 - zd - 2) * u * u
            u = (y - towers[0]) / (towers[1] - towers[0]); return 205 - (205 - zd - 8) * (1 - (2 * u - 1) ** 2)
        cu = bpy.data.curves.new(f'cable{sx}', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.9
        sp = cu.splines.new('POLY'); n = 120; sp.points.add(n - 1)
        for i in range(n):
            y = y0 + L * i / (n - 1); sp.points[i].co = (sx, y, cable_z(y), 1)
        c = bpy.data.objects.new(f'cable{sx}', cu); lib.link(c); c.data.materials.append(steel); out.append(c)
        for i in range(0, 200):
            y = y0 + L * (i + 0.5) / 200
            zc = cable_z(y)
            if zc - zd > 4: out.append(cyl(f'hanger{sx}_{i}', 0.25, zc - zd, (sx, y, zd), steel, seg=6))
    return out
