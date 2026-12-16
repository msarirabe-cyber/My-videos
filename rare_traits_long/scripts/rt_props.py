"""rare_traits_long - downloaded props (credits in assets/ASSETS.md). Each loader returns one empty that holds the prop,
sized to real-world size, standing on z=0 with its front facing -Y."""
import bpy, os, math
from mathutils import Vector
A = '/home/user/My-videos/assets/props/'


def _new_objs(before):
    return [o for o in bpy.data.objects if o.name not in before]


def _wrap(objs, name, size, axis, yaw=0.0):
    """parent the imported objects under an empty, scale so the bounding box's `axis` extent is `size` metres,
    centre in x/y and put the bottom on z=0"""
    bpy.context.view_layer.update()
    meshes = [o for o in objs if o.type == 'MESH']
    pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    ext = hi - lo; s = size / ext['xyz'.index(axis)]
    root = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(root)
    cen = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))
    for o in objs:
        if o.parent is None or o.parent not in objs:
            mw = o.matrix_world.copy(); o.parent = root; o.matrix_world = mw
            o.location -= cen
    inner = bpy.data.objects.new(name + '_fix', None); bpy.context.scene.collection.objects.link(inner)
    for o in list(root.children):
        mw = o.matrix_world.copy(); o.parent = inner; o.matrix_world = mw
    inner.parent = root; inner.scale = (s, s, s); inner.rotation_euler = (0, 0, math.radians(yaw))
    print('PROP', name, 'raw extent', tuple(round(v, 3) for v in ext), 'scale', round(s, 4), flush=True)
    return root


def _obj(path):
    before = set(o.name for o in bpy.data.objects)
    bpy.ops.wm.obj_import(filepath=path, forward_axis='NEGATIVE_Z', up_axis='Y')
    return _new_objs(before)


def piano(name='piano'):
    """Realistic Custom Concert Grand Piano by mert16art (CC BY 4.0), about 2.7 m long"""
    before = set(o.name for o in bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=A + 'grand_piano_mert16art/scene.gltf')
    objs = _new_objs(before)
    for o in objs:                                   # its textures carry an empty alpha: make every surface solid
        if o.type != 'MESH': continue
        for m in o.data.materials:
            if not m or not m.use_nodes: continue
            m.blend_method = 'OPAQUE'
            for n in m.node_tree.nodes:
                if n.type == 'BSDF_PRINCIPLED':
                    for l in list(n.inputs['Alpha'].links): m.node_tree.links.remove(l)
                    n.inputs['Alpha'].default_value = 1.0
    return _wrap(objs, name, 2.7, 'y', 0.0)


def school_desk(name='desk'):
    """School Desk and Chair by Pharion (CC BY 3.0), appended from the .blend (no scripts run)"""
    before = set(o.name for o in bpy.data.objects)
    with bpy.data.libraries.load(A + 'school_desk_pharion/SchoolDesk.blend', link=False) as (src, dst):
        dst.objects = [n for n in src.objects]
    objs = []
    for o in dst.objects:
        if o is None: continue
        if o.type in ('CAMERA', 'LIGHT'): bpy.data.objects.remove(o); continue
        bpy.context.scene.collection.objects.link(o); objs.append(o)
    return _wrap(objs, name, 0.76, 'z', 0.0)


def donation_chair(name='dchair'):
    """Relax Chair by semhustej (CC0) - a reclining chair, used as the blood donation chair"""
    return _wrap(_obj(A + 'relax_chair_semhustej/relaxChair.obj'), name, 1.6, 'y', 0.0)


def waiting_chair(name='wchair'):
    """Classroom chair by exL (CC0) - rows of them are the waiting chairs"""
    return _wrap(_obj(A + 'classroom_chair_exl/plasticChair.obj'), name, 0.85, 'z', 0.0)


def headphones(name='phones'):
    """Headphones by Alaskaman (CC0), about 19 cm tall"""
    return _wrap(_obj(A + 'headphones_alaskaman/headphones.obj'), name, 0.19, 'z', 0.0)


def whiteboard():
    """the mobile whiteboard (redsymbzone, CC0), about 1.9 m tall, board face toward -Y"""
    return _wrap(_obj(A + 'whiteboard_redsymbzone/whiteBoard.obj'), 'whiteboard', 1.9, 'z', 0.0)
