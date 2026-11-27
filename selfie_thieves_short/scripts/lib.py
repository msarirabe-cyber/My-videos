"""selfie_thieves_short - shared helpers: characters, sets, props, lights, camera"""
import bpy, bmesh, math, os, sys, numpy as np
from mathutils import Vector, Matrix, Euler

REPO = '/home/user/My-videos/'
A = REPO + 'assets/'
V = REPO + 'selfie_thieves_short/'
TEX = V + 'tex/'
sys.path.insert(0, REPO + 'mocap')
import mocap  # noqa

FPS = 30


# ---------------------------------------------------------------- basics
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scn = bpy.context.scene
    scn.render.fps = FPS
    return scn


def coll(name):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(c)
    return c


def mesh_bounds(objs):
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    for o in objs:
        if o.type != 'MESH':
            continue
        e = o.evaluated_get(dg)
        me = e.to_mesh()
        if len(me.vertices):
            co = np.empty(len(me.vertices) * 3)
            me.vertices.foreach_get('co', co)
            mw = np.array(e.matrix_world)
            pts.append(co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3])
        e.to_mesh_clear()
    p = np.concatenate(pts)
    return p.min(0), p.max(0)


def bb_bounds(objs):
    bpy.context.view_layer.update()
    pts = []
    for o in objs:
        if o.type != 'MESH':
            continue
        mw = np.array(o.matrix_world)
        bb = np.array(o.bound_box)
        pts.append(bb @ mw[:3, :3].T + mw[:3, 3])
    p = np.concatenate(pts)
    return p.min(0), p.max(0)


def import_any(path):
    before = set(bpy.data.objects)
    if path.endswith('.usdz') or path.endswith('.usd'):
        bpy.ops.wm.usd_import(filepath=path)
    elif path.endswith('.fbx'):
        bpy.ops.import_scene.fbx(filepath=path)
    else:
        bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    return new


def tops_of(objs):
    return [o for o in objs if o.parent is None or o.parent not in objs]


def group(objs, name, c=None):
    """parent all top objects under one empty so the asset moves as one"""
    e = bpy.data.objects.new(name, None)
    (c or bpy.context.scene.collection).objects.link(e)
    for t in tops_of(objs):
        mw = t.matrix_world.copy()
        t.parent = e
        t.matrix_world = mw
    if c is not None:
        for o in objs:
            for uc in list(o.users_collection):
                uc.objects.unlink(o)
            c.objects.link(o)
    return e


def mat(name, color, rough=0.5, metal=0.0, emit=None, estr=0.0, alpha=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if emit is not None:
        b.inputs['Emission Color'].default_value = (*emit, 1)
        b.inputs['Emission Strength'].default_value = estr
    if alpha < 1:
        b.inputs['Alpha'].default_value = alpha
    return m


def img_mat(name, path, emit=0.0, rough=0.3):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    t = nt.nodes.new('ShaderNodeTexImage')
    t.image = bpy.data.images.load(path, check_existing=True)
    t.extension = 'EXTEND'
    nt.links.new(t.outputs[0], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough
    if emit:
        nt.links.new(t.outputs[0], b.inputs['Emission Color'])
        b.inputs['Emission Strength'].default_value = emit
    return m


def pbr_mat(name, base, scale=1.0, tint=None):
    """Poly Haven texture set tex/<base>_diff/nor_gl/rough_1k.jpg (box-mapped)"""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (scale, scale, scale)
    nt.links.new(tc.outputs['Object'], mp.inputs[0])

    def tex(kind, non_color=False):
        t = nt.nodes.new('ShaderNodeTexImage')
        t.image = bpy.data.images.load(TEX + f'{base}_{kind}_1k.jpg', check_existing=True)
        if non_color:
            t.image.colorspace_settings.name = 'Non-Color'
        t.projection = 'BOX'
        t.projection_blend = 0.3
        nt.links.new(mp.outputs[0], t.inputs[0])
        return t
    d = tex('diff')
    if tint:
        mx = nt.nodes.new('ShaderNodeMix')
        mx.data_type = 'RGBA'
        mx.blend_type = 'MULTIPLY'
        mx.inputs['Factor'].default_value = 1.0
        nt.links.new(d.outputs[0], mx.inputs[6])
        mx.inputs[7].default_value = (*tint, 1)
        nt.links.new(mx.outputs[2], b.inputs['Base Color'])
    else:
        nt.links.new(d.outputs[0], b.inputs['Base Color'])
    r = tex('rough', True)
    nt.links.new(r.outputs[0], b.inputs['Roughness'])
    n = tex('nor_gl', True)
    nm = nt.nodes.new('ShaderNodeNormalMap')
    nt.links.new(n.outputs[0], nm.inputs['Color'])
    nt.links.new(nm.outputs[0], b.inputs['Normal'])
    return m


def relink_images(texdir):
    files = os.listdir(texdir)
    norm = lambda s: ''.join(ch for ch in s.lower() if ch.isalnum())
    for im in bpy.data.images:
        if im.source != 'FILE':
            continue
        if im.has_data or (im.filepath and os.path.exists(bpy.path.abspath(im.filepath))):
            continue
        key = norm(os.path.splitext(os.path.basename(im.filepath or im.name))[0])
        best = None
        for f in files:
            k = norm(os.path.splitext(f)[0].replace('.tga', ''))
            if k and (k in key or key in k or key[:20] == k[:20]):
                best = f
                break
        if best:
            im.filepath = texdir + best
            im.reload()


def bsdf_of(m):
    if not m or not m.use_nodes:
        return None
    for n in m.node_tree.nodes:
        if n.type == 'BSDF_PRINCIPLED':
            return n
    return None


def multiply_color(m, rgb, keep_tex=True):
    """put a colour multiply between the base-colour texture and the BSDF"""
    nt = m.node_tree
    b = bsdf_of(m)
    inp = b.inputs['Base Color']
    if inp.is_linked and keep_tex:
        src = inp.links[0].from_socket
        mx = nt.nodes.new('ShaderNodeMix')
        mx.data_type = 'RGBA'
        mx.blend_type = 'MULTIPLY'
        mx.inputs['Factor'].default_value = 1.0
        nt.links.new(src, mx.inputs[6])
        mx.inputs[7].default_value = (*rgb, 1)
        nt.links.new(mx.outputs[2], inp)
    else:
        for l in list(inp.links):
            nt.links.remove(l)
        inp.default_value = (*rgb, 1)


# ---------------------------------------------------------------- characters
class Char:
    pass


def _finish_char(new, name, height, texdir=None):
    for o in new:
        if o.animation_data:
            o.animation_data.action = None
            for t in list(o.animation_data.nla_tracks):
                o.animation_data.nla_tracks.remove(t)
    arm = [o for o in new if o.type == 'ARMATURE'][0]
    for o in new:  # glTF helper spheres etc.
        if o.type == 'MESH' and not any(m.type == 'ARMATURE' for m in o.modifiers) and o.parent is None:
            o.hide_render = True
            o.hide_viewport = True
    if texdir:
        relink_images(texdir)
    for pb in arm.pose.bones:
        pb.location = (0, 0, 0)
        pb.rotation_mode = 'QUATERNION'
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.scale = (1, 1, 1)
    top = arm
    while top.parent is not None:
        top = top.parent
    top.name = name
    bpy.context.view_layer.update()
    meshes = [o for o in new if o.type == 'MESH' and any(m.type == 'ARMATURE' for m in o.modifiers) and not o.hide_render]
    lo, hi = mesh_bounds(meshes)
    s = height / (hi[2] - lo[2])
    top.scale = [v * s for v in top.scale]
    bpy.context.view_layer.update()
    lo, hi = mesh_bounds(meshes)
    top.location = top.location + Vector((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2]))
    bpy.context.view_layer.update()
    c = Char()
    c.name, c.top, c.arm, c.meshes, c.objs = name, top, arm, meshes, new
    return c


def place_char(c, x, y, z=0.0):
    """move the character so its hips are over (x,y), feet at z (rest pose)"""
    bpy.context.view_layer.update()
    T = mocap.Target(c.arm)
    h = T.head('Hips')
    c.top.location += Vector((x - h[0], y - h[1], z))
    bpy.context.view_layer.update()


def load_cool_man(name='Thief1', height=1.80):
    new = import_any(A + 'characters/cool_man/scene.gltf')
    c = _finish_char(new, name, height)
    # THIEF 1: dark hoodie look - coat and top go dark charcoal, glasses removed
    for o in c.meshes:
        for m in o.data.materials:
            if not m:
                continue
            if 'Outfit_Top' in m.name:
                multiply_color(m, (0.13, 0.14, 0.16))
            if 'Glasses' in m.name:
                o.hide_render = True
    return c


def load_teen(name='Teen', height=1.72):
    new = import_any(A + 'characters/teen_boy/source/protagonist.fbx')
    return _finish_char(new, name, height, A + 'characters/teen_boy/textures/')


def load_dancer(name='Owner', height=1.66):
    new = import_any(A + 'characters/dancer_girl/source/Wave Hip Hop Dance (1).fbx')
    return _finish_char(new, name, height, A + 'characters/dancer_girl/textures/')


FOOL_RENAME = {'spine': 'Hips', 'spine.001': 'Spine', 'spine.002': 'Spine1', 'spine.003': 'Spine2',
               'spine.004': 'Neck', 'spine.006': 'Head'}


def load_fool(name='Thief2', height=1.76):
    new = import_any(A + 'characters/the_fool/source/The Fool Character Model.fbx')
    arm = [o for o in new if o.type == 'ARMATURE'][0]
    for b in arm.data.bones:
        if b.name in FOOL_RENAME:
            b.name = FOOL_RENAME[b.name]
    c = _finish_char(new, name, height, A + 'characters/the_fool/textures/')
    return c


# ---------------------------------------------------------------- re-clothing
def face_groups(o):
    """dominant vertex group (bone) name per face"""
    me = o.data
    names = {g.index: g.name for g in o.vertex_groups}
    vbest = []
    for v in me.vertices:
        if v.groups:
            g = max(v.groups, key=lambda g: g.weight)
            vbest.append(names.get(g.group, ''))
        else:
            vbest.append('')
    out = []
    for p in me.polygons:
        cnt = {}
        for vi in p.vertices:
            cnt[vbest[vi]] = cnt.get(vbest[vi], 0) + 1
        out.append(max(cnt, key=cnt.get))
    return out


def assign_regions(o, rule, mats):
    """rule(bone_name, face_center_local, face_index) -> key in mats or None (keep)"""
    me = o.data
    idx = {}
    for k, m in mats.items():
        me.materials.append(m)
        idx[k] = len(me.materials) - 1
    fg = face_groups(o)
    for i, p in enumerate(me.polygons):
        k = rule(fg[i], p.center, i)
        if k is not None:
            p.material_index = idx[k]


def fabric(name, rgb, rough=0.85, scale=220.0, bump=0.25):
    """solid cloth colour with a fine weave noise so it doesn't look plastic"""
    m = mat(name, rgb, rough)
    nt = m.node_tree
    b = bsdf_of(m)
    n = nt.nodes.new('ShaderNodeTexNoise')
    n.inputs['Scale'].default_value = scale
    n.inputs['Detail'].default_value = 6
    bm = nt.nodes.new('ShaderNodeBump')
    bm.inputs['Strength'].default_value = bump
    bm.inputs['Distance'].default_value = 0.002
    nt.links.new(n.outputs[0], bm.inputs['Height'])
    nt.links.new(bm.outputs[0], b.inputs['Normal'])
    # tiny colour variation
    mx = nt.nodes.new('ShaderNodeMix')
    mx.data_type = 'RGBA'
    mx.inputs['Factor'].default_value = 0.12
    mx.inputs[6].default_value = (*rgb, 1)
    mx.inputs[7].default_value = (rgb[0] * 0.7, rgb[1] * 0.7, rgb[2] * 0.7, 1)
    nt.links.new(n.outputs[0], mx.inputs['Factor'])
    mr = nt.nodes.new('ShaderNodeMath')
    mr.operation = 'MULTIPLY'
    mr.inputs[1].default_value = 0.25
    nt.links.new(n.outputs[0], mr.inputs[0])
    nt.links.new(mr.outputs[0], mx.inputs['Factor'])
    nt.links.new(mx.outputs[2], b.inputs['Base Color'])
    return m


def skin_mat(name, rgb=(0.62, 0.42, 0.32)):
    m = mat(name, rgb, 0.5)
    b = bsdf_of(m)
    b.inputs['Subsurface Weight'].default_value = 0.15
    b.inputs['Subsurface Radius'].default_value = (0.9, 0.4, 0.25)
    b.inputs['Subsurface Scale'].default_value = 0.01
    return m


def restyle_fool(c):
    """THIEF 2: red cap (separate prop), grey hoodie, jeans, natural skin"""
    o = [m for m in c.meshes if m.name.startswith('LP')][0]
    mats = {'skin': skin_mat('fool_skin', (0.60, 0.40, 0.30)),
            'hood': fabric('fool_hoodie', (0.33, 0.34, 0.36)),
            'jeans': pbr_denim('fool_jeans'),
            'hair': fabric('fool_hair', (0.09, 0.06, 0.04), 0.7, 600, 0.5),
            'shoe': mat('fool_shoe', (0.05, 0.05, 0.05), 0.6)}
    # head size for hair split
    zs = np.array([v.co for v in o.data.vertices])

    z0, z1 = zs[:, 2].min(), zs[:, 2].max()

    def rule(g, ctr, i):
        h = (ctr.z - z0) / (z1 - z0)
        if g in ('Head', 'Jaw', 'Neck') or g.startswith('Eyeball'):
            return 'skin'
        if g.startswith('hand'):
            return 'skin'
        if g.startswith(('shin', 'thigh', 'pelvis')) or (g == 'Hips' and h < 0.50):
            return 'jeans' if h < 0.50 else 'hood'
        if g.startswith(('foot', 'toe', 'heel')):
            return 'shoe'
        return 'hood'
    assign_regions(o, rule, mats)
    # hair = upper back part of the head faces (rest-pose mesh coords)
    hz = None
    me = o.data
    fg = face_groups(o)
    head = [p for i, p in enumerate(me.polygons) if fg[i] == 'Head']
    if head:
        zc = np.array([p.center.z for p in head])
        top = zc.max()
        lo = np.percentile(zc, 5)
        cut = lo + (top - lo) * 0.70
        hidx = list(me.materials).index(mats['hair'])
        for p in head:
            if p.center.z > cut:
                p.material_index = hidx
    # teeth: plain off-white, eyes: natural brown iris, eyeballs a bit smaller
    new = {'Teeth': mat('fool_teeth', (0.80, 0.77, 0.70), 0.35),
           'Eye: White': mat('fool_eyewhite', (0.80, 0.78, 0.74), 0.2),
           'Eye: Pupil': mat('fool_pupil', (0.01, 0.01, 0.01), 0.1),
           'Eye: Iris': mat('fool_iris', (0.16, 0.08, 0.035), 0.2)}
    for ob in c.objs:
        if ob.type != 'MESH' or ob.name.startswith('LP'):
            continue
        for k, mt in enumerate(ob.data.materials):
            if mt and mt.name.split('.')[0] in new:
                ob.data.materials[k] = new[mt.name.split('.')[0]]
    c.restyled = True


def pbr_denim(name):
    m = fabric(name, (0.10, 0.17, 0.32), 0.9, 400, 0.4)
    return m


def restyle_dancer(c):
    """OWNER: home clothes - long-sleeve top + soft sweatpants; keep face/hands/shoes"""
    o = c.meshes[0]
    tex = A + 'characters/dancer_girl/textures/'
    base = bpy.data.materials.new('owner_skin')
    base.use_nodes = True
    nt = base.node_tree
    b = bsdf_of(base)
    t = nt.nodes.new('ShaderNodeTexImage')
    t.image = bpy.data.images.load(tex + 'Sasha3_Coat_BaseColor.tga.png', check_existing=True)
    nt.links.new(t.outputs[0], b.inputs['Base Color'])
    tn = nt.nodes.new('ShaderNodeTexImage')
    tn.image = bpy.data.images.load(tex + 'Sasha3_Coat_Normal.tga.png', check_existing=True)
    tn.image.colorspace_settings.name = 'Non-Color'
    nm = nt.nodes.new('ShaderNodeNormalMap')
    nt.links.new(tn.outputs[0], nm.inputs['Color'])
    nt.links.new(nm.outputs[0], b.inputs['Normal'])
    b.inputs['Roughness'].default_value = 0.55
    o.data.materials.clear()
    o.data.materials.append(base)
    mats = {'top': fabric('owner_top', (0.10, 0.22, 0.26)),
            'pants': fabric('owner_pants', (0.07, 0.07, 0.085))}

    def rule(g, ctr, i):
        g = g.replace('mixamorig:', '')
        if g in ('Spine', 'Spine1', 'Spine2', 'LeftShoulder', 'RightShoulder', 'LeftArm', 'RightArm',
                 'LeftForeArm', 'RightForeArm'):
            return 'top'
        if g in ('Hips', 'LeftUpLeg', 'RightUpLeg', 'LeftLeg', 'RightLeg'):
            return 'pants'
        return None
    assign_regions(o, rule, mats)


def restyle_teen(c):
    """TEEN: plain t-shirt (the model's shirt print is a superhero logo - removed)"""
    for o in c.meshes:
        for m in o.data.materials:
            if m and m.name == 'outfit_top':
                b = bsdf_of(m)
                for l in list(b.inputs['Base Color'].links):
                    m.node_tree.links.remove(l)
                b.inputs['Base Color'].default_value = (0.13, 0.22, 0.17, 1)


# ---------------------------------------------------------------- props built in code
def _obj(name, me, c=None):
    o = bpy.data.objects.new(name, me)
    (c or bpy.context.scene.collection).objects.link(o)
    return o


def rounded_slab(name, w, h, d, r, bevel_seg=6, mats=None):
    """device body: w (x) x h (y) x d (z) with rounded corners r and a small edge bevel"""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= w
        v.co.y *= h
        v.co.z *= d
    # round the 4 vertical corner edges
    edges = [e for e in bm.edges if abs((e.verts[0].co - e.verts[1].co).z) > d * 0.9]
    bmesh.ops.bevel(bm, geom=edges, offset=r, segments=bevel_seg, affect='EDGES', profile=0.5)
    # small bevel on the remaining (front/back rim) edges
    rim = [e for e in bm.edges if abs((e.verts[0].co - e.verts[1].co).z) < 1e-6]
    bmesh.ops.bevel(bm, geom=rim, offset=min(d * 0.35, 0.0025), segments=3, affect='EDGES', profile=0.5)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    o = _obj(name, me)
    return o


def screen_mat(name, path, strength=1.0):
    """pure emission screen (no reflections) so the picture is identical in every shot"""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Strength'].default_value = strength
    t = nt.nodes.new('ShaderNodeTexImage')
    if path and os.path.exists(path):
        t.image = bpy.data.images.load(path, check_existing=True)
        t.interpolation = 'Cubic'
        t.extension = 'EXTEND'
        nt.links.new(t.outputs[0], em.inputs['Color'])
    else:
        em.inputs['Color'].default_value = (0.02, 0.025, 0.03, 1)
    nt.links.new(em.outputs[0], out.inputs['Surface'])
    return m


def screen_plane(name, w, h, material, z, uvs=((0, 0), (1, 0), (1, 1), (0, 1))):
    me = bpy.data.meshes.new(name)
    hw, hh = w / 2, h / 2
    me.from_pydata([(-hw, -hh, z), (hw, -hh, z), (hw, hh, z), (-hw, hh, z)], [], [(0, 1, 2, 3)])
    me.uv_layers.new()
    uv = me.uv_layers[0].data
    for i, (u, v) in enumerate(uvs):
        uv[i].uv = (u, v)
    me.materials.append(material)
    return _obj(name, me)


def device(name, w, h, d, r, bezel, screen_img, emit=1.0, body_rgb=(0.02, 0.02, 0.022), cam_back=True,
           uvs=((0, 0), (1, 0), (1, 1), (0, 1))):
    """tablet/phone: long side along local Y, screen faces local +Z. Origin at the centre."""
    body = rounded_slab(name, w, h, d, r)
    body.data.materials.append(mat(name + '_body', body_rgb, 0.35, 0.3))
    glass = mat(name + '_bezel', (0.01, 0.01, 0.012), 0.08)
    # black glass front covering the bezel
    fr = rounded_slab(name + '_front', w - 0.001, h - 0.001, 0.0004, r * 0.95)
    fr.location.z = d / 2 + 0.0001
    fr.data.materials.append(glass)
    fr.parent = body
    sm = screen_mat(name + '_screen', screen_img, emit)
    sc = screen_plane(name + '_screen', w - 2 * bezel, h - 2 * bezel, sm, d / 2 + 0.0006, uvs)
    sc.parent = body
    body['screen'] = sc.name
    if cam_back:
        bpy.ops.mesh.primitive_cylinder_add(radius=min(w, h) * 0.035, depth=0.0012, vertices=24,
                                            location=(-w / 2 + min(w, h) * 0.09, h / 2 - min(w, h) * 0.09, -d / 2 - 0.0004))
        cm = bpy.context.object
        cm.name = name + '_camlens'
        cm.data.materials.append(mat(name + '_lens', (0.0, 0.0, 0.0), 0.05, 0.5))
        cm.parent = body
    return body


IPAD_UV = ((1, 0), (1, 1), (0, 1), (0, 0))      # landscape: picture up = local +X, right = local -Y


def ipad(img):
    # 24.5 x 17.5 x 0.6 cm, black bezel; long side along Y; held landscape
    return device('iPad', 0.175, 0.245, 0.006, 0.010, 0.010, img, body_rgb=(0.35, 0.35, 0.37), uvs=IPAD_UV)


def phone(name, img):
    return device(name, 0.072, 0.150, 0.008, 0.009, 0.0035, img, body_rgb=(0.05, 0.05, 0.06))


def cap(name, color=(0.55, 0.03, 0.03)):
    """baseball cap: dome of six panels + curved brim + button. Fits a head of ~0.19 m"""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=0.1)
    for v in list(bm.verts):
        if v.co.z < -0.002:
            bm.verts.remove(v)
    for v in bm.verts:
        v.co.z *= 0.95
        v.co.y *= 1.08
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    dome = _obj(name, me)
    sol = dome.modifiers.new('thick', 'SOLIDIFY')
    sol.thickness = 0.004
    m = fabric(name + '_mat', color, 0.8, 500, 0.3)
    dome.data.materials.append(m)
    for p in me.polygons:
        p.use_smooth = True
    # brim: flat half-annulus in front (-Y), slightly curved down
    bm = bmesh.new()
    segs = 20
    vs = []
    for i in range(segs + 1):
        a = math.pi * i / segs
        for rr in (0.095, 0.17):
            x = math.cos(a) * 0.098
            y = -math.sin(a) * (rr if rr > 0.1 else 0.105)
            drop = -0.022 * (abs(x) / 0.098) ** 2 - (0.012 if rr > 0.1 else 0)
            vs.append(bm.verts.new((x, y, 0.004 + drop)))
    for i in range(segs):
        a, b, c2, d2 = vs[2 * i], vs[2 * i + 1], vs[2 * i + 3], vs[2 * i + 2]
        bm.faces.new((a, b, c2, d2))
    me2 = bpy.data.meshes.new(name + '_brim')
    bm.to_mesh(me2)
    bm.free()
    brim = _obj(name + '_brim', me2)
    s2 = brim.modifiers.new('thick', 'SOLIDIFY')
    s2.thickness = 0.005
    brim.data.materials.append(m)
    brim.parent = dome
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.008, location=(0, 0, 0.095))
    bt = bpy.context.object
    bt.name = name + '_button'
    bt.data.materials.append(m)
    bt.parent = dome
    return dome


def attach_to_bone(o, arm, bone, world_matrix=None):
    """parent o to a bone keeping its current (or given) world transform"""
    bpy.context.view_layer.update()
    mw = world_matrix if world_matrix is not None else o.matrix_world.copy()
    o.parent = arm
    o.parent_type = 'BONE'
    o.parent_bone = bone
    bpy.context.view_layer.update()
    o.matrix_world = mw


def load_asset(path, name, size_axis=None, size=None, scale=None, c=None):
    """import an asset, group it, scale (uniform) so that its extent on size_axis
    (0=x,1=y,2=z) equals size, put its bottom-centre at the origin"""
    new = import_any(path)
    meshes = [o for o in new if o.type == 'MESH']
    g = group(new, name, c)
    bpy.context.view_layer.update()
    lo, hi = bb_bounds(meshes)
    s = scale if scale else size / (hi[size_axis] - lo[size_axis])
    g.scale = (s, s, s)
    bpy.context.view_layer.update()
    lo, hi = bb_bounds(meshes)
    g.location = Vector((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2]))
    bpy.context.view_layer.update()
    g['meshes'] = [o.name for o in meshes]
    return g, meshes


def move_group(g, loc=None, rot_z_deg=None):
    if rot_z_deg is not None:
        g.rotation_euler.z = math.radians(rot_z_deg)
        g.location = Matrix.Rotation(math.radians(rot_z_deg), 3, 'Z') @ g.location
    if loc is not None:
        g.location += Vector(loc)
    bpy.context.view_layer.update()


def ground_plane(name, x0, x1, y0, y1, z, material, c=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [], [(0, 1, 2, 3)])
    o = _obj(name, me, c)
    o.data.materials.append(material)
    return o


def box_obj(name, center, size, material, c=None, bevel=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= size[0]
        v.co.y *= size[1]
        v.co.z *= size[2]
    if bevel:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=3, affect='EDGES', profile=0.5)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = _obj(name, me, c)
    o.location = center
    o.data.materials.append(material)
    return o


def street_light(name, loc, height=6.0, arm_dir=(0, -1), c=None, power=900, color=(1.0, 0.72, 0.42)):
    """cobra-head street light: tapered steel pole, curved arm, lamp head with warm area light"""
    pole_m = mat(name + '_steel', (0.32, 0.33, 0.34), 0.45, 0.8)
    # tapered pole
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=20, radius1=0.10, radius2=0.06, depth=height)
    me = bpy.data.meshes.new(name + '_pole')
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    pole = _obj(name + '_pole', me, c)
    pole.location = (loc[0], loc[1], height / 2)
    pole.data.materials.append(pole_m)
    # base
    bpy.ops.mesh.primitive_cylinder_add(radius=0.16, depth=0.35, vertices=20, location=(loc[0], loc[1], 0.175))
    base = bpy.context.object
    base.name = name + '_base'
    base.data.materials.append(pole_m)
    # curved arm (bezier with bevel)
    cu = bpy.data.curves.new(name + '_armc', 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = 0.035
    cu.bevel_resolution = 3
    sp = cu.splines.new('BEZIER')
    sp.bezier_points.add(1)
    ax, ay = arm_dir
    p0 = Vector((loc[0], loc[1], height - 0.3))
    p1 = Vector((loc[0] + ax * 1.6, loc[1] + ay * 1.6, height + 0.25))
    sp.bezier_points[0].co = p0
    sp.bezier_points[0].handle_left = p0 - Vector((0, 0, 0.3))
    sp.bezier_points[0].handle_right = p0 + Vector((0, 0, 0.5))
    sp.bezier_points[1].co = p1
    sp.bezier_points[1].handle_left = p1 - Vector((ax * 0.7, ay * 0.7, 0))
    sp.bezier_points[1].handle_right = p1 + Vector((ax * 0.3, ay * 0.3, 0))
    arm = _obj(name + '_arm', cu, c)
    arm.data.materials.append(pole_m)
    # lamp head: flattened rounded body + emissive lens underneath
    head = rounded_slab(name + '_head', 0.30, 0.65, 0.12, 0.12)
    head.location = p1 + Vector((ax * 0.25, ay * 0.25, -0.02))
    head.rotation_euler.z = math.atan2(ay, ax) - math.pi / 2
    head.data.materials.append(mat(name + '_headm', (0.42, 0.43, 0.44), 0.4, 0.6))
    lens = rounded_slab(name + '_lens', 0.22, 0.45, 0.02, 0.09)
    lens.parent = head
    lens.location = (0, 0, -0.06)
    lens.data.materials.append(mat(name + '_lensm', (1, 0.9, 0.7), 0.2, 0, color, 25.0))
    for o in (base, head, lens):
        if c is not None:
            for uc in list(o.users_collection):
                uc.objects.unlink(o)
            c.objects.link(o)
    ld = bpy.data.lights.new(name + '_L', 'SPOT')
    ld.energy = power
    ld.color = color
    ld.spot_size = math.radians(130)
    ld.spot_blend = 0.6
    ld.shadow_soft_size = 0.25
    L = _obj(name + '_L', ld, c)
    L.location = head.location + Vector((0, 0, -0.1))
    return L


def world_hdri(path, strength=0.3, tint=(1, 1, 1), bg_strength=None):
    scn = bpy.context.scene
    w = bpy.data.worlds.new('world')
    scn.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes['Background']
    env = nt.nodes.new('ShaderNodeTexEnvironment')
    env.image = bpy.data.images.load(path, check_existing=True)
    mx = nt.nodes.new('ShaderNodeMix')
    mx.data_type = 'RGBA'
    mx.blend_type = 'MULTIPLY'
    mx.inputs['Factor'].default_value = 1
    nt.links.new(env.outputs[0], mx.inputs[6])
    mx.inputs[7].default_value = (*tint, 1)
    nt.links.new(mx.outputs[2], bg.inputs['Color'])
    bg.inputs['Strength'].default_value = strength
    return w


def sun(name, rot_deg, energy, color, angle=2.0):
    ld = bpy.data.lights.new(name, 'SUN')
    ld.energy = energy
    ld.color = color
    ld.angle = math.radians(angle)
    o = _obj(name, ld)
    o.rotation_euler = [math.radians(a) for a in rot_deg]
    return o


def area(name, loc, target, energy, color=(1, 1, 1), size=1.0, kind='AREA'):
    ld = bpy.data.lights.new(name, kind)
    try:
        ld.cycles.is_caustics_light = False
    except Exception:
        pass
    ld.energy = energy
    ld.color = color
    if kind == 'AREA':
        ld.size = size
    else:
        ld.shadow_soft_size = size
    o = _obj(name, ld)
    o.visible_camera = False
    o.visible_glossy = False
    o.location = loc
    d = Vector(target) - Vector(loc)
    o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    return o


def render_setup(res=(720, 1280), samples=32, pct=100):
    scn = bpy.context.scene
    scn.render.engine = 'CYCLES'
    scn.cycles.device = 'CPU'
    scn.cycles.samples = samples
    scn.cycles.use_adaptive_sampling = True
    scn.cycles.adaptive_threshold = 0.05
    scn.cycles.use_denoising = True
    scn.cycles.denoiser = 'OPENIMAGEDENOISE'
    scn.cycles.max_bounces = 4
    scn.cycles.diffuse_bounces = 2
    scn.cycles.glossy_bounces = 2
    scn.cycles.transmission_bounces = 4
    scn.cycles.transparent_max_bounces = 8
    scn.cycles.caustics_reflective = False
    scn.cycles.caustics_refractive = False
    scn.cycles.blur_glossy = 1.0
    scn.render.resolution_x, scn.render.resolution_y = res
    scn.render.resolution_percentage = pct
    scn.render.use_motion_blur = False
    scn.render.fps = FPS
    scn.view_settings.view_transform = 'AgX'
    scn.view_settings.look = 'AgX - Medium High Contrast'
    scn.render.image_settings.file_format = 'PNG'
    scn.render.threads_mode = 'AUTO'
    return scn


def camera(name='Cam', lens=35):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.clip_start = 0.02
    cd.clip_end = 400
    cd.sensor_width = 36
    o = _obj(name, cd)
    bpy.context.scene.camera = o
    return o


def look(cam, loc, target, roll=0.0):
    cam.location = Vector(loc)
    d = Vector(target) - Vector(loc)
    q = d.to_track_quat('-Z', 'Y')
    e = q.to_euler()
    cam.rotation_euler = e
    if roll:
        cam.rotation_euler.rotate_axis('Z', math.radians(roll))
