"""Characters for the museum short.
GUARD  : The Fool (assets/characters/the_fool, CC BY 4.0) + face rig (fool_face.py) in a grey
         security uniform: grey-blue shirt, charcoal trousers. Cap / badge /
         radio / belt / pocket are props (props.py).
MANAGER: Cool Man (assets/characters/cool_man, CC BY 4.0) re-coloured into a dark suit.
VISITORS: two re-coloured Cool Man copies, far away in shot 1 only."""
import bpy, os, sys, math
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
MH = os.path.join(REPO, 'assets/characters/makehuman_man')
sys.path.insert(0, os.path.join(MH, 'scripts'))
sys.path.insert(0, os.path.join(REPO, 'mocap')); sys.path.insert(0, os.path.join(REPO, 'mocap', 'examples'))
import look
import scene_utils as su

SHIRT = (0.075, 0.088, 0.11)      # uniform grey-blue
TROUSERS = (0.035, 0.037, 0.042)  # charcoal


def load_guard():
    """The Fool with the face rig (assets/characters/the_fool/the_fool_face_rig.blend), re-clothed in a
    grey-blue uniform shirt (long sleeves) and charcoal trousers; shoes, skin and hair kept."""
    import bmesh
    path = os.path.join(REPO, 'assets/characters/the_fool/the_fool_face_rig.blend')
    with bpy.data.libraries.load(path, link=False) as (src, dst):
        dst.objects = list(src.objects)
    for o in dst.objects:
        if o is not None: bpy.context.scene.collection.objects.link(o)
    rig = bpy.data.objects['Fool']; rig.name = 'Guard'
    lp = bpy.data.objects['Fool.body']
    mats = lp.data.materials; src = mats[0]
    shirt = _plain_cloth('Guard_shirt', SHIRT, src, 0.22, 0.88)
    pants = _plain_cloth('Guard_trousers', TROUSERS, src, 0.25, 0.8)
    for m in mats:
        if m and m.name.startswith(('Fool_skin', 'Fool_hair')):
            b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
            for l in list(b.inputs['Metallic'].links): m.node_tree.links.remove(l)
            b.inputs['Metallic'].default_value = 0.0
    mats.append(shirt); mats.append(pants); i_shirt, i_pants = len(mats) - 2, len(mats) - 1
    names = [g.name for g in lp.vertex_groups]
    B = lambda n: rig.matrix_world @ rig.data.bones[n].head_local
    hem_z = B('Hips').z + 0.075
    mw = lp.matrix_world
    bm = bmesh.new(); bm.from_mesh(lp.data); dl = bm.verts.layers.deform.verify()
    skin_i = [i for i, m in enumerate(mats) if m and m.name.startswith(('Fool_skin', 'Fool_hair'))]
    for f in bm.faces:
        acc = {}
        for v in f.verts:
            for g, w in v[dl].items(): acc[names[g]] = acc.get(names[g], 0) + w
        if not acc: continue
        dom = max(acc, key=acc.get)
        if f.material_index in skin_i and not dom.startswith(('forearm', 'upper_arm')):
            continue
        if dom.startswith(('foot', 'toe', 'heel')): continue
        if dom.startswith(('hand', 'index', 'middle', 'ring', 'pinky', 'thumb')) and f.material_index in skin_i: continue
        if dom.startswith(('forearm', 'upper_arm', 'shoulder', 'breast', 'Spine', 'Neck', 'spine')):
            f.material_index = i_shirt; continue
        if dom.startswith(('thigh', 'shin', 'pelvis')):
            f.material_index = i_pants; continue
        if f.material_index in skin_i: continue
        p = mw @ f.calc_center_median()
        f.material_index = i_shirt if p.z > hem_z else i_pants
    bm.to_mesh(lp.data); bm.free()
    return rig


def _plain_cloth(name, color, src, noise=0.2, rough=0.9):
    """fabric: flat colour x knit noise, atlas normal map kept"""
    m = src.copy(); m.name = name; nt = m.node_tree; N, L = nt.nodes, nt.links
    b = [n for n in N if n.type == 'BSDF_PRINCIPLED'][0]
    for inp in ('Base Color', 'Metallic', 'Roughness'):
        for l in list(b.inputs[inp].links): L.remove(l)
    b.inputs['Metallic'].default_value = 0.0; b.inputs['Roughness'].default_value = rough
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 420; nz.inputs['Detail'].default_value = 6
    mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = noise
    mx.inputs[6].default_value = (*color, 1); L.new(nz.outputs['Color'], mx.inputs[7])
    L.new(mx.outputs[2], b.inputs['Base Color'])
    if 'Sheen Weight' in b.inputs: b.inputs['Sheen Weight'].default_value = 0.0
    for k in ('Coat Weight', 'Transmission Weight', 'Subsurface Weight'):
        if k in b.inputs:
            for l in list(b.inputs[k].links): L.remove(l)
            b.inputs[k].default_value = 0.0
    b.inputs['Specular IOR Level'].default_value = 0.3
    return m


def _tint(mat, rgb, rough=None, keep=0.25):
    """multiply the base texture toward a flat colour (keep = how much texture detail stays)"""
    nt = mat.node_tree
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    if not b.inputs['Base Color'].links:
        b.inputs['Base Color'].default_value = (*rgb, 1); return
    src = b.inputs['Base Color'].links[0].from_socket
    bw = nt.nodes.new('ShaderNodeRGBToBW'); nt.links.new(src, bw.inputs[0])
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = 1 - keep; mr.inputs['To Max'].default_value = 1 + keep
    mr.inputs['From Min'].default_value = 0.0; mr.inputs['From Max'].default_value = 0.6
    nt.links.new(bw.outputs[0], mr.inputs[0])
    m = nt.nodes.new('ShaderNodeMix'); m.data_type = 'RGBA'; m.blend_type = 'MULTIPLY'
    m.inputs['Factor'].default_value = 1.0; m.inputs[6].default_value = (*rgb, 1)
    nt.links.new(mr.outputs[0], m.inputs[7]); nt.links.new(m.outputs[2], b.inputs['Base Color'])
    if rough is not None:
        for l in list(b.inputs['Roughness'].links): nt.links.remove(l)
        b.inputs['Roughness'].default_value = rough
    for l in list(b.inputs['Metallic'].links): nt.links.remove(l)
    b.inputs['Metallic'].default_value = 0.0


COOL = os.path.join(REPO, 'assets/characters/cool_man/scene.gltf')


def load_coolman(name, top, bottom, shoes=(0.02, 0.02, 0.02), hair=None, at=(0, 0, 0), glasses=True):
    root, arm, meshes = su.import_character(COOL, 1.80, at=at, name=name + '_root')
    arm.name = name
    for o in meshes + [c for c in root.children_recursive if c.type == 'MESH']:
        o.name = name + '.' + (o.data.materials[0].name.split('.')[0].replace('Wolf3D_', '') if o.data.materials else 'x')
        for i, m in enumerate(o.data.materials):
            if m is None: continue
            m2 = m.copy(); o.data.materials[i] = m2; m2.name = name + '_' + m.name
            n = m.name
            if 'Outfit_Top' in n: _tint(m2, top, 0.75, 0.3)
            elif 'Outfit_Bottom' in n: _tint(m2, bottom, 0.8, 0.3)
            elif 'Footwear' in n: _tint(m2, shoes, 0.45, 0.3)
            elif 'Hair' in n and hair: _tint(m2, hair, 0.6, 0.4)
            elif 'Glasses' in n and not glasses: o.hide_render = True; o.hide_viewport = True
    return root, arm
