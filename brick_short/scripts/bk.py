"""brick_short - shared scene code (Blender 4.2 bpy). Reuses the 30 IQ / snakebite PS1 pipeline
(iq30_build.py, ps1.py unchanged)."""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import bpy, bmesh, math, json, random
import numpy as np
from mathutils import Vector, Matrix, Quaternion, Euler
import iq30_build as B
from iq30_build import mat, obj_from_bm, bbox, area, world, camera, render, noise_image
import ps1, faces, mocap
if 'wink' not in faces.FACES: faces.FACES.append('wink')

VID = os.path.abspath(os.path.join(HERE, '..'))
A = B.A
FPS = 24
def fr(t): return int(round(t * FPS)) + 1
def ss(u): u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)
def ease_out(u): u = max(0.0, min(1.0, u)); return 1 - (1 - u) ** 3
def lerp(a, b, u): return a + (b - a) * u

# ---------------------------------------------------------------- set
GLASS_X = 3.01          # outer face of the bank's front glass (door opening)
FLOOR = 1.06            # porch / bank floor height
DOOR_Y = (-1.66, 1.66); DOOR_Z = (1.14, 4.34)

def fix_textures(objs, tex_dir):
    files = [f for f in os.listdir(tex_dir) if f.lower().endswith(('.png', '.jpg'))]
    img = bpy.data.images.load(os.path.join(tex_dir, files[0]), check_existing=True)
    for o in objs:
        for s in getattr(o, 'material_slots', []):
            m = s.material
            if not m: continue
            m.use_nodes = True; nt = m.node_tree
            tis = [n for n in nt.nodes if n.type == 'TEX_IMAGE']
            b = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED']
            if not b: continue
            if tis:
                for t in tis:
                    if t.image is None or t.image.size[0] == 0: t.image = img
                    t.interpolation = 'Closest'
            elif m.name == 'TEXTURE':
                t = nt.nodes.new('ShaderNodeTexImage'); t.image = img; t.interpolation = 'Closest'
                nt.links.new(t.outputs[0], b[0].inputs['Base Color'])
            b[0].inputs['Specular IOR Level'].default_value = 0.2; b[0].inputs['Metallic'].default_value = 0.0

def glass_mat(name='shop_glass', alpha=0.22):
    m = bpy.data.materials.get(name)
    if m: return m
    m = mat(name, (0.55, 0.75, 0.8), rough=0.05, spec=0.9)
    b = m.node_tree.nodes['Principled BSDF']; b.inputs['Alpha'].default_value = alpha
    b.inputs['Transmission Weight'].default_value = 0.0
    m.surface_render_method = 'BLENDED'; m.use_backface_culling = False
    try: m.use_transparency_overlap = True
    except Exception: pass
    return m

def load_bank():
    objs = B._new_objs(lambda: bpy.ops.import_scene.fbx(filepath=A + '/buildings/low_poly_bank/source/Banca.fbx'))
    fix_textures(objs, A + '/buildings/low_poly_bank/textures')
    for o in list(objs):
        if o.type == 'MESH' and o.name.startswith('Text'):       # no bank name / logo: remove the 3D letters
            objs.remove(o); bpy.data.objects.remove(o, do_unlink=True)
    for o in objs:
        if o.type == 'MESH' and o.name.startswith('VETRI'):
            o.material_slots[0].material = glass_mat('bank_glass', 0.2)
    door = bpy.data.objects.get('VETRI PORTA')
    if door: door.hide_render = True; door.hide_viewport = True     # replaced by our breakable pane
    return [o for o in objs if o.type == 'MESH']

def tile_tex(name, c1, c2, px=32, n=4, seed=1):
    r = np.random.default_rng(seed); a = np.zeros((px, px, 4), np.float32); a[..., 3] = 1
    s = px // n
    for i in range(n):
        for j in range(n):
            c = np.array(c1 if (i + j) % 2 == 0 else c2) * r.uniform(0.92, 1.05)
            a[i * s:(i + 1) * s, j * s:(j + 1) * s, :3] = c
    a[::s, :, :3] *= 0.6; a[:, ::s, :3] *= 0.6
    a[..., :3] += r.normal(0, 0.015, (px, px, 1))
    img = bpy.data.images.new(name, px, px, alpha=True); img.pixels.foreach_set(np.clip(a, 0, 1).ravel()); img.pack()
    return img

def plane(name, x0, x1, y0, y1, z, m, uv_scale=1.0):
    bm = bmesh.new()
    vs = [bm.verts.new(v) for v in ((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z))]
    f = bm.faces.new(vs); uv = bm.loops.layers.uv.new('UVMap')
    for l in f.loops: l[uv].uv = (l.vert.co.x * uv_scale, l.vert.co.y * uv_scale)
    o = obj_from_bm(bm, name, m)
    for p in o.data.polygons: p.use_smooth = False
    return o

def box(name, c, size, m, bevel=0.0):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if bevel: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=1, affect='EDGES')
    o = obj_from_bm(bm, name, m); o.location = c
    for p in o.data.polygons: p.use_smooth = False
    return o

def build_set():
    bank = load_bank()
    # street + far sidewalk in front of the bank (the bank's own plaza ends at x=16.7)
    asph = mat('asphalt', (0.09, 0.09, 0.1), rough=0.9, img=noise_image('asph_tex', (0.1, 0.1, 0.11), 0.025, 32, 3))
    walk = mat('pavement', (0.4, 0.4, 0.4), rough=0.9, img=tile_tex('pave_tex', (0.42, 0.42, 0.43), (0.38, 0.38, 0.39), 32, 4, 2))
    plane('STREET', 16.7, 30, -40, 40, -0.36, asph)
    plane('SIDEWALK_FAR', 30, 34, -40, 40, -0.2, walk, 0.5)
    plane('GROUND', -60, 16.7, -40, 40, -0.37, walk, 0.5)
    # bank interior floor (marble tiles) + a counter row far inside (seen through the glass)
    marble = mat('marble', (0.7, 0.66, 0.6), rough=0.35, spec=0.5, img=tile_tex('marble_tex', (0.78, 0.74, 0.68), (0.55, 0.5, 0.45), 32, 4, 5))
    plane('BANK_FLOOR', -3.0, GLASS_X - 0.005, -6.0, 6.0, FLOOR + 0.002, marble, 0.5)
    wood = mat('counter_wood', (0.35, 0.2, 0.1), rough=0.6, img=noise_image('wood_tex', (0.36, 0.21, 0.11), 0.03, 32, 7))
    box('COUNTER', (-1.6, 0, FLOOR + 0.55), (0.7, 6.0, 1.1), wood, 0.02)
    wall = mat('bank_wall_in', (0.75, 0.68, 0.55), rough=0.8)
    plane_w = box('BACK_WALL', (-2.9, 0, FLOOR + 2.5), (0.1, 12, 5), wall)
    lamps = []
    lampm = mat('lamp_glow', (1.0, 0.85, 0.6), rough=0.5)
    b = lampm.node_tree.nodes['Principled BSDF']; b.inputs['Emission Color'].default_value = (1.0, 0.8, 0.5, 1); b.inputs["Emission Strength"].default_value = 3.0
    for y in (-3, 0, 3):
        lamps.append(box('LAMP_%d' % y, (0.0, y, FLOOR + 4.6), (0.5, 0.5, 0.08), lampm, 0.02))
    return dict(bank=bank, floor=FLOOR)

def night_lights():
    """night: blue moonlight + warm glow from inside the bank + cool rim light on the robbers (from the street)"""
    world((0.035, 0.05, 0.11), 1.0)
    moon = B.sun((55, 0, 115), 0.9, (0.55, 0.65, 1.0))
    inside = [area((0.5, y, FLOOR + 3.4), (0, 0, 0), 2.5, 160, (1.0, 0.78, 0.5)) for y in (-2.0, 2.0)]
    glow = area((2.6, 0, FLOOR + 1.8), (0, 90, 0), 3.0, 70, (1.0, 0.8, 0.55))      # spills out of the window onto them
    rim = area((7.5, 0, FLOOR + 2.6), (0, -70, 0), 3.0, 260, (0.6, 0.72, 1.0))     # from the street behind them
    sc = bpy.context.scene; sc.eevee.use_shadows = True
    return dict(moon=moon, inside=inside, glow=glow, rim=rim)

# ---------------------------------------------------------------- characters
ROBBERS = {'r1': ('psx_walk_cycle_man', 'Player walk.fbx', 'Vitalik_edit_2.png', (0.06, 0.06, 0.07)),
           'r2': ('psx_male_02', 'Walking.fbx', 'Male_Jacket.png', (0.35, 0.06, 0.05))}

def load_robber(key, height=None):
    folder, fbx, tex, beanie_col = ROBBERS[key]
    objs = B._new_objs(lambda: bpy.ops.import_scene.fbx(filepath=f'{A}/characters/psx/{folder}/source/{fbx}'))
    img = bpy.data.images.load(faces.face_path(folder, 'neutral', 'robber'), check_existing=True)
    meshes = [o for o in objs if o.type == 'MESH']
    arm = [o for o in objs if o.type == 'ARMATURE'][0]
    arm.name = key.upper();
    for o in meshes:
        o.name = key.upper() + '_' + o.name
        for s in o.material_slots:
            m = s.material.copy(); s.material = m; m.use_nodes = True; nt = m.node_tree
            ti = [n for n in nt.nodes if n.type == 'TEX_IMAGE']
            if not ti:
                t = nt.nodes.new('ShaderNodeTexImage'); bb = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]
                nt.links.new(t.outputs[0], bb.inputs['Base Color']); ti = [t]
            for t in ti: t.image = img; t.interpolation = 'Closest'
            for n in nt.nodes:
                if n.type == 'BSDF_PRINCIPLED':
                    n.inputs['Specular IOR Level'].default_value = 0.0; n.inputs['Roughness'].default_value = 1.0
                    if n.inputs['Alpha'].is_linked: nt.links.remove(n.inputs['Alpha'].links[0])
                    n.inputs['Alpha'].default_value = 1.0
    img['psx_face_base'] = folder
    faces.setup(meshes, folder, base_image=img, variant='robber')
    if arm.animation_data:
        arm.animation_data.action = None
    bean = make_beanie(arm, meshes[0], beanie_col, key)
    return arm, meshes, bean

def make_beanie(arm, body, color, key, depth_front=0.085, depth_back=0.12, off=0.007, cuff=0.035, cuff_off=0.011):
    """knitted beanie = the scalp faces of the character mesh copied and pushed out along the normals (so it
    follows the skull exactly and can never cut into it), deformed by the same head bone; folded cuff at the rim."""
    import bmesh as _b
    bpy.context.view_layer.update()
    head = [b.name for b in arm.pose.bones if mocap.canonical(b.name) == 'Head'][0]
    gi = body.vertex_groups[head].index if head in body.vertex_groups else None
    MW = body.matrix_world
    co = [MW @ v.co for v in body.data.vertices]
    hv = [i for i, v in enumerate(body.data.vertices) if gi is not None and any(g.group == gi and g.weight > 0.5 for g in v.groups)]
    top = max(co[i].z for i in hv)
    hc = sum((co[i] for i in hv), Vector()) / len(hv)
    # character faces -Y in rest pose (FBX psx models) -> front = -Y
    ys = [co[i].y for i in hv]; ymin, ymax = min(ys), max(ys)
    def thr(p):
        u = (p.y - ymin) / max(1e-6, ymax - ymin)           # 0 front .. 1 back
        return top - lerp(depth_front, depth_back, u)
    keep = set(i for i in hv if co[i].z > thr(co[i]))
    o = body.copy(); o.data = body.data.copy(); o.name = key.upper() + '_BEANIE'
    bpy.context.scene.collection.objects.link(o)
    for md in list(o.modifiers):
        if md.type != 'ARMATURE': o.modifiers.remove(md)
    bm = _b.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
    dead = [f for f in bm.faces if not all(v.index in keep for v in f.verts)]
    _b.ops.delete(bm, geom=dead, context='FACES')
    _b.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bm.normal_update()
    sc = sum(abs(x) for x in MW.to_scale()) / 3
    Mi = MW.inverted()
    for v in bm.verts:
        pw = MW @ v.co
        nw = (pw - hc); nw.z *= 0.7; nw = nw.normalized()
        rim = thr(pw) + cuff
        d = cuff_off if pw.z < rim else off
        v.co = Mi @ (pw + nw * d)
    # solidify-ish: close the rim by extruding it inward a few mm (no see-through edge)
    bm.to_mesh(o.data); bm.free()
    knit = noise_image('knit_%s' % key, color, 0.035, 16, 9)
    m = mat('beanie_%s' % key, color, rough=0.95, spec=0.05, img=knit)
    o.data.materials.clear(); o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth = False
    sol = o.modifiers.new('thick', 'SOLIDIFY'); sol.thickness = 0.004 / sc; sol.offset = 1.0
    # face switch property must not hit the beanie; it has its own material
    return o

def bone(arm, canon):
    return [b.name for b in arm.pose.bones if mocap.canonical(b.name) == canon][0]

def wpos(arm, canon, tail=False):
    pb = arm.pose.bones[bone(arm, canon)]
    return arm.matrix_world @ (pb.tail if tail else pb.head)

def scale_to(arm, meshes, height):
    B.bpy.context.view_layer.update()
    lo, hi = bbox(meshes); h = hi.z - lo.z
    arm.scale = arm.scale * (height / h); bpy.context.view_layer.update()

def stand(arm, meshes, x, y, heading_deg, floor=FLOOR):
    """place the rest-pose character with feet on `floor`; heading 0 = faces -Y, 90 = faces +X (mocap convention)"""
    bpy.context.view_layer.update()
    arm.rotation_euler.z = math.radians(heading_deg)
    bpy.context.view_layer.update()
    lo, hi = bbox(meshes)
    arm.location.x += x - (lo.x + hi.x) / 2; arm.location.y += y - (lo.y + hi.y) / 2; arm.location.z += floor - lo.z
    bpy.context.view_layer.update()

# ---------------------------------------------------------------- built props
def make_brick(name='BRICK', size=(0.29, 0.14, 0.09)):
    """solid red clay brick (chunky, ~15 lb look): bevelled box, slightly irregular edges, PS1 32 px clay texture
    with darker speckles, a shallow frog (dent) on top. Origin at the centre."""
    rnd = random.Random(4)
    r = np.random.default_rng(12); px = 32
    a = np.ones((px, px, 4), np.float32)
    base = np.array((0.55, 0.17, 0.09))
    a[..., :3] = base[None, None] * r.uniform(0.82, 1.12, (px, px, 1)) + r.normal(0, 0.02, (px, px, 3))
    spk = r.random((px, px)) < 0.07; a[spk, :3] *= 0.55
    img = bpy.data.images.new('brick_tex', px, px, alpha=True); img.pixels.foreach_set(np.clip(a, 0, 1).ravel()); img.pack()
    m = mat('brick_clay', tuple(base), rough=0.92, spec=0.15, img=img)
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.006, segments=2, affect='EDGES')
    bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if e.calc_length() > 0.05], cuts=2)
    for v in bm.verts:   # chipped, hand-made irregularity
        v.co += Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))) * 0.0018
    # frog (shallow dent) on the top face
    for v in bm.verts:
        if v.co.z > size[2] / 2 - 0.001 and abs(v.co.x) < size[0] * 0.3 and abs(v.co.y) < size[1] * 0.25: v.co.z -= 0.008
    uv = bm.loops.layers.uv.new('UVMap')
    for f in bm.faces:
        n = f.normal
        for l in f.loops:
            c = l.vert.co
            l[uv].uv = (c.x * 4 + 0.5, c.y * 4 + 0.5) if abs(n.z) > 0.7 else ((c.x * 4 + 0.5, c.z * 4 + 0.5) if abs(n.y) > 0.7 else (c.y * 4 + 0.5, c.z * 4 + 0.5))
    o = obj_from_bm(bm, name, m)
    for p in o.data.polygons: p.use_smooth = False
    return o

def label_image(text, name, h=64, pad=10):
    """white bold text with a thick black outline (subtitle look) -> packed RGBA image"""
    from PIL import Image, ImageDraw, ImageFont
    f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', h)
    tmp = ImageDraw.Draw(Image.new('RGBA', (8, 8)))
    x0, y0, x1, y1 = tmp.textbbox((0, 0), text, font=f, stroke_width=h // 9)
    im = Image.new('RGBA', (x1 - x0 + pad * 2, y1 - y0 + pad * 2), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((pad - x0, pad - y0), text, font=f, fill=(255, 255, 255, 255), stroke_width=h // 9, stroke_fill=(0, 0, 0, 255))
    im = im.transpose(Image.FLIP_TOP_BOTTOM)
    a = np.array(im, np.float32) / 255.0
    img = bpy.data.images.new(name, im.size[0], im.size[1], alpha=True)
    img.pixels.foreach_set(a.ravel()); img.pack(); img.colorspace_settings.name = 'sRGB'
    return img, im.size

def label(text, name, height_m):
    """text card (emission + alpha clip), origin at its centre, faces -Y; aim it at the camera with track_to."""
    img, (w, h) = label_image(text, name + '_img')
    m = bpy.data.materials.new(name + '_m'); m.use_nodes = True; nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission'); tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    mix = nt.nodes.new('ShaderNodeMixShader'); t = nt.nodes.new('ShaderNodeTexImage'); t.image = img; t.interpolation = 'Closest'
    nt.links.new(t.outputs['Color'], em.inputs[0]); em.inputs[1].default_value = 1.0
    nt.links.new(t.outputs['Alpha'], mix.inputs[0]); nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs[0])
    m.surface_render_method = 'DITHERED'; m.blend_method = 'CLIP'
    W = height_m * w / h
    bm = bmesh.new()
    vs = [bm.verts.new(v) for v in ((-W / 2, 0, -height_m / 2), (W / 2, 0, -height_m / 2), (W / 2, 0, height_m / 2), (-W / 2, 0, height_m / 2))]
    f = bm.faces.new(vs); uv = bm.loops.layers.uv.new('UVMap')
    for l, c in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): l[uv].uv = c
    o = obj_from_bm(bm, name, m)
    o.visible_shadow = False
    c = o.constraints.new('TRACK_TO'); c.track_axis = 'TRACK_NEGATIVE_Y'; c.up_axis = 'UP_Z'
    c.target = bpy.data.objects.get('CAM') or bk_cam()
    return o

def bk_cam():
    c = bpy.data.objects.new('CAM', bpy.data.cameras.new('CAM')); bpy.context.scene.collection.objects.link(c); bpy.context.scene.camera = c
    return c

def emit_mat(name, color, strength=1.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Emission Color'].default_value = (*color, 1); b.inputs['Emission Strength'].default_value = strength
    return m

def measure_line(name, length, tick=0.02, thick=0.0035):
    """white measuring line with end ticks + black outline, along local X from 0..length, in the XZ plane (faces -Y)"""
    wm = emit_mat('measure_white', (1, 1, 1), 1.0); km = emit_mat('measure_black', (0, 0, 0), 0.0)
    parts = []
    def bar(x0, x1, z0, z1, m, y):
        bm = bmesh.new()
        vs = [bm.verts.new(v) for v in ((x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1))]
        bm.faces.new(vs); o = obj_from_bm(bm, name + '_p', m); o.visible_shadow = False; parts.append(o)
    k = thick * 0.9
    for (m, e, y) in ((km, k, 0.0005), (wm, 0, 0.0)):
        bar(-e, length + e, -thick / 2 - e, thick / 2 + e, m, y)
        bar(-thick / 2 - e, thick / 2 + e, -tick / 2 - e, tick / 2 + e, m, y)
        bar(length - thick / 2 - e, length + thick / 2 + e, -tick / 2 - e, tick / 2 + e, m, y)
    root = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(root)
    for p in parts: p.parent = root
    return root, parts

def make_tape_measure(name='TAPE'):
    """small yellow tape measure: rounded case 6.5 x 6.5 x 3 cm, black rubber grip band, belt clip,
    a yellow steel blade with black tick marks coming out of the slot and a hook at its tip.
    Origin at the slot; blade extends along +X (set blade length with shape: scale the BLADE object x)."""
    yel = mat('tape_yellow', (0.95, 0.72, 0.05), rough=0.45, spec=0.4)
    blk = mat('tape_black', (0.04, 0.04, 0.04), rough=0.7)
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=(0.065, 0.03, 0.065), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=[e for e in bm.edges if abs(e.verts[0].co.y - e.verts[1].co.y) > 1e-6], offset=0.022, segments=5, affect='EDGES')
    bmesh.ops.bevel(bm, geom=[e for e in bm.edges if abs(e.verts[0].co.y - e.verts[1].co.y) < 1e-6], offset=0.003, segments=1, affect='EDGES')
    bmesh.ops.translate(bm, vec=(-0.0325, 0, 0.0325), verts=bm.verts)
    case = obj_from_bm(bm, name, yel)
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=(0.05, 0.032, 0.012), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.003, segments=1, affect='EDGES'); bmesh.ops.translate(bm, vec=(-0.0325, 0, 0.066), verts=bm.verts)
    g = obj_from_bm(bm, name + '_grip', blk); g.parent = case
    # blade texture: yellow with black ticks every 1/8 inch (32 px per inch)
    px = 64; a = np.ones((8, px, 4), np.float32); a[..., :3] = (0.95, 0.8, 0.1)
    for i in range(0, px, 4): a[:4 if i % 16 else 7, i, :3] = 0.02
    img = bpy.data.images.new('blade_tex', px, 8, alpha=True); img.pixels.foreach_set(a.ravel()); img.pack()
    bmat = mat('tape_blade', (0.95, 0.8, 0.1), rough=0.35, spec=0.5, img=img)
    bm = bmesh.new()
    L = 0.0254 * 2   # 2 inches of texture per unit scale (blade object scaled in x)
    vs = [bm.verts.new(v) for v in ((0, -0.0095, 0.004), (1, -0.0095, 0.004), (1, 0.0095, 0.004), (0, 0.0095, 0.004))]
    f = bm.faces.new(vs); uv = bm.loops.layers.uv.new('UVMap')
    for l, c in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): l[uv].uv = c
    bl = obj_from_bm(bm, name + '_BLADE', bmat); bl.parent = case
    for p in bl.data.polygons: p.use_smooth = False
    return case, bl

def make_bird(name, color=(1.0, 0.85, 0.1)):
    """tiny cartoon bird (PS1 low poly): round body, head, beak, two flat wings, tail; ~6 cm."""
    y = mat('bird_' + name, color, rough=0.6); o_m = mat('beak_orange', (1.0, 0.45, 0.05), rough=0.5); k = mat('eye_black', (0.01, 0.01, 0.01), rough=0.3)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.022); bmesh.ops.scale(bm, vec=(1.25, 0.9, 0.95), verts=bm.verts)
    body = obj_from_bm(bm, name, y)
    bm = bmesh.new(); g = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.015); bmesh.ops.translate(bm, vec=(0.026, 0, 0.017), verts=g['verts'])
    h = obj_from_bm(bm, name + '_head', y); h.parent = body
    bm = bmesh.new(); g = bmesh.ops.create_cone(bm, cap_ends=True, segments=4, radius1=0.006, radius2=0, depth=0.014)
    bmesh.ops.rotate(bm, verts=g['verts'], cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(90), 3, 'Y')); bmesh.ops.translate(bm, vec=(0.045, 0, 0.016), verts=g['verts'])
    b = obj_from_bm(bm, name + '_beak', o_m); b.parent = body
    for s in (-1, 1):
        bm = bmesh.new(); g = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.003); bmesh.ops.translate(bm, vec=(0.036, s * 0.009, 0.022), verts=g['verts'])
        e = obj_from_bm(bm, name + '_eye', k); e.parent = body
        bm = bmesh.new()
        vs = [bm.verts.new(v) for v in ((-0.012, s * 0.012, 0.006), (0.012, s * 0.012, 0.006), (0.004, s * 0.05, 0.012), (-0.016, s * 0.044, 0.01))]
        bm.faces.new(vs if s > 0 else vs[::-1]); w = obj_from_bm(bm, name + ('_wingL' if s > 0 else '_wingR'), y); w.parent = body
    bm = bmesh.new(); vs = [bm.verts.new(v) for v in ((-0.02, -0.006, 0.0), (-0.02, 0.006, 0.0), (-0.042, 0.012, 0.01), (-0.042, -0.012, 0.01))]
    bm.faces.new(vs); t = obj_from_bm(bm, name + '_tail', y); t.parent = body
    for c in [body] + list(body.children):
        for p in c.data.polygons: p.use_smooth = False
        c.visible_shadow = False
    return body

def make_tooth(name='TOOTH'):
    m = mat('tooth_white', (0.95, 0.93, 0.85), rough=0.3, spec=0.6)
    bm = bmesh.new()
    prof = [(0.0, 0.0), (0.0035, 0.0006), (0.0045, 0.004), (0.004, 0.008), (0.0025, 0.011), (0.0, 0.0115)]
    vs = [bm.verts.new((r, 0, z)) for r, z in prof]
    for a_, b_ in zip(vs, vs[1:]): bm.edges.new((a_, b_))
    bmesh.ops.spin(bm, geom=bm.verts[:] + bm.edges[:], angle=2 * math.pi, steps=8, axis=(0, 0, 1), cent=(0, 0, 0))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.scale(bm, vec=(1.0, 0.75, 1.0), verts=bm.verts)
    o = obj_from_bm(bm, name, m)
    return o

def make_drop(name, r=0.006):
    m = mat('cartoon_red', (0.75, 0.02, 0.03), rough=0.25, spec=0.6)
    bm = bmesh.new(); g = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r)
    for v in bm.verts:
        if v.co.z > 0: v.co.z *= 1.8
    o = obj_from_bm(bm, name, m)
    for p in o.data.polygons: p.use_smooth = False
    return o

# ---------------------------------------------------------------- breakable glass
class Pane:
    """the bank's front glass (door opening) as a pre-fractured pane: Voronoi cells, dense around the impact
    point (where his head goes in), big cells further out that stay in the frame. thick = 6 mm."""
    def __init__(self, impact_yz, x=GLASS_X, ylim=DOOR_Y, zlim=DOOR_Z, n_inner=70, n_outer=26, r_break=0.30, thick=0.006, seed=3):
        from scipy.spatial import Voronoi
        from shapely.geometry import Polygon, box as sbox
        rng = np.random.default_rng(seed)
        cy, cz = impact_yz
        pts = []
        for i in range(n_inner):
            rr = r_break * 1.25 * math.sqrt(rng.random()) ** 1.3; a = rng.random() * 2 * math.pi
            pts.append((cy + rr * math.cos(a), cz + rr * math.sin(a) * 1.1))
        for i in range(n_outer):
            pts.append((rng.uniform(*ylim), rng.uniform(*zlim)))
        pts = np.array(pts)
        far = np.array([[cy - 50, cz - 50], [cy + 50, cz - 50], [cy + 50, cz + 50], [cy - 50, cz + 50]])
        vor = Voronoi(np.vstack([pts, far]))
        frame = sbox(ylim[0], zlim[0], ylim[1], zlim[1])
        gm = glass_mat('shop_glass', 0.14)
        self.cells = []
        for i in range(len(pts)):
            reg = vor.regions[vor.point_region[i]]
            if -1 in reg or not reg: continue
            poly = Polygon(vor.vertices[reg]).intersection(frame)
            if poly.is_empty or poly.area < 1e-5: continue
            c = poly.centroid
            d = math.hypot((c.x - cy), (c.y - cz) / 1.1)
            ring = list(poly.exterior.coords)[:-1]
            bm = bmesh.new()
            top = [bm.verts.new((0.0, y - c.x, z - c.y)) for y, z in ring]
            bot = [bm.verts.new((thick, y - c.x, z - c.y)) for y, z in ring]
            bm.faces.new(top); bm.faces.new(bot[::-1])
            n = len(ring)
            for k in range(n): bm.faces.new((top[k], bot[k], bot[(k + 1) % n], top[(k + 1) % n]))
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            o = obj_from_bm(bm, 'SHARD_%03d' % i, gm)
            for p in o.data.polygons: p.use_smooth = False
            o.location = (x - thick, c.x, c.y)   # glass from x-thick (inside face) to x (outside face)
            o.rotation_mode = 'QUATERNION'
            area_ = poly.area
            dmax = max(math.hypot(y_ - cy, (z_ - cz) / 1.15) for y_, z_ in ring)
            self.cells.append(dict(obj=o, c=Vector((x - thick, c.x, c.y)), d=d, area=area_, flies=d < r_break and dmax < r_break * 1.55, ring=ring))
        self.flying = [c for c in self.cells if c['flies']]
        self.impact = Vector((x, cy, cz)); self.thick = thick
        print('PANE cells', len(self.cells), 'flying', len(self.flying))

    def simulate(self, t_of_frame, f0, f1, floor=FLOOR + 0.002, seed=5, x_wall=None):
        """ballistic shards (real-time physics t_of_frame(f) seconds after impact), gravity, bounce on the bank floor,
        settle flat. Keyframes location + rotation every frame f0..f1."""
        rng = np.random.default_rng(seed)
        g = 9.81
        for c in self.flying:
            o = c['obj']; p0 = c['c'].copy()
            rad = Vector((0, p0.y - self.impact.y, p0.z - self.impact.z))
            rl = max(0.02, rad.length); rad = rad / rl
            v = Vector((-rng.uniform(1.6, 3.4) * (1.2 - rl / 0.4), 0, 0)) + rad * rng.uniform(0.4, 1.4) + Vector((0, 0, rng.uniform(0.2, 1.0)))
            w = Vector(rng.normal(0, 1, 3)).normalized() * rng.uniform(8, 22)
            delay = rl / 6.0          # crack front travels outward from the head
            c.update(v=v, w=w, delay=delay)
            # integrate on a fine real-time grid
            dt = 1 / 480.0; T = t_of_frame(f1) + 0.05
            pos = p0.copy(); vel = v.copy(); q = Quaternion(); wv = w.copy(); landed = None
            hist = []
            t = 0.0
            while t <= T:
                if t >= delay:
                    if landed is None:
                        vel.z -= g * dt; pos += vel * dt
                        q = Quaternion(wv.normalized(), wv.length * dt) @ q if wv.length > 1e-6 else q
                        lowest = pos.z - 0.5 * math.sqrt(c['area'])
                        if pos.z - 0.003 <= floor + 0.003 or lowest < floor - 0.25:
                            if pos.z <= floor + 0.01:
                                landed = t
                    else:
                        pos.x += vel.x * dt; pos.y += vel.y * dt
                        vel.x *= (1 - 6 * dt); vel.y *= (1 - 6 * dt)
                hist.append((t, pos.copy(), q.copy(), landed))
                t += dt
            c['hist'] = hist
        # settle: once landed lie flat (normal up) on the floor, eased over 0.08 s real time
        for f in range(f0, f1 + 1):
            tt = t_of_frame(f)
            for c in self.cells:
                o = c['obj']
                if not c['flies']:
                    o.location = c['c']; o.rotation_quaternion = Quaternion()
                else:
                    h = c['hist']; i = min(len(h) - 1, max(0, int(tt * 480)))
                    t_, p, q, landed = h[i]
                    if landed is not None:
                        # flat on the floor: rotate the pane normal (+X local) to +Z, keep spin about Z
                        k = ss((t_ - landed) / 0.08)
                        flat = Quaternion((0, 1, 0), math.radians(-90))
                        q = q.slerp(Quaternion((0, 0, 1), c['w'].z * 0.02) @ flat, k)
                        p = Vector((p.x, p.y, lerp(p.z, floor + self.thick / 2 + 0.0005, k)))
                    o.location = p; o.rotation_quaternion = q
                o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_quaternion', frame=f)
