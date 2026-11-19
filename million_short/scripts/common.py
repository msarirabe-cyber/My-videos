"""Shared helpers: character loading, materials, rendering setup."""
import bpy, mathutils, math, os
from mathutils import Vector, Matrix, Euler

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = lambda *p: os.path.join(ROOT, *p)

CHAR_SRC = {
    "alice":   ("fbx",  A("assets/dancer/source/Wave Hip Hop Dance (1).fbx"), 1.66),
    "mr":      ("gltf", A("assets/mr_man/scene.gltf"), 1.80),
    "manager": ("gltf", A("assets/cool_man/scene.gltf"), 1.80),
}

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def world_bbox(objs):
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    for o in objs:
        if o.type != 'MESH': continue
        oe = o.evaluated_get(dg)
        me = oe.to_mesh()
        mw = o.matrix_world
        pts += [mw @ v.co for v in me.vertices]
        oe.to_mesh_clear()
    mn = Vector([min(p[i] for p in pts) for i in range(3)])
    mx = Vector([max(p[i] for p in pts) for i in range(3)])
    return mn, mx

class Char:
    pass

def load_char(kind, name):
    fmt, path, height = CHAR_SRC[kind]
    before = set(bpy.data.objects); acts_before = set(bpy.data.actions)
    mats_before = set(bpy.data.materials)
    if fmt == "gltf":
        bpy.ops.import_scene.gltf(filepath=path)
    else:
        bpy.ops.import_scene.fbx(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    for o in list(new):
        if o.type == 'MESH' and o.name.startswith("Icosphere"):
            new.remove(o); bpy.data.objects.remove(o, do_unlink=True)
    # rename materials so each character copy has its own
    for o in new:
        if o.type == 'MESH':
            for slot in o.material_slots:
                if slot.material and slot.material in mats_before:
                    slot.material = slot.material.copy()
    c = Char(); c.name = name; c.kind = kind
    c.arm = [o for o in new if o.type == 'ARMATURE'][0]
    c.meshes = [o for o in new if o.type == 'MESH']
    c.objs = new
    c.actions = {a.name: a for a in bpy.data.actions if a not in acts_before}
    # top-level parent
    root = bpy.data.objects.new("CHAR_" + name, None)
    bpy.context.scene.collection.objects.link(root)
    for o in new:
        if o.parent is None:
            o.parent = root
    c.root = root
    if c.arm.animation_data:
        c.arm.animation_data.action = None
    for pb in c.arm.pose.bones:
        pb.rotation_mode = 'QUATERNION'
        pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0); pb.scale = (1, 1, 1)
    bpy.context.view_layer.update()
    mn, mx = world_bbox(c.meshes)
    s = height / (mx.z - mn.z)
    root.scale = (s, s, s)
    bpy.context.view_layer.update()
    mn, mx = world_bbox(c.meshes)
    root.location = (-(mn.x + mx.x) / 2, -(mn.y + mx.y) / 2, -mn.z)
    bpy.context.view_layer.update()
    c.scale = s
    # bone lookup by mixamo short name
    c.bones = {}
    for b in c.arm.pose.bones:
        n = b.name.split(":")[-1]
        if b.name.startswith("mixamorig:"):
            # strip numeric suffix from gltf names
            parts = n.rsplit("_", 1)
            if len(parts) == 2 and parts[1].isdigit(): n = parts[0]
            c.bones[n] = b
    return c

def principled(name, color, rough=0.5, metal=0.0, emit=None, emit_strength=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*color, 1) if len(color) == 3 else color
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    if emit is not None:
        p.inputs["Emission Color"].default_value = (*emit, 1)
        p.inputs["Emission Strength"].default_value = emit_strength
    return m

def setup_render(w, h, samples=16, engine='CYCLES'):
    s = bpy.context.scene
    s.render.engine = engine
    s.render.resolution_x = w; s.render.resolution_y = h; s.render.resolution_percentage = 100
    s.render.use_motion_blur = False
    s.render.fps = 30
    s.cycles.samples = samples
    s.cycles.use_denoising = True
    s.cycles.use_adaptive_sampling = True
    s.cycles.max_bounces = 4; s.cycles.diffuse_bounces = 2; s.cycles.glossy_bounces = 2
    s.cycles.transparent_max_bounces = 4; s.cycles.transmission_bounces = 2
    s.cycles.device = 'CPU'
    s.view_settings.view_transform = 'Khronos PBR Neutral'
    s.view_settings.look = 'None'; s.view_settings.exposure = -0.2
    s.render.image_settings.file_format = 'PNG'

def add_camera(loc, target, lens=35):
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    bpy.context.scene.collection.objects.link(cam)
    cam.data.lens = lens
    cam.location = loc
    look_at(cam, target)
    bpy.context.scene.camera = cam
    return cam

def look_at(obj, target):
    d = Vector(target) - Vector(obj.location)
    obj.rotation_mode = 'QUATERNION'
    obj.rotation_quaternion = d.to_track_quat('-Z', 'Y')

def render(path):
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
