"""closet short - shared helpers (materials, asset import, house build)"""
import bpy, bmesh, math, os, sys
import numpy as np
from mathutils import Vector, Matrix, Euler
REPO = '/home/user/My-videos'
PH = os.environ.get('PH_DIR', '/home/user/ph')
sys.path.insert(0, REPO + '/mocap'); sys.path.insert(0, REPO + '/mocap/examples')

def coll(name):
    c = bpy.data.collections.get(name)
    if not c:
        c = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c)
    return c

def link(o, c):
    for cc in list(o.users_collection): cc.objects.unlink(o)
    c.objects.link(o)

# ---------------- materials
def flat(name, color, rough=0.6, metal=0.0, emit=None, estr=1.0, alpha=1.0, trans=0.0):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = estr
    if alpha < 1: b.inputs['Alpha'].default_value = alpha; m.blend_method = 'BLEND'
    if trans: b.inputs['Transmission Weight'].default_value = trans
    return m

def _img(path, non_color=False):
    im = bpy.data.images.load(path, check_existing=True)
    if non_color: im.colorspace_settings.name = 'Non-Color'
    return im

def tex_nodes(nt, folder, scale=1.0, coords='world', tint=None, rot90=False):
    """returns (color_socket, rough_socket, normal_socket) using box projection"""
    N = nt.nodes; L = nt.links
    tc = N.new('ShaderNodeTexCoord')
    if coords == 'world':
        g = N.new('ShaderNodeNewGeometry'); src = g.outputs['Position']
    elif coords == 'uv':
        src = tc.outputs['UV']
    else:
        src = tc.outputs['Object']
    mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (scale, scale, scale)
    if rot90: mp.inputs['Rotation'].default_value = (0, 0, math.pi / 2)
    L.new(src, mp.inputs['Vector'])
    out = []
    # tangent-space normal maps need UVs; many imported model meshes have none (renders black) -> uv only
    for f, nc in (('Diffuse.jpg', False), ('Rough.jpg', True), ('nor_gl.jpg', True) if coords == 'uv' else ('__none__', True)):
        p = f'{PH}/{folder}/{f}'
        if not os.path.exists(p): out.append(None); continue
        t = N.new('ShaderNodeTexImage'); t.image = _img(p, nc)
        if coords != 'uv': t.projection = 'BOX'; t.projection_blend = 0.25
        L.new(mp.outputs['Vector'], t.inputs['Vector']); out.append(t)
    col = out[0].outputs['Color']
    if tint:
        mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'
        mx.inputs['Factor'].default_value = 1.0; mx.inputs[7].default_value = (*tint, 1)
        L.new(col, mx.inputs[6]); col = mx.outputs[2]
    nrm = None
    if out[2]:
        nm = N.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 0.6
        L.new(out[2].outputs['Color'], nm.inputs['Color']); nrm = nm.outputs['Normal']
    return col, (out[1].outputs['Color'] if out[1] else None), nrm

def tex(name, folder, scale=1.0, coords='world', tint=None, rough=None, rot90=False):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    c, r, n = tex_nodes(nt, folder, scale, coords, tint, rot90)
    nt.links.new(c, b.inputs['Base Color'])
    if r and rough is None: nt.links.new(r, b.inputs['Roughness'])
    elif rough is not None: b.inputs['Roughness'].default_value = rough
    if n: nt.links.new(n, b.inputs['Normal'])
    return m

def shoji_paper():
    m = bpy.data.materials.get('shoji_paper')
    if m: return m
    m = bpy.data.materials.new('shoji_paper'); m.use_nodes = True; nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.93, 0.9, 0.82, 1); b.inputs['Roughness'].default_value = 0.9
    b.inputs['Transmission Weight'].default_value = 0.0
    b.inputs['Subsurface Weight'].default_value = 0.0
    # translucent paper: mix diffuse with translucent
    tr = nt.nodes.new('ShaderNodeBsdfTranslucent'); tr.inputs['Color'].default_value = (1.0, 0.95, 0.85, 1)
    mx = nt.nodes.new('ShaderNodeMixShader'); mx.inputs['Fac'].default_value = 0.45
    out = nt.nodes['Material Output']
    nt.links.new(b.outputs[0], mx.inputs[1]); nt.links.new(tr.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs['Surface'])
    return m

# ---------------- geometry
def box(name, center, size, mat=None, c=None, rot_z=0.0, bevel=0.0):
    me = bpy.data.meshes.new(name); o = bpy.data.objects.new(name, me)
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts: v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    bm.to_mesh(me); bm.free()
    o.location = center; o.rotation_euler = (0, 0, rot_z)
    if mat: me.materials.append(mat)
    (c or bpy.context.scene.collection).objects.link(o)
    if bevel:
        md = o.modifiers.new('bv', 'BEVEL'); md.width = bevel; md.segments = 2
    # uv for tex(coords='uv')
    me.uv_layers.new()
    return o

def cyl(name, center, r, h, mat=None, c=None, verts=24, axis='Z'):
    me = bpy.data.meshes.new(name); o = bpy.data.objects.new(name, me)
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=verts, radius1=r, radius2=r, depth=h)
    bm.to_mesh(me); bm.free(); o.location = center
    if axis == 'X': o.rotation_euler = (0, math.pi / 2, 0)
    if axis == 'Y': o.rotation_euler = (math.pi / 2, 0, 0)
    if mat: me.materials.append(mat)
    for p in me.polygons: p.use_smooth = True
    (c or bpy.context.scene.collection).objects.link(o)
    return o

def join(objs, name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join(); o = objs[0]; o.name = name
    # keep the parts' coordinates as given: origin back at (0,0,0)
    o.data.transform(o.matrix_basis); o.matrix_basis = Matrix.Identity(4)
    return o

def import_gltf(path, c=None, loc=(0, 0, 0), rot_z=0.0, scale=1.0, name=None):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new(name or os.path.basename(path), None)
    (c or bpy.context.scene.collection).objects.link(root)
    for o in new:
        if c: link(o, c)
        if o.parent is None: o.parent = root
    root.location = loc; root.rotation_euler = (0, 0, rot_z); root.scale = (scale,) * 3
    return root, new

def ph_model(asset, **kw):
    return import_gltf(f'{PH}/{asset}/{asset}.gltf', **kw)

def bounds(objs):
    bpy.context.view_layer.update()
    pts = []
    for o in objs:
        if o.type != 'MESH': continue
        for c in o.bound_box: pts.append(o.matrix_world @ Vector(c))
    a = np.array(pts); return a.min(0), a.max(0)

def world_hdri(name='kloofendal_48d_partly_cloudy_puresky', strength=1.0, rot_deg=0.0):
    sc = bpy.context.scene
    w = bpy.data.worlds.new('world_' + name); sc.world = w; w.use_nodes = True; nt = w.node_tree
    env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(f'{PH}/{name}_2k.hdr', check_existing=True)
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Rotation'].default_value = (0, 0, math.radians(rot_deg))
    nt.links.new(tc.outputs['Generated'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], env.inputs['Vector'])
    bg = nt.nodes['Background']; nt.links.new(env.outputs['Color'], bg.inputs['Color']); bg.inputs['Strength'].default_value = strength
    return w
