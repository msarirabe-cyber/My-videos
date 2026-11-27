"""Shared helpers for the gator short."""
import bpy, bmesh, math, os, sys
from mathutils import Vector, Matrix, Euler
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
VID = os.path.join(REPO, 'gator_short')
BUILD = os.path.join(VID, 'build')
ASSETS = os.path.join(REPO, 'assets')
TEX = os.path.join(BUILD, 'tex')
sys.path.insert(0, os.path.join(REPO, 'mocap'))

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def bounds(objs):
    mn = Vector((1e9,) * 3); mx = -mn
    for o in objs:
        if o.type != 'MESH':
            continue
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            mn = Vector(map(min, mn, w)); mx = Vector(map(max, mx, w))
    return mn, mx

def new_objects(before):
    return [o for o in bpy.data.objects if o.name not in before]

def import_any(path):
    before = set(o.name for o in bpy.data.objects)
    ext = path.lower().rsplit('.', 1)[1]
    if ext == 'usdz' or ext == 'usdc':
        bpy.ops.wm.usd_import(filepath=path)
    elif ext == 'fbx':
        bpy.ops.import_scene.fbx(filepath=path)
    elif ext == 'blend':
        with bpy.data.libraries.load(path, link=False) as (src, dst):
            dst.objects = src.objects
        for o in dst.objects:
            if o is not None:
                bpy.context.scene.collection.objects.link(o)
    else:
        bpy.ops.import_scene.gltf(filepath=path)
    return new_objects(before)

def wrap(objs, name):
    """parent top-level objects under one empty; returns the empty"""
    e = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(e)
    for o in objs:
        if o.parent is None and o is not e:
            o.parent = e
    return e

def save(path):
    bpy.ops.wm.save_as_mainfile(filepath=path, compress=True)

def append_root(path, root_name):
    """append everything from a prepared blend; return its root empty"""
    objs = import_any(path)
    for o in objs:
        if o.name.startswith(root_name) and o.parent is None:
            return o, objs
    raise RuntimeError('no root ' + root_name)

def mat_simple(name, color, rough=0.5, metal=0.0, emit=None, emit_str=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1)
        b.inputs['Emission Strength'].default_value = emit_str
    return m

def mat_tex(name, folder, rough=None, scale=1.0, tint=None):
    """Poly Haven texture set in TEX/<folder>: diff/rough/nor jpgs, box-projected in object space"""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (scale, scale, scale)
    nt.links.new(tc.outputs['UV'], mp.inputs['Vector'])
    d = os.path.join(TEX, folder)
    def img(kind, non_color=False):
        for f in os.listdir(d):
            if kind in f.lower():
                t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(d, f))
                if non_color: t.image.colorspace_settings.name = 'Non-Color'
                nt.links.new(mp.outputs['Vector'], t.inputs['Vector'])
                return t
    c = img('diff')
    if c:
        if tint:
            mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'
            mx.inputs['Factor'].default_value = 1.0
            nt.links.new(c.outputs['Color'], mx.inputs['A']); mx.inputs['B'].default_value = (*tint, 1)
            nt.links.new(mx.outputs['Result'], b.inputs['Base Color'])
        else:
            nt.links.new(c.outputs['Color'], b.inputs['Base Color'])
    r = img('rough', True)
    if r and rough is None: nt.links.new(r.outputs['Color'], b.inputs['Roughness'])
    elif rough is not None: b.inputs['Roughness'].default_value = rough
    n = img('nor_gl', True)
    if n:
        nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 0.6
        nt.links.new(n.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    return m

def cube_uv(obj, size=1.0):
    """world-size box UVs so tiled textures keep real scale"""
    bpy.context.view_layer.objects.active = obj
    me = obj.data
    bm = bmesh.new(); bm.from_mesh(me)
    uv = bm.loops.layers.uv.verify()
    S = obj.matrix_world.to_3x3()
    for f in bm.faces:
        n = S @ f.normal; ax = max(range(3), key=lambda i: abs(n[i]))
        for l in f.loops:
            p = obj.matrix_world @ l.vert.co
            u, v = [(p.y, p.z), (p.x, p.z), (p.x, p.y)][ax]
            l[uv].uv = (u / size, v / size)
    bm.to_mesh(me); bm.free()

def render_settings(res=(720, 1280), samples=24, engine='CYCLES'):
    sc = bpy.context.scene
    sc.render.engine = engine
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.fps = 30
    sc.render.use_motion_blur = False
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2
    sc.cycles.transmission_bounces = 4; sc.cycles.transparent_max_bounces = 8
    sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.05
    sc.cycles.device = 'CPU'
    sc.render.threads_mode = 'AUTO'
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.render.image_settings.file_format = 'PNG'
    sc.render.use_persistent_data = True
