"""import the three allowed character models, scale to real height, restyle per role"""
import bpy, math, os, numpy as np
from mathutils import Vector
from common import A, import_any, mat
import mocap

PATHS = {'mr_man': A + '/characters/mr_man_walking/scene.gltf',
         'cool_man': A + '/characters/cool_man/scene.gltf',
         'dancer': A + '/characters/dancer_girl/source/Wave Hip Hop Dance (1).fbx'}


def _mesh_pts(meshes):
    dg = bpy.context.evaluated_depsgraph_get(); pts = []
    for o in meshes:
        e = o.evaluated_get(dg); me = e.to_mesh()
        co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co)
        mw = np.array(e.matrix_world); pts.append(co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]); e.to_mesh_clear()
    return np.concatenate(pts)


def dancer_textures(meshes):
    td = A + '/characters/dancer_girl/textures/'
    m = bpy.data.materials.new('Sasha'); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    def tex(f, cs='Non-Color'):
        n = nt.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(td + f); n.image.colorspace_settings.name = cs; return n
    c = tex('Sasha3_Coat_BaseColor.tga.png', 'sRGB'); nt.links.new(c.outputs[0], b.inputs['Base Color'])
    r = tex('Sasha3_Coat_Roughness.tga.png'); nt.links.new(r.outputs[0], b.inputs['Roughness'])
    mt = tex('Sasha3_Coat_Metalness.tga.png'); nt.links.new(mt.outputs[0], b.inputs['Metallic'])
    nm = tex('Sasha3_Coat_Normal.tga.png'); nmap = nt.nodes.new('ShaderNodeNormalMap')
    nt.links.new(nm.outputs[0], nmap.inputs['Color']); nt.links.new(nmap.outputs[0], b.inputs['Normal'])
    for o in meshes:
        o.data.materials.clear(); o.data.materials.append(m)
    return m


def import_char(kind, name, height=1.78, at=(0, 0, 0)):
    new = import_any(PATHS[kind])
    arm = [o for o in new if o.type == 'ARMATURE'][0]
    root = arm
    while root.parent is not None:
        root = root.parent
    for o in new:
        if o.type == 'MESH' and not any(m.type == 'ARMATURE' for m in o.modifiers):
            o.hide_render = True; o.hide_viewport = True     # glTF bone-shape helpers
        if o.animation_data:
            o.animation_data.action = None
    meshes = [o for o in new if o.type == 'MESH' and any(m.type == 'ARMATURE' for m in o.modifiers)]
    if kind == 'dancer':
        dancer_textures(meshes)
    for pb in arm.pose.bones:
        pb.location = (0, 0, 0); pb.rotation_quaternion = (1, 0, 0, 0); pb.rotation_euler = (0, 0, 0); pb.scale = (1, 1, 1)
    bpy.context.view_layer.update()
    p = _mesh_pts(meshes); s = height / (p[:, 2].max() - p[:, 2].min())
    root.scale = [v * s for v in root.scale]; bpy.context.view_layer.update()
    p = _mesh_pts(meshes); c = (p.min(0) + p.max(0)) / 2
    root.location = root.location + Vector((at[0] - c[0], at[1] - c[1], at[2] - p[:, 2].min()))
    bpy.context.view_layer.update()
    root.name = name
    return root, arm, meshes


# ---------------------------------------------------------------- restyling
import bmesh


def bone(arm, key):
    for b in arm.pose.bones:
        if b.name.split(':')[-1].split('_')[0] == key:
            return b
    raise KeyError(key)


def facing(arm):
    h = math.radians(mocap.rest_heading(mocap.Target(arm)))
    return Vector((math.sin(h), -math.cos(h), 0))


def solid(o, color, rough=0.6, metal=0.0, name=None, sheen=0.0):
    """replace an object's material by a plain cloth colour, keeping its normal map"""
    old = o.data.materials[0] if o.data.materials else None
    m = old.copy() if old else bpy.data.materials.new(name or 'cloth')
    m.name = name or (o.name + '_solid')
    m.use_nodes = True
    nt = m.node_tree; b = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]
    for l in list(b.inputs['Base Color'].links): nt.links.remove(l)
    for k in ('Roughness', 'Metallic', 'Alpha'):
        for l in list(b.inputs[k].links): nt.links.remove(l)
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    b.inputs['Alpha'].default_value = 1.0
    b.inputs['Sheen Weight'].default_value = sheen
    b.inputs['Coat Weight'].default_value = 0.0
    b.inputs['Specular IOR Level'].default_value = 0.35
    o.data.materials.clear(); o.data.materials.append(m)
    return m


def rest_coords(o):
    mw = o.matrix_world
    return [mw @ v.co for v in o.data.vertices]


def shell(src, name, keep, offset, material, height, base_z=0.0, front=None):
    """a clothing layer made from the model's own surface: copy the vertices `keep`
    selects (keep(p, n, h) with rest world point, world normal, height ratio),
    pushed `offset` metres out along the normal. Keeps the skin weights."""
    o = src.copy(); o.data = src.data.copy(); o.name = name
    for c in src.users_collection: c.objects.link(o)
    o.shape_key_clear() if o.data.shape_keys else None
    mw = o.matrix_world; n3 = mw.to_3x3()
    s = mw.to_scale()[0]
    bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
    dead = []
    for v in bm.verts:
        p = mw @ v.co; n = (n3 @ v.normal).normalized()
        h = (p.z - base_z) / height
        if not keep(p, n, h):
            dead.append(v)
    bmesh.ops.delete(bm, geom=dead, context='VERTS')
    for v in bm.verts:
        w = offset(v, mw, n3) if callable(offset) else offset
        v.co += v.normal * (w / s)
    bm.to_mesh(o.data); bm.free()
    o.data.materials.clear(); o.data.materials.append(material)
    for p in o.data.polygons: p.use_smooth = True
    return o


def inflate(o, amount_fn):
    """push an existing clothing mesh outward (fuller body through clothing only)"""
    mw = o.matrix_world; n3 = mw.to_3x3(); s = mw.to_scale()[0]
    keys = o.data.shape_keys
    bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
    for v in bm.verts:
        p = mw @ v.co; n = (n3 @ v.normal).normalized()
        v.co += v.normal * (amount_fn(p, n) / s)
    bm.to_mesh(o.data); bm.free()


def attach(obj, arm, bone_name):
    """parent a prop to a bone keeping its current world placement"""
    bpy.context.view_layer.update()
    mwo = obj.matrix_world.copy()
    obj.parent = arm; obj.parent_type = 'BONE'; obj.parent_bone = bone_name
    bpy.context.view_layer.update()
    obj.matrix_world = mwo


def stripe_mat(name, base, stripe, bands, rough=0.7):
    """cloth with reflective bands at given rest heights (uses the 'rest_h' attribute)"""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'rest_h'
    acc = None
    for lo, hi in bands:
        g1 = nt.nodes.new('ShaderNodeMath'); g1.operation = 'GREATER_THAN'; g1.inputs[1].default_value = lo
        l1 = nt.nodes.new('ShaderNodeMath'); l1.operation = 'LESS_THAN'; l1.inputs[1].default_value = hi
        nt.links.new(at.outputs['Fac'], g1.inputs[0]); nt.links.new(at.outputs['Fac'], l1.inputs[0])
        mu = nt.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'
        nt.links.new(g1.outputs[0], mu.inputs[0]); nt.links.new(l1.outputs[0], mu.inputs[1])
        if acc is None: acc = mu
        else:
            mx = nt.nodes.new('ShaderNodeMath'); mx.operation = 'MAXIMUM'
            nt.links.new(acc.outputs[0], mx.inputs[0]); nt.links.new(mu.outputs[0], mx.inputs[1]); acc = mx
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'
    mix.inputs[6].default_value = (*base, 1); mix.inputs[7].default_value = (*stripe, 1)
    nt.links.new(acc.outputs[0], mix.inputs[0]); nt.links.new(mix.outputs[2], b.inputs['Base Color'])
    rr = nt.nodes.new('ShaderNodeMapRange'); rr.inputs[3].default_value = rough; rr.inputs[4].default_value = 0.25
    nt.links.new(acc.outputs[0], rr.inputs[0]); nt.links.new(rr.outputs[0], b.inputs['Roughness'])
    # fabric bump
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 400
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.08
    nt.links.new(nz.outputs[0], bp.inputs['Height']); nt.links.new(bp.outputs[0], b.inputs['Normal'])
    return m


def store_rest_h(o, height, base_z=0.0, torso_half=0.21):
    """rest-pose height ratio per vertex (for stripes); T-pose arm vertices get -1 (no torso bands on sleeves)"""
    mw = o.matrix_world
    pts = [mw @ v.co for v in o.data.vertices]
    cx = sum(p.x for p in pts) / len(pts)
    a = o.data.attributes.get('rest_h') or o.data.attributes.new('rest_h', 'FLOAT', 'POINT')
    for i, p in enumerate(pts):
        a.data[i].value = (p.z - base_z) / height if abs(p.x - cx) < torso_half else -1.0


def knit_mat(name, color):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = 0.95
    b.inputs['Sheen Weight'].default_value = 0.1
    tc = nt.nodes.new('ShaderNodeTexCoord')
    wv = nt.nodes.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'X'
    wv.inputs['Scale'].default_value = 260; wv.inputs['Distortion'].default_value = 0.0
    nt.links.new(tc.outputs['Object'], wv.inputs['Vector'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.9
    nt.links.new(wv.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs[0], b.inputs['Normal'])
    return m


def meshes_by_mat(meshes, key):
    return [o for o in meshes if o.data.materials and key.lower() in o.data.materials[0].name.lower()]


def add_dust(m, amount=0.32, color=(0.42, 0.4, 0.37)):
    """grey duct dust over a cloth material (patchy, from noise)"""
    nt = m.node_tree; b = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]
    base = b.inputs['Base Color'].default_value[:]
    src = b.inputs['Base Color'].links[0].from_socket if b.inputs['Base Color'].links else None
    tc = nt.nodes.new('ShaderNodeTexCoord'); nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 14.0; nz.inputs['Detail'].default_value = 6
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    rp = nt.nodes.new('ShaderNodeMapRange'); rp.inputs[1].default_value = 0.35; rp.inputs[2].default_value = 0.7
    rp.inputs[3].default_value = amount * 0.4; rp.inputs[4].default_value = amount
    nt.links.new(nz.outputs[0], rp.inputs[0])
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'
    if src: nt.links.new(src, mx.inputs[6])
    else: mx.inputs[6].default_value = base
    mx.inputs[7].default_value = (*color, 1)
    nt.links.new(rp.outputs[0], mx.inputs[0]); nt.links.new(mx.outputs[2], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 1.0
