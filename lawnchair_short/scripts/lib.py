"""Lawn Chair Larry - shared helpers: asset import (normalised to metres, on the floor), render setup."""
import bpy, re, os, sys, math, gzip, numpy as np
from mathutils import Vector, Matrix, Euler
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
A = os.path.join(REPO, 'assets')
WORK = os.path.join(REPO, 'lawnchair_short', 'work')
sys.path.insert(0, os.path.join(REPO, 'mocap')); sys.path.insert(0, os.path.join(REPO, 'mocap', 'examples'))

def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def wbounds(objs):
    bpy.context.view_layer.update()
    pts = []
    for o in objs:
        if o.type == 'MESH' and len(o.data.vertices):
            co = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', co)
            mw = np.array(o.matrix_world); pts.append(co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3])
    p = np.concatenate(pts); return p.min(0), p.max(0)

def descendants(o):
    out = [o]
    for c in o.children: out += descendants(c)
    return out

def _wrap(new, name):
    """parent all new top-level objects to one empty"""
    root = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(root)
    for o in new:
        if o.parent is None: o.parent = root
    return root

def normalise(root, length=None, height=None, axis=None, yaw=0.0):
    """scale so the given world extent matches, centre on XY, put the lowest point on z=0"""
    ms = [o for o in descendants(root) if o.type == 'MESH']
    root.rotation_euler = (0, 0, yaw)
    lo, hi = wbounds(ms); d = hi - lo
    if height: s = height / d[2]
    elif length: s = length / (d[axis] if axis is not None else max(d[0], d[1]))
    else: s = 1
    root.scale = [v * s for v in root.scale]
    lo, hi = wbounds(ms); c = (lo + hi) / 2
    root.location = Vector(root.location) + Vector((-c[0], -c[1], -lo[2]))
    bpy.context.view_layer.update()
    return root

def imp(path, name, kind=None):
    before = set(bpy.data.objects)
    kind = kind or os.path.splitext(path)[1].lower()
    if kind in ('.gltf', '.glb'): bpy.ops.import_scene.gltf(filepath=path)
    elif kind == '.fbx': bpy.ops.import_scene.fbx(filepath=path)
    else: bpy.ops.wm.usd_import(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        if o.type in ('LIGHT', 'CAMERA'): bpy.data.objects.remove(o)
    new = [o for o in bpy.data.objects if o not in before]
    return _wrap(new, name), new

def meshes(root): return [o for o in descendants(root) if o.type == 'MESH']

def bsdf(m): return m.node_tree.nodes.get('Principled BSDF')

def new_mat(name, color, rough=0.6, metal=0.0, alpha=1.0, emit=None, trans=0.0, spec=0.5, coat=0.0, sss=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = bsdf(m)
    b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal; b.inputs['Alpha'].default_value = alpha
    b.inputs['Specular IOR Level'].default_value = spec
    b.inputs['Transmission Weight'].default_value = trans; b.inputs['Coat Weight'].default_value = coat
    if sss: b.inputs['Subsurface Weight'].default_value = sss; b.inputs['Subsurface Radius'].default_value = (.1, .1, .1)
    if emit: b.inputs['Emission Color'].default_value = (*emit[:3], 1); b.inputs['Emission Strength'].default_value = emit[3]
    return m

def tint(m, color, mix=1.0, sat=None, val=None):
    """recolour a textured material: multiply the base-colour texture (optionally desaturated) by `color`"""
    nt = m.node_tree; b = bsdf(m); inp = b.inputs['Base Color']
    if not inp.links:
        inp.default_value = (*color, 1); return
    src = inp.links[0].from_socket
    hsv = nt.nodes.new('ShaderNodeHueSaturation'); hsv.inputs['Saturation'].default_value = 0.0 if sat is None else sat
    hsv.inputs['Value'].default_value = 1.0 if val is None else val
    nt.links.new(src, hsv.inputs['Color'])
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = mix
    nt.links.new(hsv.outputs['Color'], mx.inputs[6]); mx.inputs[7].default_value = (*color, 1)
    nt.links.new(mx.outputs[2], inp)

def assign(o, m):
    o.data.materials.clear(); o.data.materials.append(m)

def smooth(o, angle=40):
    for p in o.data.polygons: p.use_smooth = True
    try:
        md = o.modifiers.new('wn', 'WEIGHTED_NORMAL'); md.keep_sharp = True
    except Exception: pass

def join(objs, name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join(); o = bpy.context.view_layer.objects.active; o.name = name; return o

def mesh_obj(name, verts, faces, mat=None, uvs=None):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts], [], [tuple(f) for f in faces]); me.update()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    if mat: me.materials.append(mat)
    return o

# ---------------------------------------------------------------- render
def setup_render(w=720, h=1280, samples=48, engine='CYCLES'):
    s = bpy.context.scene; s.render.engine = engine
    s.render.resolution_x = w; s.render.resolution_y = h; s.render.resolution_percentage = 100
    s.render.use_motion_blur = False; s.render.fps = 30
    if engine == 'CYCLES':
        c = s.cycles; c.samples = samples; c.use_denoising = True; c.use_adaptive_sampling = True; c.adaptive_threshold = 0.05
        c.max_bounces = 5; c.diffuse_bounces = 2; c.glossy_bounces = 3; c.transmission_bounces = 5; c.transparent_max_bounces = 8
        c.caustics_reflective = False; c.caustics_refractive = False; c.sample_clamp_indirect = 4
        s.render.threads_mode = 'AUTO'
    s.view_settings.view_transform = 'Filmic'; s.view_settings.look = 'Medium High Contrast'
    return s

def sky(sun_elev=50, sun_rot=140, strength=1.0, dusk=False, turbidity=2.5):
    """procedural physical sky (Nishita) + a real sun lamp - used until the Poly Haven HDRI is in"""
    s = bpy.context.scene; w = bpy.data.worlds.new('sky'); s.world = w; w.use_nodes = True; nt = w.node_tree
    nt.nodes.clear(); out = nt.nodes.new('ShaderNodeOutputWorld'); bg = nt.nodes.new('ShaderNodeBackground')
    t = nt.nodes.new('ShaderNodeTexSky'); t.sky_type = 'NISHITA'; t.sun_elevation = math.radians(sun_elev)
    t.sun_rotation = math.radians(sun_rot); t.sun_disc = False; t.air_density = 1.0; t.dust_density = turbidity; t.ozone_density = 1.5
    nt.links.new(t.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 0.12 * strength
    nt.links.new(bg.outputs[0], out.inputs[0])
    sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 4.0 * strength * (0.5 if dusk else 1); sun.angle = math.radians(1.5)
    sun.color = (1, .62, .38) if dusk else (1, .96, .9)
    so = bpy.data.objects.new('sun', sun); s.collection.objects.link(so)
    az = math.radians(sun_rot); el = math.radians(sun_elev)
    d = Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el)))   # direction TO the sun
    so.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    return so

def camera(loc, target, lens=35, name='cam'):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.clip_start = 0.02; cd.clip_end = 30000
    co = bpy.data.objects.new(name, cd); bpy.context.scene.collection.objects.link(co)
    co.location = loc; co.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.camera = co; return co

def area(loc, target, size, energy, color=(1, 1, 1)):
    l = bpy.data.lights.new('area', 'AREA'); l.size = size; l.energy = energy; l.color = color
    o = bpy.data.objects.new('area', l); bpy.context.scene.collection.objects.link(o)
    o.location = loc; o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o

def render(path):
    bpy.context.scene.render.filepath = path; bpy.ops.render.render(write_still=True)

def wrap(root, name=None):
    """freeze a normalised model under a fresh parent at the origin, so setting .location later can't undo the floor offset"""
    w = bpy.data.objects.new(name or root.name + '_w', None); bpy.context.scene.collection.objects.link(w); root.parent = w
    for k in root.keys(): w[k] = root[k]
    return w

def dup(root, name=None):
    """linked copy of a whole hierarchy (shares mesh data - cheap instances)"""
    def rec(o, parent):
        c = o.copy(); bpy.context.scene.collection.objects.link(c); c.parent = parent
        if parent is not None: c.matrix_parent_inverse = o.matrix_parent_inverse.copy()
        for ch in o.children: rec(ch, c)
        return c
    c = rec(root, None)
    if name: c.name = name
    return c

def final_render():
    """FINAL quality chosen by the owner: HIGH = true 1080x1920 (no upscale), medium samples, denoised"""
    return setup_render(1080, 1920, samples=96)
