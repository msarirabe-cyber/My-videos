"""Shared builders for the 'Be kind for no reason' Short: materials, characters, props, sets.

Run with the bpy module (python 3.11 venv):  /opt/bl/bin/python -I <script>.py
World convention: characters walk along +X on y = 0, the camera stands on the
-Y side (in the road) looking at the building fronts on the +Y side.
"""
import bpy, bmesh, os, sys, math, zipfile
import numpy as np
from mathutils import Vector, Matrix, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
ASSETS = os.path.join(REPO, 'assets')
CACHE = os.environ.get('KIND_CACHE', '/tmp/kind_cache')
sys.path.insert(0, os.path.join(REPO, 'mocap')); sys.path.insert(0, os.path.join(REPO, 'mocap', 'examples'))
import mocap, scene_utils as su

FPS = 30

# --------------------------------------------------------------------------
# materials
# --------------------------------------------------------------------------
_mats = {}


def mat(name, color, rough=0.6, metal=0.0, emit=0.0, alpha=1.0, spec=None):
    key = name
    if key in _mats and _mats[key].name in bpy.data.materials:
        return _mats[key]
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if spec is not None:
        b.inputs['Specular IOR Level'].default_value = spec
    if emit:
        b.inputs['Emission Color'].default_value = (*color, 1)
        b.inputs['Emission Strength'].default_value = emit
    if alpha < 1:
        b.inputs['Alpha'].default_value = alpha
    _mats[key] = m
    return m


def stripes_mat(name, c1, c2, scale=6.0, axis='X', rough=0.7):
    """two-colour stripes in object space (awning)"""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = scale
    fr = nt.nodes.new('ShaderNodeMath'); fr.operation = 'FRACT'
    gt = nt.nodes.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = 0.5
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'
    mix.inputs['A'].default_value = (*c1, 1); mix.inputs['B'].default_value = (*c2, 1)
    nt.links.new(tc.outputs['Object'], sep.inputs[0]); nt.links.new(sep.outputs[axis], mul.inputs[0])
    nt.links.new(mul.outputs[0], fr.inputs[0]); nt.links.new(fr.outputs[0], gt.inputs[0])
    nt.links.new(gt.outputs[0], mix.inputs['Factor']); nt.links.new(mix.outputs['Result'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough
    return m


def tiles_mat(name, c1, c2, size=0.6, line=0.012, rough=0.85):
    """pale paving slabs with thin joints (world XY)"""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    br = nt.nodes.new('ShaderNodeTexBrick')
    br.inputs['Color1'].default_value = (*c1, 1); br.inputs['Color2'].default_value = (*[c * 0.96 for c in c1], 1)
    br.inputs['Mortar'].default_value = (*c2, 1)
    br.inputs['Scale'].default_value = 1.0
    br.inputs['Mortar Size'].default_value = line
    br.inputs['Brick Width'].default_value = size * 2; br.inputs['Row Height'].default_value = size
    nt.links.new(tc.outputs['Object'], br.inputs['Vector']); nt.links.new(br.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough
    return m


def recolor(m, color, lo=0.55, hi=1.25, src=(0.0, 0.6), rough=None):
    """keep a texture's light/dark detail (folds, seams) but give it a new colour:
    luminance mapped from `src` to [lo, hi], multiplied by `color`."""
    nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
    if b is None:
        return
    sock = b.inputs['Base Color']
    if rough is not None:
        for l in list(b.inputs['Roughness'].links): nt.links.remove(l)
        b.inputs['Roughness'].default_value = rough
    for l in list(b.inputs['Metallic'].links): nt.links.remove(l)
    b.inputs['Metallic'].default_value = 0
    if not sock.is_linked:
        sock.default_value = (*color, 1); return
    srcsock = sock.links[0].from_socket
    bw = nt.nodes.new('ShaderNodeRGBToBW'); mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['From Min'].default_value, mr.inputs['From Max'].default_value = src
    mr.inputs['To Min'].default_value, mr.inputs['To Max'].default_value = lo, hi
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
    mix.inputs['Factor'].default_value = 1.0; mix.inputs['B'].default_value = (*color, 1)
    nt.links.new(srcsock, bw.inputs[0]); nt.links.new(bw.outputs[0], mr.inputs['Value'])
    nt.links.new(mr.outputs[0], mix.inputs['A']); nt.links.new(mix.outputs['Result'], sock)


def tint(m, color):
    """multiply the existing texture by a colour (skin tones)"""
    nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
    sock = b.inputs['Base Color']
    if not sock.is_linked:
        return
    srcsock = sock.links[0].from_socket
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
    mix.inputs['Factor'].default_value = 1.0; mix.inputs['B'].default_value = (*color, 1)
    nt.links.new(srcsock, mix.inputs['A']); nt.links.new(mix.outputs['Result'], sock)


# --------------------------------------------------------------------------
# mesh helpers
# --------------------------------------------------------------------------
def link(o, coll=None):
    (coll or bpy.context.scene.collection).objects.link(o)
    return o


def obj_from_bm(name, bm, material=None, smooth=False, parent=None):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    if smooth:
        for p in me.polygons: p.use_smooth = True
    o = bpy.data.objects.new(name, me); link(o)
    if material: me.materials.append(material)
    if parent: o.parent = parent
    return o


def box(name, center, size, material=None, parent=None, bevel=0.0, rot=(0, 0, 0)):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=2, affect='EDGES')
    o = obj_from_bm(name, bm, material, smooth=False, parent=parent)
    o.location = center; o.rotation_euler = rot
    return o


def cyl(name, center, r, h, material=None, parent=None, seg=24, r2=None, axis='Z', smooth=True, cap=True):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=cap, cap_tris=False, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=h)
    o = obj_from_bm(name, bm, material, smooth=smooth, parent=parent)
    if smooth:
        _autosmooth(o)
    o.location = center
    if axis == 'X': o.rotation_euler = (0, math.pi / 2, 0)
    if axis == 'Y': o.rotation_euler = (math.pi / 2, 0, 0)
    return o


def _autosmooth(o, angle=40):
    me = o.data
    for p in me.polygons: p.use_smooth = True
    try:
        me.set_sharp_from_angle(angle=math.radians(angle))
    except Exception:
        pass


def sphere(name, center, r, material=None, parent=None, seg=20, scale=(1, 1, 1)):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=r)
    for v in bm.verts:
        v.co = Vector((v.co.x * scale[0], v.co.y * scale[1], v.co.z * scale[2]))
    o = obj_from_bm(name, bm, material, smooth=True, parent=parent); o.location = center
    return o


def tube(name, pts, r, material=None, parent=None, seg=10, closed=False):
    """round tube along a polyline (curve bevel, converted to mesh)"""
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'
    sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for p, q in zip(sp.points, pts): p.co = (*q, 1)
    sp.use_cyclic_u = closed
    cu.bevel_depth = r; cu.bevel_resolution = max(1, seg // 4); cu.use_fill_caps = True
    o = bpy.data.objects.new(name, cu); link(o)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(o); bpy.data.curves.remove(cu)
    o = bpy.data.objects.new(name, me); link(o)
    for p in me.polygons: p.use_smooth = True
    if material: me.materials.append(material)
    if parent: o.parent = parent
    return o


def join(objs, name=None):
    objs = [o for o in objs if o is not None]
    with bpy.context.temp_override(active_object=objs[0], selected_editable_objects=objs, selected_objects=objs, object=objs[0]):
        bpy.ops.object.join()
    if name: objs[0].name = name
    return objs[0]


def group(name, objs, at=(0, 0, 0)):
    """empty that parents `objs` (world transforms kept)"""
    e = bpy.data.objects.new(name, None); link(e); e.location = at
    bpy.context.view_layer.update()
    for o in objs:
        mw = o.matrix_world.copy(); o.parent = e; o.matrix_world = mw
    return e


def world_bounds(objs):
    pts = []
    for o in objs:
        if o.type == 'MESH':
            mw = np.array(o.matrix_world)
            bb = np.array(o.bound_box)
            pts.append(bb @ mw[:3, :3].T + mw[:3, 3])
    p = np.concatenate(pts)
    return p.min(0), p.max(0)


def descendants(o):
    out = [o]
    for c in o.children: out += descendants(c)
    return out


# --------------------------------------------------------------------------
# asset import
# --------------------------------------------------------------------------
def import_asset(path, name, height=None, width=None, scale=None, keep=None, drop=None):
    """import a glTF / usdz, put everything under one empty with its base centred
    on the origin. keep/drop: substrings of object names."""
    before = set(bpy.data.objects)
    if path.endswith('.usdz'):
        d = os.path.join(CACHE, os.path.basename(path)[:-5])
        if not os.path.exists(os.path.join(d, 'scene.usdc')):
            os.makedirs(d, exist_ok=True); zipfile.ZipFile(path).extractall(d)
        bpy.ops.wm.usd_import(filepath=os.path.join(d, 'scene.usdc'))
    else:
        bpy.ops.import_scene.gltf(filepath=path)
    names = [o.name for o in bpy.data.objects if o not in before]
    for n in names:
        o = bpy.data.objects[n]
        o.animation_data_clear()
        if o.type == 'MESH' and ((keep and not any(k in n for k in keep)) or (drop and any(k in n for k in drop))
                                 or n.startswith('Icosphere')):
            bpy.data.objects.remove(o)
    new = [bpy.data.objects[n] for n in names if n in bpy.data.objects]
    bpy.context.view_layer.update()
    meshes = [o for o in new if o.type == 'MESH']
    lo, hi = world_bounds(meshes)
    root = bpy.data.objects.new(name, None); link(root)
    for o in new:
        if o.parent is None and o is not root:
            o.parent = root
    c = (lo + hi) / 2
    s = scale or 1.0
    if height: s = height / (hi[2] - lo[2])
    if width: s = width / (hi[0] - lo[0])
    root.scale = (s, s, s)
    root.location = (-c[0] * s, -c[1] * s, -lo[2] * s)
    bpy.context.view_layer.update()
    top = bpy.data.objects.new(name + '_root', None); link(top)
    root.parent = top
    top['meshes'] = [o.name for o in meshes]
    return top


def polyhaven(pid, name=None, **kw):
    return import_asset(os.path.join(ASSETS, 'polyhaven', pid, pid + '.gltf'), name or pid, **kw)


def meshes_of(root):
    return [o for o in descendants(root) if o.type == 'MESH']


# --------------------------------------------------------------------------
# characters
# --------------------------------------------------------------------------
class Char:
    pass


def _bone(arm, canon):
    for b in arm.data.bones:
        if mocap.canonical(b.name) == canon:
            return b.name
    return None


def _rest_pts(o):
    dg = bpy.context.evaluated_depsgraph_get()
    e = o.evaluated_get(dg); me = e.to_mesh()
    n = len(me.vertices)
    co = np.empty(n * 3); me.vertices.foreach_get('co', co)
    no = np.empty(n * 3); me.vertices.foreach_get('normal', no)
    mw = np.array(e.matrix_world); e.to_mesh_clear()
    R = mw[:3, :3]
    nw = no.reshape(-1, 3) @ np.linalg.inv(R)
    nw /= (np.linalg.norm(nw, axis=1, keepdims=True) + 1e-12)
    return co.reshape(-1, 3) @ R.T + mw[:3, 3], nw


def _weights(o, pred):
    """per-vertex sum of weights of the groups whose canonical bone name satisfies pred"""
    idx = {g.index for g in o.vertex_groups if pred(mocap.canonical(g.name) or g.name)}
    w = np.zeros(len(o.data.vertices))
    for v in o.data.vertices:
        for g in v.groups:
            if g.group in idx: w[v.index] += g.weight
    return w


def load_char(model, name, height=1.8, at=(0, 0, 0), wide=1.0):
    _mats_before = set(bpy.data.materials)
    path = os.path.join(ASSETS, 'characters', model, 'scene.gltf')
    before = set(bpy.data.materials)
    root, arm, meshes = su.import_character(path, height, at, name)
    c = Char(); c.name = name; c.root = root; c.arm = arm; c.meshes = meshes; c.height = height; c.model = model
    c.mats = {}
    for o in meshes:
        o.name = name + '_' + o.name
        for m in o.data.materials:
            if m: c.mats[m.name.split('.')[0].replace('Wolf3D_', '').replace('mat', '').replace('Outfit_', '')] = m
    c.by_mat = {}
    for o in meshes:
        for m in o.data.materials:
            if m: c.by_mat.setdefault(m.name.split('.')[0].replace('Wolf3D_', '').replace('mat', '').replace('Outfit_', ''), []).append(o)
    c.props = {}
    c.extra = []
    bpy.context.view_layer.update()
    return c


def bone_world(c, canon, tail=False):
    b = c.arm.pose.bones[_bone(c.arm, canon)]
    return np.array(c.arm.matrix_world @ (b.tail if tail else b.head))


def attach(c, obj, canon):
    """parent obj to a bone, keeping its current world transform"""
    bpy.context.view_layer.update()
    mw = obj.matrix_world.copy()
    obj.parent = c.arm; obj.parent_type = 'BONE'; obj.parent_bone = _bone(c.arm, canon)
    bpy.context.view_layer.update()
    obj.matrix_world = mw
    bpy.context.view_layer.update()
    return obj


def shell(c, src, name, keep, offset=0.006, material=None):
    """a garment layer made from the character's own mesh: the faces whose verts
    satisfy keep(co, normal, weights_fn) are copied, pushed out along the normals
    and keep the same skinning - so it follows the body and never goes through it"""
    co, no = _rest_pts(src)
    mask = keep(co, no, lambda pred: _weights(src, pred))
    o = src.copy(); o.data = src.data.copy(); o.name = c.name + '_' + name
    for col in src.users_collection: col.objects.link(o)
    bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
    # offset in local space along the vertex normals
    s = 1.0 / np.linalg.norm(np.array(src.matrix_world)[:3, 0])
    for v in bm.verts:
        v.co = v.co + v.normal * (offset * s)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not mask[v.index]], context='VERTS')
    bm.to_mesh(o.data); bm.free()
    o.data.materials.clear()
    if material: o.data.materials.append(material)
    c.extra.append(o)
    return o


class E:
    """tiny node-expression builder: E values combine with + - * < > into Math nodes"""
    def __init__(self, nt, sock): self.nt = nt; self.s = sock
    def _op(self, op, other, swap=False):
        n = self.nt.nodes.new('ShaderNodeMath'); n.operation = op
        a, b = (other, self) if swap else (self, other)
        for i, v in enumerate((a, b)):
            if isinstance(v, E): self.nt.links.new(v.s, n.inputs[i])
            else: n.inputs[i].default_value = float(v)
        return E(self.nt, n.outputs[0])
    def __add__(self, o): return self._op('ADD', o)
    def __sub__(self, o): return self._op('SUBTRACT', o)
    def __rsub__(self, o): return self._op('SUBTRACT', o, True)
    def __mul__(self, o): return self._op('MULTIPLY', o)
    def __lt__(self, o): return self._op('LESS_THAN', o)
    def __gt__(self, o): return self._op('GREATER_THAN', o)
    def abs(self): return self._op('ABSOLUTE', 0)
    def max(self, o): return self._op('MAXIMUM', o)


def paint(c, part, color, fn, rough=0.8):
    """paint a garment onto a body part's material. fn(x, y, z) -> mask (E, 0..1) written in
    REST-POSE WORLD coordinates (stored per vertex), so the edge is crisp and moves with the body."""
    for o in c.by_mat[part]:
        if 'rest' not in o.data.attributes:
            co, _ = _rest_pts(o)
            a = o.data.attributes.new('rest', 'FLOAT_VECTOR', 'POINT')
            a.data.foreach_set('vector', co.ravel())
    m = c.mats[part]; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'rest'
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(at.outputs['Vector'], sep.inputs[0])
    mask = fn(E(nt, sep.outputs['X']), E(nt, sep.outputs['Y']), E(nt, sep.outputs['Z']))
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'
    old = b.inputs['Base Color'].links[0].from_socket
    # keep the cloth folds: multiply the garment colour by the (remapped) luminance of the texture
    bw = nt.nodes.new('ShaderNodeRGBToBW'); mr = nt.nodes.new('ShaderNodeMapRange')
    tex = [n for n in nt.nodes if n.type == 'TEX_IMAGE' and n.outputs[0].links and n.image and 'diffuse' in n.image.name.lower() or (n.type == 'TEX_IMAGE' and n.image and 'baseColor' in n.image.name)]
    mr.inputs['From Min'].default_value, mr.inputs['From Max'].default_value = 0.0, 0.5
    mr.inputs['To Min'].default_value, mr.inputs['To Max'].default_value = 0.8, 1.3
    mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1.0
    mul.inputs['B'].default_value = (*color, 1)
    if tex:
        nt.links.new(tex[0].outputs['Color'], bw.inputs[0]); nt.links.new(bw.outputs[0], mr.inputs['Value']); nt.links.new(mr.outputs[0], mul.inputs['A'])
    else:
        mul.inputs['A'].default_value = (1, 1, 1, 1)
    nt.links.new(mask.s, mix.inputs['Factor']); nt.links.new(old, mix.inputs['A']); nt.links.new(mul.outputs['Result'], mix.inputs['B'])
    nt.links.new(mix.outputs['Result'], b.inputs['Base Color'])


def head_box(c, zmin=None):
    """bounds (rest pose) of everything skinned mostly to the head, incl. hair"""
    pts = []
    for o in c.meshes:
        if not o.visible_get() or o.hide_render:
            continue
        co, _ = _rest_pts(o)
        w = _weights(o, lambda n: n in ('Head',) or 'HeadTop' in n or 'Eye' in n)
        k = (w > 0.6) if zmin is None else (w > 0.6) & (co[:, 2] > zmin)
        if k.any(): pts.append(co[k])
    p = np.concatenate(pts)
    return p.min(0), p.max(0)


def make_cap(c, color, brim_color=None, badge=None, style='cap'):
    """rigid hat fitted over the head + hair, parented to the head bone.
    style: 'cap' (peaked), 'fedora' (wide brim), 'painter' (soft flat cap)"""
    lo, hi = head_box(c)
    z0 = hi[2] - 0.088 * c.height / 1.8          # hat band height (just above the brow)
    lo, hi = head_box(c, z0 - 0.005)  # the skull + hair above the band only
    cx, cy = (lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2
    rx, ry = (hi[0] - lo[0]) / 2 + 0.010, (hi[1] - lo[1]) / 2 + 0.010
    hgt = hi[2] - z0 + 0.018
    m = mat(c.name + '_hat', color, 0.8)
    mb = mat(c.name + '_hatbrim', brim_color or [x * 0.5 for x in color], 0.6)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=12, radius=1.0)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.01], context='VERTS')
    for v in bm.verts:
        k = 1.0
        if style == 'fedora':
            k = 0.92 + 0.08 * (1 - v.co.z)          # straighter crown
        zz = max(v.co.z, 0.0) ** (0.55 if style != 'painter' else 0.75)      # flatter top, steeper sides
        v.co = Vector((v.co.x * rx * k, v.co.y * ry * k, zz * hgt * (1.12 if style == 'fedora' else 1.0)))
    crown = obj_from_bm(c.name + '_hat', bm, m, smooth=True)
    crown.location = (cx, cy, z0)
    parts = [crown]
    if style == 'fedora':
        brim = cyl('brim', (cx, cy, z0), 1.0, 0.012, mb, seg=32)
        brim.scale = (rx + 0.085, ry + 0.085, 1)
        band = cyl('band', (cx, cy, z0 + 0.02), 1.0, 0.035, mat(c.name + '_hatband', [x * 0.45 for x in color], 0.7), seg=32)
        band.scale = (rx * 1.012, ry * 1.012, 1)
        parts += [brim, band]
    else:
        # peak: a solid half-disc out to the front (the character faces -Y)
        L = 0.085 if style == 'cap' else 0.06
        bm = bmesh.new()
        ring = [bm.verts.new((math.cos(t) * rx * 0.95, -math.sin(t) * (ry + L), 0)) for t in np.linspace(0, math.pi, 17)]
        ring += [bm.verts.new((-rx * 0.95, ry * 0.3, 0)), bm.verts.new((rx * 0.95, ry * 0.3, 0))]
        f = bm.faces.new(ring)
        ex = bmesh.ops.extrude_face_region(bm, geom=[f])
        bmesh.ops.translate(bm, vec=(0, 0, 0.010), verts=[v for v in ex['geom'] if isinstance(v, bmesh.types.BMVert)])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        peak = obj_from_bm('peak', bm, mb, smooth=False)
        peak.location = (cx, cy, z0 + 0.006); peak.rotation_euler = (math.radians(-8), 0, 0)
        parts.append(peak)
        if style == 'cap':
            band = cyl('band', (cx, cy, z0 + 0.018), 1.0, 0.036, mat(c.name + '_hatband', [x * 0.6 for x in color], 0.6), seg=32)
            band.scale = (rx * 1.012, ry * 1.012, 1); parts.append(band)
        if badge:
            b = cyl('badge', (cx, cy - ry * 1.0 - 0.004, z0 + hgt * 0.42), 0.022, 0.008, mat('badge_' + c.name, badge, 0.3, 0.9), seg=8, axis='Y', smooth=False)
            parts.append(b)
    hat = join(parts, c.name + '_hat')
    bpy.context.view_layer.update()
    c.props['hat'] = hat
    return hat


def put_hat_on(c):
    attach(c, c.props['hat'], 'Head')


# ---- the cast ---------------------------------------------------------------
NAVY = (0.018, 0.04, 0.19)


def torso_only(wf, thr=0.35):
    arms = wf(lambda n: any(k in n for k in ('Arm', 'ForeArm', 'Hand')) and 'Shoulder' not in n)
    return arms < thr


def make_hero(at=(0, 0, 0)):
    c = load_char('cool_man', 'Hero', 1.80, at)
    recolor(c.mats['Top'], NAVY, 0.6, 1.35, (0.0, 0.7), rough=0.75)
    recolor(c.mats['Bottom'], (0.016, 0.03, 0.13), 0.6, 1.6, (0.0, 0.4), rough=0.8)
    recolor(c.mats['Footwear'], (0.03, 0.03, 0.035), 0.6, 1.5, (0.0, 0.5))
    make_cap(c, NAVY, (0.02, 0.03, 0.10), badge=(0.85, 0.75, 0.3), style='cap')
    put_hat_on(c)
    make_mailbag(c)
    make_thermos(c)
    c.hand_rest = {s_: hand_frame(c, s_) for s_ in ('Left', 'Right')}
    c.source = 'assets/characters/cool_man/scene.gltf'
    return c


def make_mailbag(c):
    """brown leather satchel behind the left hip, strap over the right shoulder"""
    H = c.height
    leather = mat('leather', (0.33, 0.17, 0.07), 0.55)
    dark = mat('leather_dark', (0.20, 0.10, 0.04), 0.6)
    brass = mat('brass', (0.8, 0.6, 0.25), 0.3, 1.0)
    top = c.by_mat['Top'][0]
    co, _ = _rest_pts(top)
    hips = bone_world(c, 'Hips')
    # bag: the character faces -Y, his left is +X. sits on the left hip, a little behind
    W, Hh, D = 0.36, 0.27, 0.11
    zc = hips[2] - 0.06
    tor = torso_only(lambda pred: _weights(top, pred), 0.2)
    band = co[tor & (np.abs(co[:, 2] - zc) < 0.12) & (np.abs(co[:, 1] - hips[1]) < 0.12)]
    xside = band[:, 0].max()
    torso = shell(c, top, 'torso_tmp', lambda co, no, wf: torso_only(wf, 0.5), 0.0, None)   # wrap target without the sleeves
    bx = xside + D / 2 + 0.012
    body = box('bag_body', (0, 0, 0), (D, W, Hh), leather, bevel=0.02)
    pocket = box('bag_pocket', (D / 2 + 0.008, 0, -0.03), (0.02, W * 0.7, Hh * 0.5), dark, bevel=0.006)
    bag = join([body, pocket], 'Mailbag')
    bag.location = (bx, hips[1] + 0.05, zc)
    # flap: hinged at the top inner edge, folds over the top and down the outer face
    f1 = box('flap_top', (0, 0, 0.006), (D + 0.012, W + 0.012, 0.012), dark, bevel=0.004)
    f2 = box('flap_front', (D / 2 + 0.006, 0, -Hh * 0.30), (0.012, W + 0.012, Hh * 0.62), dark, bevel=0.004)
    buckle = box('buckle', (D / 2 + 0.015, 0, -Hh * 0.5), (0.008, 0.04, 0.05), brass)
    flap = join([f1, f2, buckle], 'Mailbag_flap')
    # hinge pivot at the inner top edge
    pivot = bpy.data.objects.new('Mailbag_flap_hinge', None); link(pivot)
    pivot.parent = bag; pivot.location = (-D / 2, 0, Hh / 2)
    flap.parent = pivot; flap.location = (D / 2, 0, 0)
    # letters peeking out are added in the scenes. strap: a ribbon ring around the torso
    sh = bone_world(c, 'RightArm')           # right shoulder joint
    p_top = np.array([sh[0] * 0.55, hips[1], sh[2] + 0.06])      # over the right shoulder near the neck
    p_bot = np.array([bx - 0.02, hips[1] + 0.05, zc + Hh / 2 - 0.02])   # top of the bag
    ctr = (p_top + p_bot) / 2; u = (p_top - p_bot) / 2; v = np.array([0, 1.0, 0]) * 0.20
    N, wd = 72, 0.045
    nrm = np.cross(u, v); nrm /= np.linalg.norm(nrm)
    bm = bmesh.new(); ring = []
    for i in range(N):
        a = 2 * math.pi * i / N
        p = ctr + u * math.cos(a) + v * math.sin(a)
        ring.append((bm.verts.new(p - nrm * wd / 2), bm.verts.new(p + nrm * wd / 2)))
    for i in range(N):
        a, b = ring[i], ring[(i + 1) % N]
        bm.faces.new((a[0], b[0], b[1], a[1]))
    strap = obj_from_bm('Mailbag_strap', bm, dark, smooth=True)
    # wrap onto the uniform, then skin it like the uniform
    sw = strap.modifiers.new('wrap', 'SHRINKWRAP'); sw.target = torso; sw.wrap_method = 'NEAREST_SURFACEPOINT'
    sw.wrap_mode = 'OUTSIDE_SURFACE'; sw.offset = 0.012
    so = strap.modifiers.new('solid', 'SOLIDIFY'); so.thickness = 0.006; so.offset = 1
    dt = strap.modifiers.new('dt', 'DATA_TRANSFER'); dt.object = torso; dt.use_vert_data = True
    dt.data_types_verts = {'VGROUP_WEIGHTS'}; dt.vert_mapping = 'POLYINTERP_NEAREST'
    bpy.context.view_layer.update()
    with bpy.context.temp_override(active_object=strap, object=strap, selected_objects=[strap]):
        bpy.ops.object.modifier_apply(modifier='wrap')
        bpy.ops.object.modifier_apply(modifier='solid')
        bpy.ops.object.datalayout_transfer(modifier='dt')
        bpy.ops.object.modifier_apply(modifier='dt')
    c.extra.remove(torso); bpy.data.objects.remove(torso)
    am = strap.modifiers.new('arm', 'ARMATURE'); am.object = c.arm
    strap.parent = c.arm
    strap.matrix_world = Matrix.Identity(4)
    attach(c, bag, 'Hips')
    c.props['bag'] = bag; c.props['flap_hinge'] = pivot; c.props['flap'] = flap; c.props['strap'] = strap
    return bag


def hand_frame(c, side):
    """palm-centre position, across-palm axis (pinky->index), palm normal (out of the palm), finger axis"""
    hand = bone_world(c, side + 'Hand'); idx = bone_world(c, side + 'HandIndex1'); pk = bone_world(c, side + 'HandPinky1')
    mid = bone_world(c, side + 'HandMiddle1')
    across = idx - pk; across /= np.linalg.norm(across)
    fwd = mid - hand; fwd /= np.linalg.norm(fwd)
    n = np.cross(fwd, across) if side == 'Right' else np.cross(across, fwd)
    n /= np.linalg.norm(n)
    # make sure the normal points to the palm side (thumb is on the palm side of the hand plane)
    th = bone_world(c, side + 'HandThumb2') - hand
    if np.dot(th - np.dot(th, across) * across, n) < 0:
        n = -n
    return hand, mid, across, n, fwd


def make_thermos(c):
    """steel thermos gripped in the right hand (axis across the palm)"""
    steel = mat('steel', (0.72, 0.74, 0.76), 0.28, 1.0)
    cap = mat('steel_cap', (0.50, 0.52, 0.55), 0.35, 1.0)
    blk = mat('thermos_black', (0.03, 0.03, 0.035), 0.5)
    r = 0.034
    body = cyl('thermos_body', (0, 0, 0), r, 0.19, steel, seg=24)
    base = cyl('thermos_base', (0, 0, -0.10), r * 1.02, 0.012, blk, seg=24)
    neck = cyl('thermos_neck', (0, 0, 0.105), r, 0.02, blk, seg=24, r2=r * 0.86)
    cup = cyl('thermos_cup', (0, 0, 0.142), r * 0.9, 0.055, cap, seg=24, r2=r * 0.84)
    th = join([body, base, neck, cup], 'Thermos')
    hand, mid, across, n, fwd = hand_frame(c, 'Right')
    centre = (hand * 0.35 + mid * 0.65) + n * (r + 0.012) + across * 0.015
    z = across; x = n; y = np.cross(z, x)
    M = Matrix(((x[0], y[0], z[0], centre[0]), (x[1], y[1], z[1], centre[1]), (x[2], y[2], z[2], centre[2]), (0, 0, 0, 1)))
    th.matrix_world = M
    attach(c, th, 'RightHand')
    c.props['thermos'] = th
    return th


def curl_fingers(c, side, amount=1.0, thumb=0.6, frame=None):
    """finger pose for gripping (allowed on top of mocap): every knuckle bends toward the palm"""
    hand, mid, across, n, fwd = c.hand_rest[side] if hasattr(c, 'hand_rest') else hand_frame(c, side)
    act = c.arm.animation_data.action if c.arm.animation_data else None
    for pb in c.arm.pose.bones:
        cn = mocap.canonical(pb.name) or ''
        if not cn.startswith(side + 'Hand') or cn == side + 'Hand' or pb.name.startswith('Ctrl'):
            continue
        if cn.endswith('4'):
            continue
        is_thumb = 'Thumb' in cn
        ang = math.radians((38 if is_thumb else 62) * (thumb if is_thumb else amount))
        if cn.endswith('1') and not is_thumb:
            ang *= 0.9
        # rotation axis in world: across the palm for fingers; for the thumb, the finger direction
        axis_w = Vector(across if not is_thumb else fwd)
        if side == 'Left':
            axis_w = -axis_w
        if is_thumb:
            axis_w = -axis_w
        R = (c.arm.matrix_world.to_3x3() @ pb.bone.matrix_local.to_3x3()).inverted() @ axis_w
        if act is not None and frame is None:       # static grip: drop the mocap's relaxed-curl keys
            for fc in [f for f in act.fcurves if f.data_path == 'pose.bones["%s"].rotation_quaternion' % pb.name]:
                act.fcurves.remove(fc)
        pb.rotation_mode = 'QUATERNION'
        from mathutils import Quaternion
        pb.rotation_quaternion = Quaternion(R.normalized(), ang)
        if frame is not None:
            pb.keyframe_insert('rotation_quaternion', frame=frame)


def hand_frame_pose(c, side):
    return hand_frame(c, side)


PEOPLE = {
    # name: height, build, hair colour, beard, moustache, glasses, skin tint, top, bottom, shoes
    'Dad':      dict(h=1.80, wide=1.00, hair=(0.16, 0.09, 0.04), beard=True,  mous=True,  glasses=False, skin=(1, 1, 1),
                     top=((0.10, 0.36, 0.14), 0.7, 1.5), bottom=((0.16, 0.24, 0.42), 0.7, 1.7), shoes=(0.25, 0.14, 0.07)),
    'Shopper':  dict(h=1.68, wide=1.04, hair=(0.55, 0.55, 0.56), beard=False, mous=False, glasses=True,  skin=(1, 0.95, 0.92),
                     top=((0.95, 0.72, 0.03), 0.8, 1.4), bottom=((0.30, 0.30, 0.33), 0.7, 1.6), shoes=(0.05, 0.25, 0.10)),
    'Painter':  dict(h=1.75, wide=1.00, hair=(0.05, 0.04, 0.03), beard=False, mous=True,  glasses=False, skin=(0.92, 0.85, 0.80),
                     top=((0.55, 0.70, 0.85), 0.8, 1.4), bottom=((0.90, 0.90, 0.87), 0.85, 1.25), shoes=(0.55, 0.52, 0.48)),
    'FruitMan': dict(h=1.72, wide=1.13, hair=(0.08, 0.06, 0.05), beard=False, mous=True,  glasses=False, skin=(0.95, 0.86, 0.80),
                     top=((0.88, 0.84, 0.72), 0.8, 1.3), bottom=((0.30, 0.20, 0.12), 0.7, 1.6), shoes=(0.10, 0.07, 0.05)),
    'Musician': dict(h=1.84, wide=0.95, hair=(0.30, 0.16, 0.06), beard=True,  mous=True,  glasses=False, skin=(1, 1, 1),
                     top=((0.80, 0.76, 0.66), 0.8, 1.3), bottom=((0.33, 0.35, 0.30), 0.7, 1.6), shoes=(0.22, 0.12, 0.06)),
    'Waiter':   dict(h=1.78, wide=0.97, hair=(0.02, 0.02, 0.02), beard=False, mous=False, glasses=False, skin=(1, 0.97, 0.93),
                     top=((0.93, 0.93, 0.93), 0.85, 1.25), bottom=((0.025, 0.025, 0.03), 0.7, 1.8), shoes=(0.02, 0.02, 0.02)),
    'KiteGuy':  dict(h=1.66, wide=0.98, hair=(0.75, 0.55, 0.20), beard=False, mous=False, glasses=False, skin=(1, 1, 1),
                     top=((1.0, 0.36, 0.02), 0.75, 1.4), bottom=((0.35, 0.50, 0.70), 0.75, 1.5), shoes=(0.9, 0.9, 0.9)),
    'Courier':  dict(h=1.88, wide=1.02, hair=(0.02, 0.02, 0.02), beard=True,  mous=True,  glasses=False, skin=(0.50, 0.38, 0.32),
                     top=((0.42, 0.10, 0.62), 0.75, 1.45), bottom=((0.55, 0.46, 0.32), 0.75, 1.5), shoes=(0.03, 0.03, 0.03)),
}


def make_person(name, at=(0, 0, 0)):
    P = PEOPLE[name]
    c = load_char('mr_man_walking', name, P['h'], at, P['wide'])
    c.source = 'assets/characters/mr_man_walking/scene.gltf'
    col, lo, hi = P['top']; recolor(c.mats['Top'], col, lo, hi, (0.0, 0.5), rough=0.8)
    col, lo, hi = P['bottom']; recolor(c.mats['Bottom'], col, lo, hi, (0.0, 0.25), rough=0.85)
    recolor(c.mats['Shoes'], P['shoes'], 0.6, 1.6, (0.0, 0.4))
    for k in ('Hair', 'Beard', 'Moustache'):
        recolor(c.mats[k], P['hair'], 0.6, 1.8, (0.0, 0.5))
    seen = set()
    for k, m in c.mats.items():
        if k.startswith('Body') and m.name not in seen:
            seen.add(m.name); tint(m, P['skin'])
    def vis(key, on):
        for o in c.by_mat.get(key, []):
            o.hide_render = not on; o.hide_viewport = not on
    vis('Beard', P['beard']); vis('Moustache', P['mous']); vis('Eyewear', P['glasses'])
    top = c.by_mat['Top'][0]; bot = c.by_mat['Bottom'][0]
    H = P['h']; z0 = at[2]
    hips = bone_world(c, 'Hips'); neck = bone_world(c, 'Neck')
    zw = hips[2] + 0.02          # waist line
    shx = abs(bone_world(c, 'LeftArm')[0] - hips[0])      # shoulder joint half-width
    front = lambda no: no[:, 1] < 0.25

    if name == 'Dad':
        # open green jacket: a slightly longer hem over the hips
        g = mat('dad_jacket', (0.10, 0.36, 0.14), 0.8)
        shell(c, bot, 'jacket_hem', lambda co, no, wf: co[:, 2] > hips[2] - 0.10, 0.012, g)
    if name == 'Shopper':
        y = mat('raincoat', (0.95, 0.72, 0.03), 0.4)
        shell(c, bot, 'coat_hem', lambda co, no, wf: co[:, 2] > hips[2] - 0.13, 0.014, y)
        hood = sphere('hood', (neck[0], neck[1] + 0.085, neck[2] - 0.02), 0.085, y, scale=(1.15, 0.6, 0.9))
        attach(c, hood, 'Spine2'); c.extra.append(hood)
    if name == 'Painter':
        w = mat('overalls', (0.92, 0.92, 0.89), 0.85)
        ch = zw + (neck[2] - zw) * 0.62
        def bib(co, no, wf):
            t = torso_only(wf)
            body = t & (co[:, 2] < ch)
            strap = t & (co[:, 2] >= ch) & (np.abs(np.abs(co[:, 0] - hips[0]) - 0.085) < 0.028)
            return body | strap
        shell(c, top, 'bib', bib, 0.007, w)
        make_cap(c, (0.93, 0.93, 0.90), (0.85, 0.85, 0.82), style='painter'); put_hat_on(c)
    if name == 'FruitMan':
        red = (0.72, 0.03, 0.03); x0 = float(hips[0]); ymid = float(hips[1]) + 0.02
        ch = float(zw + (neck[2] - zw) * 0.72)
        def bib(x, y, z):
            dx = (x - x0).abs()
            front = y < ymid
            body = front * (dx < 0.19) * (z < ch)
            straps = (z > ch - 0.005) * ((dx - 0.10).abs() < 0.022) * (z < float(neck[2]) + 0.2) * (dx < shx - 0.02)
            tie = ((z - float(zw) - 0.03).abs() < 0.02) * (dx < shx)
            return (body + straps + tie).max(0) > 0.5
        paint(c, 'Top', red, bib)
        paint(c, 'Bottom', red, lambda x, y, z: (y < ymid + 0.03) * (z > float(hips[2]) - 0.34))
    if name == 'Musician':
        x0 = float(hips[0]); ymid = float(hips[1]) + 0.02; zV = float(zw + (neck[2] - zw) * 0.35)
        def vest(x, y, z):
            dx = (x - x0).abs()
            opening = (y < ymid) * (dx < (z - zV).max(0) * 0.42 + 0.03)
            return (dx < shx - 0.005) * (z < float(neck[2]) + 0.3) * (1 - opening) > 0.5
        paint(c, 'Top', (0.26, 0.14, 0.06), vest)
        make_cap(c, (0.33, 0.18, 0.08), (0.28, 0.15, 0.06), style='fedora')
        put_hat_on(c)
    if name == 'Waiter':
        k = mat('vest_black', (0.02, 0.02, 0.025), 0.6)
        x0 = float(hips[0]); ymid = float(hips[1]) + 0.02; zV = float(zw + (neck[2] - zw) * 0.42)
        def vest(x, y, z):
            dx = (x - x0).abs()
            opening = (y < ymid) * (dx < (z - zV).max(0) * 0.40)
            return (dx < shx - 0.005) * (z < float(neck[2]) + 0.3) * (1 - opening) > 0.5
        paint(c, 'Top', (0.035, 0.035, 0.04), vest)
        tie = box('bowtie', (neck[0], neck[1] - 0.085, neck[2] - 0.04), (0.085, 0.018, 0.034), k, bevel=0.004)
        attach(c, tie, 'Spine2'); c.extra.append(tie)
    if name == 'KiteGuy':
        o = mat('hoodie', (1.0, 0.36, 0.02), 0.85)
        hood = sphere('hood', (neck[0], neck[1] + 0.075, neck[2] - 0.015), 0.09, o, scale=(1.2, 0.62, 0.95))
        attach(c, hood, 'Spine2'); c.extra.append(hood)
        shell(c, bot, 'hoodie_hem', lambda co, no, wf: co[:, 2] > hips[2] - 0.07, 0.012, o)
        pocket = lambda co, no, wf: torso_only(wf) & front(no) & (co[:, 2] < zw + 0.20) & (np.abs(co[:, 0] - hips[0]) < 0.13) & (co[:, 2] > zw + 0.03)
        shell(c, top, 'pocket', pocket, 0.008, mat('hoodie_dark', (0.85, 0.28, 0.01), 0.85))
    if name == 'Courier':
        make_cap(c, (0.42, 0.10, 0.62), (0.25, 0.05, 0.40), style='cap'); put_hat_on(c)
        wcol = mat('polo_collar', (0.93, 0.93, 0.93), 0.8)
        shell(c, top, 'collar', lambda co, no, wf: torso_only(wf) & (co[:, 2] > neck[2] - 0.035), 0.004, wcol)
    return c


class Layered(mocap.Sequence):
    """a mocap Sequence whose chosen limbs come from OTHER mocap sequences:
    `layer(seq, joints, weight, offset)` - the joints (and everything below them)
    take their local rotations from `seq` (frame f - offset), blended by weight[f].
    Used for: the hero's right arm carrying the thermos (drink_coffee) while the
    rest of the body walks, reaches with the free hand, etc. Everything is mocap."""

    def __init__(self, base):
        self.fps = base.fps; self.base = base; self.items = base.items; self.layers = []

    def layer(self, seq, joints, weight=1.0, offset=0, index=None):
        """index: optional per-output-frame frame numbers into `seq` (to hold / replay / reverse a move)"""
        self.layers.append((seq, joints, weight, offset, index)); return self

    def build(self):
        ref, loc, root, marks = self.base.build()
        loc = loc.copy(); F = len(loc)
        for seq, joints, weight, offset, index in self.layers:
            r2, l2, _, _ = seq.build() if hasattr(seq, 'build') else seq
            idx = []
            for j, n in enumerate(ref.names):
                k = j
                while k >= 0:
                    if ref.names[k] in joints: idx.append(j); break
                    k = ref.parents[k]
            fi = np.clip(np.arange(F) - offset, 0, len(l2) - 1)
            if index is not None:
                ix = np.asarray(index, float); ix = np.concatenate([ix, np.repeat(ix[-1:], max(0, F - len(ix)))])[:F]
                i0 = np.clip(np.floor(ix).astype(int), 0, len(l2) - 1); i1 = np.clip(i0 + 1, 0, len(l2) - 1)
                l2 = mocap.slerp_mats(l2[i0], l2[i1], (ix - np.floor(ix))[:, None]); fi = np.arange(F)
            w = np.atleast_1d(np.asarray(weight, float))
            w = np.concatenate([w, np.repeat(w[-1:], max(0, F - len(w)))])[:F]
            loc[:, idx] = mocap.slerp_mats(loc[:, idx], l2[fi][:, idx], w[:, None])
        return ref, loc, root, marks


RARM = ('RightShoulder',)
LARM = ('LeftShoulder',)


def carry_seq(n_frames, t=1.5):
    """right arm holding a drink upright in front of the body: one held frame of the drink_coffee clip"""
    s = mocap.Sequence(FPS); s.add('drink_coffee', start=t, end=t + 0.04, hold=n_frames / FPS + 1)
    return s


def pose_from_clip(c, clip, t, at=None, heading=None, start=0.0):
    """stand the character in one frame of a mocap clip (for stills)"""
    seq = mocap.Sequence(FPS); seq.add(clip, start=start, end=t + 0.2)
    res = mocap.apply(c.arm, seq, start_frame=1, at=at, heading=heading)
    return res


# --------------------------------------------------------------------------
# props built in code
# --------------------------------------------------------------------------
def wheel(name, r, w, tyre, hub, parent=None, at=(0, 0, 0)):
    t = cyl(name + '_tyre', (0, 0, 0), r, w, tyre, seg=24, axis='Y')
    h = cyl(name + '_hub', (0, 0, 0), r * 0.55, w * 1.1, hub, seg=12, axis='Y')
    o = join([t, h], name); o.location = at
    if parent: o.parent = parent
    return o


def make_stroller(color=(0.85, 0.06, 0.05)):
    """pram with the hood up (no baby visible). origin on the ground between the wheels,
    rolls along +X, handle at -X."""
    red = mat('stroller_red', color, 0.7); dark = mat('stroller_dark', (0.06, 0.06, 0.07), 0.6)
    chrome = mat('chrome', (0.8, 0.8, 0.82), 0.25, 1.0); tyre = mat('tyre', (0.03, 0.03, 0.03), 0.9)
    root = bpy.data.objects.new('Stroller', None); link(root)
    R = 0.13
    wheels = []
    for sx in (-0.30, 0.30):
        for sy in (-0.24, 0.24):
            wheels.append(wheel(f'stroller_wheel_{sx}_{sy}', R, 0.035, tyre, chrome, root, (sx, sy, R)))
    for sx in (-0.30, 0.30):
        cyl('axle', (sx, 0, R), 0.012, 0.50, chrome, root, seg=8, axis='Y')
    # frame: X struts each side + handle
    for sy in (-0.22, 0.22):
        tube('strutA', [(-0.30, sy, R), (0.22, sy, 0.62)], 0.012, chrome, root)
        tube('strutB', [(0.30, sy, R), (-0.28, sy, 0.66), (-0.50, sy, 0.98)], 0.012, chrome, root)
    tube('handle', [(-0.50, -0.22, 0.98), (-0.50, 0.22, 0.98)], 0.016, dark, root)
    # bassinet
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        top = v.co.z > 0
        v.co = Vector((v.co.x * (0.80 if top else 0.66), v.co.y * (0.42 if top else 0.36), v.co.z * 0.26))
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.035, segments=3, affect='EDGES')
    tub = obj_from_bm('bassinet', bm, red, smooth=True, parent=root); _autosmooth(tub, 50); tub.location = (0, 0, 0.68)
    box('bassinet_trim', (0, 0, 0.812), (0.80, 0.43, 0.02), dark, root, bevel=0.008)
    # hood: part of a sphere over the handle end, opening toward +X
    bm = bmesh.new(); nu, nv = 14, 16; grid = []
    for i in range(nu + 1):
        th = math.radians(180 - 125 * i / nu)        # from the back rim, up and over
        row = []
        for j in range(nv + 1):
            ph = math.radians(-90 + 180 * j / nv)
            row.append(bm.verts.new((math.cos(th) * math.cos(ph) * 0.40, math.sin(ph) * 0.215, max(0.0, math.sin(th)) * math.cos(ph) * 0.36)))
        grid.append(row)
    for i in range(nu):
        for j in range(nv):
            try: bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]))
            except Exception: pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
    hood = obj_from_bm('hood', bm, red, smooth=True, parent=root); hood.location = (-0.02, 0, 0.815)
    so = hood.modifiers.new('s', 'SOLIDIFY'); so.thickness = 0.012
    # blanket filling the opening so nothing is visible inside
    box('blanket', (0.10, 0, 0.80), (0.52, 0.38, 0.03), mat('blanket', (0.95, 0.93, 0.85), 0.9), root, bevel=0.012)
    root['wheel_r'] = R
    root['wheels'] = [w.name for w in wheels]
    return root


def make_paper_bag(torn=False):
    """brown paper grocery bag, origin at the bottom centre"""
    paper = mat('paper_bag', (0.62, 0.45, 0.28), 0.9)
    root = bpy.data.objects.new('PaperBag', None); link(root)
    W, D, Hh = 0.26, 0.16, 0.36
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * W, v.co.y * D, (v.co.z + 0.5) * Hh))
    top = [f for f in bm.faces if f.normal.z > 0.5]
    bot = [f for f in bm.faces if f.normal.z < -0.5]
    bmesh.ops.delete(bm, geom=top + (bot if torn else []), context='FACES')
    o = obj_from_bm('bag_shell', bm, paper, parent=root)
    so = o.modifiers.new('s', 'SOLIDIFY'); so.thickness = 0.004
    if torn:
        # ragged flaps hanging from the torn bottom
        for i, (x, a) in enumerate(((-0.07, 50), (0.06, -65), (0.0, 35))):
            f = box(f'tear{i}', (x, (-1) ** i * 0.05, -0.03), (0.09, 0.004, 0.08), paper, root, rot=(math.radians(a), 0, 0.3 * i))
    return root


def make_ladder_bucket():
    """paint bucket (origin bottom centre) with a wire handle"""
    steel = mat('bucket_steel', (0.75, 0.76, 0.78), 0.35, 0.9)
    paint = mat('paint_yellow', (1.0, 0.78, 0.02), 0.35)
    root = bpy.data.objects.new('PaintBucket', None); link(root)
    b = cyl('bucket', (0, 0, 0.11), 0.10, 0.22, steel, root, seg=24, r2=0.12, cap=True)
    cyl('paint_top', (0, 0, 0.222), 0.112, 0.006, paint, root, seg=24)
    cyl('paint_drip', (0.098, 0, 0.16), 0.02, 0.10, paint, root, seg=8)
    pts = [(0.12 * math.cos(a), 0, 0.20 + 0.13 * math.sin(a)) for a in np.linspace(0, math.pi, 12)]
    tube('bucket_handle', pts, 0.004, steel, root)
    return root


def make_brush():
    root = bpy.data.objects.new('Brush', None); link(root)
    box('brush_handle', (0, 0, 0.07), (0.022, 0.012, 0.14), mat('wood_light', (0.75, 0.55, 0.32), 0.6), root, bevel=0.004)
    box('brush_ferrule', (0, 0, 0.155), (0.065, 0.016, 0.03), mat('bucket_steel', (0.75, 0.76, 0.78), 0.35, 0.9), root)
    box('brush_bristles', (0, 0, 0.20), (0.065, 0.014, 0.06), mat('paint_yellow', (1.0, 0.78, 0.02), 0.35), root, bevel=0.003)
    return root


def make_cart():
    """supermarket shopping cart, origin on the ground at the centre, handle at -X, rolls +X"""
    chrome = mat('chrome', (0.8, 0.8, 0.82), 0.25, 1.0); tyre = mat('tyre', (0.03, 0.03, 0.03), 0.9)
    grip = mat('cart_grip', (0.10, 0.25, 0.75), 0.5)
    root = bpy.data.objects.new('Cart', None); link(root)
    L, Wb, Wt = 0.80, 0.42, 0.52
    zb, zt = 0.42, 0.92
    # basket: wire grid sides (tapered towards the front)
    def P(u, side, top):          # u: 0 back (-X) .. 1 front
        x = -L / 2 + u * L * (1.0 if top else 0.86)
        w = (Wt if top else Wb) * (1 - 0.16 * u) / 2
        return (x, side * w, zt if top else zb + 0.06 * (1 - u) * 0)
    r = 0.006
    for side in (-1, 1):
        tube('rim', [P(0, side, True), P(1, side, True)], r * 1.6, chrome, root)
        tube('base', [P(0, side, False), P(1, side, False)], r * 1.3, chrome, root)
        for u in np.linspace(0, 1, 9):
            tube('v', [P(u, side, False), P(u, side, True)], r, chrome, root)
        for k in (0.33, 0.66):
            a, b = np.array(P(0, side, False)), np.array(P(0, side, True)); c, d = np.array(P(1, side, False)), np.array(P(1, side, True))
            tube('h', [tuple(a + (b - a) * k), tuple(c + (d - c) * k)], r, chrome, root)
    for u, nm in ((0, 'back'), (1, 'front')):
        for top in (True, False):
            tube(nm, [P(u, -1, top), P(u, 1, top)], r * (1.6 if top else 1.3), chrome, root)
        for k in np.linspace(0.15, 0.85, 5):
            a, b = np.array(P(u, -1, False)), np.array(P(u, 1, False)); c, d = np.array(P(u, -1, True)), np.array(P(u, 1, True))
            tube('gv', [tuple(a + (b - a) * k), tuple(c + (d - c) * k)], r, chrome, root)
    for k in np.linspace(0.12, 0.88, 6):
        a, b = np.array(P(0, -1, False)), np.array(P(0, 1, False)); c, d = np.array(P(1, -1, False)), np.array(P(1, 1, False))
        tube('floor', [tuple(a + (b - a) * k), tuple(c + (d - c) * k)], r, chrome, root)
    # chassis + the low bar the hero hooks with his foot
    for side in (-1, 1):
        tube('leg', [(-L / 2 + 0.02, side * 0.22, zt - 0.02), (-L / 2 + 0.06, side * 0.22, 0.16), (L / 2 - 0.12, side * 0.17, 0.16), (L / 2 - 0.16, side * 0.17, zb)], 0.011, chrome, root)
    tube('lower_bar', [(-L / 2 + 0.06, -0.22, 0.16), (-L / 2 + 0.06, 0.22, 0.16)], 0.011, chrome, root)
    tube('lower_bar_f', [(L / 2 - 0.12, -0.25, 0.16), (L / 2 - 0.12, 0.25, 0.16)], 0.011, chrome, root)
    tube('handle', [(-L / 2 - 0.10, -0.25, zt + 0.08), (-L / 2 - 0.10, 0.25, zt + 0.08)], 0.016, grip, root)
    for side in (-1, 1):
        tube('handle_arm', [(-L / 2, side * 0.25, zt), (-L / 2 - 0.10, side * 0.25, zt + 0.08)], 0.010, chrome, root)
    ws = []
    for sx, sy in ((-L / 2 + 0.06, 0.22), (-L / 2 + 0.06, -0.22), (L / 2 - 0.12, 0.25), (L / 2 - 0.12, -0.25)):
        ws.append(wheel('cart_wheel', 0.055, 0.03, tyre, chrome, root, (sx, sy, 0.055)))
        tube('fork', [(sx, sy, 0.055), (sx, sy, 0.16)], 0.008, chrome, root)
    root['wheels'] = [w.name for w in ws]; root['bar_x'] = -L / 2 + 0.06; root['bar_z'] = 0.16
    return root


def load_apple():
    """the scanned apple from assets/props/apple, decimated, ~8 cm, origin at its centre"""
    cache = os.path.join(CACHE, 'apple_low2.blend')
    if os.path.exists(cache):
        with bpy.data.libraries.load(cache) as (src, dst):
            dst.objects = [n for n in src.objects if n == 'Apple']
        o = dst.objects[0]; link(o)
        return o
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(ASSETS, 'props', 'apple', 'scene.gltf'))
    new = [o for o in bpy.data.objects if o not in before]
    ms = [o for o in new if o.type == 'MESH']
    for o in ms:
        mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
    others = [x.name for x in new if x.type != 'MESH']
    o = join(ms, 'Apple')
    for n in others:
        if n in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects[n])
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5); bm.to_mesh(o.data); bm.free()
    d = o.modifiers.new('d', 'DECIMATE'); d.ratio = 3000 / max(1, len(o.data.polygons))
    with bpy.context.temp_override(active_object=o, object=o, selected_objects=[o]):
        bpy.ops.object.modifier_apply(modifier='d')
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        bpy.ops.object.origin_set(type='ORIGIN_GEOMETRY', center='BOUNDS')
    s = 0.082 / max(o.dimensions)
    o.scale = (s, s, s); o.location = (0, 0, 0)
    with bpy.context.temp_override(active_object=o, object=o, selected_objects=[o]):
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    for p in o.data.polygons: p.use_smooth = True
    for m in o.data.materials:          # a clearer, redder apple (the accent colour of scene 2)
        if m: recolor(m, (0.85, 0.06, 0.05), 0.45, 1.5, (0.0, 0.6), rough=0.35)
    os.makedirs(CACHE, exist_ok=True)
    bpy.data.libraries.write(cache, {o}, fake_user=True)
    return o


def copy_obj(o, name=None, linked=True):
    n = o.copy()
    if not linked and o.data: n.data = o.data.copy()
    if name: n.name = name
    link(n)
    for ch in o.children:
        cc = copy_obj(ch, None, linked); cc.parent = n; cc.matrix_parent_inverse = ch.matrix_parent_inverse.copy()
    return n


def make_fruit_stand(apple=None):
    """market stall with a red/white striped awning; origin on the ground, front faces -Y"""
    wood = mat('stand_wood', (0.62, 0.44, 0.26), 0.75); dark = mat('stand_wood_dark', (0.40, 0.26, 0.14), 0.8)
    aw = stripes_mat('awning_stripes', (0.85, 0.05, 0.04), (0.96, 0.95, 0.92), scale=3.2, axis='X')
    root = bpy.data.objects.new('FruitStand', None); link(root)
    W, D = 2.2, 0.9
    box('counter', (0, 0, 0.45), (W, D, 0.9), wood, root, bevel=0.01)
    box('counter_top', (0, 0, 0.92), (W + 0.06, D + 0.06, 0.04), dark, root, bevel=0.008)
    for sx in (-W / 2 + 0.05, W / 2 - 0.05):
        for sy in (-D / 2 + 0.05, D / 2 - 0.05):
            box('post', (sx, sy, 1.55), (0.06, 0.06, 1.3), dark, root)
    # sloped display crates on top
    crate_m = mat('crate', (0.72, 0.55, 0.33), 0.8)
    fruit_cols = {'apple': (0.80, 0.05, 0.04), 'orange': (1.0, 0.45, 0.02), 'lemon': (0.98, 0.85, 0.10), 'pear': (0.55, 0.72, 0.15)}
    names = ['apple', 'orange', 'lemon', 'pear']
    for i, nm in enumerate(names):
        cx = -W / 2 + 0.32 + i * 0.52
        cr = bpy.data.objects.new('crate_' + nm, None); link(cr); cr.parent = root
        cr.location = (cx, -0.08, 0.955); cr.rotation_euler = (math.radians(14), 0, 0)
        box('floor', (0, 0, 0.01), (0.46, 0.62, 0.02), crate_m, cr)
        for sx in (-0.23, 0.23): box('side', (sx, 0, 0.07), (0.02, 0.62, 0.12), crate_m, cr)
        for sy in (-0.31, 0.31): box('end', (0, sy, 0.07), (0.46, 0.02, 0.12), crate_m, cr)
        fm = mat('fruit_' + nm, fruit_cols[nm], 0.45)
        rng = np.random.default_rng(i)
        for ix in range(4):
            for iy in range(5):
                p = (-0.165 + ix * 0.11 + rng.uniform(-0.008, 0.008), -0.24 + iy * 0.12, 0.062)
                if nm == 'apple' and apple is not None:
                    a = copy_obj(apple); a.parent = cr; a.location = p; a.rotation_euler = tuple(rng.uniform(-0.4, 0.4, 3))
                else:
                    sphere('fruit', p, 0.043, fm, cr, seg=12, scale=(1, 1, 0.92 if nm != 'pear' else 1.2))
    # awning: sloped striped canopy + scalloped front edge
    bm = bmesh.new()
    vs = [bm.verts.new(p) for p in ((-W / 2 - 0.15, D / 2 + 0.05, 2.30), (W / 2 + 0.15, D / 2 + 0.05, 2.30), (W / 2 + 0.15, -D / 2 - 0.55, 2.02), (-W / 2 - 0.15, -D / 2 - 0.55, 2.02))]
    bm.faces.new(vs)
    a = obj_from_bm('awning', bm, aw, parent=root)
    so = a.modifiers.new('s', 'SOLIDIFY'); so.thickness = 0.02
    n = 11
    for i in range(n):
        x = -W / 2 - 0.15 + (i + 0.5) * (W + 0.3) / n
        c = cyl('scallop', (x, -D / 2 - 0.55, 2.02 - 0.0), (W + 0.3) / n / 2, 0.012, aw, root, seg=16, axis='Y', smooth=False)
        c.scale = (1, 1, 1)
    return root


def make_guitar(color=(1.0, 0.42, 0.03)):
    """acoustic guitar, bright orange body. origin at the body centre, neck along +Z, front faces -Y"""
    body_m = mat('guitar_body', color, 0.3); neck_m = mat('guitar_neck', (0.25, 0.14, 0.07), 0.5)
    dark = mat('guitar_dark', (0.03, 0.02, 0.02), 0.5); steel = mat('chrome', (0.8, 0.8, 0.82), 0.25, 1.0)
    root = bpy.data.objects.new('Guitar', None); link(root)
    lower = cyl('g_lower', (0, 0, -0.07), 0.19, 0.10, body_m, root, seg=32, axis='Y')
    upper = cyl('g_upper', (0, 0, 0.16), 0.145, 0.10, body_m, root, seg=32, axis='Y')
    waist = box('g_waist', (0, 0, 0.05), (0.24, 0.10, 0.16), body_m, root)
    cyl('g_hole', (0, -0.051, 0.07), 0.05, 0.004, dark, root, seg=24, axis='Y')
    box('g_bridge', (0, -0.053, -0.10), (0.12, 0.008, 0.022), dark, root)
    box('g_neck', (0, -0.035, 0.52), (0.05, 0.025, 0.50), neck_m, root, bevel=0.005)
    box('g_head', (0, -0.035, 0.83), (0.07, 0.022, 0.14), neck_m, root, bevel=0.006)
    for i in range(6):
        x = -0.018 + i * 0.0072
        tube('string', [(x, -0.058, -0.10), (x, -0.051, 0.80)], 0.0008, steel, root, seg=4)
    return root


def make_guitar_case():
    """open guitar case lying flat on the ground (for coins); origin at centre on the ground, long axis X"""
    shell_m = mat('case_black', (0.05, 0.05, 0.055), 0.6); lining = mat('case_lining', (0.45, 0.08, 0.10), 0.95)
    root = bpy.data.objects.new('GuitarCase', None); link(root)
    box('case_base', (0, 0, 0.06), (1.10, 0.42, 0.12), shell_m, root, bevel=0.03)
    box('case_lining', (0, 0, 0.118), (1.02, 0.34, 0.008), lining, root)
    lid = box('case_lid', (0, 0.21 + 0.04, 0.32), (1.10, 0.08, 0.42), shell_m, root, bevel=0.03)
    lid.rotation_euler = (math.radians(-12), 0, 0)
    root['top_z'] = 0.122
    return root


def make_coin(parent=None, at=(0, 0, 0)):
    return cyl('coin', at, 0.012, 0.002, mat('coin_gold', (0.95, 0.72, 0.2), 0.25, 1.0), parent, seg=12)


def make_tray():
    """round waiter's tray (origin centre of the underside)"""
    root = bpy.data.objects.new('Tray', None); link(root)
    m = mat('tray_steel', (0.80, 0.80, 0.82), 0.22, 1.0)
    cyl('tray_plate', (0, 0, 0.005), 0.20, 0.01, m, root, seg=32)
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=False, segments=32, radius1=0.20, radius2=0.208, depth=0.018)
    rim = obj_from_bm('tray_rim', bm, m, smooth=True, parent=root); rim.location = (0, 0, 0.018)
    so = rim.modifiers.new('s', 'SOLIDIFY'); so.thickness = 0.004
    root['top_z'] = 0.01
    return root


def make_glass(tall=True, drink=(1.0, 0.55, 0.05)):
    """drinking glass with a coloured drink; origin at the bottom centre"""
    root = bpy.data.objects.new('Glass', None); link(root)
    g = bpy.data.materials.new('glass'); g.use_nodes = True
    b = g.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.92, 0.97, 1, 1); b.inputs['Roughness'].default_value = 0.05
    b.inputs['Alpha'].default_value = 0.28
    h = 0.15 if tall else 0.10; r = 0.03
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=False, segments=20, radius1=r * 0.85, radius2=r, depth=h)
    o = obj_from_bm('glass_wall', bm, g, smooth=True, parent=root); o.location = (0, 0, h / 2)
    so = o.modifiers.new('s', 'SOLIDIFY'); so.thickness = 0.002
    cyl('glass_base', (0, 0, 0.004), r * 0.85, 0.008, g, root, seg=20)
    cyl('drink', (0, 0, 0.008 + h * 0.36), r * 0.86, h * 0.72, mat('drink_%d' % int(drink[1] * 100), drink, 0.15), root, seg=20, r2=r * 0.93)
    root['h'] = h; root['r'] = r
    return root


def make_umbrella(color=(0.10, 0.55, 0.22)):
    """cafe parasol, origin at the base on the ground"""
    root = bpy.data.objects.new('Umbrella', None); link(root)
    pole = mat('umb_pole', (0.9, 0.9, 0.88), 0.4); m = mat('umb_green', color, 0.8)
    cyl('umb_base', (0, 0, 0.04), 0.22, 0.08, mat('umb_base', (0.3, 0.3, 0.32), 0.7), root, seg=24)
    cyl('umb_pole', (0, 0, 1.25), 0.022, 2.5, pole, root, seg=12)
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=False, segments=8, radius1=1.25, radius2=0.03, depth=0.42)
    c = obj_from_bm('umb_canopy', bm, m, parent=root); c.location = (0, 0, 2.42)
    so = c.modifiers.new('s', 'SOLIDIFY'); so.thickness = 0.012
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=False, segments=8, radius1=1.25, radius2=1.25, depth=0.12)
    v = obj_from_bm('umb_valance', bm, m, parent=root); v.location = (0, 0, 2.15)
    so = v.modifiers.new('s', 'SOLIDIFY'); so.thickness = 0.008
    return root


def make_kite(color=(1.0, 0.10, 0.55)):
    """diamond kite with a tail of bows; origin at the centre (bridle point), flat in the XZ plane"""
    root = bpy.data.objects.new('Kite', None); link(root)
    m = mat('kite_pink', color, 0.6); stick = mat('kite_stick', (0.85, 0.75, 0.5), 0.6); bow = mat('kite_bow', (1.0, 0.85, 0.1), 0.6)
    bm = bmesh.new()
    vs = [bm.verts.new(p) for p in ((0, 0, 0.42), (0.30, 0, 0.10), (0, 0, -0.50), (-0.30, 0, 0.10))]
    bm.faces.new(vs)
    k = obj_from_bm('kite_sail', bm, m, parent=root)
    so = k.modifiers.new('s', 'SOLIDIFY'); so.thickness = 0.004; so.offset = 0
    tube('kite_spine', [(0, 0.006, 0.42), (0, 0.006, -0.50)], 0.005, stick, root, seg=6)
    tube('kite_spar', [(-0.30, 0.006, 0.10), (0.30, 0.006, 0.10)], 0.005, stick, root, seg=6)
    pts = [(0.05 * math.sin(i * 1.3), 0, -0.50 - i * 0.14) for i in range(7)]
    tube('kite_tail', pts, 0.004, bow, root, seg=4)
    for i in (1, 3, 5):
        b = box('bow', pts[i], (0.10, 0.006, 0.035), bow, root); b.rotation_euler = (0, 0.5 * (-1) ** i, 0)
    return root


def make_tree(seed=3, trunk_h=2.6, crown_r=1.9):
    """stylised street tree: trunk, a few real branches, round leaf clumps. origin at the base"""
    rng = np.random.default_rng(seed)
    bark = mat('bark', (0.32, 0.22, 0.14), 0.9)
    leaves = [mat('leaf_a', (0.20, 0.50, 0.14), 0.85), mat('leaf_b', (0.28, 0.60, 0.18), 0.85), mat('leaf_c', (0.15, 0.42, 0.13), 0.85)]
    root = bpy.data.objects.new('Tree', None); link(root)
    cyl('trunk', (0, 0, trunk_h / 2), 0.17, trunk_h, bark, root, seg=14, r2=0.11)
    cyl('trunk_flare', (0, 0, 0.12), 0.24, 0.24, bark, root, seg=14, r2=0.165)
    branches = []
    for i in range(7):
        a = i * 2 * math.pi / 7 + rng.uniform(-0.3, 0.3)
        L = rng.uniform(1.1, 1.7); rise = rng.uniform(0.5, 1.2)
        p0 = np.array([0, 0, trunk_h - rng.uniform(0.1, 0.7)])
        p1 = p0 + np.array([math.cos(a) * L * 0.5, math.sin(a) * L * 0.5, rise * 0.6])
        p2 = p0 + np.array([math.cos(a) * L, math.sin(a) * L, rise])
        tube('branch', [tuple(p0), tuple(p1), tuple(p2)], 0.045, bark, root, seg=8)
        branches.append(p2)
        sphere('leaves', tuple(p2 + [0, 0, 0.25]), rng.uniform(0.55, 0.8), leaves[i % 3], root, seg=14, scale=(1, 1, 0.8))
    sphere('leaves_top', (0, 0, trunk_h + 1.5), crown_r * 0.62, leaves[1], root, seg=16, scale=(1, 1, 0.8))
    root['branches'] = [list(map(float, b)) for b in branches]
    return root


def make_letter(i=0):
    """a white envelope (22 x 11 cm), origin at its centre, lying flat"""
    m = mat('letter_white', (0.97, 0.97, 0.95), 0.6)
    o = box(f'letter{i}', (0, 0, 0), (0.22, 0.11, 0.003), m)
    return o


def make_newspaper():
    """rolled-up newspaper, origin at one end, pointing +Z"""
    return cyl('newspaper', (0, 0, 0.17), 0.028, 0.34, mat('newsprint', (0.82, 0.80, 0.74), 0.9), seg=12)


def make_box_stack(n=4):
    """a tall stack of cardboard boxes (Poly Haven cardboard_box_01), origin under the bottom box"""
    root = bpy.data.objects.new('BoxStack', None); link(root)
    z = 0.0; rng = np.random.default_rng(5); boxes = []
    for i in range(n):
        b = polyhaven('cardboard_box_01', f'cbox{i}')
        s = (0.95, 1.0, 0.86, 0.78, 0.7)[i]
        b.scale = (s, s, s * 0.8); b.rotation_euler = (0, 0, math.pi / 2 + rng.uniform(-0.12, 0.12))
        b.location = (0, 0, z); b.parent = root
        z += 0.345 * s * 0.8
        boxes.append(b)
    root['boxes'] = [b.name for b in boxes]; root['h'] = z
    return root


def make_shop_door(color=(0.45, 0.12, 0.68), width=0.95, height=2.15):
    """door leaf hinged on its +X edge... returns (frame_root, hinge_empty). origin on the ground at
    the centre of the opening; the door lies in the XZ plane and opens inward (+Y)."""
    root = bpy.data.objects.new('ShopDoor', None); link(root)
    fr = mat('door_frame', (0.93, 0.92, 0.88), 0.6); m = mat('door_purple', color, 0.45)
    glass = mat('door_glass', (0.55, 0.70, 0.78), 0.1, 0.0)
    brass = mat('brass', (0.8, 0.6, 0.25), 0.3, 1.0)
    t = 0.09
    box('jamb_l', (-width / 2 - t / 2, 0, height / 2), (t, 0.16, height), fr, root)
    box('jamb_r', (width / 2 + t / 2, 0, height / 2), (t, 0.16, height), fr, root)
    box('lintel', (0, 0, height + t / 2), (width + 2 * t, 0.16, t), fr, root)
    hinge = bpy.data.objects.new('ShopDoor_hinge', None); link(hinge); hinge.parent = root
    hinge.location = (width / 2, 0, 0)
    leaf = box('door_leaf', (-width / 2, 0, height / 2 + 0.01), (width - 0.01, 0.045, height - 0.02), m, hinge, bevel=0.004)
    box('door_window', (-width / 2, 0, height * 0.68), (width * 0.62, 0.05, height * 0.38), glass, hinge)
    box('door_panel', (-width / 2, 0, height * 0.22), (width * 0.62, 0.052, height * 0.26), mat('door_purple_d', [c * 0.8 for c in color], 0.45), hinge)
    h = tube('door_handle', [(-width + 0.10, -0.03, 0.98), (-width + 0.10, -0.075, 0.98), (-width + 0.10, -0.075, 1.16), (-width + 0.10, -0.03, 1.16)], 0.012, brass, hinge, seg=8)
    root['hinge'] = hinge.name
    return root, hinge


# --------------------------------------------------------------------------
# sets
# --------------------------------------------------------------------------
PALE_WALLS = [(0.93, 0.89, 0.80), (0.90, 0.86, 0.80), (0.86, 0.90, 0.92), (0.95, 0.92, 0.86), (0.90, 0.92, 0.86)]


def world_daylight(strength=1.0):
    """soft morning daylight: pale sky, low warm sun, soft shadows"""
    scn = bpy.context.scene
    w = bpy.data.worlds.new('morning'); scn.world = w; w.use_nodes = True
    nt = w.node_tree; bg = nt.nodes['Background']
    sky = nt.nodes.new('ShaderNodeTexSky'); sky.sky_type = 'NISHITA'
    sky.sun_elevation = math.radians(32); sky.sun_rotation = math.radians(205); sky.sun_disc = False
    sky.air_density = 1.0; sky.dust_density = 0.6; sky.ozone_density = 2.0
    nt.links.new(sky.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = float(os.environ.get('KIND_SKY', '0.075')) * strength
    sun = bpy.data.objects.new('Sun', bpy.data.lights.new('Sun', 'SUN')); link(sun)
    sun.data.energy = float(os.environ.get('KIND_SUN', '2.3')) * strength; sun.data.angle = math.radians(6); sun.data.color = (1.0, 0.93, 0.82)
    # light comes from the camera side, front-left, so faces are lit and shadows fall back-right
    sun.rotation_euler = (math.radians(58), 0, math.radians(-38))
    fill = bpy.data.objects.new('RimSun', bpy.data.lights.new('RimSun', 'SUN')); link(fill)
    fill.data.energy = 0.8 * strength; fill.data.angle = math.radians(12); fill.data.color = (0.85, 0.92, 1.0)
    fill.rotation_euler = (math.radians(-62), 0, math.radians(25))      # from behind: rim light
    return sun, fill


def render_setup(res=(720, 1280), samples=24):
    scn = bpy.context.scene
    scn.render.engine = 'CYCLES'; scn.cycles.device = 'CPU'
    scn.cycles.samples = samples; scn.cycles.use_denoising = True
    try:
        scn.cycles.denoiser = 'OPENIMAGEDENOISE'
    except Exception:
        pass
    scn.cycles.max_bounces = 4; scn.cycles.diffuse_bounces = 2; scn.cycles.glossy_bounces = 2
    scn.cycles.transparent_max_bounces = 6; scn.cycles.transmission_bounces = 2
    scn.cycles.use_adaptive_sampling = True; scn.cycles.adaptive_threshold = 0.05
    scn.cycles.caustics_reflective = False; scn.cycles.caustics_refractive = False
    scn.render.use_motion_blur = False
    scn.render.resolution_x, scn.render.resolution_y = res
    scn.render.resolution_percentage = 100
    scn.render.fps = FPS
    scn.view_settings.view_transform = os.environ.get('KIND_VT', 'Standard')
    scn.view_settings.look = 'None'
    scn.view_settings.exposure = float(os.environ.get('KIND_EXP', '0'))
    scn.render.film_transparent = False
    scn.render.threads_mode = 'AUTO'
    scn.render.use_persistent_data = True
    cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); link(cam); scn.camera = cam
    cam.data.clip_start = 0.05; cam.data.clip_end = 3000
    return cam


def look_at(cam, pos, target, lens=35, roll=0.0):
    cam.location = pos; cam.data.lens = lens
    d = Vector(target) - Vector(pos)
    q = d.to_track_quat('-Z', 'Y')
    cam.rotation_euler = (q.to_matrix() @ Matrix.Rotation(math.radians(roll), 3, 'Z')).to_euler()


def window(parent, x, z, w=1.0, h=1.5, y=0.0, frame_c=(0.97, 0.97, 0.95), shutters=None, box_c=None):
    fr = mat('win_frame', frame_c, 0.6); gl = mat('win_glass', (0.42, 0.56, 0.66), 0.08)
    box('win_glass', (x, y - 0.02, z), (w, 0.04, h), gl, parent)
    t = 0.07
    box('win_t', (x, y - 0.05, z + h / 2 + t / 2), (w + 2 * t, 0.10, t), fr, parent)
    box('win_b', (x, y - 0.07, z - h / 2 - t / 2), (w + 2 * t + 0.08, 0.16, t), fr, parent)
    for s in (-1, 1):
        box('win_s', (x + s * (w / 2 + t / 2), y - 0.05, z), (t, 0.10, h), fr, parent)
    box('win_mx', (x, y - 0.045, z), (0.04, 0.05, h), fr, parent); box('win_mz', (x, y - 0.045, z + h * 0.12), (w, 0.05, 0.04), fr, parent)
    if shutters:
        sm = mat('shutter_%d' % int(shutters[0] * 255), shutters, 0.7)
        for s in (-1, 1):
            box('shutter', (x + s * (w / 2 + t + w * 0.24), y - 0.03, z), (w * 0.46, 0.04, h + 0.04), sm, parent)


def facade(name, x0, x1, wall_c, y=2.4, height=9.5, floors=3, base_c=None, door=None, door_c=(0.35, 0.25, 0.18),
           shutters=None, win_w=1.0, ground_windows=True, seed=0):
    """a pale building front between x0 and x1 on the +Y side of the sidewalk"""
    root = bpy.data.objects.new(name, None); link(root)
    W = x1 - x0; cx = (x0 + x1) / 2
    wm = mat('wall_%s' % name, wall_c, 0.9)
    box('wall', (cx, y + 0.4, height / 2), (W, 0.8, height), wm, root)
    bc = base_c or [c * 0.86 for c in wall_c]
    box('plinth', (cx, y - 0.03, 0.30), (W, 0.10, 0.60), mat('plinth_%s' % name, bc, 0.9), root)
    box('cornice', (cx, y - 0.10, height - 0.12), (W + 0.1, 0.36, 0.24), mat('cornice', (0.96, 0.95, 0.92), 0.8), root)
    box('band', (cx, y - 0.05, 3.35), (W, 0.14, 0.14), mat('cornice', (0.96, 0.95, 0.92), 0.8), root)
    n = max(1, int(W // 2.4)); fh = (height - 3.5) / max(1, floors - 1) if floors > 1 else 3
    xs = [x0 + (i + 0.5) * W / n for i in range(n)]
    for f in range(floors):
        z = 1.95 if f == 0 else 3.5 + (f - 0.5) * fh + 0.1
        for i, x in enumerate(xs):
            if f == 0:
                if door is not None and abs(x - door) < 1.3: continue
                if not ground_windows: continue
            window(root, x, z, win_w, 1.5 if f else 1.4, y, shutters=shutters)
    if door is not None:
        dm = mat('door_%s' % name, door_c, 0.5)
        box('door', (door, y - 0.0, 1.08), (1.0, 0.08, 2.16), dm, root, bevel=0.004)
        box('door_frame_t', (door, y - 0.05, 2.22), (1.24, 0.14, 0.12), mat('win_frame', (0.97, 0.97, 0.95), 0.6), root)
        for s in (-1, 1):
            box('door_frame_s', (door + s * 0.56, y - 0.05, 1.08), (0.12, 0.14, 2.16), mat('win_frame', (0.97, 0.97, 0.95), 0.6), root)
        box('door_step', (door, y - 0.22, 0.05), (1.5, 0.44, 0.10), mat('step', (0.80, 0.79, 0.76), 0.9), root)
        cyl('door_knob', (door - 0.36, y - 0.07, 1.02), 0.03, 0.05, mat('brass', (0.8, 0.6, 0.25), 0.3, 1.0), root, seg=12, axis='Y')
    return root


def street_base(x0=-14, x1=14, wall_y=2.4, curb_y=-1.9, slope=0.0):
    """pale sidewalk, curb, road, far sidewalk. Returns the root."""
    root = bpy.data.objects.new('Street', None); link(root)
    cx, W = (x0 + x1) / 2, x1 - x0
    pav = tiles_mat('paving', (0.80, 0.78, 0.74), (0.66, 0.64, 0.60), size=0.6)
    s = box('sidewalk', (cx, (wall_y + 1.0 + curb_y) / 2, -0.10), (W, wall_y + 1.0 - curb_y, 0.20), pav, root)
    box('curb', (cx, curb_y - 0.08, -0.075), (W, 0.16, 0.15), mat('curb', (0.70, 0.69, 0.66), 0.85), root)
    box('road', (cx, curb_y - 4.16, -0.16), (W, 8.0, 0.04), mat('asphalt', (0.33, 0.34, 0.37), 0.9), root)
    for i in range(int(W // 3)):
        box('lane', (x0 + 1.5 + i * 3.0, curb_y - 4.0, -0.138), (1.4, 0.12, 0.004), mat('lane_paint', (0.92, 0.92, 0.88), 0.7), root)
    return root


_skyline = None


def skyline(y=160.0, tint_c=(0.80, 0.84, 0.90)):
    """the Manhattan model far behind as a pale skyline"""
    top = import_asset(os.path.join(ASSETS, 'buildings', 'manhattan', 'Manhattan.usdz'), 'Skyline')
    m = mat('skyline', tint_c, 1.0)
    for o in meshes_of(top):
        o.data.materials.clear(); o.data.materials.append(m)
        if 'GOOGLE' in o.name: o.hide_render = True
    top.scale = (0.25, 0.25, 0.42); top.location = (0, y + 420, -2)
    return top


def apartment(name, width=None, tint_c=(0.93, 0.90, 0.84)):
    """Old Apartment Building asset, real-world scale, pale tint. Front on the -Y side, base at z=0, centred on x"""
    top = import_asset(os.path.join(ASSETS, 'buildings', 'old_apartment_building', 'Old_Apartment_Building.usdz'), name,
                       drop=['Material2.002'])
    # its texture does not survive the usdz import (renders black), so it gets plain pale walls and blue glass
    wall = mat('apt_wall_' + name, tint_c, 0.9); glass = mat('win_glass', (0.42, 0.56, 0.66), 0.08)
    for o in meshes_of(top):
        me = bpy.data.meshes.new(o.name + '_clean')          # rebuild: drops the broken custom normals
        bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(me); bm.free()
        mats_ = [sl.material for sl in o.material_slots]
        for m in mats_: me.materials.append(m)
        o.data = me
        for sl, m in zip(o.material_slots, mats_): sl.link = 'DATA'; sl.material = m
        for sl in o.material_slots:                 # usd binds materials on the object slots
            if sl.material is not None:
                sl.material = glass if 'glass' in sl.material.name.lower() else wall
    return top


def make_ladder(length=3.9, width=0.46, shelf_z=1.22, shelf_side=1):
    """straight wooden ladder standing vertical on its pivot (origin between the feet). Tilt it by
    rotating the pivot about X. A small bucket shelf sticks out on the +X side at hand height."""
    wood = mat('ladder_wood', (0.78, 0.60, 0.36), 0.7)
    piv = bpy.data.objects.new('Ladder', None); link(piv)
    for sx in (-1, 1):
        box('rail', (sx * width / 2, 0, length / 2), (0.045, 0.07, length), wood, piv, bevel=0.006)
        box('foot', (sx * width / 2, 0, 0.012), (0.06, 0.09, 0.024), mat('rubber', (0.05, 0.05, 0.05), 0.9), piv)
    zs = np.arange(0.28, length - 0.1, 0.28)
    for z in zs:
        cyl('rung', (0, 0, z), 0.017, width, wood, piv, seg=10, axis='X')
    box('shelf', (shelf_side * (width / 2 + 0.19), 0, shelf_z - 0.012), (0.34, 0.30, 0.024), wood, piv, bevel=0.004)
    box('shelf_bracket', (shelf_side * (width / 2 + 0.10), 0, shelf_z - 0.10), (0.16, 0.03, 0.16), wood, piv)
    piv['rungs'] = [float(z) for z in zs]; piv['shelf'] = [shelf_side * (width / 2 + 0.19), 0.0, shelf_z]; piv['width'] = width
    return piv


def hero_face(c):
    """two simple face shapes for the hero (the models have no face rig): 'open' = jaw dropped,
    brows up; 'smile' = mouth corners up and out. Returns {'open': key, 'smile': key} or None."""
    try:
        head = c.by_mat['Skin'][0]
        co, no = _rest_pts(head)
        w = _weights(head, lambda n: n == 'Head')
        f = (w > 0.5)
        zs = co[f, 2]; ztop, zbot = zs.max(), zs.min()
        hh = ztop - zbot
        yfront = co[f, 1].min(); cx = np.median(co[f, 0])
        zm = zbot + hh * 0.30                    # mouth line
        teeth = c.by_mat.get('Teeth', [])
        if teeth:
            tc, _ = _rest_pts(teeth[0]); zm = float((tc[:, 2].max() + tc[:, 2].min()) / 2)
        front = f & (co[:, 1] < yfront + 0.05)
        zchin = float(co[front, 2].min())
        s = 1.0 / np.linalg.norm(np.array(head.matrix_world)[:3, 0])
        Rinv = np.linalg.inv(np.array(head.matrix_world)[:3, :3])
        if head.data.shape_keys is None: head.shape_key_add(name='Basis')
        out = {}
        for nm in ('open', 'smile'):
            k = head.shape_key_add(name=nm); d = np.zeros_like(co)
            x = co[:, 0] - cx; z = co[:, 2]; fr = np.clip((yfront + 0.075 - co[:, 1]) / 0.05, 0, 1) * f
            if nm == 'open':
                # the jaw drops: everything below the mouth line (the teeth mark it), wide across the face
                lat = np.clip((0.115 - np.abs(x)) / 0.045, 0, 1)
                jaw = np.clip((zm - z) / 0.006, 0, 1) * np.clip((z - (zchin - 0.035)) / 0.03, 0, 1) * lat
                d[:, 2] = -0.017 * jaw * np.clip((yfront + 0.14 - co[:, 1]) / 0.06, 0, 1) * f
                brow = np.exp(-((z - (zbot + hh * 0.70)) / (hh * 0.05)) ** 2) * np.clip(1 - np.abs(x) / 0.07, 0, 1)
                d[:, 2] += 0.006 * brow * fr
            else:
                corner = np.exp(-((z - zm) / 0.012) ** 2) * np.exp(-((np.abs(x) - 0.026) / 0.012) ** 2)
                d[:, 2] = 0.008 * corner * fr; d[:, 0] = 0.007 * np.sign(x) * corner * fr
            dl = d @ Rinv.T
            for i, v in enumerate(k.data):
                if dl[i].any(): v.co = v.co + Vector(dl[i])
            k.value = 0; out[nm] = k
        teeth = c.by_mat.get('Teeth', [])
        return out
    except Exception as e:
        print('hero_face failed:', e); return None
