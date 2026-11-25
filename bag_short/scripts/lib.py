"""bag_short build library: characters, code-built props, sets, lights, two looks.
Run with the bpy venv:  /root/bvenv/bin/python <script>
"""
import bpy, bmesh, math, os, sys, random
import numpy as np
from mathutils import Vector, Matrix, Euler

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
sys.path.insert(0, os.path.join(REPO, 'mocap')); sys.path.insert(0, os.path.join(REPO, 'mocap', 'examples'))
import mocap, scene_utils as su

COOL = os.path.join(REPO, 'assets/characters/cool_man/scene.gltf')
GIRL = os.path.join(REPO, 'assets/characters/dancer_girl/source/Wave Hip Hop Dance (1).fbx')
GIRL_TEX = os.path.join(REPO, 'assets/characters/dancer_girl/textures')
GAS = '/root/gs/Gas_station/Gas_station.fbx'          # extracted from assets/buildings/gas_station/source/Gas_station.rar
JAIL = os.path.join(REPO, 'assets/buildings/jail_cell/scene.gltf')
WORK = os.path.join(REPO, 'bag_short', 'work')


# ----------------------------------------------------------------- basics
def clear():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for c in list(bpy.data.collections):
        bpy.data.collections.remove(c)


def coll(name):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c)
    return c


def link(o, c):
    for uc in list(o.users_collection):
        uc.objects.unlink(o)
    c.objects.link(o)


def new_obj(name, me, c):
    o = bpy.data.objects.new(name, me); c.objects.link(o); return o


def mat(name, color, rough=0.5, metal=0.0, emit=None, estr=0.0, alpha=1.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = estr
    if alpha < 1:
        b.inputs['Alpha'].default_value = alpha
        m.surface_render_method = 'BLENDED'
    return m


def bevel_mod(o, w=0.004, seg=2):
    m = o.modifiers.new('bev', 'BEVEL'); m.width = w; m.segments = seg; m.limit_method = 'ANGLE'
    o.modifiers.new('wn', 'WEIGHTED_NORMAL') if hasattr(o.data, 'polygons') else None
    return o


def cube(name, c, size, m=None, col=None, bev=0.004, rot=(0, 0, 0)):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1); bm.to_mesh(me); bm.free()
    o = new_obj(name, me, col or bpy.context.scene.collection)
    o.scale = size; o.location = c; o.rotation_euler = rot
    bpy.context.view_layer.objects.active = o
    o.select_set(True); bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); o.select_set(False)
    if m: o.data.materials.append(m)
    if bev: bevel_mod(o, bev)
    return o


def lathe(name, prof, m=None, col=None, seg=48, loc=(0, 0, 0)):
    """revolve a (r, z) profile around Z"""
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    rings = []
    for r, z in prof:
        ring = [bm.verts.new((r * math.cos(2 * math.pi * i / seg), r * math.sin(2 * math.pi * i / seg), z)) for i in range(seg)]
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        for i in range(seg):
            bm.faces.new((a[i], a[(i + 1) % seg], b[(i + 1) % seg], b[i]))
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    o = new_obj(name, me, col or bpy.context.scene.collection); o.location = loc
    if m: o.data.materials.append(m)
    return o


def parent_keep(o, parent, bone=None):
    bpy.context.view_layer.update()
    mw = o.matrix_world.copy()
    o.parent = parent
    if bone:
        o.parent_type = 'BONE'; o.parent_bone = bone
    bpy.context.view_layer.update()
    o.matrix_world = mw


def bone_name(arm, key):
    for b in arm.data.bones:
        if b.name.split(':')[-1].split('_')[0] == key:
            return b.name
    raise KeyError(key)


def bone_head(arm, key):
    b = arm.pose.bones[bone_name(arm, key)]
    return arm.matrix_world @ b.head


# ----------------------------------------------------------------- characters
def _retint(m, sat=0.0, val=1.0, tint=(1, 1, 1), name=None):
    """copy a glTF material and recolour its base-colour texture"""
    m = m.copy(); m.name = name or m.name + '_v'
    nt = m.node_tree; b = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]
    lk = b.inputs['Base Color'].links
    src = lk[0].from_socket if lk else None
    hsv = nt.nodes.new('ShaderNodeHueSaturation'); hsv.inputs['Saturation'].default_value = sat; hsv.inputs['Value'].default_value = val
    mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs[0].default_value = 1.0
    mul.inputs[7].default_value = (*tint, 1)
    if src:
        nt.links.new(src, hsv.inputs['Color'])
    else:
        hsv.inputs['Color'].default_value = b.inputs['Base Color'].default_value
    nt.links.new(hsv.outputs['Color'], mul.inputs[6]); nt.links.new(mul.outputs[2], b.inputs['Base Color'])
    return m


# variant: {material-keyword: (sat, val, tint)} ; hide: keywords of meshes to hide
VARIANTS = {
    'jamie':     dict(rec={'Top': (0.0, 1.35, (0.80, 0.81, 0.84)), 'Bottom': (0.0, 2.6, (0.62, 0.63, 0.66))}, hide=['Glasses']),
    'friend':    dict(rec={'Top': (0.0, 0.25, (0.16, 0.18, 0.24)), 'Bottom': (0.0, 1.1, (0.28, 0.30, 0.38)), 'Hair': (0.6, 0.55, (1, 1, 1))}, hide=['Glasses']),
    'detective': dict(rec={'Top': (0.75, 0.95, (0.78, 0.62, 0.45)), 'Bottom': (0.0, 1.6, (0.32, 0.32, 0.34))}, hide=[]),
    'police':    dict(rec={'Top': (0.0, 0.9, (0.13, 0.17, 0.30)), 'Bottom': (0.0, 1.3, (0.12, 0.14, 0.22))}, hide=['Glasses']),
    'scientist': dict(rec={'Top': (0.0, 2.1, (0.97, 0.97, 0.97)), 'Bottom': (0.0, 1.8, (0.30, 0.32, 0.38))}, hide=[]),
}


class Char:
    pass


def load_cool(variant, name, at=(0, 0, 0), height=1.78, col=None):
    before = set(bpy.data.objects)
    root, arm, meshes = su.import_character(COOL, height, at, name)
    new = [o for o in bpy.data.objects if o not in before]
    v = VARIANTS[variant]
    for o in meshes:
        for i, s in enumerate(o.material_slots):
            if s.material is None: continue
            for k, (sat, val, tint) in v['rec'].items():
                if k in s.material.name:
                    s.material = _retint(s.material, sat, val, tint, f'{name}_{k}')
        if any(any(k in (s.material.name if s.material else '') for k in v['hide']) for s in o.material_slots):
            o.hide_render = True; o.hide_viewport = True
    if col:
        for o in new: link(o, col)
    c = Char(); c.root, c.arm, c.meshes, c.name, c.objs = root, arm, [m for m in meshes if not m.hide_render], name, new
    return c


def _girl_uniform_texture():
    """repaint the dancer's crop top / shorts / bare skin into a plain shop uniform
    (polo shirt + trousers), per UV triangle by its 3D body region. Cached."""
    out = os.path.join(WORK, 'girl_uniform.png')
    return out


def load_girl(name='cashier', at=(0, 0, 0), height=1.66, col=None):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=GIRL)
    new = [o for o in bpy.data.objects if o not in before]
    arm = [o for o in new if o.type == 'ARMATURE'][0]
    body = [o for o in new if o.type == 'MESH'][0]
    for o in new:
        if o.animation_data: o.animation_data.action = None
    for pb in arm.pose.bones:
        pb.location = (0, 0, 0); pb.rotation_quaternion = (1, 0, 0, 0); pb.rotation_euler = (0, 0, 0)
    root = arm
    while root.parent: root = root.parent
    bpy.context.view_layer.update()
    lo, hi = su.mesh_bounds([body]); s = height / (hi[2] - lo[2])
    root.scale = [x * s for x in root.scale]; bpy.context.view_layer.update()
    lo, hi = su.mesh_bounds([body]); c = (lo + hi) / 2
    root.location = root.location + Vector((at[0] - c[0], at[1] - c[1], at[2] - lo[2])); bpy.context.view_layer.update()
    tex = os.path.join(WORK, 'girl_uniform.png')
    if not os.path.exists(tex):
        make_girl_uniform(body, tex)
    m = bpy.data.materials.new(name + '_skin'); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    im = nt.nodes.new('ShaderNodeTexImage'); im.image = bpy.data.images.load(tex)
    nt.links.new(im.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.6
    body.data.materials.clear(); body.data.materials.append(m)
    if col:
        for o in new: link(o, col)
    root.name = name
    ch = Char(); ch.root, ch.arm, ch.meshes, ch.name, ch.objs = root, arm, [body], name, new
    return ch


def make_girl_uniform(body, out):
    from PIL import Image
    src = np.asarray(Image.open(os.path.join(GIRL_TEX, 'Sasha3_Coat_BaseColor.tga.png')).convert('RGB')).astype(np.float32) / 255
    H, W = src.shape[:2]
    img = src.copy()
    dg = bpy.context.evaluated_depsgraph_get(); e = body.evaluated_get(dg); me = e.to_mesh()
    mw = np.array(e.matrix_world)
    co = np.array([mw[:3, :3] @ np.array(v.co) + mw[:3, 3] for v in me.vertices])
    zmin, zmax = co[:, 2].min(), co[:, 2].max(); hgt = zmax - zmin; xc = (co[:, 0].min() + co[:, 0].max()) / 2
    uvl = me.uv_layers.active.data
    me.calc_loop_triangles()
    lum = src.mean(2)
    shirt = np.array([0.16, 0.30, 0.26]); trousers = np.array([0.10, 0.10, 0.12])
    for tri in me.loop_triangles:
        vs = [co[i] for i in tri.vertices]; cen = np.mean(vs, 0)
        uv = np.array([uvl[l].uv[:] for l in tri.loops]); px = uv * [W, H]; px[:, 1] = H - px[:, 1]
        z = (cen[2] - zmin) / hgt; ax = abs(cen[0] - xc)
        # region by height (A-pose): torso + upper arms = shirt, legs = trousers
        if 0.50 <= z < 0.835 and ax < 0.20 * hgt / 1.66 * 1.66:
            col = shirt
            # forearms/hands (far out at the sides, low) stay skin
            if ax > 0.30 * hgt / 1.66: col = None
        elif 0.09 <= z < 0.50:
            col = trousers
        else:
            col = None
        if 0.66 <= z < 0.835 and 0.15 < ax < 0.36 * hgt / 1.66:   # short sleeves
            col = shirt
        if col is None: continue
        x0, y0 = np.floor(px.min(0)).astype(int); x1, y1 = np.ceil(px.max(0)).astype(int)
        x0, y0 = max(x0 - 1, 0), max(y0 - 1, 0); x1, y1 = min(x1 + 1, W - 1), min(y1 + 1, H - 1)
        if x1 < x0 or y1 < y0: continue
        # blond hair hanging over the shoulders keeps its colour
        cy, cx = int(np.clip(px[:, 1].mean(), 0, H - 1)), int(np.clip(px[:, 0].mean(), 0, W - 1))
        r, g, bb = src[cy, cx]
        if r > 0.55 and g > 0.42 and bb < 0.45 and r - bb > 0.25: continue
        ys, xs = np.mgrid[y0:y1 + 1, x0:x1 + 1]
        a, b, c = px
        d = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(d) < 1e-9: continue
        l1 = ((b[1] - c[1]) * (xs - c[0]) + (c[0] - b[0]) * (ys - c[1])) / d
        l2 = ((c[1] - a[1]) * (xs - c[0]) + (a[0] - c[0]) * (ys - c[1])) / d
        inside = (l1 >= -0.03) & (l2 >= -0.03) & (1 - l1 - l2 >= -0.03)
        shade = 0.85 + 0.3 * (lum[ys, xs] - lum[ys, xs].mean())
        img[ys[inside], xs[inside]] = col * shade[inside][:, None]
    e.to_mesh_clear()
    os.makedirs(os.path.dirname(out), exist_ok=True)
    Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).save(out)


def pose_with(ch, clips, at, heading, start_frame=1, check=True, obstacles=()):
    seq = mocap.Sequence(30)
    for c in clips:
        seq.add(*c[:3], blend=c[3] if len(c) > 3 else 0.4, **(c[4] if len(c) > 4 else {}))
    res = mocap.apply(ch.arm, seq, start_frame=start_frame, at=at, heading=heading, name=ch.name + '_act')
    ch.res = res
    return res


# ----------------------------------------------------------------- props
def head_points(ch):
    """world-space vertices of the head/hair meshes above the neck (current pose)"""
    neck = bone_head(ch.arm, 'Neck')
    dg = bpy.context.evaluated_depsgraph_get(); pts = []
    for o in ch.meshes:
        e = o.evaluated_get(dg); me = e.to_mesh(); mw = e.matrix_world
        for v in me.vertices:
            p = mw @ v.co
            if p.z > neck.z + 0.02: pts.append(p.copy())
        e.to_mesh_clear()
    return neck, pts


def plastic_bag(ch, col):
    """thin clear carrier bag pulled over the whole head, bunched at the neck,
    two handles hanging; parented to the head bone. Returns the object."""
    neck, pts = head_points(ch)
    P = np.array([p[:] for p in pts]); c = (P.min(0) + P.max(0)) / 2
    head = bone_head(ch.arm, 'Head')
    me = bpy.data.meshes.new('bag'); bm = bmesh.new()
    seg, rows = 40, 26
    rng = random.Random(4)
    top = P[:, 2].max() + 0.035; bot = neck.z - 0.035
    rings = []
    for j in range(rows + 1):
        t = j / rows                                   # 0 = top (bag bottom), 1 = neck opening
        z = top - (top - bot) * t
        ring = []
        for i in range(seg):
            a = 2 * math.pi * i / seg
            d = np.array([math.cos(a), math.sin(a)])
            # head radius at this height along this direction (+ air gap)
            sel = P[np.abs(P[:, 2] - z) < 0.025]
            if len(sel):
                q = (sel[:, :2] - c[:2]) @ d
                rr = max(q.max(), 0.02) + 0.03
            else:
                rr = 0.05
            if t < 0.12: rr = max(rr, 0.03) * (0.5 + 4 * t)
            if t > 0.80: rr = rr * (1 - (t - 0.8) * 1.6) + 0.012
            rr = max(rr, 0.045 if t > 0.1 else rr)
            ring.append(bm.verts.new((c[0] + d[0] * rr, c[1] + d[1] * rr, z)))
        rings.append(ring)
    cap = bm.verts.new((c[0], c[1], top + 0.012))
    for i in range(seg):
        bm.faces.new((cap, rings[0][(i + 1) % seg], rings[0][i]))
    for a, b in zip(rings, rings[1:]):
        for i in range(seg):
            bm.faces.new((a[i], a[(i + 1) % seg], b[(i + 1) % seg], b[i]))
    # frilly opening below the gather
    last = rings[-1]; prev = last
    for k in range(3):
        nr = []
        for i, v in enumerate(prev):
            dv = Vector((v.co.x - c[0], v.co.y - c[1], 0)).normalized()
            nr.append(bm.verts.new(v.co + dv * (0.012 + 0.01 * k) + Vector((0, 0, -0.022))))
        for i in range(seg):
            bm.faces.new((prev[i], prev[(i + 1) % seg], nr[(i + 1) % seg], nr[i]))
        prev = nr
    bm.normal_update(); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    o = new_obj('PlasticBag', me, col)
    # wrinkles: two noise displacements (big folds + fine crinkles)
    for nm, size, st in (('folds', 0.06, 0.010), ('crinkle', 0.012, 0.0035)):
        tx = bpy.data.textures.new('bag_' + nm, 'CLOUDS'); tx.noise_scale = size; tx.noise_depth = 2
        d = o.modifiers.new(nm, 'DISPLACE'); d.texture = tx; d.strength = st; d.mid_level = 0.5; d.texture_coords = 'OBJECT'
        emp = bpy.data.objects.new('bagtex_' + nm, None); col.objects.link(emp); emp.location = c
        d.texture_coords_object = emp; o['tex_' + nm] = emp.name
        parent_keep(emp, ch.arm, bone_name(ch.arm, 'Head'))
    sub = o.modifiers.new('sub', 'SUBSURF'); sub.levels = 1; sub.render_levels = 1
    sol = o.modifiers.new('thick', 'SOLIDIFY'); sol.thickness = 0.0008
    # handles: two flat loops hanging from the opening on the left & right
    for side in (-1, 1):
        h = handle_loop(Vector((c[0] + side * 0.085, c[1] + 0.0, bot - 0.02)), side, col)
        h.data.materials.append(bag_material())
        parent_keep(h, ch.arm, bone_name(ch.arm, 'Neck'))
    o.data.materials.append(bag_material())
    # pivot at the head centre (so breathing scale swells the bag in place)
    me.transform(Matrix.Translation(-Vector(c))); o.location = Vector(c)
    parent_keep(o, ch.arm, bone_name(ch.arm, 'Head'))
    return o


def handle_loop(base, side, col):
    me = bpy.data.meshes.new('handle'); bm = bmesh.new()
    n = 24; pts = []
    for i in range(n + 1):
        a = math.pi * i / n
        pts.append(base + Vector((side * 0.035 * math.sin(a), 0.06 * math.cos(a) - 0.0, -0.09 * math.sin(a))))
    prev = None
    for p in pts:
        a = bm.verts.new(p + Vector((0, 0, 0.009))); b = bm.verts.new(p - Vector((0, 0, 0.009)))
        if prev: bm.faces.new((prev[0], prev[1], b, a))
        prev = (a, b)
    bm.to_mesh(me); bm.free()
    o = new_obj('BagHandle', me, col)
    o.modifiers.new('thick', 'SOLIDIFY').thickness = 0.0008
    return o


def bag_material():
    m = bpy.data.materials.get('ClearBag')
    if m: return m
    m = bpy.data.materials.new('ClearBag'); m.use_nodes = True; nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value = (0.97, 0.98, 1.0, 1)
    gl = nt.nodes.new('ShaderNodeBsdfPrincipled'); gl.inputs['Base Color'].default_value = (0.92, 0.95, 1.0, 1)
    gl.inputs['Roughness'].default_value = 0.18; gl.inputs['Specular IOR Level'].default_value = 0.9
    lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = 0.15
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = 0.02; mr.inputs['To Max'].default_value = 0.40
    nt.links.new(lw.outputs['Facing'], mr.inputs['Value'])
    mx = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(mr.outputs[0], mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(gl.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs[0])
    m.surface_render_method = 'BLENDED'; m.use_backface_culling = False
    m['is_bag'] = 1
    return m


def scarf(ch, col):
    """knitted scarf wrapped over nose & mouth (eyes showing), tail hanging down the chest"""
    neck, pts = head_points(ch)
    P = np.array([p[:] for p in pts]); c = (P.min(0) + P.max(0)) / 2
    head = bone_head(ch.arm, 'Head')
    me = bpy.data.meshes.new('scarf'); bm = bmesh.new()
    seg = 48; zs = np.linspace(neck.z - 0.03, c[2] - 0.005, 9)   # from neck up to just under the eyes
    rings = []
    for z in zs:
        ring = []
        sel = P[np.abs(P[:, 2] - z) < 0.02]
        for i in range(seg):
            a = 2 * math.pi * i / seg; d = np.array([math.cos(a), math.sin(a)])
            rr = (max(((sel[:, :2] - c[:2]) @ d).max(), 0.05) if len(sel) else 0.06) + 0.009
            ring.append(bm.verts.new((c[0] + d[0] * rr, c[1] + d[1] * rr, z)))
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        for i in range(seg):
            bm.faces.new((a[i], a[(i + 1) % seg], b[(i + 1) % seg], b[i]))
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    o = new_obj('Scarf', me, col)
    o.modifiers.new('thick', 'SOLIDIFY').thickness = 0.007
    sm = o.modifiers.new('smooth', 'SMOOTH'); sm.iterations = 6; sm.factor = 0.5
    o.modifiers.new('sub', 'SUBSURF').levels = 1
    o.data.materials.append(knit_material())
    parent_keep(o, ch.arm, bone_name(ch.arm, 'Head'))
    return o


def knit_material():
    m = bpy.data.materials.get('Knit')
    if m: return m
    m = bpy.data.materials.new('Knit'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    w = nt.nodes.new('ShaderNodeTexWave'); w.inputs['Scale'].default_value = 60; w.bands_direction = 'Z'
    w.inputs['Distortion'].default_value = 3
    ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].color = (0.10, 0.02, 0.025, 1); ramp.color_ramp.elements[1].color = (0.22, 0.04, 0.04, 1)
    nt.links.new(w.outputs['Fac'], ramp.inputs[0]); nt.links.new(ramp.outputs[0], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.95
    bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.4
    nt.links.new(w.outputs['Fac'], bump.inputs['Height']); nt.links.new(bump.outputs[0], b.inputs['Normal'])
    return m


def police_cap(ch, col):
    # fit to the skull + hair only (never the coat's collar)
    keep = [o for o in ch.meshes if any(s.material and any(k in s.material.name for k in ('Skin', 'Hair')) for s in o.material_slots)]
    saved = ch.meshes; ch.meshes = keep
    neck, pts = head_points(ch); ch.meshes = saved
    hz = bone_head(ch.arm, 'Head').z + 0.04
    pts = [p for p in pts if p.z > hz]
    P = np.array([p[:] for p in pts]); c = (P.min(0) + P.max(0)) / 2; top = P[:, 2].max()
    r = (P[:, 0].max() - P[:, 0].min()) / 2 + 0.008
    navy = mat('CapNavy', (0.03, 0.04, 0.08), 0.6); blk = mat('CapPeak', (0.01, 0.01, 0.01), 0.25)
    o = lathe('PoliceCap', [(r, 0), (r + 0.004, 0.045), (r + 0.022, 0.07), (r + 0.016, 0.08), (0.0, 0.085)], navy, col, loc=(c[0], c[1] + 0.005, top - 0.06))
    o.modifiers.new('thick', 'SOLIDIFY').thickness = 0.004
    band = lathe('CapBand', [(r + 0.002, 0.0), (r + 0.006, 0.0), (r + 0.006, 0.03), (r + 0.002, 0.03)], mat('CapBand', (0.85, 0.85, 0.85), 0.5), col, loc=o.location)
    peak = cube('CapPeak', (c[0], c[1] - r - 0.02, top - 0.07), (0.15, 0.06, 0.006), blk, col, bev=0.003, rot=(math.radians(-18), 0, 0))
    for x in (o, band, peak): parent_keep(x, ch.arm, bone_name(ch.arm, 'Head'))
    return o


def till(loc, rotz, col):
    """cash register: body, sloped keypad, customer display, drawer (slides out)"""
    g = mat('TillBody', (0.08, 0.08, 0.09), 0.45); k = mat('TillKeys', (0.75, 0.76, 0.78), 0.4)
    scr = mat('TillScreen', (0.02, 0.05, 0.03), 0.2, emit=(0.15, 0.6, 0.35), estr=1.5)
    root = bpy.data.objects.new('Till', None); col.objects.link(root); root.location = loc; root.rotation_euler = (0, 0, rotz)
    parts = [cube('TillBase', (0, 0, 0.05), (0.42, 0.40, 0.10), g, col, 0.008),
             cube('TillTop', (0, 0.03, 0.13), (0.38, 0.28, 0.07), g, col, 0.01, rot=(math.radians(-12), 0, 0)),
             cube('TillPole', (0, 0.17, 0.22), (0.03, 0.03, 0.18), g, col, 0.004),
             cube('TillDisplay', (0, 0.17, 0.33), (0.20, 0.03, 0.08), g, col, 0.006),
             cube('TillDispGlow', (0, 0.153, 0.33), (0.17, 0.004, 0.055), scr, col, 0)]
    for i in range(4):
        for j in range(4):
            parts.append(cube(f'TillKey{i}{j}', (-0.09 + i * 0.045, -0.06 + j * 0.035 + 0.03, 0.172 + j * 0.0075), (0.034, 0.026, 0.012), k, col, 0.003, rot=(math.radians(-12), 0, 0)))
    drawer = cube('TillDrawer', (0, -0.01, 0.035), (0.40, 0.40, 0.065), mat('TillDrawer', (0.12, 0.12, 0.13), 0.4), col, 0.006)
    for p in parts + [drawer]: p.parent = root
    return root, drawer


def bottle(name, loc, col, color=(0.15, 0.35, 0.12), h=0.26):
    gm = mat(name + 'Glass', color, 0.08); gm.node_tree.nodes['Principled BSDF'].inputs['Transmission Weight'].default_value = 0.7
    prof = [(0.0, 0), (0.034, 0.0), (0.036, 0.01), (0.036, h * 0.6), (0.03, h * 0.7), (0.014, h * 0.82), (0.013, h * 0.97), (0.015, h), (0.0, h)]
    o = lathe(name, prof, gm, col, seg=24, loc=loc)
    lab = lathe(name + 'Label', [(0.0365, h * 0.22), (0.0365, h * 0.48)], mat(name + 'Lab', (0.85, 0.80, 0.62), 0.6), col, seg=24, loc=loc)
    lab.parent = o; lab.location = (0, 0, 0)
    return o


def cctv_camera(loc, rotz, col, tilt=-25):
    w = mat('CCTVWhite', (0.85, 0.86, 0.86), 0.4); b = mat('CCTVBlack', (0.02, 0.02, 0.02), 0.2)
    root = bpy.data.objects.new('CCTV', None); col.objects.link(root); root.location = loc; root.rotation_euler = (0, 0, rotz)
    mount = cube('CCTVMount', (0, 0.06, 0), (0.07, 0.02, 0.10), w, col, 0.004)
    arm_ = cube('CCTVArm', (0, 0.0, 0.0), (0.025, 0.12, 0.025), w, col, 0.004)
    body = cube('CCTVBody', (0, -0.11, -0.03), (0.09, 0.22, 0.09), w, col, 0.015, rot=(math.radians(tilt), 0, 0))
    lens = lathe('CCTVLens', [(0.0, 0), (0.03, 0), (0.03, 0.02), (0.0, 0.02)], b, col, 24)
    lens.rotation_euler = (math.radians(90 + tilt), 0, 0); lens.location = (0, -0.22, -0.03 + 0.11 * math.sin(math.radians(tilt)))
    led = lathe('CCTVLed', [(0, 0), (0.006, 0), (0.006, 0.004), (0, 0.004)], mat('CCTVLed', (1, 0, 0), 0.3, emit=(1, 0.05, 0.02), estr=6), col, 12)
    led.rotation_euler = lens.rotation_euler; led.location = (0.035, -0.215, 0.0)
    for p in (mount, arm_, body, lens, led): p.parent = root
    return root


def monitor(loc, rotz, col, screen_image=None):
    b = mat('MonBlack', (0.02, 0.02, 0.025), 0.35)
    root = bpy.data.objects.new('Monitor', None); col.objects.link(root); root.location = loc; root.rotation_euler = (0, 0, rotz)
    frame = cube('MonFrame', (0, 0, 0.30), (0.62, 0.05, 0.40), b, col, 0.01)
    stand = cube('MonStand', (0, 0.03, 0.08), (0.06, 0.04, 0.16), b, col, 0.005)
    foot = cube('MonFoot', (0, 0.03, 0.006), (0.26, 0.18, 0.012), b, col, 0.004)
    me = bpy.data.meshes.new('MonScreen'); bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5); bm.to_mesh(me); bm.free()
    scr = new_obj('MonScreen', me, col); scr.scale = (0.56, 0.34, 1); scr.rotation_euler = (math.radians(90), 0, 0); scr.location = (0, -0.0262, 0.30)
    sm = bpy.data.materials.new('MonScreen'); sm.use_nodes = True; nt = sm.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission'); em.inputs[1].default_value = 1.6
    if screen_image:
        im = nt.nodes.new('ShaderNodeTexImage'); im.image = bpy.data.images.load(screen_image); im.extension = 'CLIP'
        nt.links.new(im.outputs[0], em.inputs[0])
    else:
        em.inputs[0].default_value = (0.3, 0.4, 0.5, 1)
    nt.links.new(em.outputs[0], out.inputs[0]); scr.data.materials.append(sm)
    me.uv_layers.new()
    for p in (frame, stand, foot, scr): p.parent = root
    root['screen'] = scr.name
    return root


def handcuffs(loc, col):
    st = mat('Steel', (0.75, 0.76, 0.78), 0.22, 1.0)
    root = bpy.data.objects.new('Cuffs', None); col.objects.link(root); root.location = loc
    for s in (-1, 1):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.042, minor_radius=0.007, location=(s * 0.06, 0, 0.007))
        t = bpy.context.object; t.name = 'Cuff'; link(t, col); t.data.materials.append(st); t.parent = root
    for i in range(3):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.008, minor_radius=0.0025, location=(-0.012 + i * 0.012, 0, 0.004), rotation=(0, math.radians(90 * (i % 2)), 0))
        t = bpy.context.object; t.name = 'CuffChain'; link(t, col); t.data.materials.append(st); t.parent = root
    return root


def brain_dome(loc, col):
    """cartoon brain (wrinkly pink lobes) on a stand under a glass bell dome"""
    root = bpy.data.objects.new('BrainDome', None); col.objects.link(root); root.location = loc
    pink = mat('Brain', (0.85, 0.45, 0.50), 0.45)
    tx = bpy.data.textures.new('brainfold', 'MARBLE'); tx.noise_scale = 0.035; tx.turbulence = 9; tx.marble_type = 'SHARPER'; tx.noise_depth = 3
    halves = []
    for sx in (-1, 1):       # two hemispheres with a deep groove between them
        bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=0.1, location=(sx * 0.047, 0, 0.145))
        br = bpy.context.object; br.name = 'Brain'; link(br, col); br.scale = (0.46, 1.12, 0.72); br.data.materials.append(pink)
        for p in br.data.polygons: p.use_smooth = True
        br.modifiers.new('sub', 'SUBSURF').levels = 2
        d = br.modifiers.new('folds', 'DISPLACE'); d.texture = tx; d.strength = 0.018; d.mid_level = 0.6
        halves.append(br)
    br = halves[0]
    groove = halves[1]
    stand = lathe('DomeBase', [(0, 0), (0.16, 0), (0.17, 0.01), (0.17, 0.04), (0.15, 0.05), (0, 0.05)], mat('DomeBase', (0.25, 0.15, 0.08), 0.35), col, 48)
    glass = mat('DomeGlass', (0.95, 0.97, 1.0), 0.03); gb = glass.node_tree.nodes['Principled BSDF']
    gb.inputs['Transmission Weight'].default_value = 1.0; gb.inputs['Alpha'].default_value = 0.25; glass.surface_render_method = 'BLENDED'
    prof = [(0.145, 0.05)] + [(0.145 * math.cos(a), 0.05 + 0.22 + 0.145 * math.sin(a)) for a in np.linspace(0, math.pi / 2, 12)]
    prof = [(0.145, 0.05), (0.145, 0.27)] + prof[2:]
    dome = lathe('Dome', prof, glass, col, 48)
    knob = lathe('DomeKnob', [(0, 0), (0.02, 0), (0.025, 0.02), (0, 0.035)], mat('Knob', (0.6, 0.5, 0.2), 0.3, 1.0), col, 24, loc=(0, 0, 0.415))
    for p in (br, groove, stand, dome, knob): p.parent = root
    return root


def magnifier(col):
    h = mat('MagHandle', (0.12, 0.07, 0.04), 0.4); r = mat('MagRim', (0.7, 0.55, 0.2), 0.3, 1.0)
    root = bpy.data.objects.new('Magnifier', None); col.objects.link(root)
    hd = lathe('MagHandle', [(0, 0), (0.012, 0), (0.014, 0.05), (0.012, 0.11), (0.008, 0.12), (0, 0.12)], h, col, 16)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.05, minor_radius=0.005, location=(0, 0, 0.175), rotation=(math.radians(90), 0, 0))
    rim = bpy.context.object; rim.name = 'MagRim'; link(rim, col); rim.data.materials.append(r)
    lens = lathe('MagLens', [(0, -0.003), (0.05, -0.001), (0.05, 0.001), (0, 0.003)], mat('MagLens', (0.9, 0.95, 1.0), 0.02, alpha=0.25), col, 32)
    lens.rotation_euler = (math.radians(90), 0, 0); lens.location = (0, 0, 0.175)
    for p in (hd, rim, lens): p.parent = root
    return root


# ----------------------------------------------------------------- sets
GS = 0.82          # the station model is ~20% oversize (counter 1.23 m, door 2.5 m): scale to real size


def _flat_tex_image(name, w, h, fn):
    im = bpy.data.images.new(name, w, h)
    px = np.zeros((h, w, 4), np.float32); fn(px); im.pixels = px.ravel()
    im.pack(); return im


def load_gas(col):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=GAS)
    new = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new('GasStation', None); col.objects.link(root); root.scale = (GS, GS, GS)
    for o in new:
        link(o, col)
        if o.type in ('CAMERA', 'LIGHT'):
            bpy.data.objects.remove(o); continue
        if o.parent is None: o.parent = root
    new = [o for o in new if o.name in bpy.data.objects]
    # no real-brand look-alikes and no readable text: hide the logo, blank the signs
    for o in new:
        if o.name.startswith('6twelve_Logo') or o.name.startswith('Toilets_Sing') or o.name.startswith('Background'):
            o.hide_render = True; o.hide_viewport = True
    def stripe(px):        # generic canopy fascia: dark blue with one thin white line
        px[:] = (0.03, 0.08, 0.20, 1); h = px.shape[0]; px[int(h * 0.45):int(h * 0.55)] = (0.85, 0.87, 0.9, 1)
    def pylon(px):
        px[:] = (0.06, 0.06, 0.07, 1)
    for m in bpy.data.materials:
        if not m.use_nodes: continue
        for n in m.node_tree.nodes:
            if n.type == 'TEX_IMAGE' and n.image:
                nm = n.image.name.lower()
                if nm.startswith('sign'):
                    n.image = _flat_tex_image('GenericFascia', 64, 64, stripe)
                elif nm.startswith('6twelve_sign'):
                    n.image = _flat_tex_image('GenericPylon', 16, 16, pylon)
        # night: wet, darker ground
        if any(k in m.name for k in ('Asphalt', 'Road', 'Ground', 'Sidewalk', 'Concrete')):
            b = [n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED']
            if b:
                b = b[0]; nt = m.node_tree
                for l in list(b.inputs['Roughness'].links): nt.links.remove(l)
                nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 0.35; nz.inputs['Detail'].default_value = 4
                mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.45; mr.inputs['From Max'].default_value = 0.6
                mr.inputs['To Min'].default_value = 0.06; mr.inputs['To Max'].default_value = 0.45
                nt.links.new(nz.outputs['Fac'], mr.inputs['Value']); nt.links.new(mr.outputs[0], b.inputs['Roughness'])
                for l in list(b.inputs['Metallic'].links): nt.links.remove(l)
                b.inputs['Metallic'].default_value = 0.0
    # the pylon's lit panel: plain white glow (no text)
    for o in new:
        if o.name.startswith('6twelve_Sign'):
            for s in o.material_slots:
                s.material = mat('PylonPanel', (0.9, 0.92, 0.95), 0.3, emit=(0.75, 0.85, 1.0), estr=2.5)
    bpy.context.view_layer.update()
    return root, new


def W(x, y, z=0.0):
    """station-model coordinates (as in the FBX) -> world"""
    return Vector((x * GS, y * GS, z * GS))


def gas_lights(col, warm=(1.0, 0.78, 0.5)):
    L = []
    def area(name, loc, size, e, color, rot=(0, 0, 0)):
        d = bpy.data.lights.new(name, 'AREA'); d.size = size; d.energy = e; d.color = color
        o = bpy.data.objects.new(name, d); col.objects.link(o); o.location = loc; o.rotation_euler = rot; L.append(o); return o
    # canopy lights (12 panels under the canopy roof)
    for x in (1.97, -3.64, 9.72, 14.98):
        for y in (2.03, -4.0, -9.64):
            area('Canopy', W(x, y, 6.45), 1.6, 900, (1.0, 0.93, 0.80))
    # shop ceiling lights
    for x in (1.3, 3.76, 6.27, 9.48):
        for y in (17.36, 21.62):
            area('Shop', W(x, y, 3.95), 1.3, 260, warm)
    for x in (2.05, 4.73, 7.83):
        area('Shop', W(x, 26.6, 3.95), 1.3, 220, warm)
    # glow spilling out of the shop windows onto the forecourt
    area('Spill', W(5.0, 12.4, 2.2), 6.0, 900, warm, rot=(math.radians(80), 0, 0))
    # moon: cool blue key from high behind
    s = bpy.data.lights.new('Moon', 'SUN'); s.energy = 0.35; s.color = (0.55, 0.68, 1.0); s.angle = math.radians(1.5)
    o = bpy.data.objects.new('Moon', s); col.objects.link(o); o.rotation_euler = (math.radians(55), 0, math.radians(150)); L.append(o)
    return L


def night_world(strength=0.5):
    sc = bpy.context.scene
    w = bpy.data.worlds.get('Night') or bpy.data.worlds.new('Night'); sc.world = w; w.use_nodes = True
    nt = w.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputWorld'); bg = nt.nodes.new('ShaderNodeBackground')
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.0; ramp.color_ramp.elements[0].color = (0.035, 0.05, 0.10, 1)
    ramp.color_ramp.elements[1].position = 0.5; ramp.color_ramp.elements[1].color = (0.006, 0.012, 0.035, 1)
    nt.links.new(tc.outputs['Generated'], sep.inputs[0]); nt.links.new(sep.outputs['Z'], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = strength
    nt.links.new(bg.outputs[0], out.inputs[0])
    return w


def load_jail(col, at=(40, 0, 0)):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=JAIL)
    new = [o for o in bpy.data.objects if o not in before]
    for o in new: link(o, col)
    bpy.context.view_layer.update()
    meshes = [o for o in new if o.type == 'MESH']
    lo, hi = su.mesh_bounds(meshes)
    top = [o for o in new if o.parent is None]
    root = bpy.data.objects.new('Jail', None); col.objects.link(root)
    for o in top: o.parent = root
    c = (lo + hi) / 2
    root.location = Vector((at[0] - c[0], at[1] - c[1], at[2] - lo[2]))
    bpy.context.view_layer.update()
    return root, new, (Vector(lo) + root.location, Vector(hi) + root.location)


def tilt_head(ch, deg, f0, f1, ease=8):
    """layer a head/neck pitch (+ = chin down) between scene frames f0..f1 (eased in/out),
    e.g. to put the eyes on what the character is looking at"""
    res = ch.res; T = res.T; M = res.M.copy()
    P = mocap.target_fk(T, M, res.hips)
    n = len(M); fr = np.arange(n) + res.frames[0]
    w = np.clip(np.minimum((fr - f0) / ease, (f1 - fr) / ease), 0, 1)
    w = w * w * (3 - 2 * w)
    for bone, share in (('Neck', 0.4), ('Head', 0.6)):
        ib = T.j(bone)
        if ib is None: continue
        side = P[:, T.map['LeftUpLeg']] - P[:, T.map['RightUpLeg']]
        R = mocap.rot_axis(side, np.radians(deg * share) * w)
        desc = {ib}
        for i in T.order:
            if T.parent[i] in desc: desc.add(i)
        for i in desc:
            M[:, i] = R @ M[:, i]
    res.M = M
    mocap.write_action(T, M, res.hips, res.frames[0], res.action.name)


def turn_head(ch, deg, f0, f1, ease=8):
    """layer a head turn (+ = to the character's left) between frames f0..f1, eased;
    the neck takes 40%, the head 60% (stay inside the 80 deg limit)"""
    res = ch.res; T = res.T; M = res.M.copy()
    n = len(M); fr = np.arange(n) + res.frames[0]
    w = np.clip(np.minimum((fr - f0) / ease, (f1 - fr) / ease), 0, 1); w = w * w * (3 - 2 * w)
    for bone, share in (('Neck', 0.4), ('Head', 0.6)):
        ib = T.j(bone)
        if ib is None: continue
        R = mocap.rot_axis(np.array([0, 0, 1.0]), np.radians(deg * share) * w)
        desc = {ib}
        for i in T.order:
            if T.parent[i] in desc: desc.add(i)
        for i in desc:
            M[:, i] = R @ M[:, i]
    res.M = M
    mocap.write_action(T, M, res.hips, res.frames[0], res.action.name)


def _head_frame(arm):
    g = lambda k: bone_head(arm, k)
    top = arm.matrix_world @ arm.pose.bones[bone_name(arm, 'HeadTop')].head
    neck = g('Neck')
    side = (g('LeftShoulder') - g('RightShoulder')); side.z = 0; side.normalize()
    fwd = side.cross(Vector((0, 0, 1))).normalized()
    return neck, (top - neck).normalized(), side, fwd


def head_angles(arm):
    """(sideways roll, pitch) of the neck+head in degrees; rest pose = (0, ~24)"""
    neck, up, side, fwd = _head_frame(arm)
    return math.degrees(math.asin(max(-1, min(1, up.dot(side))))), math.degrees(math.asin(max(-1, min(1, up.dot(fwd)))))


def level_head(ch, f0, f1, pitch=(14.0, 34.0)):
    """Keep the head STRAIGHT on every frame f0..f1: remove all sideways tilt (roll = 0)
    and keep the nod inside `pitch` (degrees, rest pose = 24: ~10 deg up/down).
    The retargeted CMU clips tilt this rig's neck sideways (up to 60 deg); this
    corrects the Neck bone in Blender per frame and keys it."""
    arm = ch.arm; sc = bpy.context.scene
    pb = arm.pose.bones[bone_name(arm, 'Neck')]
    pb.rotation_mode = 'QUATERNION'
    imw = arm.matrix_world.inverted()
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        neck, up, side, fwd = _head_frame(arm)
        p = math.degrees(math.asin(max(-1, min(1, up.dot(fwd)))))
        p = min(max(p, pitch[0]), pitch[1])
        tgt = Vector((0, 0, 1)) * math.cos(math.radians(p)) + fwd * math.sin(math.radians(p))
        q = up.rotation_difference(tgt)
        Mn = arm.matrix_world @ pb.matrix
        R = Matrix.Translation(neck) @ q.to_matrix().to_4x4() @ Matrix.Translation(-neck)
        pb.matrix = imw @ (R @ Mn)
        pb.keyframe_insert('rotation_quaternion', frame=f, group=pb.name)


def remove_hood(ch):
    """delete the hood bunched behind the neck from the outfit top (rest-pose test)"""
    arm = ch.arm
    nb = arm.data.bones[bone_name(arm, 'Neck')]
    neck = arm.matrix_world @ nb.head_local
    for o in ch.meshes:
        if not any(s.material and 'Top' in s.material.name for s in o.material_slots):
            continue
        bm = bmesh.new(); bm.from_mesh(o.data)
        mw = o.matrix_world
        kill = [v for v in bm.verts if (lambda p: p.z > neck.z - 0.07 and p.y > neck.y - 0.005)(mw @ v.co)]
        bmesh.ops.delete(bm, geom=kill, context='VERTS'); bm.to_mesh(o.data); bm.free()
        return len(kill)
