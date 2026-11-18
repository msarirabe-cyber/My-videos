"""Character loading + normalisation (feet on z=0, facing -Y, given height)."""
import bpy, os
from mathutils import Vector, Matrix

ROOT = os.environ.get('TP_ASSETS', '')
EXTRA = os.environ.get('TP_EXTRA', '')

SRC = {
 'worker':   ('usd',  'assets/man_player/scene.usdc', 1.80),
 'ceo':      ('fbx',  'assets/dave-business/source/e6ac2dc2-58a1-4f85-96ee-4a76c6e9dc0d.fbx', 1.84),
 'customer': ('fbx',  'assets/catherine-fun/source/e6ac2dc2-58a1-4f85-96ee-4a76c6e9dc0d.fbx', 1.70),
 'engineer': ('obj',  'assets/iwi-male-character-04/source/inner/IWI-Character-04/IWI-Character-04.obj', 1.80),
 'coolman':  ('gltfx','cool_man/scene.gltf', 1.78),
 'mrman':    ('gltfx','mr_man_walking/scene.gltf', 1.78),
 'topmodel': ('gltfx','man_top_model/scene.gltf', 1.83),
 'runner':   ('gltfx','runing_characters/scene.gltf', 1.75),
 'dancer':   ('fbxx', 'dancer-girl/source/Wave Hip Hop Dance (1).fbx', 1.66),
}

def _import(kind, path):
    before = set(bpy.data.objects)
    if kind.startswith('usd'): bpy.ops.wm.usd_import(filepath=path)
    elif kind.startswith('fbx'): bpy.ops.import_scene.fbx(filepath=path)
    elif kind.startswith('gltf'): bpy.ops.import_scene.gltf(filepath=path)
    elif kind.startswith('obj'): bpy.ops.wm.obj_import(filepath=path)
    return [o for o in bpy.data.objects if o not in before]

def mesh_bbox(objs):
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    mn = Vector((1e9,)*3); mx = -mn
    for o in objs:
        if o.type != 'MESH': continue
        e = o.evaluated_get(dg)
        mw = o.matrix_world
        for v in e.data.vertices:
            w = mw @ v.co
            mn = Vector(map(min, mn, w)); mx = Vector(map(max, mx, w))
    return mn, mx

def load(name, rest=True):
    kind, rel, height = SRC[name]
    base = EXTRA if kind in ('gltfx','fbxx') else ROOT
    objs = _import(kind, os.path.join(base, rel))
    for o in list(objs):
        if o.name.startswith('Icosphere') and o.type == 'MESH' and not o.modifiers:
            objs.remove(o); bpy.data.objects.remove(o)
    arms = [o for o in objs if o.type == 'ARMATURE']
    if rest and name != 'worker':
        for a in arms: a.data.pose_position = 'REST'
    root = bpy.data.objects.new('CH_' + name, None)
    bpy.context.scene.collection.objects.link(root)
    tops = [o for o in objs if o.parent is None]
    for o in tops:
        o.parent = root
    meshes = [o for o in objs if o.type == 'MESH']
    fix_alpha(meshes)
    mn, mx = mesh_bbox(meshes)
    s = height / (mx.z - mn.z)
    root.scale = (s, s, s)
    root.location = (-(mn.x + mx.x) / 2 * s, -(mn.y + mx.y) / 2 * s, -mn.z * s)
    bpy.context.view_layer.update()
    return root, objs


KEEP_ALPHA = ('scalp', 'hair', 'lash', 'brow', 'beard', 'moustache', 'glass', 'cornea', 'tear', 'occlusion', 'eyewear')


def fix_alpha(meshes):
    """Opaque materials must not take alpha from their RGBA textures."""
    seen = set()
    for o in meshes:
        for m in o.data.materials:
            if not m or m.name in seen or not m.use_nodes:
                continue
            seen.add(m.name)
            if any(k in m.name.lower() for k in ('skin', 'body')):
                for n in m.node_tree.nodes:
                    if n.type == 'BSDF_PRINCIPLED':
                        for l in list(n.inputs['Metallic'].links):
                            m.node_tree.links.remove(l)
                        n.inputs['Metallic'].default_value = 0.0
            if any(k in m.name.lower() for k in KEEP_ALPHA):
                continue
            for n in m.node_tree.nodes:
                if n.type == 'BSDF_PRINCIPLED':
                    a = n.inputs['Alpha']
                    for l in list(a.links):
                        m.node_tree.links.remove(l)
                    a.default_value = 1.0
            try:
                m.surface_render_method = 'DITHERED'
                m.blend_method = 'OPAQUE'
            except Exception:
                pass
