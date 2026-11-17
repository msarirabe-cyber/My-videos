"""Characters of the Adar Short.

Boy 1 (older, BLUE): taller (1.66 m), slimmer face, short dark curly hair (new mesh), no glasses (review),
light olive skin (review: not dark), navy kippah.
Boy 2 (younger, ORANGE): shorter (1.60 m), stockier build, rounder face, light ginger-brown straight hair
with a side part (the model's hair, recoloured, part line added), freckles, lighter skin, black velvet kippah.
Both are the "3D Character Young Boy" model (no second free rigged teen model was reachable from here);
they differ in hair, face shape, height, build, skin, accessories and clothes.
Babies: "Baby" (CC base rig), swaddled in a bassinet. Boy 1's baby: darker skin, dark hair tufts, blue
blanket. Boy 2's baby: lighter skin, light ginger fuzz, rounder cheeks, orange blanket."""
import os, sys, math, random
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(REPO, 'shorts_common'))
import bpy, bmesh
from mathutils import Vector, Matrix, Quaternion, Euler
from mathutils.bvhtree import BVHTree
import kit, lib
from lib import mat

BABY = os.path.join(REPO, '.assets', 'baby', 'source', 'babyTpose.fbx')
BLUE = (0.03, 0.12, 0.5)
ORANGE = (0.9, 0.26, 0.02)

# ------------------------------------------------------------------ helpers
def tint(m, col, fac=1.0, add=None):
    """Multiply a material's base colour (image) by `col` (fac blends toward the original)."""
    nt = m.node_tree
    b = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]
    src = b.inputs['Base Color'].links[0].from_socket if b.inputs['Base Color'].links else None
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = fac
    if src is not None: nt.links.new(src, mx.inputs[6])
    else: mx.inputs[6].default_value = b.inputs['Base Color'].default_value
    mx.inputs[7].default_value = (*col, 1)
    out = mx.outputs[2]
    if add is not None:     # lighten: mix toward a colour
        m2 = nt.nodes.new('ShaderNodeMix'); m2.data_type = 'RGBA'; m2.blend_type = 'MIX'; m2.inputs[0].default_value = add[1]
        nt.links.new(out, m2.inputs[6]); m2.inputs[7].default_value = (*add[0], 1); out = m2.outputs[2]
    nt.links.new(out, b.inputs['Base Color'])
    return mx

def edit_rest(o, fn):
    """Move rest-pose vertices of mesh `o`: fn(world_co, index) -> world delta. Applied to every shape key."""
    M = o.matrix_world; Mi3 = M.to_3x3().inverted()
    me = o.data
    blocks = me.shape_keys.key_blocks if me.shape_keys else None
    basis = [M @ (blocks[0].data[i].co if blocks else v.co) for i, v in enumerate(me.vertices)]
    deltas = [Mi3 @ fn(p, i) for i, p in enumerate(basis)]
    for i, v in enumerate(me.vertices): v.co += deltas[i]
    if blocks:
        for kb in blocks:
            for i, d in enumerate(deltas): kb.data[i].co += d
    me.update()

def head_metrics(a):
    """World-space head landmarks in the rest pose (character faces -y)."""
    W = a.root.matrix_world
    eyes = [o for o in a.meshes if 'Eye' in o.name and 'Eyes' not in o.name]
    ez = sum((o.matrix_world @ Vector(sum((v.co for v in o.data.vertices), Vector()) / len(o.data.vertices))).z for o in eyes) / max(1, len(eyes))
    hj = W @ a.P('head'); nk = W @ a.P('neck')
    head = a.mesh_named('Wolf3D_Head')
    pts = [head.matrix_world @ v.co for v in head.data.vertices]
    top = max(p.z for p in pts)
    cx = sum(p.x for p in pts) / len(pts)
    front = min(p.y for p in pts)
    cy = sum(p.y for p in pts if p.z > ez) / max(1, len([p for p in pts if p.z > ez]))
    return dict(eye=ez, head=hj.z, neck=nk.z, top=top, cx=cx, cy=cy, front=front)

def face_shape(a, k_slim, cheek_round=0.0):
    """Narrow (k_slim<0) or widen (k_slim>0) the lower face (cheeks/jaw), fading to zero at the neck seam
    and above the eyes; cheek_round pushes the cheeks a little forward/out (rounder face)."""
    h = head_metrics(a)
    z0 = h['head'] - 0.015; z1 = h['eye'] + 0.01      # neck seam .. eye line
    def fn(p, i):
        if p.z < z0 or p.z > z1 + 0.04: return Vector()
        t = (p.z - z0) / (z1 + 0.04 - z0)
        w = math.sin(math.pi * min(1.0, t)) ** 1.2
        dx = (p.x - h['cx']) * k_slim * w
        d = Vector((dx, 0, 0))
        if cheek_round:
            side = abs(p.x - h['cx']); fr = max(0.0, (h['cy'] - p.y)) / 0.1
            cz = math.exp(-((p.z - (h['eye'] - 0.035)) / 0.03) ** 2)
            d += Vector((math.copysign(1, p.x - h['cx']) * cheek_round * cz * min(1, side / 0.05), -cheek_round * 0.6 * cz * min(1, side / 0.04) * min(1, fr), 0))
        return d
    for o in a.meshes:
        if any(k in o.name for k in ('Head', 'Teeth')): edit_rest(o, fn)

def build_width(a, k):
    """Stockier build: widen torso/hips/thighs in x and y using the skin weights (arms untouched)."""
    W = a.root.matrix_world
    names = {a.B('hips'): 1.0, a.B('spine'): 1.0, a.B('spine1'): 1.0, a.B('chest'): 0.9, a.B('neck'): 0.35,
             a.B('Lthigh'): 0.8, a.B('Rthigh'): 0.8, a.B('Lshin'): 0.45, a.B('Rshin'): 0.45}
    cx = (W @ a.P('hips')).x; cy = (W @ a.P('hips')).y
    sh = {s: W @ a.P(s + 'thigh') for s in 'LR'}
    for o in a.meshes:
        if not any(t in o.name for t in ('Body', 'Outfit_Top', 'Outfit_Bottom', 'Footwear')): continue
        gi = {g.index: g.name for g in o.vertex_groups}
        wts = []
        for v in o.data.vertices:
            w = sum(g.weight * names.get(gi.get(g.group), 0.0) for g in v.groups)
            tot = sum(g.weight for g in v.groups) or 1.0
            wts.append(w / tot)
        def fn(p, i):
            w = wts[i]
            if w <= 0: return Vector()
            if p.z < (W @ a.P('Lshin')).z:      # lower legs: about each leg's own axis
                s = 'L' if (p.x - cx) * (sh['L'].x - cx) > 0 else 'R'
                c = W @ a.P(s + 'shin'); return Vector(((p.x - c.x) * k * w, (p.y - c.y) * k * w, 0))
            if p.z < (W @ a.P('hips')).z - 0.06:  # thighs
                s = 'L' if (p.x - cx) * (sh['L'].x - cx) > 0 else 'R'
                c = W @ a.P(s + 'thigh')
                return Vector(((p.x - c.x) * k * w + (c.x - cx) * k * 0.5 * w, (p.y - c.y) * k * w, 0))
            return Vector(((p.x - cx) * k * w, (p.y - cy) * k * 0.8 * w, 0))
        edit_rest(o, fn)
    bpy.context.view_layer.update()

def round_glasses(a, name, col=(0.05, 0.04, 0.035)):
    """Round wire glasses on the nose bridge, parented to the head bone."""
    h = head_metrics(a)
    head = a.mesh_named('Wolf3D_Head')
    W = a.root.matrix_world
    eyes = sorted([o for o in a.meshes if 'Eye' in o.name and 'Eyes' not in o.name], key=lambda o: (o.matrix_world @ o.data.vertices[0].co).x)
    cs = [o.matrix_world @ (sum((v.co for v in o.data.vertices), Vector()) / len(o.data.vertices)) for o in eyes]
    # front surface in front of each eye
    bvh = BVHTree.FromPolygons([head.matrix_world @ v.co for v in head.data.vertices], [p.vertices[:] for p in head.data.polygons])
    m = mat(name + '_m', col, 0.3, metal=0.8)
    lens_m = mat(name + '_lens', (0.9, 0.95, 1.0), 0.02, alpha=0.08, spec=0.9)
    objs = []
    R = 0.024
    ys = []
    for c in cs:
        hit = bvh.ray_cast(c + Vector((0, -0.2, 0)), Vector((0, 1, 0)))
        ys.append((hit[0].y if hit[0] else c.y - 0.012) - 0.012)
    y = min(ys)
    for k, c in enumerate(cs):
        bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=0.0016, major_segments=40, minor_segments=8,
                                         location=(c.x, y, c.z), rotation=(math.pi / 2, 0, 0))
        t = bpy.context.active_object; t.name = f'{name}_rim{k}'; t.data.materials.append(m); objs.append(t)
        bpy.ops.mesh.primitive_cylinder_add(radius=R, depth=0.001, vertices=40, location=(c.x, y, c.z), rotation=(math.pi / 2, 0, 0))
        l = bpy.context.active_object; l.name = f'{name}_lens{k}'; l.data.materials.append(lens_m); objs.append(l)
    mid = (cs[0] + cs[1]) / 2
    # bridge: small arc over the nose
    bm = bmesh.new()
    pts = [Vector((cs[0].x + R * (1 if cs[0].x < cs[1].x else -1), y, cs[0].z + 0.004))]
    pts.append(Vector((mid.x, y - 0.003, mid.z + 0.011)))
    pts.append(Vector((cs[1].x - R * (1 if cs[0].x < cs[1].x else -1), y, cs[1].z + 0.004)))
    cu = bpy.data.curves.new(name + '_br', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.0014
    sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts): sp.points[i].co = (*p, 1)
    br = bpy.data.objects.new(name + '_bridge', cu); lib.link(br); br.data.materials.append(m); objs.append(br)
    # temples: from the outer rim back to above the ears, hugging the side of the head
    for k, c in enumerate(cs):
        sg = -1 if c.x < mid.x else 1
        start = Vector((c.x + sg * R, y + 0.001, c.z + 0.003))
        hit = bvh.ray_cast(Vector((c.x + sg * 0.2, y + 0.07, c.z + 0.004)), Vector((-sg, 0, 0)))
        sx = (hit[0].x + sg * 0.006) if hit[0] else c.x + sg * 0.04
        hit2 = bvh.ray_cast(Vector((c.x + sg * 0.2, y + 0.11, c.z - 0.004)), Vector((-sg, 0, 0)))
        ex = (hit2[0].x + sg * 0.005) if hit2[0] else sx
        cu = bpy.data.curves.new(f'{name}_t{k}', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.0014
        sp = cu.splines.new('POLY'); P = [start, Vector((sx, y + 0.012, c.z + 0.004)), Vector((sx, y + 0.07, c.z + 0.004)), Vector((ex, y + 0.11, c.z - 0.006))]
        sp.points.add(len(P) - 1)
        for i, p in enumerate(P): sp.points[i].co = (*p, 1)
        t = bpy.data.objects.new(f'{name}_temple{k}', cu); lib.link(t); t.data.materials.append(m); objs.append(t)
    for o in objs: kit.attach_to_head(a, o)
    return objs

def curly_hair(a, name, col=(0.025, 0.017, 0.012)):
    """Short tight curly hair: a shell over the scalp (from the head mesh), displaced by a curl texture,
    skinned to the head bone. Replaces the model's hair."""
    h = head_metrics(a)
    head = a.mesh_named('Wolf3D_Head')
    hair = a.mesh_named('Wolf3D_Hair')
    M = head.matrix_world
    bm = bmesh.new(); bm.from_mesh(head.data)
    if head.data.shape_keys:
        lay = bm.verts.layers.shape.get('Basis')
    bm.verts.ensure_lookup_table()
    hl_front = h['eye'] + 0.045          # hairline on the forehead
    ear_top = h['eye'] - 0.005
    def keep(v):
        p = M @ v.co
        dy = p.y - h['cy']; dx = abs(p.x - h['cx'])
        if p.z > hl_front + 0.01: return True
        if dy < -0.03:                   # forehead / face
            return p.z > hl_front - 0.012 * min(1.0, dx / 0.06) * 2.5 and dx > 0.0 or p.z > hl_front
        if dy < 0.02:                    # temples, above the ears
            return p.z > ear_top + 0.025
        return p.z > h['head'] - 0.005   # back of the head down to the nape
    kill = [v for v in bm.verts if not keep(v)]
    bmesh.ops.delete(bm, geom=kill, context='VERTS')
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0008)
    bm.normal_update()
    for v in bm.verts: v.co += v.normal * 0.0035
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); lib.link(o)
    o.matrix_world = head.matrix_world.copy()
    if me.shape_keys: o.shape_key_clear()
    # skin: copy the head's groups (vertex groups are copied with the mesh data) + armature modifier
    for g in head.vertex_groups: o.vertex_groups.new(name=g.name)
    o.parent = head.parent; o.matrix_world = head.matrix_world.copy()
    o.modifiers.new('sub', 'SUBSURF').levels = 2
    tx = bpy.data.textures.new(name + '_curl', 'VORONOI'); tx.noise_scale = 0.0055; tx.distance_metric = 'DISTANCE'
    d = o.modifiers.new('curl', 'DISPLACE'); d.texture = tx; d.strength = -0.006; d.mid_level = 0.75; d.texture_coords = 'LOCAL'
    md = o.modifiers.new('arm', 'ARMATURE'); md.object = a.arm
    m = bpy.data.materials.new(name + '_m'); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = 0.62
    try: b.inputs['Coat Weight'].default_value = 0.1
    except Exception: pass
    tc = nt.nodes.new('ShaderNodeTexCoord')
    vo = nt.nodes.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 420; vo.feature = 'F1'
    nt.links.new(tc.outputs['Generated'], vo.inputs['Vector'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.9; bp.inputs['Distance'].default_value = 0.004
    nt.links.new(vo.outputs['Distance'], bp.inputs['Height']); nt.links.new(bp.outputs[0], b.inputs['Normal'])
    hi = nt.nodes.new('ShaderNodeMath'); hi.operation = 'MULTIPLY'; hi.inputs[1].default_value = 0.25
    cr = nt.nodes.new('ShaderNodeMix'); cr.data_type = 'RGBA'; cr.inputs[6].default_value = (*col, 1)
    cr.inputs[7].default_value = (col[0] * 2.6, col[1] * 2.4, col[2] * 2.2, 1)
    nt.links.new(vo.outputs['Distance'], cr.inputs[0]); nt.links.new(cr.outputs[2], b.inputs['Base Color'])
    o.data.materials.append(m)
    o.name = a.name + '_Wolf3D_Hair'           # keep "Hair" so the kippah presses it
    if hair is not None:
        a.meshes.remove(hair); bpy.data.objects.remove(hair)
    a.meshes.append(o); a.objs.append(o)
    return o

def freckles(a, seed=3, n=120):
    """Paint freckles over the nose and cheeks into a copy of the face texture (rest pose UVs)."""
    from PIL import Image, ImageDraw
    import numpy as np
    head = a.mesh_named('Wolf3D_Head'); h = head_metrics(a)
    m = head.data.materials[0]
    tn = [n_ for n_ in m.node_tree.nodes if n_.type == 'TEX_IMAGE'][0]
    img = tn.image
    out = os.path.join(REPO, 'build', 'adar', f'face_freckles.png')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    W_, H_ = img.size
    px = np.array(img.pixels[:], dtype=np.float32).reshape(H_, W_, 4)
    im = Image.fromarray((np.flipud(px[..., :3]) * 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    uv = head.data.uv_layers.active.data
    rnd = random.Random(seed)
    M = head.matrix_world
    cand = []
    for p in head.data.polygons:
        c = M @ p.center
        if c.y > h['cy'] - 0.012: continue                        # front half of the face only
        dz = c.z - (h['eye'] - 0.03); dx = abs(c.x - h['cx'])
        if -0.026 < dz < 0.014 and 0.01 < dx < 0.062:
            cand.append(p)
    for _ in range(n):
        p = rnd.choice(cand)
        li = list(p.loop_indices)
        w = [rnd.random() for _ in li]; s = sum(w)
        u = sum(uv[l].uv.x * ww for l, ww in zip(li, w)) / s; vv = sum(uv[l].uv.y * ww for l, ww in zip(li, w)) / s
        x, y = u * im.width, (1 - vv) * im.height
        r = rnd.uniform(1.0, 1.7) * im.width / 512
        a_ = rnd.uniform(0.45, 0.75)
        base = im.getpixel((int(min(im.width - 1, max(0, x))), int(min(im.height - 1, max(0, y)))))
        col = tuple(int(b_ * (1 - a_) + t_ * a_) for b_, t_ in zip(base, (150, 80, 45)))
        d.ellipse((x - r, y - r, x + r, y + r), fill=col)
    im.save(out)
    m2 = m.copy(); head.data.materials[0] = m2
    t2 = [n_ for n_ in m2.node_tree.nodes if n_.type == 'TEX_IMAGE'][0]
    t2.image = bpy.data.images.load(out, check_existing=False)
    return m2

def flatten_hair(a, k=0.55, side_part=True):
    """Thin the model's voluminous hair toward the scalp (a flatter, straight cut) and press a side-part groove
    on the left of the crown."""
    head = a.mesh_named('Wolf3D_Head'); hair = a.mesh_named('Wolf3D_Hair')
    h = head_metrics(a)
    bvh = BVHTree.FromPolygons([head.matrix_world @ v.co for v in head.data.vertices], [p.vertices[:] for p in head.data.polygons])
    part_x = h['cx'] + 0.035
    def fn(p, i):
        loc, n, idx, d = bvh.find_nearest(p)
        if loc is None: return Vector()
        off = p - loc
        if off.dot(n) < 0: return Vector()
        q = loc + off * k
        # the side part: a shallow groove running front-to-back
        if side_part and p.z > h['eye'] + 0.04:
            g = math.exp(-((p.x - part_x) / 0.006) ** 2) * min(1.0, max(0.0, (p.z - h['eye'] - 0.04) / 0.03))
            q = q - n * 0.006 * g * min(1.0, off.length / 0.01)
        return q - p
    edit_rest(hair, fn)

def part_line(a, name):
    """A thin side-part line on Boy 2's straight hair (a darker parting stripe, follows the head bone)."""
    hair = a.mesh_named('Wolf3D_Hair'); h = head_metrics(a)
    m = hair.data.materials[0]
    return m

# ------------------------------------------------------------------ boys at 13
def make_boy(which, name=None):
    """which = 1 (older, blue) or 2 (younger, orange)."""
    name = name or f'boy{which}'
    height = 1.66 if which == 1 else 1.60
    a = lib.Actor(name, lib.BOY, 'w3d', height, drop=('Icosphere', 'Glasses'))
    bpy.context.view_layer.update()
    skin_cols = {1: ((1.0, 0.95, 0.9), ((1.0, 0.87, 0.74), 0.12)), 2: ((1.0, 0.93, 0.88), ((1.0, 0.86, 0.78), 0.12))}
    done = {}
    for o in a.meshes:
        for i, m in enumerate(o.data.materials):
            if m is None: continue
            if m.name not in done:
                mc = m.copy(); done[m.name] = mc
                if 'Outfit_Top' in m.name: lib.recolor_flat(mc, BLUE if which == 1 else ORANGE, 0.3, rough=0.75)
                elif 'Outfit_Bottom' in m.name: lib.recolor_flat(mc, (0.05, 0.05, 0.06) if which == 1 else (0.1, 0.08, 0.07), 0.4, rough=0.7)
                elif 'Footwear' in m.name: lib.recolor_flat(mc, (0.03, 0.03, 0.03), 0.3, rough=0.5)
                elif 'Skin' in m.name or 'Body' in m.name:
                    c, add = skin_cols[which]; tint(mc, c, 1.0, add)
                elif 'Hair' in m.name and which == 2:
                    lib.recolor_flat(mc, (0.42, 0.2, 0.08), 0.65, rough=0.55)
            o.data.materials[i] = done[m.name]
    if which == 1:
        face_shape(a, -0.085)
        curly_hair(a, name + '_curls')
        a.glasses = []                                   # no glasses (review)
    else:
        face_shape(a, 0.075, cheek_round=0.004)
        build_width(a, 0.075)
        flatten_hair(a)
        freckles(a)
    a.which = which
    bpy.context.view_layer.update()
    return a

def add_kippah(a):
    if a.which == 1:
        k = lib.kippah(a, col=(0.02, 0.04, 0.16), r=0.066)
        if k: k.data.materials[0] = mat('kippah_navy', (0.02, 0.045, 0.17), 0.75, spec=0.2)
    else:
        k = lib.kippah(a, col=(0.008, 0.008, 0.009), r=0.062)
        if k:
            vm = kit.fabric('kippah_velvet', (0.012, 0.012, 0.014), rough=1.0, sheen=0.35, noise=0.05, scale=400)
            b = vm.node_tree.nodes['Principled BSDF']
            try: b.inputs['Specular IOR Level'].default_value = 0.05; b.inputs['Sheen Roughness'].default_value = 0.3
            except Exception: pass
            k.data.materials[0] = vm
    a.kippah = k
    print('KIPPAH', a.name, 'ok' if k else 'FAILED', tuple(round(x, 3) for x in k.matrix_world.translation) if k else '', k.hide_render if k else '', tuple(round(x,3) for x in k.dimensions) if k else '')
    return k

def make_adult(name, kind, role, height):
    """Shul / family people: modest clothes."""
    if kind == 'man':
        a = lib.make_man(name, 'shul', height)
    elif kind == 'dave':
        a = lib.make_dave(name, 'shul', height)
    else:
        a = lib.Actor(name, kit.CATH, 'w3d', height)
        cols = {'mom1': (0.12, 0.2, 0.42), 'mom2': (0.45, 0.2, 0.18)}.get(role, (0.2, 0.25, 0.35))
        for o in a.meshes:
            for i, m in enumerate(o.data.materials):
                if m and 'Outfit_Top' in m.name:
                    mc = m.copy(); lib.recolor_flat(mc, cols, 0.45, rough=0.8); o.data.materials[i] = mc
    return a

# ------------------------------------------------------------------ babies
class Baby:
    pass

def make_baby(which, name=None, loc=Vector((0, 0, 0)), yaw=0.0):
    """Swaddled newborn lying on its back (head toward +x of its local frame before yaw), in its blanket.
    Returns Baby with .root (empty at the mattress centre), .head_world(), .objs, .blanket."""
    name = name or f'baby{which}'
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=BABY)
    objs = [o for o in bpy.data.objects if o not in before]
    arm = [o for o in objs if o.type == 'ARMATURE'][0]
    meshes = [o for o in objs if o.type == 'MESH']
    for o in objs: o.name = f'{name}_{o.name}'
    bpy.context.view_layer.update()
    # pose: arms down and slightly forward, folded on the chest (hidden inside the swaddle), legs together
    arm.data.pose_position = 'POSE'
    pb = arm.pose.bones
    def rot(bn, axis, ang):
        b = pb[bn]; b.rotation_mode = 'XYZ'
        e = list(b.rotation_euler); e['XYZ'.index(axis)] += ang; b.rotation_euler = e
    # find the axis that brings each upper arm down: try and measure
    def tip(bn):
        bpy.context.view_layer.update(); return arm.matrix_world @ pb[bn].tail
    for s in ('L', 'R'):
        bn = f'CC_Base_{s}_Upperarm'
        best = None
        for ax in 'XYZ':
            for sgn in (1, -1):
                pb[bn].rotation_euler = (0, 0, 0)
                rot(bn, ax, sgn * math.radians(70))
                z = tip(bn).z
                if best is None or z < best[0]: best = (z, ax, sgn)
        pb[bn].rotation_euler = (0, 0, 0); rot(bn, best[1], best[2] * math.radians(72))
        fb = f'CC_Base_{s}_Forearm'
        bestf = None
        for ax in 'XYZ':
            for sgn in (1, -1):
                pb[fb].rotation_euler = (0, 0, 0); rot(fb, ax, sgn * math.radians(80))
                # forearm should come forward (-y) toward the chest
                y = tip(fb).y
                if bestf is None or y < bestf[0]: bestf = (y, ax, sgn)
        pb[fb].rotation_euler = (0, 0, 0); rot(fb, bestf[1], bestf[2] * math.radians(95))
    bpy.context.view_layer.update()
    # normalise size: 0.52 m long; measure posed mesh
    dg = bpy.context.evaluated_depsgraph_get()
    body = [o for o in meshes if 'Body' in o.name][0]
    def pts_of(o):
        oe = o.evaluated_get(dg); me = oe.to_mesh(); P = [o.matrix_world @ v.co for v in me.vertices]; oe.to_mesh_clear(); return P
    P = pts_of(body)
    mn = Vector([min(p[i] for p in P) for i in range(3)]); mx = Vector([max(p[i] for p in P) for i in range(3)])
    s = 0.52 / (mx.z - mn.z)
    root = lib.empty(name + '_ROOT')
    # lie on the back: standing baby faces -y; rotate +90 deg about x so the face looks up (+z), head toward +y
    inner = lib.empty(name + '_INNER')
    fix = Matrix.Rotation(math.radians(-90), 4, 'X') @ Matrix.Scale(s, 4) @ Matrix.Translation(-Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, (mn.z + mx.z) / 2)))
    for o in objs:
        if o.parent is None: o.matrix_world = fix @ o.matrix_world; o.parent = inner
    inner.parent = root
    bpy.context.view_layer.update()
    # skin + face
    mb = body.data.materials[0].copy(); body.data.materials[0] = mb
    if which == 1: tint(mb, (1.0, 0.93, 0.86), 1.0, ((1.0, 0.86, 0.74), 0.08))
    else: tint(mb, (1.0, 0.95, 0.9), 1.0, ((1.0, 0.88, 0.8), 0.1))
    pb_ = [n_ for n_ in mb.node_tree.nodes if n_.type == 'BSDF_PRINCIPLED'][0]
    for inp, val in (('Roughness', 0.62), ('Specular IOR Level', 0.25), ('Coat Weight', 0.0)):
        try:
            for l in list(pb_.inputs[inp].links): mb.node_tree.links.remove(l)
            pb_.inputs[inp].default_value = val
        except Exception: pass
    try: pb_.inputs['Subsurface Weight'].default_value = 0.15
    except Exception: pass
    sk = body.data.shape_keys
    if sk:
        vals = {1: {'Mouth_Smile': 0.3, 'Eye_Blink': 1.0},
                2: {'Cheek_Blow_L': 0.5, 'Cheek_Blow_R': 0.5, 'Mouth_Smile': 0.45, 'Cheek_Raise_L': 0.35, 'Cheek_Raise_R': 0.35, 'Eye_Blink': 1.0}}[which]
        for k, v_ in vals.items():
            if k in sk.key_blocks: sk.key_blocks[k].value = v_
    for o in meshes:
        if 'Diaper' in o.name: o.hide_render = True; o.hide_viewport = True
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    P = pts_of(body)
    # local frame: lying along y (head at +y), face up (+z)
    head_y = max(p.y for p in P)
    hp_ = [p for p in P if p.y > head_y - 0.11]
    head_w = max(p.x for p in hp_) - min(p.x for p in hp_)
    hcz = (max(p.z for p in hp_) + min(p.z for p in hp_)) / 2
    hcx = (max(p.x for p in hp_) + min(p.x for p in hp_)) / 2
    # the neck: narrowest x-extent just below the head
    best = None
    for k in range(40):
        y = head_y - 0.09 - k * 0.002
        sl = [p.x for p in P if abs(p.y - y) < 0.002 and abs(p.z - hcz) < 0.06]
        if len(sl) > 4:
            w = max(sl) - min(sl)
            if best is None or w < best[0]: best = (w, y)
    neck_y = best[1] if best else head_y - 0.13
    # hide the body below the neck (the swaddle replaces it: nothing can poke through)
    me_ = body.data
    vg = body.vertex_groups.new(name='keep_head')
    oe_ = body.evaluated_get(bpy.context.evaluated_depsgraph_get()); em = oe_.to_mesh()
    keep = [i for i, v in enumerate(em.vertices) if (body.matrix_world @ v.co).y > neck_y - 0.035]
    oe_.to_mesh_clear()
    vg.add(keep, 1.0, 'REPLACE')
    mk = body.modifiers.new('mask', 'MASK'); mk.vertex_group = 'keep_head'
    cyc = Vector((hcx, 0, hcz - 0.012))
    hx = head_w * 0.78; hz = head_w * 0.62
    L0, L1 = neck_y - 0.36, neck_y + 0.012
    bm = bmesh.new()
    nu, nv = 40, 28
    rings = []
    for j in range(nv + 1):
        t = j / nv; y = L0 + (L1 - L0) * t
        # profile: rounded at the feet, full through the body, tucking in a bit at the shoulders
        prof = math.sqrt(max(0.0, 1 - ((1 - t) * 1.0) ** 6)) if t < 0.5 else 1.0 - 0.12 * max(0.0, (t - 0.82) / 0.18) ** 2
        prof = max(prof, 0.15)
        ring = []
        for i in range(nu):
            a_ = 2 * math.pi * i / nu
            x = cyc.x + hx * prof * math.cos(a_) * (1 + 0.04 * math.sin(3 * a_ + 5 * t))
            z = cyc.z + hz * prof * math.sin(a_) * (0.88 if math.sin(a_) < 0 else 1.0)
            ring.append(bm.verts.new((x, y, z)))
        rings.append(ring)
    for j in range(nv):
        for i in range(nu):
            i2 = (i + 1) % nu
            bm.faces.new((rings[j][i], rings[j][i2], rings[j + 1][i2], rings[j + 1][i]))
    bm.faces.new(list(reversed(rings[0])))
    me = bpy.data.meshes.new(name + '_blanket'); bm.to_mesh(me); bm.free()
    bl = bpy.data.objects.new(name + '_blanket', me); lib.link(bl)
    for p in me.polygons: p.use_smooth = True
    bcol = BLUE if which == 1 else ORANGE
    bmat = kit.fabric(name + '_blanket_m', bcol, rough=0.9, noise=0.1, scale=220)
    bl.data.materials.append(bmat)
    sub = bl.modifiers.new('sub', 'SUBSURF'); sub.levels = 1
    tx = bpy.data.textures.new(name + '_folds', 'CLOUDS'); tx.noise_scale = 0.05
    dp = bl.modifiers.new('folds', 'DISPLACE'); dp.texture = tx; dp.strength = 0.012; dp.mid_level = 0.5
    bl.modifiers.new('sol', 'SOLIDIFY').thickness = 0.006
    # the folded top edge (a soft roll across the chest, under the chin)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=12, radius=1.0)
    for v_ in bm.verts: v_.co = Vector((cyc.x + v_.co.x * (hx * 0.92), L1 - 0.03 + v_.co.y * 0.03, cyc.z + v_.co.z * hz * 0.98 + 0.004))
    me2 = bpy.data.meshes.new(name + '_fold'); bm.to_mesh(me2); bm.free()
    fo = bpy.data.objects.new(name + '_fold', me2); lib.link(fo); fo.data.materials.append(bmat)
    for p in me2.polygons: p.use_smooth = True
    for o in (bl, fo): o.parent = inner
    hair = baby_hair(name, which, body, inner, head_y, neck_y)
    b = Baby(); b.root = root; b.inner = inner; b.objs = objs + [bl, fo] + hair; b.body = body; b.blanket = bl; b.which = which
    b.meshes = [o for o in objs if o.type == 'MESH' and not o.hide_render] + [bl, fo] + [h_ for h_ in hair if h_.type == 'MESH']
    b.head_local = Vector((hcx, head_y - 0.06, hcz)); b.head_world = lambda: inner.matrix_world @ b.head_local
    b.head_y = head_y; b.neck_y = neck_y; b.z_bottom = min(min(p.z for p in hp_), cyc.z - hz * 0.88 - 0.004)
    root.location = loc; root.rotation_euler = (0, 0, yaw)
    bpy.context.view_layer.update()
    return b

def baby_hair(name, which, body, parent, head_y, neck_y):
    """Boy 1: dark little tufts (short curved strands) on the crown. Boy 2: light ginger fuzz (a thin fuzzy
    shell over the scalp)."""
    dg = bpy.context.evaluated_depsgraph_get()
    oe = body.evaluated_get(dg); me = oe.to_mesh()
    M = body.matrix_world
    verts = [(M @ v.co, (M.to_3x3() @ v.normal).normalized()) for v in me.vertices]
    oe.to_mesh_clear()
    hp = [(p, n) for p, n in verts if p.y > head_y - 0.12]
    cz = sum(p.z for p, _ in hp) / len(hp); cx = sum(p.x for p, _ in hp) / len(hp)
    face_up = max(p.z for p, _ in hp)
    hc = Vector((cx, head_y - 0.06, cz))
    def scalp(p, n):
        d = p - hc
        # scalp: crown + back + sides of the head; not the face (the face looks up, +z, and toward -y less)
        return (p.y > head_y - 0.05 and d.z > -0.03) or (p.y > head_y - 0.085 and -0.035 < d.z < -0.005 and abs(d.x) < 0.045)
    sc = [(p, n) for p, n in hp if scalp(p, n)]
    print('BABYHAIR', name, len(hp), len(sc))
    objs = []
    rnd = random.Random(7 + which)
    if True:
        if which == 1:
            m = kit.hair_mat(name + '_tuft_m', (0.02, 0.014, 0.01)); NS, L0_, L1_, R_, up_ = 900, 0.006, 0.012, 0.0006, 0.3
        else:
            m = kit.hair_mat(name + '_fuzzs_m', (0.72, 0.33, 0.09)); NS, L0_, L1_, R_, up_ = 2600, 0.004, 0.007, 0.00035, 0.4
        cu = bpy.data.curves.new(name + '_tufts', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = R_; cu.bevel_resolution = 1
        cu.use_fill_caps = True
        for _ in range(NS):
            p, n = rnd.choice(sc)
            if which == 2:      # thinner toward the hairline (soft edge)
                d = p - hc
                if d.z > -0.03 and rnd.random() > max(0.0, min(1.0, (p.y - (head_y - 0.05)) / 0.03)): continue
            t = (n.cross(Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))))).normalized()
            L = rnd.uniform(L0_, L1_)
            pts = [p - n * 0.001, p + n * L * up_ + t * L * 0.45, p + n * L * up_ + t * L * 0.95]
            sp = cu.splines.new('BEZIER'); sp.bezier_points.add(2)
            for k, q in enumerate(pts):
                bp = sp.bezier_points[k]; bp.co = q; bp.handle_left_type = bp.handle_right_type = 'AUTO'
                bp.radius = (1.0, 0.8, 0.3)[k]
        o = bpy.data.objects.new(name + '_tufts', cu); lib.link(o); o.data.materials.append(m); objs.append(o)
    if which == 2:
        bm = bmesh.new(); idx = {}
        me = body.data
        oe = body.evaluated_get(dg); me2 = oe.to_mesh()
        keep = set(i for i, v in enumerate(me2.vertices) if scalp(M @ v.co, None))
        vmap = {}
        for i in keep:
            v = me2.vertices[i]; vmap[i] = bm.verts.new(M @ v.co + (M.to_3x3() @ v.normal).normalized() * 0.0016)
        for p in me2.polygons:
            if all(i in keep for i in p.vertices):
                try: bm.faces.new([vmap[i] for i in p.vertices])
                except ValueError: pass
        oe.to_mesh_clear()
        m2 = bpy.data.meshes.new(name + '_fuzz'); bm.to_mesh(m2); bm.free()
        o = bpy.data.objects.new(name + '_fuzz', m2); lib.link(o)
        at = m2.attributes.new('fade', 'FLOAT', 'POINT')
        for i, v in enumerate(m2.vertices):
            d = v.co - hc
            f_ = 1.0
            if d.z > -0.03: f_ = max(0.0, min(1.0, (v.co.y - (head_y - 0.05)) / 0.03))
            at.data[i].value = f_
        for p in m2.polygons: p.use_smooth = True
        m = bpy.data.materials.new(name + '_fuzz_m'); m.use_nodes = True
        nt = m.node_tree; b = nt.nodes['Principled BSDF']
        b.inputs['Base Color'].default_value = (0.78, 0.36, 0.1, 1); b.inputs['Roughness'].default_value = 0.85
        nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 2500; nz.inputs['Detail'].default_value = 3
        mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.4; mr.inputs['From Max'].default_value = 0.62
        mr.inputs['To Min'].default_value = 0.1; mr.inputs['To Max'].default_value = 0.85
        nt.links.new(nz.outputs['Fac'], mr.inputs[0])
        atn = nt.nodes.new('ShaderNodeAttribute'); atn.attribute_name = 'fade'
        mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'
        nt.links.new(mr.outputs[0], mul.inputs[0]); nt.links.new(atn.outputs['Fac'], mul.inputs[1])
        nt.links.new(mul.outputs[0], b.inputs['Alpha'])
        try: m.blend_method = 'HASHED'
        except Exception: pass
        o.data.materials.append(m); objs.append(o)
    for o in objs: o.parent = parent; o.matrix_parent_inverse = parent.matrix_world.inverted()
    return objs
