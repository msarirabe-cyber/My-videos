"""Import the marine FBX, relink textures, normalise scale, add a fitted humanoid armature and bind with automatic weights.
usage: python marine_rig.py FBX TEXDIR OUT.blend PREVIEW.png
"""
import bpy, sys, os, math
import numpy as np
from mathutils import Vector, Matrix

FBX, TEX, OUT, PREV = sys.argv[1:5]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=FBX)
meshes = [o for o in bpy.data.objects if o.type == 'MESH']

# ---- textures: point every image at the .jpeg files shipped in textures/
cache = {}
for m in bpy.data.materials:
    if not m.use_nodes: continue
    for n in m.node_tree.nodes:
        if n.type != 'TEX_IMAGE' or not n.image or not n.image.filepath: continue
        base = os.path.splitext(os.path.basename(n.image.filepath))[0]
        cand = os.path.join(TEX, base + '.jpeg')
        if not os.path.exists(cand): print('MISSING', base); continue
        if base not in cache:
            im = bpy.data.images.load(os.path.abspath(cand)); im.name = base
            if base.endswith('_NM'): im.colorspace_settings.name = 'Non-Color'
            cache[base] = im
        n.image = cache[base]
for im in list(bpy.data.images):
    if im.users == 0: bpy.data.images.remove(im)
for im in bpy.data.images: print('IMG', im.name, im.size[:], im.colorspace_settings.name)
# untextured parts: brass cartridges, gunmetal buckles
for m in bpy.data.materials:
    if not m.use_nodes: continue
    b = m.node_tree.nodes.get('Principled BSDF')
    if not b: continue
    if m.name.startswith('Bullets'):
        b.inputs['Base Color'].default_value = (0.55, 0.38, 0.12, 1); b.inputs['Metallic'].default_value = 1; b.inputs['Roughness'].default_value = 0.35
    elif m.name.startswith('Metal'):
        b.inputs['Base Color'].default_value = (0.12, 0.12, 0.11, 1); b.inputs['Metallic'].default_value = 1; b.inputs['Roughness'].default_value = 0.45
    else:
        b.inputs['Roughness'].default_value = max(b.inputs['Roughness'].default_value, 0.7)
        b.inputs['Specular IOR Level'].default_value = 0.3

# ---- normalise: 1.83 m tall (helmet included), centred, feet on the ground; apply transforms
CX, Z0, HFILE = -0.031, -1.064, 1.0656 + 1.064
S = 1.83 / HFILE
for o in meshes:
    o.matrix_world = Matrix.Translation((-CX * S, 0, -Z0 * S)) @ Matrix.Scale(S, 4) @ o.matrix_world
bpy.ops.object.select_all(action='DESELECT')
for o in meshes: o.select_set(True)
bpy.context.view_layer.objects.active = meshes[0]
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)


def P(x, y, z):                      # file coords (relative to body centre x) -> normalised scene coords
    return Vector((x * S, y * S, (z - Z0) * S))


# ---- joints measured from the T-pose body mesh (file units, x relative to the body centre line)
J = {
    'hips': P(0, 0.035, 0.0), 'spine': P(0, 0.045, 0.2), 'chest': P(0, 0.045, 0.45), 'neck': P(0, 0.055, 0.68),
    'head': P(0, 0.035, 0.78), 'head_end': P(0, 0.02, 1.03),
}
for sd, sx in (('L', 1), ('R', -1)):
    J[f'clav.{sd}'] = P(sx * 0.03, 0.03, 0.64); J[f'shoulder.{sd}'] = P(sx * 0.17, 0.045, 0.595)
    J[f'elbow.{sd}'] = P(sx * 0.54, 0.035, 0.585); J[f'wrist.{sd}'] = P(sx * 0.86, 0.0, 0.56)
    J[f'hand_end.{sd}'] = P(sx * 1.06, -0.03, 0.51)
    J[f'hip.{sd}'] = P(sx * 0.095, 0.035, -0.02); J[f'knee.{sd}'] = P(sx * 0.17, 0.045, -0.48)
    J[f'ankle.{sd}'] = P(sx * 0.235, 0.085, -0.95); J[f'toe.{sd}'] = P(sx * 0.255, -0.13, -1.02)

arm_d = bpy.data.armatures.new('MarineRig'); arm = bpy.data.objects.new('MarineRig', arm_d)
bpy.context.collection.objects.link(arm)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode='EDIT')
eb = arm_d.edit_bones


def bone(name, h, t, parent=None, connect=False, roll_up=None):
    b = eb.new(name); b.head = J[h] if isinstance(h, str) else h; b.tail = J[t] if isinstance(t, str) else t
    if parent: b.parent = eb[parent]; b.use_connect = connect
    if roll_up is not None: b.align_roll(Vector(roll_up))
    return b


bone('hips', 'hips', 'spine', roll_up=(0, -1, 0))
bone('spine', 'spine', 'chest', 'hips', True, (0, -1, 0))
bone('chest', 'chest', 'neck', 'spine', True, (0, -1, 0))
bone('neck', 'neck', 'head', 'chest', True, (0, -1, 0))
bone('head', 'head', 'head_end', 'neck', True, (0, -1, 0))
for sd in ('L', 'R'):
    bone(f'clavicle.{sd}', f'clav.{sd}', f'shoulder.{sd}', 'chest', False, (0, 0, 1))
    bone(f'upper_arm.{sd}', f'shoulder.{sd}', f'elbow.{sd}', f'clavicle.{sd}', True, (0, 0, 1))
    bone(f'forearm.{sd}', f'elbow.{sd}', f'wrist.{sd}', f'upper_arm.{sd}', True, (0, 0, 1))
    bone(f'hand.{sd}', f'wrist.{sd}', f'hand_end.{sd}', f'forearm.{sd}', True, (0, 0, 1))
    bone(f'thigh.{sd}', f'hip.{sd}', f'knee.{sd}', 'hips', False, (0, -1, 0))
    bone(f'shin.{sd}', f'knee.{sd}', f'ankle.{sd}', f'thigh.{sd}', True, (0, -1, 0))
    bone(f'foot.{sd}', f'ankle.{sd}', f'toe.{sd}', f'shin.{sd}', True, (0, 0, 1))
bpy.ops.object.mode_set(mode='OBJECT')

# ---- bind: automatic (bone heat) weights, mesh by mesh so one failure doesn't block the rest
for o in meshes:
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True); arm.select_set(True); bpy.context.view_layer.objects.active = arm
    bpy.ops.object.parent_set(type='ARMATURE_AUTO')
    unweighted = sum(1 for v in o.data.vertices if not any(g.weight > 0 for g in v.groups))
    print('BIND', o.name, 'groups', len(o.vertex_groups), 'unweighted verts', unweighted, '/', len(o.data.vertices))

# gear should follow the torso only (automatic weights let arm bones grab bandolier/pouch pieces)
ALLOW = {'Bullets1': {'hips', 'spine', 'chest', 'neck', 'clavicle.L', 'clavicle.R'},
         'Pouches_12': {'hips', 'spine'},
         'Metal1': {'hips', 'spine', 'chest'},
         'Helmet2': {'head'}, 'Eyes1': {'head'}}
for o in meshes:
    if o.name not in ALLOW: continue
    keep = ALLOW[o.name]; gi = {g.index: g.name for g in o.vertex_groups}
    for v in o.data.vertices:
        ws = {gi[g.group]: g.weight for g in v.groups}
        tot = sum(w for n, w in ws.items() if n in keep)
        for n, w in ws.items():
            g = o.vertex_groups[n]
            if n not in keep: g.remove([v.index])
            elif tot > 0: g.add([v.index], w / tot, 'REPLACE')
        if tot == 0:
            # nearest allowed bone by distance to bone segment
            best, bd = None, 1e9
            for bn in keep:
                b = arm.data.bones[bn]; a_, c_ = b.head_local, b.tail_local
                d = (v.co - a_); seg = c_ - a_; tt = max(0, min(1, d.dot(seg) / seg.length_squared))
                dist = (v.co - (a_ + seg * tt)).length
                if dist < bd: best, bd = bn, dist
            o.vertex_groups[best].add([v.index], 1.0, 'REPLACE')
    print('GEAR', o.name, 'limited to', sorted(keep))

bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)
print('SAVED', OUT)
