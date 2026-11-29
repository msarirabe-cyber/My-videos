"""walmart_short characters.

    import sys; sys.path.insert(0, '<repo>/walmart_short/scripts'); import chars
    root, arm, meshes = chars.make_idiot()
    root, arm, meshes = chars.make_cop_man(variant)     # 0..5 (Cool Man copies)
    root, arm, meshes = chars.make_cop_teen(variant)    # 0..3 (Teen boy, adult-sized)
    root, arm, meshes = chars.make_cop_girl(variant)    # 0..3
    root, arm, meshes = chars.make_kid(variant)         # 0..5

Each call imports a fresh copy, stands it at the origin facing -Y with the feet
on z=0, clears all animation, and leaves bone names that mocap/mocap.py maps.
Move/rotate `root` afterwards (or pass at=/heading= to mocap.apply).
No side effects at import time.
"""
import os, sys, math
import numpy as np

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
COOL = os.path.join(REPO, 'assets/characters/cool_man/scene.gltf')
GIRL = os.path.join(REPO, 'assets/characters/dancer_girl/source/Wave Hip Hop Dance (1).fbx')
TEEN = os.path.join(REPO, 'assets/characters/teen_boy/source/protagonist.fbx')
KID = os.path.join(REPO, 'walmart_short/models/young_boy/source/saeedd.glb')
if os.path.join(REPO, 'mocap') not in sys.path:
    sys.path.insert(0, os.path.join(REPO, 'mocap'))

NAVY = (0.018, 0.026, 0.065)
NAVY_SHIRT = (0.03, 0.045, 0.11)
SKINS = [(0.52, 0.30, 0.20), (0.26, 0.13, 0.075), (0.10, 0.05, 0.03), (0.40, 0.22, 0.14),
         (0.60, 0.38, 0.28), (0.17, 0.085, 0.05)]       # linear RGB
HAIRS = [(0.06, 0.035, 0.02), (0.012, 0.010, 0.009), (0.16, 0.09, 0.04), (0.03, 0.02, 0.015),
         (0.30, 0.18, 0.08), (0.10, 0.06, 0.03)]


# ---------------------------------------------------------------- helpers
def _import(path):
    import bpy
    before = set(bpy.data.objects)
    if path.lower().endswith('.fbx'):
        bpy.ops.import_scene.fbx(filepath=path)
    else:
        bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    arm = [o for o in new if o.type == 'ARMATURE'][0]
    root = arm
    while root.parent is not None:
        root = root.parent
    meshes = [o for o in new if o.type == 'MESH' and any(m.type == 'ARMATURE' for m in o.modifiers)]
    junk = [o for o in new if o.type == 'MESH' and o not in meshes and o.parent is None]
    new = [o for o in new if o not in junk]
    for o in junk:                          # gltf bone-shape spheres
        bpy.data.objects.remove(o, do_unlink=True)
    for o in new:
        if o.animation_data:
            o.animation_data.action = None
            for t in list(o.animation_data.nla_tracks):
                o.animation_data.nla_tracks.remove(t)
    return root, arm, meshes, new


def _rest(arm):
    import bpy
    for pb in arm.pose.bones:
        pb.location = (0, 0, 0); pb.rotation_mode = 'QUATERNION'
        pb.rotation_quaternion = (1, 0, 0, 0); pb.scale = (1, 1, 1)
    bpy.context.view_layer.update()


def _points(meshes):
    import bpy
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    for o in meshes:
        e = o.evaluated_get(dg); me = e.to_mesh()
        co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co)
        mw = np.array(e.matrix_world)
        pts.append(co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]); e.to_mesh_clear()
    return np.concatenate(pts)


def _normalize(root, arm, meshes, height):
    """scale to height, face -Y, centre on origin, feet on z=0"""
    import bpy, mocap
    from mathutils import Matrix, Vector
    _rest(arm)
    psi = mocap.rest_heading(mocap.Target(arm))
    root.matrix_world = Matrix.Rotation(math.radians(-psi), 4, 'Z') @ root.matrix_world
    bpy.context.view_layer.update()
    p = _points(meshes)
    s = height / (p[:, 2].max() - p[:, 2].min())
    root.matrix_world = Matrix.Scale(s, 4) @ root.matrix_world
    bpy.context.view_layer.update()
    p = _points(meshes)
    c = (p.min(0) + p.max(0)) / 2
    root.location = root.location + Vector((-c[0], -c[1], -p[:, 2].min()))
    bpy.context.view_layer.update()


def _bsdf(name, color, rough=0.6, sss=0.0, metal=0.0, spec=0.4):
    import bpy
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    b.inputs['Specular IOR Level'].default_value = spec
    if sss:
        b.inputs['Subsurface Weight'].default_value = sss
        b.inputs['Subsurface Radius'].default_value = (0.9, 0.35, 0.2)
        b.inputs['Subsurface Scale'].default_value = 0.008
        b.inputs['Subsurface Color'].default_value = (*color, 1) if 'Subsurface Color' in b.inputs else None
    return m, b


def _fabric(name, color, rough=0.85, scale=900.0, detail_img=None, contrast=0.35):
    """woven-looking fabric: colour modulated by fine noise and (optional) the
    original texture's luminance so seams/folds painted in it survive."""
    import bpy
    m, b = _bsdf(name, color, rough, spec=0.25)
    nt = m.node_tree; N = nt.nodes; L = nt.links
    noise = N.new('ShaderNodeTexNoise'); noise.inputs['Scale'].default_value = scale
    noise.inputs['Detail'].default_value = 4
    mr = N.new('ShaderNodeMapRange')
    mr.inputs['To Min'].default_value = 0.85; mr.inputs['To Max'].default_value = 1.12
    L.new(noise.outputs['Fac'], mr.inputs['Value'])
    mul = N.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'
    mul.inputs['Factor'].default_value = 1.0
    mul.inputs['A'].default_value = (*color, 1)
    L.new(mr.outputs['Result'], mul.inputs['B'])
    out = mul.outputs['Result']
    if detail_img is not None:
        tex = N.new('ShaderNodeTexImage'); tex.image = detail_img
        bw = N.new('ShaderNodeRGBToBW'); L.new(tex.outputs['Color'], bw.inputs['Color'])
        mr2 = N.new('ShaderNodeMapRange')
        mr2.inputs['From Min'].default_value = 0.0; mr2.inputs['From Max'].default_value = 1.0
        mr2.inputs['To Min'].default_value = 1 - contrast; mr2.inputs['To Max'].default_value = 1 + contrast
        L.new(bw.outputs['Val'], mr2.inputs['Value'])
        mul2 = N.new('ShaderNodeMix'); mul2.data_type = 'RGBA'; mul2.blend_type = 'MULTIPLY'
        mul2.inputs['Factor'].default_value = 1.0
        L.new(out, mul2.inputs['A']); L.new(mr2.outputs['Result'], mul2.inputs['B'])
        out = mul2.outputs['Result']
    L.new(out, b.inputs['Base Color'])
    bump = N.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.08
    L.new(noise.outputs['Fac'], bump.inputs['Height']); L.new(bump.outputs['Normal'], b.inputs['Normal'])
    return m


def _skin(name, color):
    import bpy
    m, b = _bsdf(name, color, 0.5, spec=0.35)
    b.inputs['Subsurface Weight'].default_value = 0.15
    b.inputs['Subsurface Radius'].default_value = (1.0, 0.4, 0.25)
    b.inputs['Subsurface Scale'].default_value = 0.01
    nt = m.node_tree
    noise = nt.nodes.new('ShaderNodeTexNoise'); noise.inputs['Scale'].default_value = 400
    bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.03
    nt.links.new(noise.outputs['Fac'], bump.inputs['Height']); nt.links.new(bump.outputs['Normal'], b.inputs['Normal'])
    return m


def _hair(name, color):
    m, b = _bsdf(name, color, 0.45, spec=0.5)
    b.inputs['Anisotropic'].default_value = 0.6 if 'Anisotropic' in b.inputs else 0
    nt = m.node_tree
    wave = nt.nodes.new('ShaderNodeTexWave'); wave.inputs['Scale'].default_value = 60
    wave.inputs['Distortion'].default_value = 6; wave.bands_direction = 'Z'
    bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.15
    nt.links.new(wave.outputs['Fac'], bump.inputs['Height']); nt.links.new(bump.outputs['Normal'], b.inputs['Normal'])
    return m


def _tint_textured(mat, color, keep=0.0, rough=None):
    """replace a glTF material's base colour by `color` x texture luminance"""
    nt = mat.node_tree; N = nt.nodes; L = nt.links
    b = [n for n in N if n.type == 'BSDF_PRINCIPLED'][0]
    src = b.inputs['Base Color'].links[0].from_node if b.inputs['Base Color'].links else None
    img = None
    while src is not None and src.type != 'TEX_IMAGE':
        ins = [i for i in src.inputs if i.links]
        src = ins[0].links[0].from_node if ins else None
    if src is not None:
        img = src
    bw = N.new('ShaderNodeRGBToBW')
    mr = N.new('ShaderNodeMapRange')
    mr.inputs['To Min'].default_value = 0.7; mr.inputs['To Max'].default_value = 1.25
    mul = N.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'
    mul.inputs['Factor'].default_value = 1.0; mul.inputs['A'].default_value = (*color, 1)
    if img is not None:
        # normalise by the texture's mean luminance so only the detail stays
        px = np.array(img.image.pixels[:]).reshape(-1, 4)[::97, :3]
        lum = (px * [0.2126, 0.7152, 0.0722]).sum(1)
        mu = max(float(np.median(lum)), 1e-3)
        mr.inputs['From Min'].default_value = 0.0; mr.inputs['From Max'].default_value = 2 * mu
        L.new(img.outputs['Color'], bw.inputs['Color']); L.new(bw.outputs['Val'], mr.inputs['Value'])
        L.new(mr.outputs['Result'], mul.inputs['B'])
    else:
        mul.inputs['B'].default_value = (1, 1, 1, 1)
    L.new(mul.outputs['Result'], b.inputs['Base Color'])
    b.inputs['Metallic'].default_value = 0.0
    if rough is not None:
        for l in list(b.inputs['Roughness'].links):
            L.remove(l)
        b.inputs['Roughness'].default_value = rough
    return mat


def _assign_by_category(mesh, cats, mats):
    """cats: per-polygon category index -> material slot"""
    me = mesh.data
    me.materials.clear()
    for m in mats:
        me.materials.append(m)
    me.polygons.foreach_set('material_index', np.asarray(cats, np.int32))
    me.update()


def _dominant_group(mesh):
    """per-vertex name of the vertex group with the highest weight"""
    names = {g.index: g.name for g in mesh.vertex_groups}
    dom = []
    for v in mesh.data.vertices:
        best, bw = '', -1
        for g in v.groups:
            if g.weight > bw:
                best, bw = names.get(g.group, ''), g.weight
        dom.append(best)
    return dom


def _bone_head_world(arm, name):
    return np.array(arm.matrix_world @ arm.data.bones[name].head_local)


def _surface_point(meshes, origin, direction):
    """first hit on the (evaluated) body meshes along a ray, world space"""
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get()
    best = None
    for o in meshes:
        e = o.evaluated_get(dg)
        mw = e.matrix_world; inv = mw.inverted()
        t = BVHTree.FromObject(e, dg)
        o_l = inv @ Vector(origin); d_l = (inv.to_3x3() @ Vector(direction)).normalized()
        hit = t.ray_cast(o_l, d_l)
        if hit[0] is not None:
            p = mw @ hit[0]; n = (mw.to_3x3() @ hit[1]).normalized()
            dist = (p - Vector(origin)).length
            if best is None or dist < best[0]:
                best = (dist, np.array(p), np.array(n))
    return best


def _parent_to_bone(obj, arm, bone):
    import bpy
    mw = obj.matrix_world.copy()
    obj.parent = arm; obj.parent_type = 'BONE'; obj.parent_bone = bone
    bpy.context.view_layer.update()
    obj.matrix_world = mw


def _badge(arm, meshes, chest_bone, height):
    """generic gold police-style shield (no text), resting on the left chest"""
    import bpy, bmesh
    from mathutils import Vector, Matrix
    s = height / 1.8
    # shield outline (pointed bottom, scalloped top), ~6 cm tall
    pts = []
    W, H = 0.025, 0.032
    for i in range(9):                     # top edge with three bumps
        x = -W + 2 * W * i / 8
        pts.append((x, H * 0.5 + 0.004 * abs(math.cos(i * math.pi / 2))))
    for i in range(1, 12):                 # right side curving to the point
        t = i / 12
        pts.append((W * math.cos(t * math.pi / 2) ** 0.8, H * 0.5 - H * 1.05 * t))
    pts.append((0, -H * 0.6))
    for x, y in reversed(pts[9:-1]):
        pts.append((-x, y))
    bm = bmesh.new()
    vs = [bm.verts.new((x * s, 0, y * s)) for x, y in pts]
    f = bm.faces.new(vs)
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    for v in [e for e in r['geom'] if isinstance(e, bmesh.types.BMVert)]:
        v.co.y -= 0.003 * s
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new('Badge'); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new('Badge', me); bpy.context.scene.collection.objects.link(ob)
    bev = ob.modifiers.new('bev', 'BEVEL'); bev.width = 0.0012 * s; bev.segments = 2
    # centre medallion (raised disc) for a readable badge silhouette
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.009 * s, depth=0.002 * s,
                                        rotation=(math.pi / 2, 0, 0))
    disc = bpy.context.object; disc.name = 'BadgeDisc'
    disc.location = (0, -0.0035 * s, -0.002 * s)
    gold, _ = _bsdf('BadgeGold', (0.95, 0.70, 0.28), 0.28, metal=1.0)
    gold2, _ = _bsdf('BadgeGoldDark', (0.75, 0.52, 0.18), 0.4, metal=1.0)
    me.materials.append(gold); disc.data.materials.append(gold2)
    disc.parent = ob
    # place on the chest: character's left = +X when facing -Y
    chest = _bone_head_world(arm, chest_bone)
    z = chest[2] + 0.07 * s
    hit = _surface_point(meshes, (0.095 * s, -1.0, z), (0, 1, 0))
    p, n = hit[1], hit[2]
    n = n / np.linalg.norm(n)
    rot = Vector((0, -1, 0)).rotation_difference(Vector(n)).to_matrix().to_4x4()
    ob.matrix_world = Matrix.Translation(Vector(p) + Vector(n) * 0.0012 * s) @ rot
    bpy.context.view_layer.update()
    _parent_to_bone(ob, arm, chest_bone)
    return ob


def _cap(arm, meshes, head_bone, head_group_verts):
    """police cap: navy crown + black brim + gold band, sits on the skull"""
    import bpy
    from mathutils import Vector
    p = head_group_verts
    top = p[:, 2].max()
    hx = (p[:, 0].max() - p[:, 0].min())
    cx, cy = (p[:, 0].max() + p[:, 0].min()) / 2, (p[:, 1].max() + p[:, 1].min()) / 2
    hy = p[:, 1].max() - p[:, 1].min()
    r = 0.5 * max(hx, hy * 0.92) + 0.006
    zb = top - 0.075 * (r / 0.1)              # cap band sits around the upper skull
    objs = []
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=r, depth=0.05, location=(cx, cy + 0.003, zb + 0.025))
    band = bpy.context.object; band.name = 'CapBand'
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=r * 1.12, depth=0.035, location=(cx, cy + 0.003, zb + 0.065))
    crown = bpy.context.object; crown.name = 'CapCrown'
    crown.scale.y = 1.05
    for o in (band, crown):
        bv = o.modifiers.new('bev', 'BEVEL'); bv.width = 0.008; bv.segments = 4
        o.modifiers.new('sub', 'SUBSURF').levels = 1
    # brim: half-disc in front (-Y), tilted down slightly
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=r * 0.95, depth=0.005,
                                        location=(cx, cy - r * 0.55, zb + 0.004))
    brim = bpy.context.object; brim.name = 'CapBrim'
    brim.scale = (1.0, 0.55, 1.0); brim.rotation_euler.x = math.radians(-12)
    bv = brim.modifiers.new('bev', 'BEVEL'); bv.width = 0.002; bv.segments = 2
    navy = _fabric('CapNavy', NAVY, 0.8, scale=700)
    black, _ = _bsdf('CapBrimBlack', (0.01, 0.01, 0.012), 0.25, spec=0.6)
    gold, _ = _bsdf('CapGold', (0.95, 0.70, 0.28), 0.3, metal=1.0)
    band.data.materials.append(black); crown.data.materials.append(navy); brim.data.materials.append(black)
    # small gold emblem on the front of the crown (no text)
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.011, depth=0.003,
                                        location=(cx, cy + 0.003 - r * 1.0 - 0.002, zb + 0.04),
                                        rotation=(math.pi / 2, 0, 0))
    emb = bpy.context.object; emb.name = 'CapEmblem'; emb.data.materials.append(gold)
    for o in (band, crown, brim, emb):
        _parent_to_bone(o, arm, head_bone)
        objs.append(o)
    return objs


def _finish(root, arm, meshes, extras=()):
    import bpy
    _rest(arm)
    if arm.animation_data:
        arm.animation_data.action = None
    for o in meshes:
        for p in o.data.polygons:
            p.use_smooth = True
    bpy.context.view_layer.update()
    return root, arm, list(meshes) + list(extras)


# ---------------------------------------------------------------- characters
def make_idiot():
    """Cool Man, 1.80 m, grey hoodie + blue jeans, glasses removed"""
    import bpy
    root, arm, meshes, new = _import(COOL)
    root.name = 'Idiot'
    keep = []
    for o in meshes:
        mn = o.data.materials[0].name if o.data.materials else ''
        if 'Glasses' in mn:
            bpy.data.objects.remove(o, do_unlink=True); continue
        keep.append(o)
        if 'Outfit_Top' in mn:
            src = o.data.materials[0]
            img = next((n.image for n in src.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image), None) if src.use_nodes else None
            o.data.materials[0] = _fabric('HoodieGrey', (0.13, 0.13, 0.135), rough=0.92, scale=900.0, detail_img=img, contrast=0.3)
        elif 'Outfit_Bottom' in mn:
            o.data.materials[0] = _tint_textured(o.data.materials[0].copy(), (0.07, 0.13, 0.27), rough=0.8)
            o.data.materials[0].name = 'Jeans'
    _normalize(root, arm, keep, 1.80)
    return _finish(root, arm, keep)


def _add_fabric_bump(mat, scale):
    nt = mat.node_tree
    b = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]
    noise = nt.nodes.new('ShaderNodeTexNoise'); noise.inputs['Scale'].default_value = scale
    bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.06
    nt.links.new(noise.outputs['Fac'], bump.inputs['Height'])
    if b.inputs['Normal'].links:
        nt.links.new(b.inputs['Normal'].links[0].from_socket, bump.inputs['Normal'])
    nt.links.new(bump.outputs['Normal'], b.inputs['Normal'])


def _split_head(mesh, vidx, arm, head_bone, front_sign=-1):
    """for the given head vertices: True = hair (top/back of skull), False = face skin"""
    mw = np.array(mesh.matrix_world)
    co = np.array([mesh.data.vertices[i].co for i in vidx])
    w = co @ mw[:3, :3].T + mw[:3, 3]
    zmin, zmax = w[:, 2].min(), w[:, 2].max()
    hgt = zmax - zmin
    ymin, ymax = w[:, 1].min(), w[:, 1].max()
    yc = (ymin + ymax) / 2
    rel_z = (w[:, 2] - zmin) / hgt
    rel_y = (w[:, 1] - yc) / max(ymax - ymin, 1e-6)          # -0.5 = front (face)
    hair = (rel_z > 0.80) | ((rel_y > 0.08) & (rel_z > 0.38)) | ((rel_z > 0.68) & (rel_y > -0.30))
    return dict(zip(vidx, hair))


def _bone(arm, canon):
    import mocap
    for b in arm.data.bones:
        if mocap.canonical(b.name) == canon:
            return b.name
    raise KeyError(canon)


COP_MAN = [  # skin, hair, height, cap
    (SKINS[0], HAIRS[1], 1.82, True), (SKINS[2], HAIRS[1], 1.79, False), (SKINS[3], HAIRS[2], 1.85, True),
    (SKINS[1], HAIRS[3], 1.80, False), (SKINS[4], HAIRS[4], 1.83, True), (SKINS[5], HAIRS[0], 1.78, False)]


def make_cop_man(variant=0):
    """male police officer: a re-clothed Cool Man copy (navy uniform, badge,
    cap on even variants), skin/hair/height by variant - clearly unlike the
    grey-hoodie idiot."""
    import bpy
    v = int(variant)
    skin, hair, height, cap = COP_MAN[v % len(COP_MAN)]
    root, arm, meshes, new = _import(COOL)
    root.name = f'CopMan{v}'
    keep = []
    for o in meshes:
        mn = o.data.materials[0].name if o.data.materials else ''
        if 'Glasses' in mn:
            bpy.data.objects.remove(o, do_unlink=True); continue
        keep.append(o)
        m = o.data.materials[0].copy(); o.data.materials[0] = m
        if 'Outfit_Top' in mn:
            _tint_textured(m, NAVY_SHIRT, rough=0.82); _add_fabric_bump(m, 900); m.name = f'CopShirt{v}'
        elif 'Outfit_Bottom' in mn:
            _tint_textured(m, NAVY, rough=0.8); m.name = f'CopPants{v}'
        elif 'Footwear' in mn:
            _tint_textured(m, (0.015, 0.015, 0.017), rough=0.3)
        elif 'Hair' in mn:
            _tint_textured(m, hair, rough=0.5)
        elif 'Skin' in mn or 'Body' in mn:
            _tint_textured(m, skin, rough=0.5)
    _normalize(root, arm, keep, height)
    body = [o for o in keep if 'Outfit_Top' in o.data.materials[0].name or 'CopShirt' in o.data.materials[0].name]
    extras = [_badge(arm, body or keep, _bone(arm, 'Spine2'), height)]
    if cap:
        head = [o for o in keep if 'Skin' in o.data.materials[0].name or 'Hair' in o.data.materials[0].name]
        hp = _points(head)
        extras += _cap(arm, keep, _bone(arm, 'Head'), hp)
    return _finish(root, arm, keep, extras)


TEEN_LOOKS = [  # skin, hair, height, cap
    (SKINS[3], HAIRS[1], 1.83, True), (SKINS[1], HAIRS[3], 1.80, False),
    (SKINS[0], HAIRS[2], 1.86, False), (SKINS[2], HAIRS[1], 1.82, True)]


def _relink_textures(objs, tex_dir):
    """FBX image paths point elsewhere: load by file name from tex_dir, and
    drop image nodes whose file does not exist (missing normal maps)"""
    import bpy
    files = {f.lower(): os.path.join(tex_dir, f) for f in os.listdir(tex_dir)}
    for o in objs:
        for m in o.data.materials:
            if not m or not m.use_nodes:
                continue
            nt = m.node_tree
            for n in list(nt.nodes):
                if n.type != 'TEX_IMAGE' or n.image is None:
                    continue
                base = os.path.basename(n.image.filepath or n.image.name).lower()
                base = base[:-4] if base.endswith('.001') else base
                if base in files:
                    n.image = bpy.data.images.load(files[base], check_existing=True)
                    if 'Color' not in base:
                        n.image.colorspace_settings.name = 'Non-Color'
                else:
                    nt.nodes.remove(n)


def make_cop_teen(variant=0):
    """Teen boy model sized and dressed as an ADULT police officer: navy
    uniform, gold badge, cap on variants 0 and 3, short dark/brown hair."""
    import bpy
    v = int(variant)
    skin, hair, height, cap = TEEN_LOOKS[v % len(TEEN_LOOKS)]
    root, arm, meshes, new = _import(TEEN)
    root.name = f'CopTeen{v}'
    _relink_textures(meshes, os.path.join(REPO, 'assets/characters/teen_boy/textures'))
    for o in meshes:
        mn = o.data.materials[0].name.split('.')[0] if o.data.materials else ''
        m = o.data.materials[0].copy(); o.data.materials[0] = m
        if mn == 'outfit_top':          # plain fabric: the original print must not show
            o.data.materials[0] = _fabric(f'TeenCopShirt{v}', NAVY_SHIRT, 0.82)
        elif mn == 'outfit_bottom':
            _tint_textured(m, NAVY, rough=0.8)
        elif mn == 'outfit_shoes':
            _tint_textured(m, (0.015, 0.015, 0.017), rough=0.3)
        elif mn == 'haircut':
            _tint_textured(m, hair, rough=0.5)
        elif mn in ('AvatarBody', 'AvatarHead'):
            _tint_textured(m, skin, rough=0.5)
    _normalize(root, arm, meshes, height)
    top = [o for o in meshes if o.data.materials[0].name.startswith('outfit_top')]
    extras = [_badge(arm, top or meshes, _bone(arm, 'Spine2'), height)]
    if cap:
        head = [o for o in meshes if o.data.materials[0].name.startswith(('AvatarHead', 'haircut'))]
        extras += _cap(arm, meshes, _bone(arm, 'Head'), _points(head))
    return _finish(root, arm, meshes, extras)


def _components(me):
    par = list(range(len(me.vertices)))
    def f(a):
        while par[a] != a:
            par[a] = par[par[a]]; a = par[a]
        return a
    for e in me.edges:
        a, b = f(e.vertices[0]), f(e.vertices[1])
        if a != b:
            par[a] = b
    return [f(i) for i in range(len(me.vertices))]


def _girl_hair(body, head_v):
    """hair = separate shells around the head; 3 = tiny shells (eyes/lashes)"""
    me = body.data
    comp = _components(me)
    mw = np.array(body.matrix_world)
    co = np.array([v.co for v in me.vertices]) @ mw[:3, :3].T + mw[:3, 3]
    hs = set(head_v)
    sizes = {}
    for i in head_v:
        sizes.setdefault(comp[i], []).append(i)
    main = max(sizes, key=lambda c: sum(1 for i in range(len(comp)) if comp[i] == c))
    out = {}
    for c, vs in sizes.items():
        ext = co[vs].max(0) - co[vs].min(0)
        if c == main:
            for i in vs:
                out[i] = False
        elif ext.max() < 0.04:
            for i in vs:
                out[i] = 'eye'
        else:
            for i in vs:
                out[i] = True
    return out


def make_cop_girl(variant=0):
    """Dancer girl as a police officer (same navy uniform + badge)"""
    import bpy
    v = int(variant)
    root, arm, meshes, new = _import(GIRL)
    root.name = f'CopGirl{v}'
    for a in list(bpy.data.actions):
        if a.users == 0 or 'mixamo' in a.name.lower() or 'Armature' in a.name:
            pass
    if arm.animation_data and arm.animation_data.action:
        act = arm.animation_data.action; arm.animation_data.action = None; bpy.data.actions.remove(act)
    body = meshes[0]
    _normalize(root, arm, [body], (1.66, 1.69, 1.65, 1.70)[v % 4])
    dom = _dominant_group(body)
    me = body.data
    def cls(g):
        g = g.replace('mixamorig:', '')
        if g in ('Head', 'HeadTop_End', 'Neck'):
            return 'head'
        if 'Hand' in g:
            return 'hand'
        if g.endswith(('UpLeg', 'Leg')) or g == 'Hips':
            return 'leg'
        if 'Foot' in g or 'Toe' in g:
            return 'foot'
        return 'torso'
    head_v = [i for i, g in enumerate(dom) if cls(g) == 'head']
    hair_of = _girl_hair(body, head_v)
    geo = _split_head(body, head_v, arm, 'mixamorig:Head')
    for i in head_v:
        if hair_of.get(i) is False and geo[i]:
            hair_of[i] = True
    mw = np.array(body.matrix_world)
    co = np.array([vv.co for vv in me.vertices]) @ mw[:3, :3].T + mw[:3, 3]
    neck_z = _bone_head_world(arm, 'mixamorig:Head')[2]
    cats = []
    for p in me.polygons:
        cnt = {}
        for i in p.vertices:
            c = cls(dom[i]); cnt[c] = cnt.get(c, 0) + 1
        c = max(cnt, key=cnt.get)
        if c == 'head':
            hv = [hair_of.get(i, False) for i in p.vertices]
            cats.append(5 if 'eye' in hv else (2 if sum(h is True for h in hv) * 2 > len(hv) else 0))
        elif c == 'hand':
            cats.append(0)
        elif c == 'leg':
            cats.append(3)
        elif c == 'foot':
            cats.append(4)
        else:
            cats.append(1)
    skin_c = SKINS[(v * 3 + 4) % len(SKINS)]
    hair_c = [(0.012, 0.010, 0.009), (0.20, 0.11, 0.045), (0.05, 0.028, 0.015), (0.35, 0.22, 0.10)][v % 4]
    m_skin = _skin(f'SkinGirl{v}', skin_c)
    m_shirt = _fabric(f'UniformShirtG{v}', NAVY_SHIRT, 0.82)
    m_hair = _hair(f'HairGirl{v}', hair_c)
    m_pants = _fabric(f'UniformPantsG{v}', NAVY, 0.8)
    m_shoe, _ = _bsdf(f'ShoesG{v}', (0.012, 0.012, 0.013), 0.3, spec=0.6)
    m_eye, _ = _bsdf(f'EyeG{v}', (0.03, 0.02, 0.012), 0.15)
    _assign_by_category(body, cats, [m_skin, m_shirt, m_hair, m_pants, m_shoe, m_eye])
    badge = _badge(arm, [body], 'mixamorig:Spine2', 1.8 * 0.93)
    return _finish(root, arm, [body], [badge])


KID_LOOKS = [  # shirt, pants, hair, skin
    ((0.60, 0.05, 0.04), (0.05, 0.08, 0.18), HAIRS[1], SKINS[0]),
    ((0.05, 0.25, 0.55), (0.25, 0.22, 0.18), HAIRS[0], SKINS[2]),
    ((0.10, 0.42, 0.12), (0.03, 0.03, 0.035), HAIRS[4], SKINS[4]),
    ((0.85, 0.62, 0.05), (0.06, 0.10, 0.22), HAIRS[3], SKINS[1]),
    ((0.40, 0.12, 0.45), (0.30, 0.30, 0.32), HAIRS[2], SKINS[3]),
    ((0.85, 0.85, 0.82), (0.12, 0.18, 0.10), HAIRS[1], SKINS[5]),
]


def make_kid(variant=0):
    """3D Character Young Boy, 1.20-1.35 m, clothes/hair/skin by variant"""
    import bpy
    v = int(variant)
    root, arm, meshes, new = _import(KID)
    root.name = f'Kid{v}'
    shirt, pants, hair, skin = KID_LOOKS[v % len(KID_LOOKS)]
    keep = []
    for o in meshes:
        mn = o.data.materials[0].name if o.data.materials else ''
        if 'Glasses' in mn:
            bpy.data.objects.remove(o, do_unlink=True); continue
        keep.append(o)
        m = o.data.materials[0].copy(); o.data.materials[0] = m
        if 'Outfit_Top' in mn:
            _tint_textured(m, shirt, rough=0.88); _add_fabric_bump(m, 800)
        elif 'Outfit_Bottom' in mn:
            _tint_textured(m, pants, rough=0.85)
        elif 'Hair' in mn:
            _tint_textured(m, hair, rough=0.5)
        elif mn in ('Wolf3D_Skin', 'Wolf3D_Body'):
            _tint_textured(m, skin, rough=0.5)
    _normalize(root, arm, keep, (1.22, 1.30, 1.26, 1.34, 1.20, 1.28)[v % 6])
    return _finish(root, arm, keep)


def test_mocap():
    """import every character and apply the mocap 'idle' clip"""
    import bpy, mocap
    out = []
    makers = [('idiot', make_idiot, 0)] + [('copman', make_cop_man, i) for i in range(2)] + \
             [('teen', make_cop_teen, i) for i in range(4)] + [('girl', make_cop_girl, i) for i in range(2)] + [('kid', make_kid, i) for i in range(2)]
    for n, f, i in makers:
        r = f(i) if n != 'idiot' else f()
        seq = mocap.Sequence(fps=30); seq.add('idle', end=3.0)
        res = mocap.apply(r[1], seq, at=(0, 0), heading=0)
        out.append((n, i, res.frames))
    return out
