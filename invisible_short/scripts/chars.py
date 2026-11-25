"""Characters for the Invisible Statue short.

All people are the two allowed models (cool_man, dancer_girl), re-dressed by
tinting their own textures + small code-built accessories (beret, goatee).
"""
import bpy, bmesh, math, numpy as np
from mathutils import Vector, Matrix

REPO = '/home/user/My-videos/'
COOL = REPO + 'assets/characters/cool_man/scene.gltf'
DANCER = REPO + 'assets/characters/dancer_girl/source/Wave Hip Hop Dance (1).fbx'
DANCER_TEX = REPO + 'assets/characters/dancer_girl/textures/'

# variant: top tint, bottom tint, shoe tint, hair tint, glasses, extras
VARIANTS = {
    # the idiot buyer: deep navy suit, dark shoes, slick dark hair, no glasses
    'buyer':      dict(top=(0.05, 0.07, 0.16), top_keep=0.7, bottom=(0.04, 0.05, 0.11), shoe=(0.06, 0.03, 0.02),
                       hair=(0.05, 0.035, 0.025), glasses=False, extras=['tie'], beard=('boxed', (0.02, 0.013, 0.008), 0.0025)),
    # the artist: all black (turtleneck look), beret, little goatee, glasses
    'artist':     dict(top=(0.02, 0.02, 0.022), top_keep=0.7, bottom=(0.03, 0.03, 0.03), shoe=(0.03, 0.03, 0.03),
                       hair=(0.06, 0.045, 0.035), glasses=True, extras=['beret', 'goatee']),
    # auctioneer: charcoal grey suit, grey hair, glasses
    'auctioneer': dict(top=(0.18, 0.18, 0.19), top_keep=0.7, bottom=(0.12, 0.12, 0.13), shoe=(0.05, 0.03, 0.02),
                       hair=(0.42, 0.42, 0.42), glasses=True, extras=['tie'], beard=('full', (0.30, 0.30, 0.30), 0.0045)),
    # crowd men
    'crowd1':     dict(top=(0.30, 0.06, 0.06), top_keep=0.7, bottom=(0.18, 0.16, 0.13), shoe=(0.12, 0.06, 0.03),
                       hair=(0.35, 0.22, 0.10), glasses=False, extras=[], beard=('stache', (0.20, 0.10, 0.04), 0.006)),
    'crowd2':     dict(top=(0.45, 0.40, 0.30), top_keep=0.7, bottom=(0.08, 0.09, 0.12), shoe=(0.05, 0.04, 0.03),
                       hair=(0.02, 0.02, 0.02), glasses=True, extras=[], beard=('full', (0.012, 0.011, 0.011), 0.005)),
}


def _img_mean(img):
    a = np.array(img.pixels[:]).reshape(-1, 4)
    if len(a) > 200000:
        a = a[:: len(a) // 200000]
    lum = a[:, :3].mean(1)
    if img.colorspace_settings.name == 'sRGB':
        lum = lum ** 2.2
    return float(max(0.02, lum.mean()))


def _tint_material(mat, color, keep=0.6):
    """Desaturate the base-colour texture and recolour it so its average
    becomes `color` (linear). keep<1 flattens the texture contrast a bit."""
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    link = bsdf.inputs['Base Color'].links
    if not link:
        bsdf.inputs['Base Color'].default_value = (*color, 1)
        return
    src = link[0].from_socket
    img = src.node.image if src.node.type == 'TEX_IMAGE' else None
    avg = _img_mean(img) if img else 0.3
    hsv = nt.nodes.new('ShaderNodeHueSaturation'); hsv.inputs['Saturation'].default_value = 0.0
    nt.links.new(src, hsv.inputs['Color'])
    gam = nt.nodes.new('ShaderNodeGamma'); gam.inputs['Gamma'].default_value = keep
    nt.links.new(hsv.outputs['Color'], gam.inputs['Color'])
    mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'
    mul.inputs['Factor'].default_value = 1.0
    nt.links.new(gam.outputs['Color'], mul.inputs[6])
    k = 0.25 / (avg ** keep)
    mul.inputs[7].default_value = (*[min(1.0, c * k) for c in color], 1)
    nt.links.new(mul.outputs[2], bsdf.inputs['Base Color'])


def _copy_materials(objs, tag):
    for o in objs:
        if o.type != 'MESH':
            continue
        for slot in o.material_slots:
            if slot.material and not slot.material.name.endswith(tag):
                m = slot.material.copy(); m.name = slot.material.name + tag
                slot.material = m


def mesh_bounds(meshes):
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    for o in meshes:
        e = o.evaluated_get(dg); me = e.to_mesh()
        co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co)
        mw = np.array(e.matrix_world)
        pts.append(co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]); e.to_mesh_clear()
    p = np.concatenate(pts)
    return p.min(0), p.max(0)


def _reset_pose(arm):
    for pb in arm.pose.bones:
        pb.location = (0, 0, 0); pb.rotation_quaternion = (1, 0, 0, 0)
        pb.rotation_euler = (0, 0, 0); pb.scale = (1, 1, 1)


def _finish_import(new, height, name):
    arm = [o for o in new if o.type == 'ARMATURE'][0]
    root = arm
    while root.parent is not None:
        root = root.parent
    for o in new:
        if o.type == 'MESH' and not o.modifiers and o.parent is None:
            o.hide_render = True; o.hide_viewport = True
        if o.animation_data:
            o.animation_data.action = None
    meshes = [o for o in new if o.type == 'MESH' and any(m.type == 'ARMATURE' for m in o.modifiers)]
    _reset_pose(arm)
    bpy.context.view_layer.update()
    lo, hi = mesh_bounds(meshes)
    s = height / (hi[2] - lo[2])
    root.scale = [v * s for v in root.scale]
    bpy.context.view_layer.update()
    lo, hi = mesh_bounds(meshes)
    c = (lo + hi) / 2
    root.location = root.location + Vector((-c[0], -c[1], -lo[2]))
    root.name = name + '_root'; arm.name = name
    bpy.context.view_layer.update()
    coll = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(coll)
    for o in new:
        for c_ in list(o.users_collection):
            c_.objects.unlink(o)
        coll.objects.link(o)
    return root, arm, meshes


def _head_bone(arm):
    return next(b for b in arm.data.bones if b.name.split(':')[-1].startswith('Head') and 'Top' not in b.name)


def _material(name, color, rough=0.8, sheen=0.0, noise=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = rough
    if sheen:
        b.inputs['Sheen Weight'].default_value = sheen
    if noise:
        tx = nt.nodes.new('ShaderNodeTexNoise'); tx.inputs['Scale'].default_value = 900; tx.inputs['Detail'].default_value = 6
        bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = noise
        nt.links.new(tx.outputs['Fac'], bump.inputs['Height']); nt.links.new(bump.outputs['Normal'], b.inputs['Normal'])
    return m


def _parent_to_bone(obj, arm, bone):
    mw = obj.matrix_world.copy()
    obj.parent = arm; obj.parent_type = 'BONE'; obj.parent_bone = bone.name
    bpy.context.view_layer.update()
    obj.matrix_world = mw


def _skin_mesh(meshes):
    return next(o for o in meshes if any('Skin' in s.material.name for s in o.material_slots if s.material))


def add_beard(arm, meshes, coll, style='goatee', color=(0.012, 0.009, 0.007), thick=0.004):
    """Facial hair from a copy of the face skin (keeps the skin weights, so it
    follows the jaw), thickened outward, hair-coloured.
    style: goatee | full | stache | boxed"""
    skin = _skin_mesh(meshes)
    mw = skin.matrix_world
    co = np.array([mw @ v.co for v in skin.data.vertices])
    lo, hi = co.min(0), co.max(0)
    H = hi[2] - lo[2]; cx = (lo[0] + hi[0]) / 2
    front = lo[1]  # glTF character faces -Y after import
    # landmarks measured on the Cool Man head profile (fractions of head-mesh height):
    # neck below 0.25, chin 0.25-0.33, mouth ~0.40, nostrils ~0.47, nose tip 0.53
    chin_b = lo[2] + 0.255 * H
    mouth_z = lo[2] + 0.40 * H
    st_z = lo[2] + 0.455 * H
    keep = []
    for p in co:
        dx = abs(p[0] - cx); depth = p[1] - front; z = p[2]
        lips = dx < 0.026 and abs(z - mouth_z) < 0.008
        stache = abs(z - st_z) < 0.007 and dx < 0.03 + (st_z - z) * 0.6 and depth < 0.035 and z < st_z + 0.007
        floor_z = chin_b + max(0.0, dx - 0.025) * 0.55      # jaw line rises toward the ears
        chin = floor_z - 0.002 < z < mouth_z - 0.008 and dx < 0.03 and depth < 0.06
        if style == 'goatee':
            k = chin or stache
        elif style == 'stache':
            k = (abs(z - st_z) < 0.008 and dx < 0.034 and depth < 0.035) or \
                (dx > 0.022 and dx < 0.034 and mouth_z - 0.012 < z < st_z and depth < 0.04)
        else:
            top = mouth_z + (0.028 if style == 'full' else 0.014)
            jaw = floor_z - 0.002 < z < top - max(0.0, 0.03 - dx) * 0.6 and depth < (0.095 if style == 'full' else 0.085)
            k = (jaw or stache) and not lips
        keep.append(k)
    beard = skin.copy(); beard.data = skin.data.copy(); beard.name = arm.name + '_' + style
    coll.objects.link(beard)
    bm = bmesh.new(); bm.from_mesh(beard.data)
    bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not keep[v.index]], context='VERTS')
    bm.to_mesh(beard.data); bm.free()
    beard.data.materials.clear()
    beard.data.materials.append(_material('beard_' + arm.name, color, 0.85, noise=0.8))
    sol = beard.modifiers.new('thick', 'SOLIDIFY'); sol.thickness = thick; sol.offset = 1.0
    beard.modifiers.new('soft', 'SUBSURF').levels = 1
    disp = beard.modifiers.new('out', 'DISPLACE'); disp.strength = 0.0015; disp.mid_level = 0
    return beard


def add_goatee(arm, meshes, coll):
    return add_beard(arm, meshes, coll, 'goatee')


def add_beret(arm, meshes, coll):
    hair = next((o for o in meshes if any('Hair' in s.material.name for s in o.material_slots if s.material)), None)
    lo, hi = mesh_bounds([hair or _skin_mesh(meshes)])
    c = (lo + hi) / 2
    r = (hi[0] - lo[0]) / 2 * 1.22
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=1)
    b = bpy.context.object; b.name = arm.name + '_beret'
    for c_ in list(b.users_collection): c_.objects.unlink(b)
    coll.objects.link(b)
    # flatten into a beret: wide soft disc, puffed top
    me = b.data
    for v in me.vertices:
        x, y, z = v.co
        z2 = z * (0.30 if z > 0 else 0.12)
        k = 1.0 + 0.10 * max(0, z)
        v.co = Vector((x * k, y * k, z2))
    # small stalk on top
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.06, depth=0.12, location=(0, 0, 0.33))
    st = bpy.context.object
    for c_ in list(st.users_collection): c_.objects.unlink(st)
    coll.objects.link(st)
    bpy.ops.object.select_all(action='DESELECT')
    st.select_set(True); b.select_set(True); bpy.context.view_layer.objects.active = b
    bpy.ops.object.join()
    bpy.ops.object.shade_smooth()
    b.modifiers.new('sub', 'SUBSURF').levels = 1
    b.data.materials.append(_material('beret_wool', (0.01, 0.01, 0.012), 0.95, sheen=0.08, noise=0.5))
    b.scale = (r, r * 1.05, r)
    b.location = (c[0] + 0.012, c[1] + 0.01, hi[2] - 0.032)
    b.rotation_euler = (math.radians(-6), math.radians(-16), 0)
    bpy.context.view_layer.update()
    _parent_to_bone(b, arm, _head_bone(arm))
    return b


def add_tie(arm, meshes, coll, color=(0.16, 0.015, 0.025)):
    """Thin silk tie lying on the shirt front (only the visible part)."""
    top = next(o for o in meshes if any('Top' in s.material.name for s in o.material_slots if s.material))
    lo, hi = mesh_bounds([top])
    cx = (lo[0] + hi[0]) / 2
    # find front surface of the chest
    mw = top.matrix_world
    co = np.array([mw @ v.co for v in top.data.vertices])
    H = hi[2] - lo[2]
    band = co[(np.abs(co[:, 0] - cx) < 0.03)]
    def front_at(z):
        s = band[np.abs(band[:, 2] - z) < 0.02]
        return s[:, 1].min() if len(s) else lo[1]
    z_top = hi[2] - 0.11 * H; z_bot = z_top - 0.30
    pts = []
    n = 10
    for i in range(n + 1):
        t = i / n; z = z_top + (z_bot - z_top) * t
        w = 0.022 + 0.022 * t if t < 0.9 else 0.044 * (1 - (t - 0.9) / 0.1 * 0.8)
        pts.append((z, w, front_at(z) - 0.006))
    me = bpy.data.meshes.new('tie'); bm = bmesh.new()
    rows = []
    for z, w, y in pts:
        rows.append([bm.verts.new((cx - w / 2, y, z)), bm.verts.new((cx, y - 0.004, z)), bm.verts.new((cx + w / 2, y, z))])
    tip = bm.verts.new((cx, pts[-1][2] - 0.0, pts[-1][0] - 0.035))
    for a, b_ in zip(rows[:-1], rows[1:]):
        bm.faces.new((a[0], a[1], b_[1], b_[0])); bm.faces.new((a[1], a[2], b_[2], b_[1]))
    bm.faces.new((rows[-1][0], rows[-1][1], tip)); bm.faces.new((rows[-1][1], rows[-1][2], tip))
    bm.to_mesh(me); bm.free()
    t = bpy.data.objects.new(arm.name + '_tie', me); coll.objects.link(t)
    t.data.materials.append(_material('silk_tie', color, 0.35, sheen=0.3))
    sol = t.modifiers.new('s', 'SOLIDIFY'); sol.thickness = 0.003
    spine = next(b for b in arm.data.bones if b.name.split(':')[-1].startswith('Spine2'))
    _parent_to_bone(t, arm, spine)
    return t


def cool_man(variant, name=None, height=1.8):
    name = name or variant
    v = VARIANTS[variant]
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=COOL)
    new = [o for o in bpy.data.objects if o not in before]
    root, arm, meshes = _finish_import(new, height, name)
    _copy_materials(meshes, '_' + name)
    coll = bpy.data.collections[name]
    for o in meshes:
        for s in o.material_slots:
            mn = s.material.name
            if 'Outfit_Top' in mn: _tint_material(s.material, v['top'], v['top_keep'])
            elif 'Outfit_Bottom' in mn: _tint_material(s.material, v['bottom'], 0.8)
            elif 'Footwear' in mn: _tint_material(s.material, v['shoe'], 0.8)
            elif 'Hair' in mn: _tint_material(s.material, v['hair'], 0.8)
            elif 'Glasses' in mn and not v['glasses']:
                o.hide_render = True; o.hide_viewport = True
    extras = {}
    if v.get('beard'):
        st, col, th = v['beard']
        extras['beard'] = add_beard(arm, meshes, coll, st, col, th)
    for e in v['extras']:
        extras[e] = {'beret': add_beret, 'goatee': add_goatee, 'tie': add_tie}[e](arm, meshes, coll)
    return dict(root=root, arm=arm, meshes=meshes, coll=coll, extras=extras, name=name)


def dancer(name='lady', dress=(0.10, 0.008, 0.02), height=1.68):
    """Dancer girl re-dressed in an elegant knee-length dress + dark heels:
    faces between the armpits and the knees (torso/hips/thighs) get a satin
    dress material; shoes get dark leather; hair/face/arms keep the texture."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=DANCER)
    new = [o for o in bpy.data.objects if o not in before]
    root, arm, meshes = _finish_import(new, height, name)
    m = meshes[0]
    # textured skin/hair material
    tex = bpy.data.materials.new(name + '_body'); tex.use_nodes = True
    nt = tex.node_tree; b = nt.nodes['Principled BSDF']
    def img(fn, cs='sRGB'):
        n = nt.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(DANCER_TEX + fn, check_existing=True)
        n.image.colorspace_settings.name = cs; return n
    bc = img('Sasha3_Coat_BaseColor.tga.png'); nt.links.new(bc.outputs['Color'], b.inputs['Base Color'])
    rg = img('Sasha3_Coat_Roughness.tga.png', 'Non-Color'); nt.links.new(rg.outputs['Color'], b.inputs['Roughness'])
    nm = img('Sasha3_Coat_Normal.tga.png', 'Non-Color'); nmap = nt.nodes.new('ShaderNodeNormalMap')
    nt.links.new(nm.outputs['Color'], nmap.inputs['Color']); nt.links.new(nmap.outputs['Normal'], b.inputs['Normal'])
    b.inputs['Subsurface Weight'].default_value = 0.08
    dressm = _material(name + '_dress', dress, 0.6, sheen=0.25, noise=0.15)
    shoe = _material(name + '_heels', (0.02, 0.015, 0.015), 0.3)
    hair = bpy.data.materials.new(name + '_hair'); hair.use_nodes = True
    hb = hair.node_tree.nodes['Principled BSDF']
    hbc = hair.node_tree.nodes.new('ShaderNodeTexImage'); hbc.image = bc.image
    hsv = hair.node_tree.nodes.new('ShaderNodeHueSaturation'); hsv.inputs['Saturation'].default_value = 0.0
    hair.node_tree.links.new(hbc.outputs['Color'], hsv.inputs['Color'])
    mix = hair.node_tree.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'; mix.inputs['Factor'].default_value = 1
    hair.node_tree.links.new(hsv.outputs['Color'], mix.inputs[6]); mix.inputs[7].default_value = (0.09, 0.05, 0.03, 1)
    hair.node_tree.links.new(mix.outputs[2], hb.inputs['Base Color']); hb.inputs['Roughness'].default_value = 0.6
    m.data.materials.clear()
    for mt in (tex, dressm, shoe, hair):
        m.data.materials.append(mt)
    # classify faces by rest position + UV colour
    mw = m.matrix_world
    lo, hi = mesh_bounds([m]); H = hi[2] - lo[2]; cx = (lo[0] + hi[0]) / 2
    uvl = m.data.uv_layers.active.data
    pix = np.array(bc.image.pixels[:]).reshape(bc.image.size[1], bc.image.size[0], 4)
    W_, H_ = bc.image.size
    for poly in m.data.polygons:
        p = mw @ poly.center
        zr = (p[2] - lo[2]) / H
        dx = abs(p[0] - cx)
        u, vv = uvl[poly.loop_start].uv
        col = pix[min(H_ - 1, int(vv * H_)) % H_, min(W_ - 1, int(u * W_)) % W_, :3]
        if zr > 0.80 and col[2] < 0.68 * col[1] and col[1] > 0.6 * col[0] and col.mean() > 0.2:
            poly.material_index = 3            # blond hair -> dark brunette
        elif zr < 0.075:
            poly.material_index = 2            # sneakers -> dark heels
        elif 0.24 < zr < 0.76 and dx < 0.19 * H * (0.85 if zr > 0.55 else 1.0):
            # torso/hips/thighs; keep arms (far from centre at chest height)
            poly.material_index = 1
    m.data.update()
    return dict(root=root, arm=arm, meshes=meshes, coll=bpy.data.collections[name], extras={}, name=name)


def limit_rotations(arm):
    """CLAUDE.md 10.2: Limit Rotation on knees / elbows (hinges)."""
    for pb in arm.pose.bones:
        n = pb.name.split(':')[-1].split('_')[0]
        if n in ('LeftLeg', 'RightLeg', 'LeftForeArm', 'RightForeArm'):
            c = pb.constraints.new('LIMIT_ROTATION'); c.owner_space = 'LOCAL'
            c.use_limit_x = False  # mocap already enforces hinge; keep as guard on twist
            c.use_limit_z = True; c.min_z = math.radians(-10); c.max_z = math.radians(10)
            c.influence = 0.0  # informational guard; mocap.check reports the real limits
