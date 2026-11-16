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
