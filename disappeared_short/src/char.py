"""Hero character: Cool Man (assets/characters/cool_man) restyled for 'I Disappeared'.
style='tee'   : blue tee + jeans (coat skirt, hood, gloves, glasses removed)
style='hoodie': black hoodie + jeans (coat recoloured black, skirt cut to hoodie length)
"""
import bpy, bmesh, numpy as np, os, math
from mathutils import Vector, Matrix
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))

def _fabric(name, color, rough=0.85, bump=0.25, scale=180.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Sheen Weight'].default_value = 0.3
    tc = nt.nodes.new('ShaderNodeTexCoord'); n = nt.nodes.new('ShaderNodeTexNoise')
    n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = 6
    nt.links.new(tc.outputs['Object'], n.inputs['Vector'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = 0.002
    nt.links.new(n.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    # tiny colour variation so it never looks flat
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
    mix.inputs['Factor'].default_value = 0.25; mix.inputs['A'].default_value = (*color, 1)
    nt.links.new(n.outputs['Color'], mix.inputs['B']); nt.links.new(mix.outputs['Result'], b.inputs['Base Color'])
    return m

def _delete_verts(obj, pred):
    me = obj.data; M = obj.matrix_world
    names = {g.index: g.name for g in obj.vertex_groups}
    bm = bmesh.new(); bm.from_mesh(me)
    dl = bm.verts.layers.deform.active
    kill = []
    for v in bm.verts:
        w = v[dl] if dl else {}
        dom = names[max(w.items(), key=lambda kv: kv[1])[0]] if w else ''
        if pred(M @ v.co, dom): kill.append(v)
    bmesh.ops.delete(bm, geom=kill, context='VERTS'); bm.to_mesh(me); bm.free()

def _slim(obj, arm, k_torso, k_arm):
    """pull cloth verts toward their bone (coat is bulky; tee/hoodie hug the body more)"""
    names = {g.index: g.name for g in obj.vertex_groups}
    bones = {b.name: (Vector(b.head_local), Vector(b.tail_local)) for b in arm.data.bones}
    Mi = obj.matrix_world.inverted() @ arm.matrix_world   # armature space -> mesh space
    for v in obj.data.vertices:
        if not v.groups: continue
        g = max(v.groups, key=lambda g: g.weight); n = names[g.group]
        if n not in bones: continue
        h, t = (Mi @ bones[n][0]), (Mi @ bones[n][1])
        if 'Arm' in n: k = k_arm
        elif any(s in n for s in ('Spine', 'Hips', 'Shoulder')): k = k_torso
        else: continue
        d = t - h; L = d.length_squared
        u = max(0.0, min(1.0, (v.co - h).dot(d) / L)) if L > 0 else 0
        c = h + d * u
        if any(s in n for s in ('Spine', 'Hips')):   # torso: shrink around a vertical axis only
            off = v.co - c; off.z = 0
            v.co = v.co - off * (1 - k)
        else:
            v.co = c + (v.co - c) * k

def _skin_hands(obj, skin_mat):
    """glove part of the coat mesh -> skin (fingerless gloves removed)"""
    names = {g.index: g.name for g in obj.vertex_groups}
    obj.data.materials.append(skin_mat); si = len(obj.data.materials) - 1
    hv = set()
    for v in obj.data.vertices:
        if v.groups:
            g = max(v.groups, key=lambda g: g.weight)
            if 'Hand' in names[g.group]: hv.add(v.index)
    for p in obj.data.polygons:
        if sum(1 for i in p.vertices if i in hv) * 2 >= len(p.vertices): p.material_index = si

def unparent_hips(arm):
    """the glTF rig has a 'rootJoint' bone above Hips that mocap.write_action keys with the
    heading rotation, which then rotates the hips translation too (wrong place for heading != 0).
    Detach Hips from it (rest pose unchanged)."""
    import re
    vl = bpy.context.view_layer
    prev = vl.objects.active
    for o in bpy.context.selected_objects: o.select_set(False)
    arm.select_set(True); vl.objects.active = arm
    bpy.ops.object.mode_set(mode='EDIT')
    for eb in arm.data.edit_bones:
        if re.fullmatch(r'(mixamorig:)?Hips(_\d+)?', eb.name) and eb.parent is not None:
            eb.parent = None
    bpy.ops.object.mode_set(mode='OBJECT')
    arm.select_set(False); vl.objects.active = prev

def import_hero(style='tee', name='Hero', height=1.78):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(REPO, 'assets/characters/cool_man/scene.gltf'))
    new = [o for o in bpy.data.objects if o not in before]
    arm = [o for o in new if o.type == 'ARMATURE'][0]
    root = arm
    while root.parent: root = root.parent
    root.name = name
    for o in new:
        if o.animation_data: o.animation_data.action = None
    parts = {}
    for o in new:
        if o.type != 'MESH': continue
        if not o.data.materials:      # glTF bone-shape helper
            bpy.data.objects.remove(o, do_unlink=True); continue
        parts[o.data.materials[0].name.split('.')[0].replace('Wolf3D_', '')] = o
    bpy.data.objects.remove(parts.pop('Glasses'), do_unlink=True)
    unparent_hips(arm)
    top = parts['Outfit_Top']
    glove_mat = top.data.materials[0].copy(); glove_mat.name = 'glove_orig'
    if style == 'tee':
        # cut coat to a tee: no skirt, no hood/collar
        _delete_verts(top, lambda p, d: p.z < 0.95 or 'UpLeg' in d or 'Head' in d.replace('Hand','') and 'Hand' not in d or 'Neck' in d or (p.z > 1.42 and p.y > 0.085) or (p.z > 1.50 and p.y > 0.03))
        top.data.materials[0] = _fabric('tee_blue', (0.10, 0.22, 0.50))
        _slim(top, arm, 0.86, 0.78)
    else:
        _delete_verts(top, lambda p, d: p.z < 0.90 or 'UpLeg' in d)
        top.data.materials[0] = _fabric('hoodie_black', (0.010, 0.010, 0.011), rough=0.95)
        top.data.materials[0].node_tree.nodes['Principled BSDF'].inputs['Sheen Weight'].default_value = 0.05
        _slim(top, arm, 0.93, 0.88)
    _skin_hands(top, glove_mat)   # the model's own fingerless gloves (clean geometry), not recoloured skin
    # jeans: keep their texture, push toward denim blue
    jb = parts['Outfit_Bottom'].data.materials[0]
    pb = jb.node_tree.nodes.get('Principled BSDF')
    tex = [l.from_node for l in pb.inputs['Base Color'].links]
    if tex:
        nt = jb.node_tree; mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
        mix.inputs['Factor'].default_value = 1.0; mix.inputs['B'].default_value = (0.55, 0.75, 1.3, 1)
        nt.links.new(tex[0].outputs['Color'], mix.inputs['A']); nt.links.new(mix.outputs['Result'], pb.inputs['Base Color'])
    # hair: very dark brown
    hm = parts['Hair'].data.materials[0]; hb = hm.node_tree.nodes.get('Principled BSDF')
    for l in list(hb.inputs['Base Color'].links): hm.node_tree.links.remove(l)
    hb.inputs['Base Color'].default_value = (0.018, 0.012, 0.009, 1); hb.inputs['Roughness'].default_value = 0.55
    bpy.context.view_layer.update()
    return root, arm, parts

def add_sad_face(parts):
    """shape key 'sad' on the head mesh: mouth corners down, inner brows up, outer brows down,
    upper lids slightly lowered (the model ships without facial shape keys)"""
    sk = parts['Skin']; me = sk.data
    if not me.shape_keys: sk.shape_key_add(name='Basis')
    key = sk.shape_key_add(name='sad', from_mix=False)
    M = sk.matrix_world; Mi = M.inverted().to_3x3()
    def g(p, c, r): return math.exp(-((p - c).length_squared) / (2 * r * r))
    import math as _m
    for v, kv in zip(me.vertices, key.data):
        p = M @ v.co
        if p.y > -0.06: continue
        d = Vector((0, 0, 0))
        for sx in (-1, 1):
            d += Vector((-sx * 0.0015, 0.0005, -0.0045)) * g(p, Vector((sx * 0.024, -0.104, 1.592)), 0.009)   # mouth corners down
            d += Vector((0, 0, 0.0035)) * g(p, Vector((sx * 0.014, -0.112, 1.700)), 0.009)                    # inner brows up
            d += Vector((0, 0, -0.0025)) * g(p, Vector((sx * 0.045, -0.100, 1.697)), 0.010)                   # outer brows down
            d += Vector((0, 0, -0.0015)) * g(p, Vector((sx * 0.032, -0.108, 1.678)), 0.007)                   # heavy upper lids
        d += Vector((0, 0.001, 0.0015)) * g(p, Vector((0, -0.116, 1.575)), 0.008)                             # chin pushes up (pout)
        kv.co = v.co + Mi @ (d * 1.5)
    key.value = 0.0
    return key

def split_hood(parts, arm):
    """separate the hood-down part of the hoodie into its own object (to hide it when the hood goes up)"""
    top = parts['Outfit_Top']
    names = {g.index: g.name for g in top.vertex_groups}
    M = top.matrix_world
    bpy.ops.object.select_all(action='DESELECT')
    me = top.data
    for p in me.polygons:
        p.select = False
    sel = set()
    for v in me.vertices:
        g = max(v.groups, key=lambda g: g.weight) if v.groups else None
        n = names[g.group] if g else ''
        w = M @ v.co
        if (('Neck' in n or 'Head' in n) and w.y > 0.02) or (w.z > 1.42 and w.y > 0.09):
            sel.add(v.index)
    for p in me.polygons:
        p.select = all(i in sel for i in p.vertices)
    vl = bpy.context.view_layer; vl.objects.active = top; top.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_mode(type='FACE')
    bpy.ops.object.mode_set(mode='OBJECT')
    for p in me.polygons: p.select = all(i in sel for i in p.vertices)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.separate(type='SELECTED'); bpy.ops.object.mode_set(mode='OBJECT')
    hood_down = [o for o in bpy.context.selected_objects if o != top][0]; hood_down.name = 'HoodDown'
    top.select_set(False); hood_down.select_set(False)
    return hood_down

def hood_up(parts, arm, mat_):
    """hood raised over the head: a cloth shell around head + hair, open at the face, parented to the head bone"""
    import re
    hb = [b for b in arm.data.bones if re.fullmatch(r'(mixamorig:)?Head(_\d+)?', b.name)][0]
    hw = arm.matrix_world @ hb.head_local
    bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=24, radius=1, location=(0, 0, 0))
    h = bpy.context.object; h.name = 'HoodUp'
    me = h.data
    bm = bmesh.new(); bm.from_mesh(me)
    # head + hair envelope (m): a bit wider than the hair, longer at the back, drapes to the neck
    for v in bm.verts:
        x, y, z = v.co
        sx, sy = 0.112, 0.138
        v.co = Vector((x * sx * (1 + 0.15 * max(0, -z)), y * sy - 0.055, z * 0.158 + 0.10))
    for v in bm.verts:
        if v.co.y < -0.12 and v.co.z > 0.13: v.co.y -= 0.02
    # face opening: remove front faces whose centre is in front and between chin and brow
    kill = [f for f in bm.faces if f.calc_center_median().y < -0.10 and -0.07 < f.calc_center_median().z < 0.16 and abs(f.calc_center_median().x) < 0.08]
    kill += [f for f in bm.faces if f.calc_center_median().z < -0.02 and f.calc_center_median().y < -0.05]
    bmesh.ops.delete(bm, geom=list(set(kill)), context='FACES')
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    tex = bpy.data.textures.new('hoodfolds', 'CLOUDS'); tex.noise_scale = 0.05
    dp = h.modifiers.new('folds', 'DISPLACE'); dp.texture = tex; dp.strength = 0.012; dp.mid_level = 0.5
    so = h.modifiers.new('thick', 'SOLIDIFY'); so.thickness = 0.012; so.offset = 1
    sb = h.modifiers.new('sub', 'SUBSURF'); sb.levels = 1; sb.render_levels = 2
    h.data.materials.append(mat_)
    h.parent = arm; h.parent_type = 'BONE'; h.parent_bone = hb.name
    # bone space: place the shell centre on the head (bone head + up along the bone)
    h.matrix_world = Matrix.Translation(hw) @ Matrix.Identity(4)
    return h

def tuck_hair(parts, arm, hood):
    """shape key 'under_hood' on the hair: every hair vertex that would poke through the hood is
    pulled inside it (rays from the head centre; hair visible in the face opening is left alone).
    Computed in rest pose - hood and hair both follow the head bone."""
    from mathutils.bvhtree import BVHTree
    hair = parts['Hair']
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    he = hood.evaluated_get(dg)
    tree = BVHTree.FromObject(hood, dg)
    Mh = hood.matrix_world; Mhi = Mh.inverted()
    # head centre: middle of the skin mesh bounds
    sk = parts['Skin']; P = [sk.matrix_world @ v.co for v in sk.data.vertices]
    c = sum(P, Vector()) / len(P); c.z += 0.03
    if not hair.data.shape_keys: hair.shape_key_add(name='Basis')
    key = hair.shape_key_add(name='under_hood', from_mix=False)
    Mw = hair.matrix_world; Mwi = Mw.inverted()
    moved = 0
    for v, kv in zip(hair.data.vertices, key.data):
        p = Mw @ v.co; d = (p - c); dist = d.length
        if dist < 1e-6: continue
        o = Mhi @ c; dl = (Mhi.to_3x3() @ d).normalized()
        hit, nrm, idx, t = tree.ray_cast(o, dl, 1.0)
        if hit is None: continue
        tw = (Mh @ hit - c).length
        lim = tw - 0.006
        if dist > lim:
            kv.co = Mwi @ (c + d.normalized() * max(lim, 0.02)); moved += 1
    key.value = 0.0
    return key, moved
