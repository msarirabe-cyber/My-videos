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

def swimwear(arm, meshes, color=(0.75, 0.08, 0.05), top=None, bottom=None, offset=0.007):
    """Strip to swim trunks: hide clothes + shoes, and grow board shorts out of the body mesh
    (hip region of the skin, pushed out along the normals) so they deform with the same skin weights.
    top/bottom: heights (m, rest pose standing) of the waistband and the hem; default from the body height."""
    import bmesh
    body = next(o for o in meshes if o.name.startswith('CC_Base_Body'))
    for o in meshes:
        n = o.name.lower()
        if any(k in n for k in ('shirt', 'pants', 'shoe', 'sock', 'jacket', 'hoodie', 'top', 'shorts', 'dress', 'skirt')):
            o.hide_render = True; o.hide_viewport = True
    lo, hi = _bounds([body]); H = hi.z - lo.z
    top = lo.z + 0.585 * H if top is None else top
    bottom = lo.z + 0.335 * H if bottom is None else bottom
    tr = body.copy(); tr.data = body.data.copy(); tr.name = 'swim_trunks'
    bpy.context.scene.collection.objects.link(tr)
    if tr.data.shape_keys: tr.shape_key_clear()
    keep = {i for i, s in enumerate(tr.material_slots) if s.material and s.material.name.split('.')[0] in ('Std_Skin_Body', 'Std_Skin_Leg')}
    mw = tr.matrix_world
    bm = bmesh.new(); bm.from_mesh(tr.data)
    kill = [f for f in bm.faces if f.material_index not in keep or not all(bottom <= (mw @ v.co).z <= top for v in f.verts)]
    bmesh.ops.delete(bm, geom=kill, context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bm.normal_update()
    s = 1.0 / max(mw.to_scale())
    span = top - bottom
    for v in bm.verts:   # looser toward the hem, like board shorts
        u = max(0.0, min(1.0, (top - (mw @ v.co).z) / span))
        v.co += v.normal * (offset + 0.018 * u ** 1.5) * s
    for f in bm.faces: f.material_index = 0
    bm.to_mesh(tr.data); bm.free()
    # skin that was under the clothes: drop the normal maps (they show seams where the clothes used to hide them)
    for sl in body.material_slots:
        mm = sl.material
        if mm and mm.use_nodes and mm.name.split('.')[0] in ('Std_Skin_Body', 'Std_Skin_Arm', 'Std_Skin_Leg'):
            bs = next((n for n in mm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
            if bs:
                for l in list(bs.inputs['Normal'].links): mm.node_tree.links.remove(l)
    tr.data.materials.clear()
    m = bpy.data.materials.new('swim_trunks'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = 0.7; b.inputs['Sheen Weight'].default_value = 0.3
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 400
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.15
    nt.links.new(nz.outputs[0], bp.inputs['Height']); nt.links.new(bp.outputs[0], b.inputs['Normal'])
    tr.data.materials.append(m)
    so = tr.modifiers.new('thick', 'SOLIDIFY'); so.thickness = 0.003 * s; so.offset = 1
    bpy.context.view_layer.update()
    meshes.append(tr)
    return tr
