"""shared helpers for 'I Disappeared' (3D remake)"""
import bpy, bmesh, os, math, numpy as np, zipfile
from mathutils import Vector, Euler
import sys as _sys
_sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "mocap"))
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
CACHE = os.environ.get('DIS_CACHE', '/tmp/dis_cache')

def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def render_setup(res=(540, 960), engine='EEVEE', samples=32):
    s = bpy.context.scene
    s.render.resolution_x, s.render.resolution_y = res
    s.render.resolution_percentage = 100
    s.render.fps = 30
    s.render.use_motion_blur = False
    if engine == 'EEVEE':
        s.render.engine = 'BLENDER_EEVEE_NEXT'
        e = s.eevee
        e.taa_render_samples = samples
        e.use_shadows = True
        e.use_raytracing = True
        e.ray_tracing_method = 'SCREEN'
        e.use_volumetric_shadows = True
        e.volumetric_tile_size = '8'
        e.volumetric_samples = 48
    else:
        s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'
        s.cycles.samples = samples; s.cycles.use_denoising = True
        s.cycles.max_bounces = 6
        s.render.use_persistent_data = True   # keep static scene data between frames (faster)
    s.view_settings.view_transform = 'AgX'
    s.view_settings.look = 'AgX - Medium High Contrast'
    if not s.world:
        s.world = bpy.data.worlds.new('World')
    s.world.use_nodes = True
    return s

def world(color, strength=1.0):
    w = bpy.context.scene.world
    bg = w.node_tree.nodes['Background']
    bg.inputs[0].default_value = (*color, 1); bg.inputs[1].default_value = strength

def new_coll(name):
    c = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c); return c

def _fix_usd_mesh(o):
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(o.data); bm.free()

def import_asset(path, name=None):
    """import gltf/fbx/usdz; returns (root_empty, [new objects]). usdz is extracted to CACHE so textures persist."""
    path = os.path.join(REPO, path) if not os.path.isabs(path) else path
    before = set(bpy.data.objects)
    if path.endswith(('.gltf', '.glb')):
        bpy.ops.import_scene.gltf(filepath=path)
    elif path.endswith('.fbx'):
        bpy.ops.import_scene.fbx(filepath=path)
    elif path.endswith('.usdz'):
        d = os.path.join(CACHE, os.path.basename(path)[:-5])
        if not os.path.exists(os.path.join(d, 'scene.usdc')):
            os.makedirs(d, exist_ok=True); zipfile.ZipFile(path).extractall(d)
        bpy.ops.wm.usd_import(filepath=os.path.join(d, 'scene.usdc'))
    new = [o for o in bpy.data.objects if o not in before]
    if path.endswith('.usdz'):
        for o in new:
            if o.type == 'MESH': _fix_usd_mesh(o)
    root = bpy.data.objects.new(name or os.path.basename(path), None)
    bpy.context.scene.collection.objects.link(root)
    for o in new:
        if o.parent is None: o.parent = root
    return root, new

def world_bounds(objs):
    P = []
    for o in objs:
        if o.type == 'MESH' and not o.hide_render:
            P += [o.matrix_world @ Vector(c) for c in o.bound_box]
    P = np.array(P); return P.min(0), P.max(0)

def mat(name, color, rough=0.6, metal=0.0, emit=None, emit_strength=0.0, alpha=1.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = emit_strength
    if alpha < 1:
        b.inputs['Alpha'].default_value = alpha
        m.blend_method = 'BLEND' if hasattr(m, 'blend_method') else None
    return m

def emission_mat(name, color, strength):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    e = nt.nodes.new('ShaderNodeEmission'); o = nt.nodes.new('ShaderNodeOutputMaterial')
    e.inputs[0].default_value = (*color, 1); e.inputs[1].default_value = strength
    nt.links.new(e.outputs[0], o.inputs[0]); return m

def light(kind, loc, energy, color=(1, 1, 1), size=0.2, rot=None, name=None, spot=None, coll=None):
    ld = bpy.data.lights.new(name or kind, kind); ld.energy = energy; ld.color = color
    if kind in ('POINT', 'SPOT'): ld.shadow_soft_size = size
    if kind == 'AREA': ld.size = size
    if kind == 'SUN': ld.angle = size
    if kind == 'SPOT' and spot: ld.spot_size = math.radians(spot[0]); ld.spot_blend = spot[1]
    o = bpy.data.objects.new(name or kind, ld); (coll or bpy.context.scene.collection).objects.link(o)
    o.location = loc
    if rot: o.rotation_euler = rot
    return o

def aim_obj(o, target):
    o.rotation_euler = (Vector(target) - o.location).to_track_quat('-Z', 'Y').to_euler()

def camera(name='Cam', lens=35):
    c = bpy.data.objects.new(name, bpy.data.cameras.new(name)); bpy.context.scene.collection.objects.link(c)
    c.data.lens = lens; c.data.clip_start = 0.02; c.data.clip_end = 5000
    c.data.sensor_fit = 'VERTICAL' ; c.data.sensor_height = 24
    bpy.context.scene.camera = c; return c

def look(cam, pos, target, roll=0.0):
    cam.location = pos
    q = (Vector(target) - Vector(pos)).to_track_quat('-Z', 'Y')
    cam.rotation_euler = q.to_euler()
    if roll: cam.rotation_euler.rotate_axis('Z', math.radians(roll))

def render_still(path):
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)

def hips_pos(arm):
    import re
    pb = [b for b in arm.pose.bones if re.fullmatch(r'(mixamorig:)?Hips(_\d+)?', b.name)][0]
    return arm.matrix_world @ pb.head
