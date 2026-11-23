"""shared helpers for the vent Short: import + normalize assets, materials, lights, camera"""
import bpy, math, os, sys, numpy as np
from mathutils import Vector, Matrix
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
A = os.path.join(REPO, 'assets')
sys.path.insert(0, os.path.join(REPO, 'mocap'))


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def _new_after(fn):
    before = set(bpy.data.objects)
    fn()
    return [o for o in bpy.data.objects if o not in before]


def import_any(path):
    ext = path.rsplit('.', 1)[-1].lower()
    if ext in ('gltf', 'glb'):
        return _new_after(lambda: bpy.ops.import_scene.gltf(filepath=path))
    if ext == 'fbx':
        return _new_after(lambda: bpy.ops.import_scene.fbx(filepath=path))
    if ext in ('usdz', 'usd', 'usdc'):
        objs = _new_after(lambda: bpy.ops.wm.usd_import(filepath=path))
        fix_uvmap_nodes(objs)
        return objs
    raise ValueError(path)


def fix_uvmap_nodes(objs):
    """USD imports name the UV layer 'st0' but UV Map nodes ask for 'UVMap' (-> black textures)"""
    for o in objs:
        if o.type != 'MESH' or not o.data.uv_layers: continue
        uv = o.data.uv_layers[0].name
        for m in o.data.materials:
            if m and m.use_nodes:
                for n in m.node_tree.nodes:
                    if n.type in ('UVMAP', 'NORMAL_MAP') and n.uv_map not in o.data.uv_layers: n.uv_map = uv


def bounds(objs):
    bpy.context.view_layer.update()
    mn = Vector((1e9,) * 3); mx = -mn
    for o in objs:
        if o.type != 'MESH' or o.hide_render:
            continue
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            mn = Vector(map(min, mn, w)); mx = Vector(map(max, mx, w))
    return mn, mx


def group(objs, name):
    """parent all top-level objects under one empty so the asset moves as one"""
    e = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(e)
    for o in objs:
        if o.parent is None:
            o.parent = e
    return e


def normalize(objs, name, length=None, height=None, axis='y', at=(0, 0, 0), rot_z=0.0):
    """scale an asset so its size along `axis` (or height) is real-world, sit it on z=at.z centred at at.xy"""
    root = group(objs, name)
    mn, mx = bounds(objs)
    if height:
        s = height / (mx.z - mn.z)
    else:
        i = 'xyz'.index(axis); s = length / (mx[i] - mn[i])
    root.scale = (s, s, s)
    bpy.context.view_layer.update()
    mn, mx = bounds(objs)
    c = (mn + mx) / 2
    root.location = Vector((at[0] - c.x, at[1] - c.y, at[2] - mn.z))
    # rotate about the new centre
    if rot_z:
        piv = bpy.data.objects.new(name + '_pivot', None)
        bpy.context.scene.collection.objects.link(piv)
        piv.location = Vector((at[0], at[1], at[2]))
        bpy.context.view_layer.update()
        root.parent = piv; root.matrix_parent_inverse = piv.matrix_world.inverted()
        piv.rotation_euler.z = math.radians(rot_z)
        return piv
    return root


def mat(name, color, rough=0.6, metal=0.0, emit=None, estr=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1)
        b.inputs['Emission Strength'].default_value = estr
    return m


def setup_render(res=(540, 960), samples=16, fps=30):
    scn = bpy.context.scene
    scn.render.engine = 'CYCLES'
    scn.cycles.device = 'CPU'
    scn.cycles.samples = samples
    scn.cycles.use_denoising = True
    scn.cycles.max_bounces = 4
    scn.render.use_motion_blur = False
    scn.render.use_persistent_data = True
    scn.render.resolution_x, scn.render.resolution_y = res
    scn.render.resolution_percentage = 100
    scn.render.fps = fps
    scn.view_settings.view_transform = 'AgX'
    scn.view_settings.look = 'AgX - Medium High Contrast'
    return scn


def camera(name='Cam', lens=35):
    cam = bpy.data.objects.new(name, bpy.data.cameras.new(name))
    bpy.context.scene.collection.objects.link(cam)
    cam.data.lens = lens; cam.data.clip_start = 0.02; cam.data.clip_end = 500
    bpy.context.scene.camera = cam
    return cam


def look(cam, loc, target, roll=0.0):
    cam.location = Vector(loc)
    q = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y')
    e = q.to_euler()
    cam.rotation_euler = e
    if roll:
        cam.rotation_euler.rotate_axis('Z', math.radians(roll))


def render_still(path):
    scn = bpy.context.scene
    scn.render.filepath = path
    scn.render.image_settings.file_format = 'JPEG'
    scn.render.image_settings.quality = 90
    bpy.ops.render.render(write_still=True)


def light(kind, loc, energy, color=(1, 1, 1), rot=(0, 0, 0), size=1.0, name=None):
    d = bpy.data.lights.new(name or kind, kind)
    d.energy = energy; d.color = color
    if kind == 'AREA': d.size = size
    if kind in ('POINT', 'SPOT'): d.shadow_soft_size = size
    o = bpy.data.objects.new(name or kind, d)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc; o.rotation_euler = rot
    return o


def aim_light(o, target):
    o.rotation_euler = (Vector(target) - o.location).to_track_quat('-Z', 'Y').to_euler()


def relink_textures(tex_dir):
    """point broken image paths (Desktop/...) at the asset's textures folder by matching file names"""
    files = os.listdir(tex_dir)
    def key(s):
        return os.path.splitext(os.path.basename(s))[0].lower()
    for im in bpy.data.images:
        if not im.filepath or os.path.exists(bpy.path.abspath(im.filepath)):
            continue
        k = key(im.filepath)
        hit = [f for f in files if key(f) == k] or [f for f in files if k.startswith(key(f)) or key(f).startswith(k)]
        if hit:
            im.filepath = os.path.join(tex_dir, hit[0]); im.reload()


def sky_world(top, horizon, strength=1.0, name='sky'):
    w = bpy.data.worlds.new(name); bpy.context.scene.world = w; w.use_nodes = True
    nt = w.node_tree; bg = nt.nodes['Background']
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    nt.links.new(sep.outputs['Z'], ramp.inputs[0])
    ramp.color_ramp.elements[0].position = 0.5; ramp.color_ramp.elements[0].color = (*horizon, 1)
    ramp.color_ramp.elements[1].position = 0.75; ramp.color_ramp.elements[1].color = (*top, 1)
    nt.links.new(ramp.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = strength
    return w
