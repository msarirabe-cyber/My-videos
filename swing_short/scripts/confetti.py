"""Load the confetti left by beats 4-5 (swing_short/parts/confetti_810.json) into another segment's scene.
    import confetti; pieces = confetti.load(json_path, idiot_arm, pivot=info['swing']['pivot'])
Pieces that landed on the idiot are parented to his bone (they move with him), pieces on the swing to the swing
pivot, pieces on the grass stay where they are. 'fly' pieces (2 at 8.10 s) are dropped unless keep_flying=True.
Call AFTER the idiot's action is assigned, at any frame: the bone-relative offset is pose independent."""
import json, bpy, bmesh, math
from mathutils import Matrix


def _mesh(size, curl):
    me = bpy.data.meshes.new('ConfettiPiece')
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=2, y_segments=1, size=0.5)
    for v in bm.verts:
        v.co.x *= size[0]; v.co.y *= size[1]; v.co.z = curl * math.sin(v.co.x / (size[0] / 2) * math.pi / 2)
    bm.to_mesh(me); bm.free()
    return me


def _mats(colors):
    out = []
    for k, c in enumerate(colors):
        m = bpy.data.materials.new(f'Confetti{k}'); m.use_nodes = True
        b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Roughness'].default_value = 0.55
        out.append(m)
    return out


def load(path, idiot_arm, pivot=None, keep_flying=False):
    d = json.load(open(path))
    me = _mesh(d['size_m'], d['curl_m']); mats = _mats(d['colors']); me.materials.append(mats[0])
    scn = bpy.context.scene; objs = []
    for e in d['pieces']:
        if e['state'] == 'fly' and not keep_flying:
            continue
        o = bpy.data.objects.new(f"Confetti{e['id']:03d}", me); scn.collection.objects.link(o)
        o.material_slots[0].link = 'OBJECT'; o.material_slots[0].material = mats[e['color']]
        if e['state'] == 'body':
            pb = idiot_arm.pose.bones[e['bone']]
            o.parent = idiot_arm; o.parent_type = 'BONE'; o.parent_bone = e['bone']
            bpy.context.view_layer.update()
            o.matrix_world = idiot_arm.matrix_world @ pb.matrix @ Matrix(e['local_to_bone'])
        elif e['state'] == 'swing' and pivot is not None:
            o.parent = pivot; o.matrix_parent_inverse = Matrix.Identity(4)
            o.matrix_basis = Matrix(e['local_to_pivot'])
        else:
            o.matrix_world = Matrix(e['world'])
        objs.append(o)
    bpy.context.view_layer.update()
    return objs
