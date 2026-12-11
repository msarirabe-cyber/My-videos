"""Load a Reallusion Character Creator (CC_Base_*) FBX (e.g. the Canino3d cartoon cast) into Blender:
textures relinked from ../textures, hair/lash opacity working, scaled to a height and stood at `at`.
Face: 69 CC shape keys on CC_Base_Body (+ Tongue / EyeOcclusion / TearLine) - use face(chars, {name: value}).
usage:  import load_cc;  root, arm, meshes = load_cc.load(fbx_path, height=1.78, at=(0,0,0))"""
import bpy, os, re
from mathutils import Vector

def _key(p): return re.sub(r'[^a-z0-9]', '', os.path.splitext(os.path.basename(p))[0].lower())

def load(path, height=1.78, at=(0, 0, 0), name=None):
    before = set(bpy.data.objects); imgs0 = set(bpy.data.images)
    bpy.ops.import_scene.fbx(filepath=path, use_anim=False, ignore_leaf_bones=True)
    new = [o for o in bpy.data.objects if o not in before]
    arm = [o for o in new if o.type == 'ARMATURE'][0]
    if name: arm.name = name
    # relink textures
    tdir = os.path.join(os.path.dirname(os.path.dirname(path)), 'textures')
    lib = {_key(f): os.path.join(tdir, f) for f in os.listdir(tdir)} if os.path.isdir(tdir) else {}
    for im in [i for i in bpy.data.images if i not in imgs0]:
        p = lib.get(_key(im.filepath)) or lib.get(_key(im.name))
        if p: im.filepath = p; im.reload()
    # materials: alpha-cut hair, lashes, tear lines, eye occlusion; no backface glitches
    for o in new:
        if o.type != 'MESH': continue
        for s in o.material_slots:
            m = s.material
            if not m or not m.use_nodes: continue
            b = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
            if b and b.inputs['Alpha'].is_linked or any(k in m.name.lower() for k in ('eyelash', 'tearline', 'occlusion', 'cornea', 'hair', 'scalp', 'taper')):
                m.surface_render_method = 'DITHERED'
            if any(k in m.name.lower() for k in ('tearline', 'occlusion')):
                if b: b.inputs['Alpha'].default_value = 0.0
    meshes = [o for o in new if o.type == 'MESH' and any(md.type == 'ARMATURE' for md in o.modifiers)]
    for o in new:          # loose helper meshes (no skin) stay hidden
        if o.type == 'MESH' and o not in meshes and o.parent is None: o.hide_render = True
    bpy.context.view_layer.update()
    lo, hi = _bounds(meshes)
    s = height / (hi.z - lo.z); arm.scale = [v * s for v in arm.scale]
    bpy.context.view_layer.update(); lo, hi = _bounds(meshes); c = (lo + hi) / 2
    arm.location = arm.location + Vector((at[0] - c.x, at[1] - c.y, at[2] - lo.z))
    bpy.context.view_layer.update()
    return arm, arm, meshes

def _bounds(meshes):
    dg = bpy.context.evaluated_depsgraph_get(); lo = Vector((1e9,) * 3); hi = -lo
    for o in meshes:
        oe = o.evaluated_get(dg)
        for v in oe.to_mesh().vertices:
            w = o.matrix_world @ v.co; lo = Vector(map(min, lo, w)); hi = Vector(map(max, hi, w))
        oe.to_mesh_clear()
    return lo, hi

def face(meshes, values, frame=None):
    """set (and key, if frame) CC face shape keys on every mesh that has them, e.g. {'Mouth_Smile': 0.8}"""
    for o in meshes:
        sk = o.data.shape_keys
        if not sk: continue
        for k, v in values.items():
            kb = sk.key_blocks.get(k)
            if kb:
                kb.value = v
                if frame is not None: kb.keyframe_insert('value', frame=frame)
