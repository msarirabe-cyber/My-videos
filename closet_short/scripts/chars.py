"""characters: ONLY the models named in PROMPT.md (cool_man = homeowner, mr_man_walking = 2 officers)"""
from lib import *
import scene_utils as su
import props
CHAR = '/home/user/chars'

def bone(arm, key):
    for b in arm.data.bones:
        n = b.name.split(':')[-1].rsplit('_', 1)[0] if b.name.split('_')[-1].isdigit() else b.name.split(':')[-1]
        if n == key: return b.name
    raise KeyError(key)

def _principled(m):
    return next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')

def recolor(m, color, keep_detail=0.35):
    """replace base colour by `color`, keeping some of the texture's light/dark detail"""
    nt = m.node_tree; b = _principled(m)
    src = b.inputs['Base Color'].links[0].from_socket if b.inputs['Base Color'].is_linked else None
    if src is None:
        b.inputs['Base Color'].default_value = (*color, 1); return
    bw = nt.nodes.new('ShaderNodeRGBToBW'); nt.links.new(src, bw.inputs[0])
    mp = nt.nodes.new('ShaderNodeMapRange'); mp.inputs['To Min'].default_value = 1 - keep_detail; mp.inputs['To Max'].default_value = 1 + keep_detail
    nt.links.new(bw.outputs[0], mp.inputs[0])
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1
    mx.inputs[6].default_value = (*color, 1); nt.links.new(mp.outputs[0], mx.inputs[7])
    nt.links.new(mx.outputs[2], b.inputs['Base Color'])

def two_tone(m, dark_color, light_color, thr=0.42):
    """texture luminance below thr -> dark_color, above -> light_color (keeps shading detail)"""
    nt = m.node_tree; b = _principled(m)
    src = b.inputs['Base Color'].links[0].from_socket
    bw = nt.nodes.new('ShaderNodeRGBToBW'); nt.links.new(src, bw.inputs[0])
    cr = nt.nodes.new('ShaderNodeValToRGB'); nt.links.new(bw.outputs[0], cr.inputs[0])
    e = cr.color_ramp.elements; e[0].position = thr - 0.03; e[0].color = (*dark_color, 1); e[1].position = thr + 0.03; e[1].color = (*light_color, 1)
    mp = nt.nodes.new('ShaderNodeMapRange'); mp.inputs['To Min'].default_value = 0.8; mp.inputs['To Max'].default_value = 1.15
    nt.links.new(bw.outputs[0], mp.inputs[0])
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1
    nt.links.new(cr.outputs[0], mx.inputs[6]); nt.links.new(mp.outputs[0], mx.inputs[7])
    nt.links.new(mx.outputs[2], b.inputs['Base Color'])

def _mats(meshes):
    d = {}
    for o in meshes:
        for s in o.material_slots:
            if s.material: d[s.material.name] = (s.material, o)
    return d

def _uniq(meshes, tag):
    for o in meshes:
        for s in o.material_slots:
            if s.material and not s.material.name.endswith('_' + tag):
                m = s.material.copy(); m.name = s.material.name + '_' + tag; s.material = m

def man(c, at=(0, 0, 0), name='man'):
    """HOMEOWNER - 'Cool Man' (ardhanaputra, CC BY 4.0). Modified: graying hair, dark suit jacket over a white shirt."""
    root, arm, meshes = su.import_character(f'{CHAR}/cool/scene.gltf', 1.69, at, name)
    for o in [root] + list(root.children_recursive): link(o, c)
    _uniq(meshes, name)
    M = _mats(meshes)
    for k, (m, o) in M.items():
        if k.startswith('Wolf3D_Hair'): recolor(m, (0.30, 0.29, 0.28), 0.0); _principled(m).inputs['Base Color'].default_value = (0.3, 0.29, 0.28, 1)
        if k.startswith('Wolf3D_Outfit_Top'):
            t = next(n for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.outputs['Color'].is_linked and
                     any(l.to_socket.name == 'Base Color' for l in n.outputs['Color'].links))
            t.image = bpy.data.images.load(f'{CHAR}/man_top.png', check_existing=True)   # make_textures.py
            b = _principled(m)
            for l in list(b.inputs['Roughness'].links): m.node_tree.links.remove(l)
            b.inputs['Roughness'].default_value = 0.85
            if 'Specular IOR Level' in b.inputs: b.inputs['Specular IOR Level'].default_value = 0.2
        if k.startswith('Wolf3D_Outfit_Bottom'): recolor(m, (0.09, 0.09, 0.1), 0.3)
        if k.startswith('Wolf3D_Outfit_Footwear'): recolor(m, (0.05, 0.04, 0.035), 0.3)
    return root, arm, meshes

def officer(c, variant=1, at=(0, 0, 0), name=None):
    """POLICE OFFICERS - 'Mr Man Walking' (Instinto Ideal Studio, CC BY 4.0). Modified: navy uniform, cap, belt,
    variant 1: moustache, no glasses, black hair; variant 2: clean-shaven, glasses, graying hair, slightly taller."""
    name = name or f'officer{variant}'
    root, arm, meshes = su.import_character(f'{CHAR}/mr/scene.gltf', 1.74 if variant == 1 else 1.79, at, name)
    for o in [root] + list(root.children_recursive): link(o, c)
    _uniq(meshes, name)
    M = _mats(meshes)
    for k, (m, o) in M.items():
        if k.startswith('Topmat'): recolor(m, (0.035, 0.05, 0.13), 0.25)
        if k.startswith('Bottommat'): recolor(m, (0.03, 0.04, 0.1), 0.3)
        if k.startswith('Shoesmat'): recolor(m, (0.02, 0.02, 0.02), 0.3)
        if k.startswith('Hairmat'): recolor(m, (0.05, 0.045, 0.04) if variant == 1 else (0.35, 0.34, 0.33), 0.4)
        if k.startswith('Beardmat'): o.hide_render = True; o.hide_viewport = True
        if k.startswith('Moustachemat') and variant == 2: o.hide_render = True; o.hide_viewport = True
        if k.startswith('Moustachemat') and variant == 1: recolor(m, (0.05, 0.045, 0.04), 0.4)
        if k.startswith('Eyewearmat') and variant == 1: o.hide_render = True; o.hide_viewport = True
    # cap on the head bone, belt on the hips bone (rest pose fitted)
    gear = officer_gear(c, root, arm, meshes, name)
    return root, arm, meshes, gear

def _rest_verts(meshes):
    pts = []
    dg = bpy.context.evaluated_depsgraph_get()
    for o in meshes:
        if o.hide_render: continue
        e = o.evaluated_get(dg); me = e.to_mesh()
        co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co)
        mw = np.array(e.matrix_world); pts.append(co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]); e.to_mesh_clear()
    return np.concatenate(pts)

def officer_gear(c, root, arm, meshes, name):
    bpy.context.view_layer.update()
    P = _rest_verts(meshes)
    top = P[:, 2].max()
    head = P[P[:, 2] > top - 0.12]
    hc = head.mean(0); hr = (np.ptp(head[:, 0]) + np.ptp(head[:, 1])) / 4
    cap = props.police_cap(c, name + '_cap')
    s = (hr + 0.012) / 0.105; cap.scale = (s, s * 1.05, s)
    cap.location = (hc[0], hc[1] + 0.005, top - 0.075)
    # belt at the trouser waist
    floor = P[:, 2].min(); H = top - floor
    zb = floor + 0.565 * H
    band = P[(np.abs(P[:, 2] - zb) < 0.02) & (np.abs(P[:, 0] - hc[0]) < 0.3)]
    cx, cy = band[:, 0].mean(), band[:, 1].mean()
    rx, ry = np.ptp(band[:, 0]) / 2, np.ptp(band[:, 1]) / 2
    blk = flat('belt_black', (0.02, 0.02, 0.02), 0.35)
    belt = cyl(name + '_belt', (cx, cy, zb), 1.0, 0.05, blk, verts=40); belt.scale = (rx + 0.008, ry + 0.008, 1)
    link(belt, c)
    pouch = []
    for i, ang in enumerate([-0.5, 0.5, 2.6]):
        p = box(f'{name}_pouch{i}', (cx + (rx + 0.025) * math.sin(ang), cy - (ry + 0.025) * math.cos(ang), zb - 0.03), (0.06, 0.045, 0.09), blk, c, rot_z=ang, bevel=0.01)
        pouch.append(p)
    skin_to_bone(cap, arm, bone(arm, 'Head'))
    for o in [belt] + pouch: skin_to_bone(o, arm, bone(arm, 'Hips'))
    return dict(cap=cap, belt=belt, pouches=pouch)

def skin_to_bone(o, arm, bname):
    """rigidly attach a prop mesh to one bone via an Armature modifier (call in rest pose)"""
    bpy.context.view_layer.update()
    me = o.data; me.transform(o.matrix_world)              # vertices -> world
    me.transform(arm.matrix_world.inverted())              # -> armature space
    o.matrix_world = Matrix.Identity(4)
    o.parent = arm; o.matrix_parent_inverse = Matrix.Identity(4); o.matrix_basis = Matrix.Identity(4)
    vg = o.vertex_groups.new(name=bname); vg.add(range(len(me.vertices)), 1.0, 'REPLACE')
    md = o.modifiers.new('arm', 'ARMATURE'); md.object = arm

def _parent_to_bone(o, arm, bname):
    mw = o.matrix_world.copy()
    o.parent = arm; o.parent_type = 'BONE'; o.parent_bone = bname
    bpy.context.view_layer.update()
    o.matrix_world = mw

CATH = '/home/user/cath/cf/source/e6ac2dc2-58a1-4f85-96ee-4a76c6e9dc0d.fbx'

def woman_option(c, at=(0, 0, 0), name='woman', height=1.56):
    """OPTION ONLY - waiting for the owner's OK (dancer-girl.zip has no license).
    'Catherine (Fun)' (Vladislav Kolesnikov, CC BY 4.0, already credited in earlier videos).
    Modified: graying hair, plain worn clothes (make_woman_texture.py)."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=CATH)
    new = [o for o in bpy.data.objects if o not in before]
    arm = [o for o in new if o.type == 'ARMATURE'][0]
    root = bpy.data.objects.new(name, None); c.objects.link(root)
    for o in new:
        link(o, c)
        if o.parent is None: o.parent = root
        if o.animation_data: o.animation_data.action = None
    meshes = [o for o in new if o.type == 'MESH']
    for m in meshes:
        for s in m.material_slots:
            mm = s.material.copy(); s.material = mm
            b = _principled(mm)
            t = next((n for n in mm.node_tree.nodes if n.type == 'TEX_IMAGE'), None)
            if t is None:
                t = mm.node_tree.nodes.new('ShaderNodeTexImage'); mm.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
            t.image = bpy.data.images.load('/home/user/cath/woman_tex.png', check_existing=True)
            b.inputs['Roughness'].default_value = 0.75
    for pb in arm.pose.bones:
        pb.location = (0, 0, 0); pb.rotation_quaternion = (1, 0, 0, 0); pb.rotation_euler = (0, 0, 0)
    bpy.context.view_layer.update()
    lo, hi = su.mesh_bounds(meshes)
    s = height / (hi[2] - lo[2]); root.scale = (s, s, s); bpy.context.view_layer.update()
    lo, hi = su.mesh_bounds(meshes); cc = (lo + hi) / 2
    root.location = Vector((at[0] - cc[0], at[1] - cc[1], at[2] - lo[2])); bpy.context.view_layer.update()
    return root, arm, meshes
