"""Panther short - the set: night jungle enclosure inside a zoo.
Poly Haven (CC0): mossy_forest HDRI, forest_leaves_02 ground, fern_02, calathea_orbifolia_01, pachira_aquatica_01,
shrub_02, rock_moss_set_01, boulder_01, street_lamp_01, modular_chainlink_fence.
Jungle Trees (rhcreations, CC BY) far in the background. Black panther (kenchoo, CC BY).
Layout: Jake starts at (0,0) facing +Y; the panthers stand in a crescent on the +Y half; the zoo fence runs along
y = FENCE_Y (behind him, -Y side) with a paved visitor path, lamps and visitors outside it."""
import bpy, bmesh, math, os, random, sys
from mathutils import Vector, Matrix
sys.path.insert(0, '/home/user/My-videos/seagull_short/scripts')
import sg_set as SG
from sg_set import link, simple, bounds, aim

ROOT = '/home/user/My-videos'
PH = f'{ROOT}/panther_short/set/ph'
SG.SET = f'{ROOT}/seagull_short/set'
FENCE_Y = -14.5
GATE_X = -14 + 1.95 * 7          # the gate panel spans x -0.35..1.56
VIEW = (-1.4, 2.6)               # clear corridor (x range) from the gate to the clearing, for the final shot
def open_view(x, y): return VIEW[0] < x < VIEW[1] and y < -3.5

def imp_gltf(name):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=f'{PH}/{name}/{name}.gltf')
    return [o for o in bpy.data.objects if o not in before]

def group(objs, name):
    e = link(bpy.data.objects.new(name, None))
    for o in objs:
        if o.parent is None: o.parent = e
    return e

_cache = {}
def place(name, at, rot=0.0, s=1.0, pick=None):
    """instance a Poly Haven model (linked copies of its meshes); pick = list of object names to keep"""
    if name not in _cache:
        objs = imp_gltf(name)
        for o in objs: o.hide_render = True; o.hide_viewport = True; o.location = o.location   # library copy stays hidden
        _cache[name] = objs
    src = [o for o in _cache[name] if o.type == 'MESH' and (pick is None or o.name in pick)]
    e = link(bpy.data.objects.new(f'{name}_inst', None))
    for o in src:
        c = o.copy(); link(c); c.hide_render = False; c.hide_viewport = False; c.parent = e
        if pick is not None:   # picked pieces (one plant of a set) sit on the empty
            c.location = (0, 0, c.location.z)
    e.location = at; e.rotation_euler[2] = rot; e.scale = (s, s, s)
    return e

def night_world(strength=0.12):
    """mossy_forest HDRI darkened and pushed blue = moonlit jungle"""
    SG.world('mossy_forest', strength)
    nt = bpy.context.scene.world.node_tree; bg = nt.nodes['Background']; env = next(n for n in nt.nodes if n.type == 'TEX_ENVIRONMENT')
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'; mix.inputs['Factor'].default_value = 1.0
    mix.inputs[7].default_value = (0.35, 0.55, 1.0, 1)
    nt.links.new(env.outputs[0], mix.inputs[6]); nt.links.new(mix.outputs[2], bg.inputs[0])

def ground():
    g = SG.ground('forest_leaves_02', size=60, scale=14, tint=(0.8, 0.85, 0.75), name='ground')
    for v in g.data.vertices:                        # flat (z=0) where anybody stands: inside 7 m and the visitor path
        r = math.hypot(v.co.x, v.co.y)
        if r < 14.0 or v.co.y < FENCE_Y + 0.5: v.co.z = 0.0
    return g

def path():
    """paved visitor path outside the fence: concrete slabs with joints"""
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, FENCE_Y - 2.6, 0.004))
    p = bpy.context.object; p.name = 'path'; p.scale = (40, 4.4, 1); bpy.ops.object.transform_apply(scale=True)
    m = bpy.data.materials.new('concrete'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    br = nt.nodes.new('ShaderNodeTexBrick'); br.inputs['Scale'].default_value = 0.8; br.inputs['Mortar Size'].default_value = 0.006
    br.inputs['Color1'].default_value = (0.32, 0.31, 0.29, 1); br.inputs['Color2'].default_value = (0.36, 0.35, 0.33, 1)
    br.inputs['Mortar'].default_value = (0.12, 0.12, 0.12, 1); br.offset = 0.0; br.inputs['Brick Width'].default_value = 1.0; br.inputs['Row Height'].default_value = 1.0
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 40; nz.inputs['Detail'].default_value = 8
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 0.35
    nt.links.new(tc.outputs['Object'], br.inputs['Vector']); nt.links.new(br.outputs['Color'], mx.inputs[6]); nt.links.new(nz.outputs['Color'], mx.inputs[7])
    nt.links.new(mx.outputs[2], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.85
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.25
    nt.links.new(br.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs[0], b.inputs['Normal'])
    p.data.materials.append(m)
    # low concrete kerb under the fence line
    k = SG._rounded_box('kerb', 40, 0.3, 0.12, 0.015, (0, FENCE_Y, 0.0)); k.data.materials.append(simple('kerb', (0.4, 0.39, 0.37), 0.8))
    return p

def fence(x0=-14, x1=14):
    """Poly Haven modular chainlink fence: 1.9 m panels + posts along y = FENCE_Y, standing on the kerb"""
    objs = imp_gltf('modular_chainlink_fence')
    lib = {o.name: o for o in objs}
    for o in objs: o.hide_render = True; o.hide_viewport = True
    pan, post = lib['modular_chainlink_fence_double'], lib['modular_chainlink_fence_post']
    # the 1k glTF ships no alpha for the wire: use Poly Haven's wire_alpha map (same UVs as the diffuse)
    m = bpy.data.materials['modular_chainlink_fence_wire']; nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    dif = next(n for n in nt.nodes if n.type == 'TEX_IMAGE' and 'diff' in n.image.name)
    al = nt.nodes.new('ShaderNodeTexImage'); al.image = bpy.data.images.load(f'{PH}/modular_chainlink_fence/textures/wire_alpha_2k.png'); al.image.colorspace_settings.name = 'Non-Color'
    nt.links.new(dif.inputs['Vector'].links[0].from_socket, al.inputs['Vector']); nt.links.new(al.outputs['Color'], b.inputs['Alpha'])
    m.surface_render_method = 'DITHERED'
    root = link(bpy.data.objects.new('fence', None))
    x = x0
    while x < x1:
        # source panel spans world x -1.95..-0.04 at y 0; source post is centred at (-1, 1)
        if abs(x - GATE_X) < 0.1:    # Poly Haven door frame + gate + latch instead of this panel
            for nm in ('modular_chainlink_fence_door_frame', 'modular_chainlink_fence_door_gate', 'modular_chainlink_fence_door_latch'):
                g = lib[nm].copy(); link(g); g.hide_render = g.hide_viewport = False; g.parent = root
                g.location = lib[nm].location + Vector((x - 0.04, FENCE_Y, 0.12))
        else:
            c = pan.copy(); link(c); c.hide_render = c.hide_viewport = False; c.parent = root
            c.location = pan.location + Vector((x + 1.95, FENCE_Y, 0.06))
        p = post.copy(); link(p); p.hide_render = p.hide_viewport = False; p.parent = root
        p.location = post.location + Vector((x + 1.0, FENCE_Y - 1.0, 0.12))
        x += 1.95
    return root

def big(tall=False):
    """one plant (not the whole Poly Haven set): name, at, ... -> (name, pick) for place()"""
    if tall or random.random() < 0.5:
        k = random.choice('cd') if tall else random.choice('abcd')
        return 'pachira_aquatica_01', [f'pachira_aquatica_01_bark_{k}', f'pachira_aquatica_01_leaves_{k}']
    return 'shrub_02', [f'shrub_02_{random.choice("abcd")}']

def small():
    if random.random() < 0.5: return 'fern_02', [f'fern_02_{random.choice("abcd")}']
    return 'calathea_orbifolia_01', [f'calathea_orbifolia_01_{random.choice("abc")}']

CORRIDOR = []    # plants in the gate's line of sight: hidden only for the final gate shot (keyed in pt_scene)
def pl(np_, at, rot, sc, corridor=False):
    e = place(np_[0], at, rot, sc, np_[1])
    if corridor: CORRIDOR.append(e)

def jungle(seed=5):
    """dense plants around the clearing (radius 4.5-13 m), fewer on the fence side; big trees far out"""
    random.seed(seed)
    for i in range(60):
        a = random.uniform(0, 2 * math.pi); r = random.uniform(5.2, 13.0)
        x, y = r * math.sin(a), r * math.cos(a)
        if y < FENCE_Y + 1.2: continue
        np_ = big(); rr = random.uniform(0, 6.28); ss = random.uniform(1.0, 1.5)
        pl(np_, (x, y, 0), rr, ss, open_view(x, y))
    for i in range(90):
        a = random.uniform(0, 2 * math.pi); r = random.uniform(4.2, 9.0)
        x, y = r * math.sin(a), r * math.cos(a)
        if y < FENCE_Y + 0.6: continue
        pl(small(), (x, y, 0), random.uniform(0, 6.28), random.uniform(1.0, 1.6))
    for i in range(16):     # screen of tall plants hiding the fence until the crane-up reveal
        x = -11 + i * 1.5 + random.uniform(-0.4, 0.4); y = FENCE_Y + random.uniform(2.4, 4.2)
        for dx, dy, s0, s1 in ((0, 0, 1.6, 2.0), (0.7, 1.3, 1.6, 2.0), (-0.4, 2.6, 1.7, 2.2)):
            np_ = big(True); rr = random.uniform(0, 6.28); ss = random.uniform(s0, s1)
            pl(np_, (x + dx, y + dy, 0), rr, ss, open_view(x + dx, y + dy))
    place('rock_moss_set_01', (-5.5, 3.0, 0), 0.6, 0.7)
    place('boulder_01', (5.2, 2.2, 0), 1.2, 1.3)
    place('boulder_01', (-3.6, -4.6, 0), 2.6, 0.9)

def far_trees():
    """Jungle Trees (CC BY) silhouettes, 14-30 m out"""
    before = set(bpy.data.objects)
    bpy.ops.wm.usd_import(filepath=f'{ROOT}/assets/nature/jungle_trees/Jungle_Trees.usdz')
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        if o.name.startswith(('Grass', 'Ground', 'Rock')): o.hide_render = True; o.hide_viewport = True
    tops = [o for o in new if o.parent is None]
    e = group(tops, 'far_trees'); e.scale = (0.06, 0.06, 0.06); e.location = (0, 8, 0)
    return e

def lamps():
    """warm zoo path lamps outside the fence"""
    out = []
    for x in (-5.0, 5.0):
        e = place('street_lamp_01', (x, FENCE_Y - 2.2, 0), 0.0, 1.0)
        L = link(bpy.data.objects.new('lamp_light', bpy.data.lights.new('lamp_light', 'POINT')))
        L.data.energy = 500; L.data.color = (1.0, 0.68, 0.35); L.data.shadow_soft_size = 0.25; L.location = (x, FENCE_Y - 1.85, 3.6)
        out.append(L)
    return out

def panther_eyes(meshes, strength=6.0):
    """glowing eyes: emission on the eye mesh (the small 200-vert mesh)"""
    eye = min(meshes, key=lambda o: len(o.data.vertices))
    for s in eye.material_slots:
        m = s.material.copy(); s.material = m
        b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        b.inputs['Emission Color'].default_value = (0.85, 1.0, 0.25, 1); b.inputs['Emission Strength'].default_value = strength
    return eye

def lights(sun):
    """moonlight (cool, low) + strong cool rim from behind (+Y) so the black panthers and Jake read"""
    sun.data.energy = 0.22; sun.data.color = (0.55, 0.68, 1.0); sun.rotation_euler = (math.radians(55), 0, math.radians(200))
    rim = link(bpy.data.objects.new('rim', bpy.data.lights.new('rim', 'AREA')))
    rim.data.energy = 1100; rim.data.size = 6; rim.data.color = (0.6, 0.75, 1.0)
    rim.location = (0, 9, 5); rim.rotation_euler = (Vector((0, 0, 0.8)) - rim.location).to_track_quat('-Z', 'Y').to_euler()
    key = link(bpy.data.objects.new('key', bpy.data.lights.new('key', 'AREA')))
    key.data.energy = 90; key.data.size = 4; key.data.color = (0.75, 0.82, 1.0)
    key.location = (-3, -5, 4); key.rotation_euler = (Vector((0, 0.5, 1.0)) - key.location).to_track_quat('-Z', 'Y').to_euler()
    return rim, key

def sign(lines=('MORRISTOWN ZOO', 'PANTHERS'), at=None):
    """Owner request: zoo sign on the gate (rounded green metal plate, white border + lettering), facing the visitors (-Y)."""
    import bmesh
    cx = GATE_X + 0.95 + 0.04; y = FENCE_Y - 0.09; zc = 2.25
    W, H, T = 1.5, 0.52, 0.025
    root = link(bpy.data.objects.new('zoo_sign', None)); root.location = (cx, y, zc)
    plate = SG._rounded_box('zoo_sign_plate', W, T, H, 0.02, (0, 0, -H / 2)); plate.parent = root
    plate.data.materials.append(simple('sign_green', (0.02, 0.16, 0.07), 0.45, 0.3))
    border = SG._rounded_box('zoo_sign_border', W - 0.05, T * 0.3, H - 0.05, 0.01, (0, -T / 2 - 0.002, -(H - 0.05) / 2)); border.parent = root
    border.data.materials.append(simple('sign_white', (0.9, 0.9, 0.86), 0.4))
    inner = SG._rounded_box('zoo_sign_inner', W - 0.09, T * 0.3, H - 0.09, 0.01, (0, -T / 2 - 0.004, -(H - 0.09) / 2)); inner.parent = root
    inner.data.materials.append(bpy.data.materials['sign_green'])
    font = bpy.data.fonts.load('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf')
    white = simple('sign_letters', (0.95, 0.95, 0.9), 0.35)
    b = white.node_tree.nodes['Principled BSDF']; b.inputs['Emission Color'].default_value = (1, 0.97, 0.9, 1); b.inputs['Emission Strength'].default_value = 0.6
    for i, (txt, size, z) in enumerate(zip(lines, (0.15, 0.13), (0.08, -0.12))):
        cu = bpy.data.curves.new(f'sign_txt{i}', 'FONT'); cu.body = txt; cu.font = font; cu.size = size
        cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.extrude = 0.004
        o = link(bpy.data.objects.new(f'sign_txt{i}', cu)); o.parent = root
        o.rotation_euler = (math.radians(90), 0, 0); o.location = (0, -T / 2 - 0.012, z)
        cu.materials.append(white)
    # two short brackets holding it to the gate frame top bar
    for sx in (-0.55, 0.55):
        br = SG._rounded_box('zoo_sign_bracket', 0.04, 0.12, 0.34, 0.005, (sx, 0.05, 0.0)); br.parent = root
        br.data.materials.append(simple('bracket_metal', (0.25, 0.25, 0.27), 0.4, 0.9))
    return root
