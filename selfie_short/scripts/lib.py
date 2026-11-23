"""The Better Selfie - shared scene library (sets, characters, props, screens).
Run with the bpy venv:  ~/bpyenv/bin/python -I script.py
"""
import bpy, sys, math, os, numpy as np
from mathutils import Vector, Matrix, Euler

R = '/home/user/My-videos/'
sys.path[:0] = [R + 'mocap', R + 'mocap/examples']
import mocap, scene_utils as su

SS = R + 'selfie_short/'
TX = SS + 'textures/'
PH = SS + 'polyhaven/'
GEN = SS + 'gen/'           # generated screen images
A = R + 'assets/'
os.makedirs(GEN, exist_ok=True)


# ---------------------------------------------------------------- basics
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def render_setup(w=720, h=1280, samples=24, engine='CYCLES'):
    s = bpy.context.scene
    s.render.engine = engine
    s.render.resolution_x, s.render.resolution_y = w, h
    s.render.resolution_percentage = 100
    s.render.fps = 30
    s.render.use_motion_blur = False
    s.view_settings.view_transform = 'AgX'
    s.view_settings.look = 'AgX - Medium High Contrast'
    if engine == 'CYCLES':
        s.cycles.device = 'CPU'
        s.cycles.samples = samples
        s.cycles.use_denoising = True
        s.cycles.max_bounces = 4
        s.cycles.diffuse_bounces = 2
        s.cycles.glossy_bounces = 2
        s.cycles.transmission_bounces = 4
        s.cycles.transparent_max_bounces = 8
        s.cycles.caustics_reflective = False
        s.cycles.caustics_refractive = False
        s.cycles.blur_glossy = 1.0
    return s


def sky(strength=1.0, rot_deg=0.0, sun=4.0, sun_rot=(math.radians(50), 0, math.radians(35)), hdri=None):
    s = bpy.context.scene
    w = bpy.data.worlds.new('World'); s.world = w; w.use_nodes = True
    nt = w.node_tree; bg = nt.nodes['Background']
    env = nt.nodes.new('ShaderNodeTexEnvironment')
    env.image = bpy.data.images.load(hdri or PH + 'kloofendal_48d_partly_cloudy_puresky_2k.hdr', check_existing=True)
    mp = nt.nodes.new('ShaderNodeMapping'); tc = nt.nodes.new('ShaderNodeTexCoord')
    mp.inputs['Rotation'].default_value[2] = math.radians(rot_deg)
    nt.links.new(tc.outputs['Generated'], mp.inputs['Vector'])
    nt.links.new(mp.outputs['Vector'], env.inputs['Vector'])
    nt.links.new(env.outputs['Color'], bg.inputs['Color'])
    bg.inputs['Strength'].default_value = strength
    sl = None
    if sun:
        d = bpy.data.lights.new('Sun', 'SUN'); d.energy = sun; d.angle = math.radians(2.0)
        d.color = (1.0, 0.96, 0.9)
        sl = bpy.data.objects.new('Sun', d); s.collection.objects.link(sl); sl.rotation_euler = sun_rot
    return sl


def area_light(name, loc, target, energy=200, size=1.0, color=(1, 1, 1)):
    d = bpy.data.lights.new(name, 'AREA'); d.energy = energy; d.size = size; d.color = color
    o = bpy.data.objects.new(name, d); bpy.context.scene.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return o


def camera(name='Cam', lens=35):
    c = bpy.data.objects.new(name, bpy.data.cameras.new(name)); bpy.context.scene.collection.objects.link(c)
    c.data.lens = lens; c.data.clip_start = 0.02; c.data.clip_end = 500
    bpy.context.scene.camera = c
    return c


def look(cam, loc, target, roll=0.0, lens=None):
    cam.location = loc
    q = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y')
    e = q.to_euler(); cam.rotation_euler = e
    if roll:
        cam.rotation_euler.rotate_axis('Z', math.radians(roll))
    if lens:
        cam.data.lens = lens


def render_to(path):
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


def new_objs(before):
    return [o for o in bpy.data.objects if o not in before]


def bounds(objs):
    pts = []
    for o in objs:
        if o.type != 'MESH':
            continue
        pts.append(np.array([o.matrix_world @ Vector(c) for c in o.bound_box]))
    p = np.concatenate(pts)
    return p.min(0), p.max(0)


def mesh_points(o):
    dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg); me = e.to_mesh()
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co)
    mw = np.array(e.matrix_world); e.to_mesh_clear()
    return co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]


def group(objs, name, loc=(0, 0, 0), rot_z=0.0, scale=1.0):
    """parent top-level objects to a new empty and place it"""
    root = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(root)
    for o in objs:
        if o.parent is None:
            o.parent = root
    root.location = loc; root.rotation_euler = (0, 0, math.radians(rot_z)); root.scale = (scale,) * 3
    bpy.context.view_layer.update()
    return root


def replace_image(old_sub, new_path):
    """point every image-texture node using an image whose name contains old_sub at new_path"""
    new = bpy.data.images.load(new_path, check_existing=True)
    n = 0
    for m in bpy.data.materials:
        if not m.use_nodes:
            continue
        for nd in m.node_tree.nodes:
            if nd.type == 'TEX_IMAGE' and nd.image and old_sub in nd.image.name and nd.image != new:
                nd.image = new; n += 1
    return n


# ---------------------------------------------------------------- materials
def mat(name, color, rough=0.5, metal=0.0, emit=None, emit_strength=1.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if emit is not None:
        b.inputs['Emission Color'].default_value = (*emit, 1)
        b.inputs['Emission Strength'].default_value = emit_strength
    return m


def img_mat(name, path, rough=0.3, emit=0.0, extension='CLIP'):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(path, check_existing=True)
    t.extension = extension
    nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough
    if emit:
        nt.links.new(t.outputs['Color'], b.inputs['Emission Color'])
        b.inputs['Emission Strength'].default_value = emit
    return m


def pbr_mat(name, folder, scale=1.0, rough_mult=1.0):
    k = os.path.basename(folder.rstrip('/'))
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (scale, scale, scale)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    def tex(suffix, non_color=False):
        p = f'{folder}/{k}_{suffix}.jpg'
        if not os.path.exists(p):
            return None
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(p, check_existing=True)
        if non_color:
            t.image.colorspace_settings.name = 'Non-Color'
        nt.links.new(mp.outputs['Vector'], t.inputs['Vector'])
        return t
    d = tex('Diffuse'); r = tex('Rough', True); n = tex('nor_gl', True)
    if d: nt.links.new(d.outputs['Color'], b.inputs['Base Color'])
    if r:
        mm = nt.nodes.new('ShaderNodeMath'); mm.operation = 'MULTIPLY'; mm.inputs[1].default_value = rough_mult
        nt.links.new(r.outputs['Color'], mm.inputs[0]); nt.links.new(mm.outputs[0], b.inputs['Roughness'])
    if n:
        nm = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(n.outputs['Color'], nm.inputs['Color'])
        nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    return m


def recolor(m, color, lo=0.45, hi=1.25, rough=None):
    """keep the texture's shading (folds, seams) but make the fabric one plain colour"""
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    lk = b.inputs['Base Color'].links
    bw = nt.nodes.new('ShaderNodeRGBToBW')
    if lk:
        src = lk[0].from_socket
        nt.links.new(src, bw.inputs['Color'])
    else:
        bw.inputs['Color'].default_value = (0.5, 0.5, 0.5, 1)
    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['To Min'].default_value = lo; mr.inputs['To Max'].default_value = hi
    nt.links.new(bw.outputs['Val'], mr.inputs['Value'])
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
    mix.inputs['Factor'].default_value = 1.0
    mix.inputs[6].default_value = (*color, 1)
    nt.links.new(mr.outputs['Result'], mix.inputs[7])
    nt.links.new(mix.outputs[2], b.inputs['Base Color'])
    if rough is not None:
        for l in list(b.inputs['Roughness'].links):
            nt.links.remove(l)
        b.inputs['Roughness'].default_value = rough
    return m


def flatten_texture(m, blur_color):
    """replace a fabric's printed pattern by an even colour, keep the normal map"""
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    for l in list(b.inputs['Base Color'].links):
        nt.links.remove(l)
    b.inputs['Base Color'].default_value = (*blur_color, 1)


# ---------------------------------------------------------------- characters
def _mesh_by_mat(meshes, sub):
    return [o for o in meshes if o.material_slots and sub in o.material_slots[0].name]


def _restyle_common(meshes):
    for o in meshes:                     # make every material its own copy
        for sl in o.material_slots:
            if sl.material:
                sl.material = sl.material.copy()


def _shape_key(o, name, fn):
    """add a shape key; fn(local_co[N,3]) -> displacement[N,3] (mesh local units)"""
    if o.data.shape_keys is None:
        o.shape_key_add(name='Basis', from_mix=False)
    k = o.shape_key_add(name=name, from_mix=False)
    co = np.array([v.co for v in o.data.vertices])
    d = fn(co)
    k.data.foreach_set('co', (co + d).ravel())
    k.value = 0.0
    return k


def _smooth_w(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def face_keys_mrman(body, beard=None, moust=None):
    """expressions on the Mr Man head (mesh units = cm, face towards -Y).
    squint (both eyes), mouth_open (jaw down), smile (corners up/out), frown."""
    def squint(co):
        d = np.zeros_like(co)
        for sx in (-1, 1):
            ex, ez = 3.2 * sx, 172.0
            r = np.hypot((co[:, 0] - ex) / 2.6, (co[:, 2] - ez - 0.9) / 1.4)
            w = (1 - _smooth_w(r, 0.55, 1.0)) * (co[:, 1] < -8.0)
            d[:, 2] -= 0.62 * w           # upper lid comes down
            d[:, 1] -= 0.18 * w           # stays in front of the eyeball
            r2 = np.hypot((co[:, 0] - ex) / 2.4, (co[:, 2] - ez + 1.2) / 1.0)
            w2 = (1 - _smooth_w(r2, 0.5, 1.0)) * (co[:, 1] < -8.0)
            d[:, 2] += 0.30 * w2          # lower lid / cheek pushes up
            d[:, 1] -= 0.10 * w2
            # brows pulled down + in (scowl)
            r3 = np.hypot((co[:, 0] - ex * 0.85) / 3.0, (co[:, 2] - 174.6) / 1.2)
            w3 = (1 - _smooth_w(r3, 0.4, 1.0)) * (co[:, 1] < -8.0)
            d[:, 2] -= 0.35 * w3
        return d
    def mouth_open(co):
        d = np.zeros_like(co)
        # jaw: everything below the lip line in front of the neck drops and rotates back a bit
        w = (1 - _smooth_w(co[:, 2], 162.3, 163.1)) * _smooth_w(co[:, 2], 152.0, 157.5) * \
            (1 - _smooth_w(np.abs(co[:, 0]), 4.0, 6.5)) * _smooth_w(-co[:, 1], 4.0, 8.0)
        d[:, 2] -= 1.3 * w
        d[:, 1] += 0.25 * w
        return d
    def smile(co):
        d = np.zeros_like(co)
        for sx in (-1, 1):
            r = np.hypot((co[:, 0] - 2.3 * sx) / 1.6, (co[:, 2] - 164.0) / 1.2)
            w = (1 - _smooth_w(r, 0.3, 1.0)) * (co[:, 1] < -7.5)
            d[:, 2] += 0.55 * w; d[:, 0] += 0.35 * sx * w; d[:, 1] += 0.2 * w
            r2 = np.hypot((co[:, 0] - 3.6 * sx) / 1.8, (co[:, 2] - 166.6) / 1.5)   # cheeks lift
            w2 = (1 - _smooth_w(r2, 0.3, 1.0)) * (co[:, 1] < -7.5)
            d[:, 2] += 0.35 * w2; d[:, 1] -= 0.2 * w2
        return d
    def frown(co):
        return -smile(co) * np.array([0.6, 0.0, 0.9])
    keys = {}
    for o in [body] + [x for x in (beard, moust) if x is not None]:
        keys[o.name] = {n: _shape_key(o, n, f) for n, f in
                        (('squint', squint), ('mouth_open', mouth_open), ('smile', smile), ('frown', frown))}
    return keys


def set_face(ch, **vals):
    for o in ch['face_meshes']:
        if o.data.shape_keys:
            for n, v in vals.items():
                k = o.data.shape_keys.key_blocks.get(n)
                if k: k.value = v


def key_face(ch, frame, **vals):
    for o in ch['face_meshes']:
        if o.data.shape_keys:
            for n, v in vals.items():
                k = o.data.shape_keys.key_blocks.get(n)
                if k:
                    k.value = v; k.keyframe_insert('value', frame=frame)


def hide_covered_skin(meshes, keep_z=150.0, keep_x=69.0):
    """Mr Man: delete body skin that is fully covered by the clothes (it pokes through at the waist)"""
    import bmesh
    body = _mesh_by_mat(meshes, 'Bodymat_1')[0]
    bm = bmesh.new(); bm.from_mesh(body.data)
    kill = [v for v in bm.verts if v.co.z < keep_z and abs(v.co.x) < keep_x]
    bmesh.ops.delete(bm, geom=kill, context='VERTS'); bm.to_mesh(body.data); bm.free()


def donald(at=(0, 0, 0), name='Donald'):
    """Mr Man Walking restyled: no glasses, goatee, plain olive t-shirt, blue jeans"""
    root, arm, meshes = su.import_character(A + 'characters/mr_man_walking/scene.gltf', 1.78, at=at, name=name)
    _restyle_common(meshes)
    hide_covered_skin(meshes)
    for o in _mesh_by_mat(meshes, 'Eyewear'):
        o.hide_render = True; o.hide_viewport = True
    beard = _mesh_by_mat(meshes, 'Beard')[0]
    # beard -> goatee: keep only the chin patch
    import bmesh
    bm = bmesh.new(); bm.from_mesh(beard.data)
    kill = [v for v in bm.verts if abs(v.co.x) > 2.3 or v.co.z > 161.6 and abs(v.co.x) > 1.6]
    bmesh.ops.delete(bm, geom=kill, context='VERTS'); bm.to_mesh(beard.data); bm.free()
    top = _mesh_by_mat(meshes, 'Top')[0].material_slots[0].material
    recolor(top, (0.085, 0.11, 0.045), 0.86, 1.04, rough=0.85)    # plain olive tee
    bot = _mesh_by_mat(meshes, 'Bottom')[0].material_slots[0].material
    recolor(bot, (0.10, 0.17, 0.33), 0.55, 1.35, rough=0.8)     # denim
    body = _mesh_by_mat(meshes, 'Bodymat_1')[0]
    moust = _mesh_by_mat(meshes, 'Moustache')[0]
    face_keys_mrman(body, beard, moust)
    hair = _mesh_by_mat(meshes, 'Hair')[0]
    ch = dict(root=root, arm=arm, meshes=meshes, body=body, hair=hair,
              face_meshes=[body, beard, moust], name=name)
    mouth_insert(ch)
    return ch


def officer_b(at=(0, 0, 0), name='OfficerB'):
    """second officer: Mr Man copy, full beard kept, no glasses, navy uniform shirt + trousers, black shoes"""
    root, arm, meshes = su.import_character(A + 'characters/mr_man_walking/scene.gltf', 1.80, at=at, name=name)
    _restyle_common(meshes)
    hide_covered_skin(meshes)
    for o in _mesh_by_mat(meshes, 'Eyewear'):
        o.hide_render = True; o.hide_viewport = True
    top = _mesh_by_mat(meshes, 'Top')[0].material_slots[0].material
    recolor(top, (0.03, 0.045, 0.11), 0.88, 1.03, rough=0.7)
    bot = _mesh_by_mat(meshes, 'Bottom')[0].material_slots[0].material
    recolor(bot, (0.03, 0.04, 0.09), 0.6, 1.2, rough=0.7)
    hair = _mesh_by_mat(meshes, 'Hair')[0].material_slots[0].material
    recolor(hair, (0.09, 0.07, 0.06), 0.5, 1.3)
    ch = dict(root=root, arm=arm, meshes=meshes, face_meshes=[], name=name)
    badge(ch, 'mixamorig:Spine2_04', side=1)
    return ch


def officer_a(at=(0, 0, 0), name='OfficerA'):
    """Cool Man in a plain dark-blue police uniform (coat + shirt + trousers navy), no glasses"""
    root, arm, meshes = su.import_character(A + 'characters/cool_man/scene.gltf', 1.80, at=at, name=name)
    _restyle_common(meshes)
    for o in _mesh_by_mat(meshes, 'Glasses'):
        o.hide_render = True; o.hide_viewport = True
    top = _mesh_by_mat(meshes, 'Outfit_Top')[0].material_slots[0].material
    recolor(top, (0.022, 0.032, 0.085), 0.6, 0.95, rough=0.75)
    bot = _mesh_by_mat(meshes, 'Outfit_Bottom')[0].material_slots[0].material
    recolor(bot, (0.03, 0.04, 0.09), 0.6, 1.2, rough=0.7)
    ft = _mesh_by_mat(meshes, 'Footwear')[0].material_slots[0].material
    recolor(ft, (0.03, 0.03, 0.03), 0.6, 1.3, rough=0.4)
    ch = dict(root=root, arm=arm, meshes=meshes, face_meshes=[], name=name)
    badge(ch, 'mixamorig:Spine2_81', side=1)
    return ch


def _bone_world(arm, bone):
    b = arm.data.bones[bone]
    return arm.matrix_world @ b.head_local, arm.matrix_world @ b.tail_local


def _closest_surface(meshes, p, direction):
    """first point on the body surface along -direction from p (rest pose)"""
    best = None
    for o in meshes:
        if o.hide_render:
            continue
        pts = mesh_points(o)
        d = pts - np.array(p)
        lat = d - np.outer(d @ direction, direction)
        sel = np.linalg.norm(lat, axis=1) < 0.02
        if sel.any():
            v = (d[sel] @ direction).max()
            best = v if best is None else max(best, v)
    return best


def badge(ch, bone, side=1):
    """small plain gold shield badge on the left chest (no text), parented to the chest bone"""
    arm = ch['arm']
    h, t = _bone_world(arm, bone)
    # chest point: 10 cm right/left of centre, slightly below the bone head, on the coat surface
    p = np.array(h) + np.array([0.085 * side, 0, 0.02])
    fwd = np.array([0, -1.0, 0])
    dist = _closest_surface([m for m in ch['meshes']], p, fwd)
    if dist is None:
        dist = 0.12
    loc = p + fwd * (dist + 0.004)
    # shield outline
    import bmesh
    me = bpy.data.meshes.new('badge'); bm = bmesh.new()
    pts = []
    for i in range(25):
        a = i / 24
        if a < 0.5:   # top edge with two points
            x = -0.025 + a * 2 * 0.05; y = 0.022 + 0.004 * math.sin(a * 2 * math.pi * 2)
        else:
            b2 = (a - 0.5) * 2
            x = 0.025 * math.cos(b2 * math.pi / 2 * 2 - 0) * (1 - b2 * 0.0)
            x = 0.025 - b2 * 0.05
            y = 0.022 - 0.045 * math.sin(b2 * math.pi) - 0.0
        pts.append((x, y))
    # simpler shield: top line, curved sides to a point
    pts = [(-0.022, 0.024), (-0.008, 0.028), (0.0, 0.031), (0.008, 0.028), (0.022, 0.024),
           (0.024, 0.004), (0.018, -0.012), (0.009, -0.022), (0.0, -0.028), (-0.009, -0.022),
           (-0.018, -0.012), (-0.024, 0.004)]
    vs = [bm.verts.new((x, 0, y)) for x, y in pts]
    f = bm.faces.new(vs)
    ext = bmesh.ops.extrude_face_region(bm, geom=[f])
    for v in [e for e in ext['geom'] if isinstance(e, bmesh.types.BMVert)]:
        v.co.y -= 0.003
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(ch['name'] + '_badge', me); bpy.context.scene.collection.objects.link(o)
    bev = o.modifiers.new('bev', 'BEVEL'); bev.width = 0.0012; bev.segments = 2
    o.data.materials.append(mat('badge_gold', (0.78, 0.6, 0.25), 0.28, 1.0))
    # inner star (raised)
    me2 = bpy.data.meshes.new('star'); bm = bmesh.new()
    sp = []
    for i in range(10):
        a = math.pi / 2 + i * math.pi / 5; r = 0.012 if i % 2 == 0 else 0.005
        sp.append(bm.verts.new((r * math.cos(a), -0.0035, r * math.sin(a) - 0.001)))
    f = bm.faces.new(sp); ext = bmesh.ops.extrude_face_region(bm, geom=[f])
    for v in [e for e in ext['geom'] if isinstance(e, bmesh.types.BMVert)]:
        v.co.y -= 0.0015
    bm.to_mesh(me2); bm.free()
    s = bpy.data.objects.new(ch['name'] + '_star', me2); bpy.context.scene.collection.objects.link(s)
    s.data.materials.append(mat('badge_star', (0.85, 0.72, 0.4), 0.2, 1.0)); s.parent = o
    o.location = Vector(loc)
    # parent to bone keeping world transform
    o.parent = arm; o.parent_type = 'BONE'; o.parent_bone = bone
    bpy.context.view_layer.update()
    o.matrix_parent_inverse = Matrix.Identity(4)
    o.matrix_world = Matrix.Translation(Vector(loc))
    ch['badge'] = o
    return o


# ---------------------------------------------------------------- hand grip (finger pose on top of mocap)
def grip(ch, res, side='Right', frames=None, amount=1.0, ease=6, kind='phone', thumb_swing=0.0):
    """Overwrite finger rotations with a holding grip on the given frames (scene frames, inclusive).
    kind 'phone': fingers wrap the back/side of a phone, thumb on the front.
    kind 'fist': closed hand. kind 'thumbs_up': fist with the thumb straight up."""
    T = res.T; arm = ch['arm']
    act = arm.animation_data.action
    h = T.j(side + 'Hand'); i1 = T.j(side + 'HandIndex1'); p1 = T.j(side + 'HandPinky1')
    sgn = 1 if side == 'Left' else -1
    n = sgn * np.cross(T.H[i1] - T.H[h], T.H[p1] - T.H[h]); n /= np.linalg.norm(n)
    angs = {'phone': {'Index': (8, 10, 6), 'Middle': (10, 10, 6), 'Ring': (22, 25, 12), 'Pinky': (30, 30, 15), 'Thumb': (-28, -12, -5)},
            'fist': {'Index': (80, 95, 55), 'Middle': (85, 95, 55), 'Ring': (88, 95, 55), 'Pinky': (90, 95, 55), 'Thumb': (35, 30, 25)},
            'thumbs_up': {'Index': (85, 95, 55), 'Middle': (88, 95, 55), 'Ring': (90, 95, 55), 'Pinky': (92, 95, 55), 'Thumb': (-10, -5, 0)},
            'relaxed': {'Index': (18, 28, 18), 'Middle': (22, 30, 18), 'Ring': (26, 32, 18), 'Pinky': (30, 32, 18), 'Thumb': (5, 12, 10)}}[kind]
    f0, f1 = frames
    for f, a3 in angs.items():
        for k in (1, 2, 3):
            b = T.j(f'{side}Hand{f}{k}'); c = T.j(f'{side}Hand{f}{k + 1}')
            if b is None or c is None:
                continue
            d = T.H[c] - T.H[b]
            if f == 'Thumb':
                # thumb curls across the palm
                ax = np.cross(n, d) * 0.5 + d * 0.0 + np.cross(d, T.H[i1] - T.H[p1]) * 0.0
                ax = np.cross(n, d)
            else:
                ax = np.cross(n, d)
            Rk = mocap.rot_axis(ax, math.radians(a3[k - 1] * amount))
            if f == 'Thumb' and k == 1 and thumb_swing:
                Rk = mocap.rot_axis(n, math.radians(thumb_swing)) @ Rk
            basis = T.R[b].T @ Rk @ T.R[b]
            q = mocap.mat_to_quat(basis[None])[0]
            name = T.bnames[b]
            fcs = [fc for fc in act.fcurves if fc.data_path == f'pose.bones["{name}"].rotation_quaternion']
            if not fcs:
                fcs = [act.fcurves.new(f'pose.bones["{name}"].rotation_quaternion', index=i, action_group=name) for i in range(4)]
                for i, fc in enumerate(fcs):
                    fc.keyframe_points.add(2)
                    fc.keyframe_points[0].co = (res.frames[0], [1, 0, 0, 0][i]); fc.keyframe_points[1].co = (res.frames[1], [1, 0, 0, 0][i])
            for fc in fcs:
                i = fc.array_index
                for kp in fc.keyframe_points:
                    fr = kp.co[0]
                    if fr < f0 - ease or fr > f1 + ease:
                        continue
                    w = 1.0
                    if fr < f0: w = 1 - (f0 - fr) / ease
                    if fr > f1: w = 1 - (fr - f1) / ease
                    w = w * w * (3 - 2 * w)
                    kp.co[1] = kp.co[1] * (1 - w) + q[i] * w
                fc.update()


# ---------------------------------------------------------------- props (code-built, real sizes)
def rounded_box(name, size, radius, segs=4, material=None):
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.object; o.name = name; o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    bv = o.modifiers.new('bev', 'BEVEL'); bv.width = radius; bv.segments = segs; bv.limit_method = 'NONE'
    bpy.ops.object.shade_smooth()
    if material: o.data.materials.append(material)
    return o


def phone(name='Phone', screen_img=None):
    """7.4 x 15.6 x 0.8 cm smartphone: rounded aluminium frame, black glass, emissive screen, camera bump.
    Local axes: +Z = screen normal, +Y = top of the phone. Origin = centre."""
    body = rounded_box(name, (0.074, 0.156, 0.0080), 0.0039, 5, mat(name + '_alu', (0.08, 0.08, 0.09), 0.3, 0.9))
    glass = rounded_box(name + '_glass', (0.0715, 0.1535, 0.0006), 0.0034, 4, mat(name + '_glassm', (0.005, 0.005, 0.006), 0.35))
    glass.location = (0, 0, 0.0040); glass.parent = body
    bpy.ops.mesh.primitive_plane_add(size=1); scr = bpy.context.object; scr.name = name + '_screen'
    scr.scale = (0.0675, 0.1475, 1); bpy.ops.object.transform_apply(scale=True)
    scr.location = (0, 0, 0.00435); scr.parent = body
    if screen_img:
        scr.data.materials.append(img_mat(name + '_scr', screen_img, 0.15, emit=1.6))
    bump = rounded_box(name + '_cam', (0.022, 0.022, 0.0016), 0.004, 3, mat(name + '_cambump', (0.06, 0.06, 0.065), 0.3, 0.8))
    bump.location = (-0.020, 0.058, -0.0047); bump.parent = body
    for i, (x, y) in enumerate(((-0.0245, 0.0635), (-0.0155, 0.0635), (-0.0245, 0.0525))):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.0035, depth=0.0012, vertices=24, location=(x, y, -0.0058))
        l = bpy.context.object; l.name = f'{name}_lens{i}'; l.parent = body
        l.data.materials.append(mat(name + '_lens', (0.01, 0.01, 0.015), 0.05, 0.5))
    return body, scr


def set_screen(scr, path):
    m = scr.data.materials[0]
    for nd in m.node_tree.nodes:
        if nd.type == 'TEX_IMAGE':
            nd.image = bpy.data.images.load(path, check_existing=True)


def monitor(name='Monitor', screen_img=None):
    """24-inch office monitor (53 x 31.5 cm panel) on a stand. Origin = bottom of the stand base (on the desk)."""
    dark = mat(name + '_plastic', (0.025, 0.025, 0.028), 0.45)
    base = rounded_box(name, (0.24, 0.18, 0.012), 0.005, 3, dark); base.location = (0, 0, 0.006)
    bpy.ops.object.transform_apply(location=True)
    neck = rounded_box(name + '_neck', (0.05, 0.025, 0.26), 0.008, 3, dark); neck.location = (0, 0.04, 0.14); neck.parent = base
    panel = rounded_box(name + '_panel', (0.545, 0.03, 0.33), 0.006, 3, dark); panel.location = (0, 0.012, 0.36); panel.parent = base
    bpy.ops.mesh.primitive_plane_add(size=1); scr = bpy.context.object; scr.name = name + '_screen'
    scr.scale = (0.527, 0.297, 1); bpy.ops.object.transform_apply(scale=True)
    scr.rotation_euler = (math.radians(90), 0, 0); scr.location = (0, -0.0035, 0.365); scr.parent = base
    if screen_img:
        scr.data.materials.append(img_mat(name + '_scr', screen_img, 0.2, emit=1.4))
    return base, scr


def keyboard(name='Keyboard'):
    """full-size keyboard 44 x 13 x 2 cm with individual keycaps (no legends)"""
    kb = rounded_box(name, (0.44, 0.13, 0.018), 0.004, 3, mat(name + '_case', (0.03, 0.03, 0.032), 0.5))
    keym = mat(name + '_keys', (0.05, 0.05, 0.055), 0.6)
    bpy.ops.mesh.primitive_cube_add(size=1); k = bpy.context.object; k.name = name + '_keys'
    k.scale = (0.016, 0.016, 0.008); bpy.ops.object.transform_apply(scale=True)
    bv = k.modifiers.new('bev', 'BEVEL'); bv.width = 0.002; bv.segments = 2
    arr = k.modifiers.new('ax', 'ARRAY'); arr.count = 22; arr.relative_offset_displace = (1.18, 0, 0)
    arr2 = k.modifiers.new('ay', 'ARRAY'); arr2.count = 6; arr2.relative_offset_displace = (0, 1.18, 0)
    k.location = (-0.205, -0.052, 0.012); k.parent = kb; k.data.materials.append(keym)
    return kb


def mouse(name='Mouse'):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=32, ring_count=16)
    m = bpy.context.object; m.name = name; m.scale = (0.031, 0.058, 0.019)
    bpy.ops.object.transform_apply(scale=True)
    import bmesh
    bm = bmesh.new(); bm.from_mesh(m.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.001], context='VERTS'); bm.to_mesh(m.data); bm.free()
    bpy.ops.object.shade_smooth(); m.data.materials.append(mat(name + 'm', (0.03, 0.03, 0.033), 0.4))
    return m


def handcuffs(name='Cuffs'):
    """pair of steel handcuffs: two bevelled rings (inner 6.5 cm) joined by a 3-link chain"""
    steel = mat(name + '_steel', (0.62, 0.63, 0.65), 0.22, 1.0)
    parts = []
    for i, x in enumerate((-0.07, 0.07)):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.037, minor_radius=0.0045, major_segments=48, minor_segments=10)
        r = bpy.context.object; r.name = f'{name}_ring{i}'; r.scale = (1, 1, 1.9)
        r.location = (x, 0, 0); r.rotation_euler = (math.radians(90), 0, 0)
        r.data.materials.append(steel); parts.append(r)
        bpy.ops.mesh.primitive_cube_add(size=1); blk = bpy.context.object; blk.name = f'{name}_lock{i}'
        blk.scale = (0.022, 0.016, 0.03); blk.location = (x * 0.55, 0, 0.0)
        blk.modifiers.new('b', 'BEVEL').width = 0.003; blk.data.materials.append(steel); parts.append(blk)
    for j in range(3):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.007, minor_radius=0.0018, major_segments=24, minor_segments=8)
        l = bpy.context.object; l.name = f'{name}_link{j}'; l.scale = (1.4, 1, 1)
        l.location = (-0.012 + j * 0.012, 0, 0); l.rotation_euler = (math.radians(90 * (j % 2)), 0, 0)
        l.data.materials.append(steel); parts.append(l)
    root = group(parts, name)
    for p in parts: bpy.context.view_layer.objects.active = p
    return root


# ---------------------------------------------------------------- sets
def import_usd(path, scale=0.01):
    before = set(bpy.data.objects)
    bpy.ops.wm.usd_import(filepath=path, scale=scale)
    return new_objs(before)


def import_gltf(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    return new_objs(before)


def living_room():
    objs = import_usd(A + 'buildings/living_room/Living_Room.usdz')
    for n in ('lambert18SG_baseColor_scale0', 'lambert27SG_baseColor_scale1', 'lambert28SG_baseColor_scale2', 'lambert29SG_baseColor_scale3',
              'lambert30SG_baseColor_scale0', 'lambert31SG_baseColor_scale4', 'lambert12SG_baseColor', 'lambert13SG_baseColor'):
        replace_image(n, TX + n + '.jpg')
    return objs


def sofa_info(objs):
    """the 2-seat red sofa against the back wall (faces -Y). returns centre x,y and seat top z"""
    me = [o for o in objs if o.type == 'MESH']
    # sofa region from the top view: x -0.55..1.35, y -0.65..0.10
    pts = np.concatenate([mesh_points(o) for o in me])
    sel = (pts[:, 0] > -0.45) & (pts[:, 0] < 1.25) & (pts[:, 1] > -0.62) & (pts[:, 1] < -0.15) & (pts[:, 2] > 0.2) & (pts[:, 2] < 0.75)
    return pts[sel]


def police_car(loc=(0, 0, 0), rot_z=0.0, name='PoliceCar'):
    objs = import_usd(A + 'vehicles/police_car_modern/Police_car.usdz')
    replace_image('body_baseColor', TX + 'car_body_notext.jpg')
    root = group(objs, name, loc, rot_z)
    return root, objs


def house():
    objs = import_usd(A + 'buildings/suburban_house/Suburban_House.usdz')
    return objs


def station_building():
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=A + 'buildings/building_interior_effect/source/maya2sketchfab.fbx')
    objs = new_objs(before)
    for n in ('19bf38091feec853a91bd893509f027b', 'nsled-5ovled-vertical-led-open-sign',
              'nhung_kinh_nghiem', 'IMG_3279', 'photo-1510148199876'):
        for f in os.listdir(TX):
            if f.startswith(n):
                for im in bpy.data.images:
                    pass
    # FBX image names are 'fileN' - swap by file path
    for im in list(bpy.data.images):
        fp = os.path.basename(bpy.path.abspath(im.filepath))
        if fp and os.path.exists(TX + fp):
            im.filepath = TX + fp; im.reload()
    return objs


def ground_plane(name, size, material, loc=(0, 0, 0), sx=None, sy=None):
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc)
    o = bpy.context.object; o.name = name; o.scale = (sx or size, sy or size, 1)
    bpy.ops.object.transform_apply(scale=True)
    o.data.materials.append(material)
    return o


def polyhaven(k, loc=(0, 0, 0), rot_z=0.0, scale=1.0, name=None):
    objs = import_gltf(f'{PH}{k}/{k}.gltf')
    return group(objs, name or k, loc, rot_z, scale), objs


def mouth_insert(ch):
    """dark mouth interior (code-built), merged into the skinned head mesh (100% head bone) so it
    moves exactly with the face. Hidden inside the head at rest; the 'mouth_open' shape key
    brings it forward between the lips."""
    import bmesh
    body = ch['body']; me = body.data
    hb = [b.name for b in ch['arm'].data.bones if b.name.startswith('mixamorig:Head_')][0]
    vg = body.vertex_groups.get(hb) or body.vertex_groups.new(name=hb)
    mm = mat('mouth_in', (0.03, 0.006, 0.006), 1.0)
    mm.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = 0.0
    me.materials.append(mm); mi = len(me.materials) - 1
    bm = bmesh.new(); bm.from_mesh(me)
    nv0 = len(bm.verts)
    ret = bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=12, radius=1.0)
    new = ret['verts']
    for f in {f for v in new for f in v.link_faces}:
        f.material_index = mi; f.smooth = True
    c_open = Vector((0, -11.75, 162.55)); r_open = Vector((1.4, 0.45, 0.75))
    c_shut = Vector((0, -9.0, 162.8)); r_shut = Vector((0.3, 0.1, 0.1))
    unit = [v.co.copy() for v in new]
    keys = bm.verts.layers.shape
    for v, u in zip(new, unit):
        shut = c_shut + Vector((u.x * r_shut.x, u.y * r_shut.y, u.z * r_shut.z))
        opn = c_open + Vector((u.x * r_open.x, u.y * r_open.y, u.z * r_open.z))
        v.co = shut
        for k in keys.keys():
            v[keys[k]] = opn if k == 'mouth_open' else shut
    bm.to_mesh(me); bm.free()
    idx = list(range(nv0, len(me.vertices)))
    for g in body.vertex_groups:
        if g != vg:
            g.remove(idx)
    vg.add(idx, 1.0, 'REPLACE')
    return body
