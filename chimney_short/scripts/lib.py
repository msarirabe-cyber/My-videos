"""Shared helpers for the chimney Short."""
import bpy, bmesh, math, os, sys
import numpy as np
from mathutils import Vector, Matrix, Euler
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.dirname(ROOT)
ASSETS = os.path.join(REPO, "assets")
PH = os.path.join(ROOT, "assets_ph")
TEXD = os.path.join(ROOT, "build", "tex")
sys.path.insert(0, os.path.join(REPO, "mocap")); sys.path.insert(0, os.path.join(REPO, "mocap", "examples"))

def lin(c): return tuple(((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in c)

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def coll(name, parent=None):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name); (parent or bpy.context.scene.collection).children.link(c)
    return c

def put(o, c=None):
    (c or bpy.context.scene.collection).objects.link(o); return o

def mat(name, color, rough=0.5, metal=0.0, emit=None, es=1.0, srgb=True):
    m = bpy.data.materials.new(name); m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    col = lin(color) if srgb else color
    p.inputs["Base Color"].default_value = (*col, 1)
    p.inputs["Roughness"].default_value = rough; p.inputs["Metallic"].default_value = metal
    if emit is not None:
        p.inputs["Emission Color"].default_value = (*(lin(emit) if srgb else emit), 1)
        p.inputs["Emission Strength"].default_value = es
    return m

def emit_mat(name, color, strength):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    e = nt.nodes.new("ShaderNodeEmission"); o = nt.nodes.new("ShaderNodeOutputMaterial")
    e.inputs[0].default_value = (*lin(color), 1); e.inputs[1].default_value = strength
    nt.links.new(e.outputs[0], o.inputs[0]); return m

def pbr_tex(name, stem, scale=1.0, tint=None, rough_mult=1.0, box=True, dark=None):
    """Poly Haven texture set (diff / nor_gl / rough) with box (triplanar-ish) mapping in object space."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes.new; L = nt.links.new
    p = nt.nodes["Principled BSDF"]
    tc = N("ShaderNodeTexCoord"); mp = N("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (scale,) * 3
    L(tc.outputs["Object"], mp.inputs[0])
    def img(suffix, noncolor):
        t = N("ShaderNodeTexImage"); t.image = bpy.data.images.load(os.path.join(PH, f"{stem}_{suffix}_1k.jpg"), check_existing=True)
        if noncolor: t.image.colorspace_settings.name = "Non-Color"
        if box: t.projection = 'BOX'; t.projection_blend = 0.15
        L(mp.outputs[0], t.inputs[0]); return t
    d = img("diff", False); n = img("nor_gl", True); r = img("rough", True)
    col = d.outputs[0]
    if tint:
        mx = N("ShaderNodeMix"); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1
        L(col, mx.inputs[6]); mx.inputs[7].default_value = (*tint, 1); col = mx.outputs[2]
    if dark is not None:   # dark = callable(nt) -> socket giving factor 0..1 of soot
        mx = N("ShaderNodeMix"); mx.data_type = 'RGBA'; L(dark(nt), mx.inputs[0]); L(col, mx.inputs[6])
        mx.inputs[7].default_value = (0.012, 0.010, 0.009, 1); col = mx.outputs[2]
    L(col, p.inputs["Base Color"])
    nm = N("ShaderNodeNormalMap"); L(n.outputs[0], nm.inputs["Color"]); L(nm.outputs[0], p.inputs["Normal"])
    rm = N("ShaderNodeMath"); rm.operation = 'MULTIPLY'; rm.inputs[1].default_value = rough_mult
    L(r.outputs[0], rm.inputs[0]); L(rm.outputs[0], p.inputs["Roughness"])
    return m

def mesh_obj(name, bm, mats=(), c=None):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = put(bpy.data.objects.new(name, me), c)
    for m in mats: me.materials.append(m)
    return o

def box(name, size, loc, m=None, bevel=0.0, rot=(0, 0, 0), c=None, seg=2):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    o = mesh_obj(name, bm, [m] if m else [], c); o.location = loc; o.rotation_euler = rot
    if bevel:
        b = o.modifiers.new("bev", 'BEVEL'); b.width = bevel; b.segments = seg; b.limit_method = 'ANGLE'
    return o

def cyl(name, r, depth, loc, m=None, verts=24, rot=(0, 0, 0), r2=None, c=None, bevel=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=verts, radius1=r, radius2=r if r2 is None else r2, depth=depth)
    for f in bm.faces: f.smooth = True
    o = mesh_obj(name, bm, [m] if m else [], c); o.location = loc; o.rotation_euler = rot
    if bevel:
        b = o.modifiers.new("bev", 'BEVEL'); b.width = bevel; b.segments = 2; b.limit_method = 'ANGLE'
    o.data.shade_smooth() if hasattr(o.data, "shade_smooth") else None
    return o

def smooth_shade(o, angle=40):
    for p in o.data.polygons: p.use_smooth = True
    try:
        o.data.set_sharp_from_angle(angle=math.radians(angle))
    except Exception:
        pass

def bounds(objs):
    dg = bpy.context.evaluated_depsgraph_get(); pts = []
    for o in objs:
        if o.type != 'MESH': continue
        e = o.evaluated_get(dg); me = e.to_mesh()
        co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co)
        mw = np.array(e.matrix_world); pts.append(co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]); e.to_mesh_clear()
    p = np.concatenate(pts); return p.min(0), p.max(0)

def import_any(path):
    before = set(bpy.data.objects)
    if path.endswith(".fbx"): bpy.ops.import_scene.fbx(filepath=path)
    elif path.endswith((".glb", ".gltf")): bpy.ops.import_scene.gltf(filepath=path)
    else: bpy.ops.wm.usd_import(filepath=path)
    return [o for o in bpy.data.objects if o not in before]

def group(objs, name):
    root = put(bpy.data.objects.new(name, None))
    for o in objs:
        if o.parent is None: o.parent = root
    return root

def setup_render(w, h, samples=16):
    s = bpy.context.scene
    s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'
    s.render.resolution_x = w; s.render.resolution_y = h; s.render.resolution_percentage = 100
    s.render.use_motion_blur = False; s.render.fps = 30
    s.cycles.samples = samples; s.cycles.use_denoising = True; s.cycles.use_adaptive_sampling = True
    s.cycles.max_bounces = 4; s.cycles.diffuse_bounces = 2; s.cycles.glossy_bounces = 2
    s.cycles.transparent_max_bounces = 6; s.cycles.transmission_bounces = 2
    s.cycles.light_sampling_threshold = 0.02
    s.view_settings.view_transform = 'Khronos PBR Neutral' if 'Khronos PBR Neutral' in [i.identifier for i in s.view_settings.bl_rna.properties['view_transform'].enum_items] else 'AgX'
    s.view_settings.look = 'None'; s.view_settings.exposure = 0.0
    s.render.image_settings.file_format = 'PNG'

def camera(name="Cam", lens=35):
    c = put(bpy.data.objects.new(name, bpy.data.cameras.new(name))); c.data.lens = lens
    c.data.clip_start = 0.02; c.data.clip_end = 600; bpy.context.scene.camera = c; return c

def aim(cam, loc, target, roll=0.0):
    cam.location = loc
    q = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y')
    if roll: q = q @ Euler((0, 0, math.radians(roll))).to_quaternion()
    cam.rotation_mode = 'QUATERNION'; cam.rotation_quaternion = q

def render(path):
    bpy.context.scene.render.filepath = path; bpy.ops.render.render(write_still=True)
