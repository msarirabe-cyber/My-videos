"""shared helpers for the TV-hijacker Short: characters, materials, props, sets"""
import bpy, math, os, sys, numpy as np
from mathutils import Vector, Matrix, Euler

ROOT = '/home/user/My-videos/hijack_work'
PH = ROOT + '/ph'
sys.path.insert(0, '/home/user/My-videos/mocap')
sys.path.insert(0, '/home/user/My-videos/mocap/examples')
import mocap  # noqa
import scene_utils as su  # noqa

COOL = ROOT + '/hijack_short/cool_man/scene.gltf'
MRMAN = ROOT + '/hijack_short/mr_man_walking/scene.gltf'
FPS = 30


# ---------------------------------------------------------------- scene setup
def new_scene(res=(720, 1280), samples=16, pct=100):
    su.clear()
    scn = bpy.context.scene
    scn.render.engine = 'CYCLES'
    scn.cycles.device = 'CPU'
    scn.cycles.samples = samples
    scn.cycles.use_denoising = True
    scn.cycles.max_bounces = 4
    scn.cycles.diffuse_bounces = 2
    scn.cycles.glossy_bounces = 2
    scn.cycles.transmission_bounces = 4
    scn.cycles.transparent_max_bounces = 6
    scn.cycles.caustics_reflective = False
    scn.cycles.caustics_refractive = False
    scn.cycles.blur_glossy = 1.0
    scn.render.use_motion_blur = False          # CLAUDE.md: NO motion blur
    scn.render.resolution_x, scn.render.resolution_y = res
    scn.render.resolution_percentage = pct
    scn.render.fps = FPS
    scn.render.use_persistent_data = True
    scn.view_settings.view_transform = 'AgX'
    scn.view_settings.look = 'AgX - Medium High Contrast'
    w = bpy.data.worlds.new('W'); scn.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (0.01, 0.012, 0.02, 1)
    w.node_tree.nodes['Background'].inputs[1].default_value = 1.0
    cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam'))
    scn.collection.objects.link(cam); scn.camera = cam
    cam.data.sensor_width = 36; cam.data.clip_start = 0.02; cam.data.clip_end = 3000
    return cam


def world_hdri(path, strength=1.0, rot=0.0, tint=(1, 1, 1)):
    w = bpy.context.scene.world; nt = w.node_tree
    for n in list(nt.nodes):
        if n.type not in ('OUTPUT_WORLD',):
            nt.nodes.remove(n)
    out = [n for n in nt.nodes if n.type == 'OUTPUT_WORLD'][0]
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Rotation'].default_value[2] = rot
    env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(path)
    mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'
    mul.inputs['Factor'].default_value = 1.0; mul.inputs[7].default_value = (*tint, 1)
    bg = nt.nodes.new('ShaderNodeBackground'); bg.inputs[1].default_value = strength
    nt.links.new(tc.outputs['Generated'], mp.inputs['Vector']); nt.links.new(mp.outputs[0], env.inputs[0])
    nt.links.new(env.outputs[0], mul.inputs[6]); nt.links.new(mul.outputs[2], bg.inputs[0])
    nt.links.new(bg.outputs[0], out.inputs[0])
    return bg


# ---------------------------------------------------------------- materials
def mat(name, color, rough=0.6, metal=0.0, emit=None, estr=0.0, alpha=1.0, spec=0.5):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color[:3], 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    b.inputs['Specular IOR Level'].default_value = spec
    if emit is not None:
        b.inputs['Emission Color'].default_value = (*emit[:3], 1)
        b.inputs['Emission Strength'].default_value = estr
    if alpha < 1:
        b.inputs['Alpha'].default_value = alpha
    return m


def emit_mat(name, color, strength):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.remove(nt.nodes['Principled BSDF'])
    e = nt.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = (*color[:3], 1); e.inputs[1].default_value = strength
    nt.links.new(e.outputs[0], nt.nodes['Material Output'].inputs[0])
    return m


def glass_mat(name='glass', tint=(0.9, 0.95, 1.0)):
    """thin window glass: mostly see-through with a faint reflection"""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.remove(nt.nodes['Principled BSDF'])
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value = (*tint, 1)
    gl = nt.nodes.new('ShaderNodeBsdfGlossy'); gl.inputs[1].default_value = 0.05
    fr = nt.nodes.new('ShaderNodeFresnel'); fr.inputs[0].default_value = 1.5
    mx = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(fr.outputs[0], mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(gl.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], nt.nodes['Material Output'].inputs[0])
    return m


def pbr(name, folder, scale=1.0, tint=None, rough_mul=1.0, bump=1.0, rot=(0, 0, 0)):
    """Poly Haven texture set -> material using box-mapped object coords"""
    d = f'{PH}/{folder}/textures/'
    files = os.listdir(d)
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (scale, scale, scale)
    mp.inputs['Rotation'].default_value = rot
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])

    def img(key, non_color=False):
        f = [x for x in files if key in x]
        if not f:
            return None
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(d + f[0], check_existing=True)
        t.projection = 'BOX'; t.projection_blend = 0.3
        if non_color:
            t.image.colorspace_settings.name = 'Non-Color'
        nt.links.new(mp.outputs[0], t.inputs[0])
        return t
    diff = img('_diff_') or img('_col_')
    if tint is not None:
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'
        mx.inputs['Factor'].default_value = 1.0; mx.inputs[7].default_value = (*tint, 1)
        nt.links.new(diff.outputs[0], mx.inputs[6]); nt.links.new(mx.outputs[2], b.inputs['Base Color'])
    else:
        nt.links.new(diff.outputs[0], b.inputs['Base Color'])
    arm = img('_arm_', True); rough = img('_rough_', True)
    if arm:
        sp = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(arm.outputs[0], sp.inputs[0])
        mu = nt.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = rough_mul
        nt.links.new(sp.outputs[1], mu.inputs[0]); nt.links.new(mu.outputs[0], b.inputs['Roughness'])
        nt.links.new(sp.outputs[2], b.inputs['Metallic'])
    elif rough:
        nt.links.new(rough.outputs[0], b.inputs['Roughness'])
    nor = img('_nor_gl_', True)
    if nor:
        nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs[0].default_value = bump
        nt.links.new(nor.outputs[0], nm.inputs[1]); nt.links.new(nm.outputs[0], b.inputs['Normal'])
    return m


def box(name, center, size, material=None, rot=(0, 0, 0), parent=None, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=center, rotation=rot)
    o = bpy.context.object; o.name = name; o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if bevel > 0:
        md = o.modifiers.new('bev', 'BEVEL'); md.width = bevel; md.segments = 2
    if material: o.data.materials.append(material)
    if parent: o.parent = parent
    return o


def cyl(name, center, r, depth, material=None, rot=(0, 0, 0), verts=24):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, location=center, rotation=rot, vertices=verts)
    o = bpy.context.object; o.name = name
    if material: o.data.materials.append(material)
    bpy.ops.object.shade_smooth()
    return o


def plane(name, center, size, material=None, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_plane_add(size=1, location=center, rotation=rot)
    o = bpy.context.object; o.name = name; o.scale = (size[0], size[1], 1)
    bpy.ops.object.transform_apply(scale=True)
    if material: o.data.materials.append(material)
    return o


def light(kind, loc, energy, color=(1, 1, 1), size=0.2, rot=(0, 0, 0), name=None, spot=None):
    d = bpy.data.lights.new(name or kind, kind)
    d.energy = energy; d.color = color
    if kind in ('AREA',):
        d.size = size
    elif kind in ('POINT', 'SPOT'):
        d.shadow_soft_size = size
    if kind == 'SPOT' and spot:
        d.spot_size = spot; d.spot_blend = 0.6
    o = bpy.data.objects.new(name or kind, d); bpy.context.scene.collection.objects.link(o)
    o.location = loc; o.rotation_euler = rot
    return o


def aim_at(obj, target):
    d = Vector(target) - obj.location
    obj.rotation_euler = d.to_track_quat('-Z' if obj.type in ('CAMERA', 'LIGHT') else 'Y', 'Y').to_euler()


# ---------------------------------------------------------------- Poly Haven models
def ph(name, loc=(0, 0, 0), rot_z=0.0, scale=1.0, size=None, ground=True, coll=None):
    """import a Poly Haven glTF; returns a parent empty. size=(axis,metres) rescales"""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=f'{PH}/{name}/{name}.gltf')
    new = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new(name + '_root', None); bpy.context.scene.collection.objects.link(root)
    for o in new:
        if o.parent is None:
            o.parent = root
    bpy.context.view_layer.update()
    meshes = [o for o in new if o.type == 'MESH']
    pts = np.array([o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box])
    lo, hi = pts.min(0), pts.max(0)
    if size is not None:
        ax, metres = size
        scale = metres / (hi - lo)[ax]
    # pivot: bottom centre
    for o in new:
        if o.parent is root:
            o.location = Vector(o.location) - Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2] if ground else (lo[2] + hi[2]) / 2))
    root.scale = (scale,) * 3
    root.location = loc; root.rotation_euler = (0, 0, rot_z)
    bpy.context.view_layer.update()
    root['meshes'] = [o.name for o in meshes]
    return root


def ph_meshes(root):
    return [bpy.data.objects[n] for n in root['meshes']]


def bounds(objs):
    bpy.context.view_layer.update()
    pts = np.array([o.matrix_world @ Vector(c) for o in objs for c in o.bound_box])
    return pts.min(0), pts.max(0)


# ---------------------------------------------------------------- characters
def _recolor(m, color=None, desat=0.0, bright=1.0, rough=None, mix_to=None):
    """multiply a glTF texture material by a colour (keeps the texture's pattern)"""
    nt = m.node_tree; b = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]
    link = b.inputs['Base Color'].links
    src = link[0].from_socket if link else None
    hs = nt.nodes.new('ShaderNodeHueSaturation')
    hs.inputs['Saturation'].default_value = 1.0 - desat; hs.inputs['Value'].default_value = bright
    if src is not None:
        nt.links.new(src, hs.inputs['Color'])
    else:
        hs.inputs['Color'].default_value = b.inputs['Base Color'].default_value
    last = hs.outputs[0]
    if color is not None:
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'
        mx.inputs['Factor'].default_value = 1.0; mx.inputs[7].default_value = (*color, 1)
        nt.links.new(last, mx.inputs[6]); last = mx.outputs[2]
    if mix_to is not None:
        col, f = mix_to
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'
        mx.inputs['Factor'].default_value = f; mx.inputs[7].default_value = (*col, 1)
        nt.links.new(last, mx.inputs[6]); last = mx.outputs[2]
    nt.links.new(last, b.inputs['Base Color'])
    if rough is not None:
        for l in list(b.inputs['Roughness'].links):
            nt.links.remove(l)
        b.inputs['Roughness'].default_value = rough
    return m


# Mr Man Walking copies: each clearly different, 1987 clothes
MR_VARIANTS = {
    'dad':     dict(h=1.80, top=((0.62, 0.16, 0.10), 0.85, 1.25), bottom=((0.16, 0.22, 0.42), 1.0, 1.4), hair=((0.35, 0.22, 0.12), 0.0, 1.0), hide=('Beard', 'Eyewear')),
    'son':     dict(h=1.64, top=((0.10, 0.55, 0.60), 1.0, 1.6), bottom=((0.20, 0.26, 0.45), 1.0, 1.5), hair=((0.55, 0.38, 0.22), 0.0, 1.6), hide=('Beard', 'Moustache', 'Eyewear')),
    'husband': dict(h=1.74, top=((0.45, 0.30, 0.16), 1.0, 1.2), bottom=((0.30, 0.28, 0.24), 1.0, 1.2), hair=((0.75, 0.75, 0.75), 1.0, 2.6), hide=('Beard',), facial=((0.8, 0.8, 0.8), 1.0, 2.6)),
    'wife':    dict(h=1.64, top=((0.70, 0.36, 0.55), 1.0, 1.7), bottom=((0.30, 0.14, 0.26), 1.0, 1.2), hair=((0.85, 0.60, 0.45), 0.6, 2.4), hide=('Beard', 'Moustache', 'Eyewear')),
    'fbi1':    dict(h=1.83, top=((0.06, 0.07, 0.10), 1.0, 0.9), bottom=((0.06, 0.07, 0.10), 1.0, 1.0), hair=((0.25, 0.16, 0.10), 0.0, 1.0), hide=('Beard', 'Eyewear')),
    'fbi2':    dict(h=1.77, top=((0.10, 0.10, 0.11), 1.0, 0.9), bottom=((0.10, 0.10, 0.11), 1.0, 1.0), hair=((0.20, 0.20, 0.20), 0.5, 0.8), hide=('Moustache',)),
    'gov':     dict(h=1.79, top=((0.42, 0.43, 0.45), 1.0, 1.3), bottom=((0.40, 0.41, 0.43), 1.0, 1.4), hair=((0.55, 0.52, 0.50), 0.8, 1.8), hide=('Beard', 'Moustache')),
    'young':   dict(h=1.76, top=((0.45, 0.10, 0.12), 1.0, 1.4), bottom=((0.12, 0.16, 0.30), 1.0, 1.3), hair=((0.12, 0.08, 0.06), 0.0, 0.8), hide=('Beard', 'Moustache', 'Eyewear')),
    'swatter': dict(h=1.70, top=((0.85, 0.65, 0.15), 1.0, 1.8), bottom=((0.2, 0.2, 0.25), 1.0, 1.0), hair=((0.2, 0.15, 0.1), 0.0, 1.0), hide=('Beard', 'Moustache', 'Eyewear')),
}


def _mesh_role(o):
    n = (o.data.materials[0].name if o.data.materials else o.name).lower()
    for k in ('top', 'bottom', 'hair', 'beard', 'moustache', 'eyewear', 'shoes', 'body'):
        if k in n:
            return k
    return 'other'


def import_mrman(variant, at=(0, 0, 0), name=None):
    v = MR_VARIANTS[variant]
    root, arm, meshes = su.import_character(MRMAN, v['h'], at=at, name=name or variant)
    for o in list(meshes):
        role = _mesh_role(o)
        if role.capitalize() in v['hide'] or (role == 'eyewear' and 'Eyewear' in v['hide']):
            o.hide_render = True; o.hide_viewport = True
            meshes.remove(o); continue
        # every copy gets its own materials
        o.data = o.data.copy()
        o.data.materials[0] = o.data.materials[0].copy()
        m = o.data.materials[0]
        if role == 'top':
            c, d, b = v['top']; _recolor(m, c, d, b)
        elif role == 'bottom':
            c, d, b = v['bottom']; _recolor(m, c, d, b)
        elif role == 'hair':
            c, d, b = v['hair']; _recolor(m, c, d, b)
        elif role in ('beard', 'moustache') and 'facial' in v:
            c, d, b = v['facial']; _recolor(m, c, d, b)
    arm['variant'] = variant
    return root, arm, meshes


def import_masked(at=(0, 0, 0), name='masked', height=1.80):
    """Cool Man re-dressed: dark suit, pale rubber mask with a frozen grin, dark
    square sunglasses (generic creepy mask - no blond hair, no white suit)"""
    root, arm, meshes = su.import_character(COOL, height, at=at, name=name)
    mask_img = bpy.data.images.load(ROOT + '/tex/mask_skin.png', check_existing=True)
    for o in list(meshes):
        o.data = o.data.copy(); o.data.materials[0] = o.data.materials[0].copy()
        m = o.data.materials[0]; n = m.name.lower()
        b = [x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'][0]
        if 'hair' in n:
            o.hide_render = True; o.hide_viewport = True; meshes.remove(o)
        elif 'skin' in n:
            t = [x for x in m.node_tree.nodes if x.type == 'TEX_IMAGE'][0]
            t.image = mask_img
            b.inputs['Roughness'].default_value = 0.38
            for l in list(b.inputs['Roughness'].links): m.node_tree.links.remove(l)
            b.inputs['Subsurface Weight'].default_value = 0.0
            b.inputs['Coat Weight'].default_value = 0.25
        elif 'outfit_top' in n:
            _recolor(m, (0.09, 0.09, 0.10), 1.0, 0.55, rough=0.85)
        elif 'outfit_bottom' in n:
            _recolor(m, (0.08, 0.08, 0.09), 1.0, 0.5, rough=0.85)
        elif 'glasses' in n:
            _recolor(m, (0.02, 0.02, 0.02), 1.0, 0.2, rough=0.25)
        elif 'eye' in n or 'teeth' in n:
            o.hide_render = True; o.hide_viewport = True; meshes.remove(o)
    lenses = add_sunglasses(arm, meshes)
    return root, arm, meshes, lenses


def bone(arm, canon):
    for b in arm.pose.bones:
        if mocap.canonical(b.name) == canon:
            return b
    raise KeyError(canon)


def add_sunglasses(arm, meshes):
    """two dark, square, glossy lenses on the existing frames, parented to the head bone"""
    gl = [o for o in meshes if 'glasses' in o.data.materials[0].name.lower()][0]
    bpy.context.view_layer.update()
    lo, hi = bounds([gl])
    w = hi[0] - lo[0]; cz = (lo[2] + hi[2]) / 2; fy = lo[1]
    m = mat('sunglass_lens', (0.005, 0.005, 0.008), rough=0.05, spec=1.0)
    hb = bone(arm, 'Head')
    parts = []
    for sx in (-1, 1):
        cx = (lo[0] + hi[0]) / 2 + sx * w * 0.235
        o = box('lens', (cx, fy + 0.009, cz), (w * 0.36, 0.003, (hi[2] - lo[2]) * 0.80), m, bevel=0.005)
        parts.append(o)
    bridge = box('lens_bridge', ((lo[0] + hi[0]) / 2, fy + 0.009, cz + (hi[2] - lo[2]) * 0.25), (w * 0.12, 0.005, 0.008), m)
    parts.append(bridge)
    for o in parts:
        mw = o.matrix_world.copy()
        o.parent = arm; o.parent_type = 'BONE'; o.parent_bone = hb.name
        bpy.context.view_layer.update()
        o.matrix_world = mw
    return parts


def hand_bone(arm, side):
    return bone(arm, side + 'Hand')


def parent_to_bone(obj, arm, canon):
    b = bone(arm, canon)
    bpy.context.view_layer.update()
    mw = obj.matrix_world.copy()
    obj.parent = arm; obj.parent_type = 'BONE'; obj.parent_bone = b.name
    bpy.context.view_layer.update()
    obj.matrix_world = mw


# ---------------------------------------------------------------- joint limits (CLAUDE.md 10.2)
LIMITS = {   # canonical bone: (x(min,max), y(min,max), z(min,max)) degrees in the bone's local space
    'Neck': ((-45, 60), (-80, 80), (-45, 45)),
    'Head': ((-45, 60), (-80, 80), (-45, 45)),
}


def add_limit_constraints(arm, res):
    """Limit Rotation constraints on every major joint. Ranges are the 10.2 joint
    limits, centred on the bone's own rest orientation; since each Mixamo bone
    axis is not the anatomical axis, the per-axis range is the table's widest
    motion for that joint on every axis it can't name exactly, and the hinge
    joints (elbow, knee) are locked to bend one way: measured from the mocap
    itself which sign is 'bend'."""
    import numpy as np
    act = res.action
    names = {b.name: mocap.canonical(b.name) for b in arm.pose.bones}
    table = {'Spine': 80, 'Spine1': 80, 'Spine2': 80, 'Neck': 80, 'Head': 80,
             'LeftArm': 180, 'RightArm': 180, 'LeftShoulder': 40, 'RightShoulder': 40,
             'LeftHand': 80, 'RightHand': 80, 'LeftUpLeg': 120, 'RightUpLeg': 120,
             'LeftFoot': 50, 'RightFoot': 50}
    clipped = []
    for pb in arm.pose.bones:
        c = names[pb.name]
        if c not in table and c not in ('LeftForeArm', 'RightForeArm', 'LeftLeg', 'RightLeg'):
            continue
        # sample the bone's local euler over the clip
        eul = []
        for f in range(res.frames[0], res.frames[1] + 1, 2):
            q = [act.fcurves.find(f'pose.bones["{pb.name}"].rotation_quaternion', index=i) for i in range(4)]
            if q[0] is None:
                break
            from mathutils import Quaternion
            eul.append(Quaternion([k.evaluate(f) for k in q]).to_euler('XYZ'))
        if not eul:
            continue
        E = np.degrees(np.array([[e.x, e.y, e.z] for e in eul]))
        con = pb.constraints.new('LIMIT_ROTATION'); con.owner_space = 'LOCAL'
        con.use_limit_x = con.use_limit_y = con.use_limit_z = True
        if c in table:
            lim = table[c]
            rng = [(-lim, lim)] * 3
        else:
            # hinge: dominant axis is the bend axis; allow 0..145 (elbow) / 0..140 (knee) in the
            # direction the mocap bends, 5 deg the other way; the other axes +-90 (forearm twist 85)
            ax = int(np.argmax(np.abs(E).max(0)))
            sgn = np.sign(E[np.argmax(np.abs(E[:, ax])), ax]) or 1
            bend = 145 if 'Fore' in c else 140
            rng = [(-90, 90)] * 3
            rng[ax] = (-5, bend) if sgn > 0 else (-bend, 5)
        for i, a in enumerate('xyz'):
            lo, hi = math.radians(rng[i][0]), math.radians(rng[i][1])
            setattr(con, f'min_{a}', lo); setattr(con, f'max_{a}', hi)
            if (E[:, i] < rng[i][0] - 0.5).any() or (E[:, i] > rng[i][1] + 0.5).any():
                clipped.append((pb.name, a, float(E[:, i].min()), float(E[:, i].max())))
        pb.rotation_mode = 'QUATERNION'
    return clipped


def actor(kind, at, heading, seq, start_frame=1, name=None):
    """import a character standing at `at` (x, y) and retarget `seq` there.
    (mocap.apply's own `at` mirrors the position when the rig is turned, so
    the character is placed by import instead.) kind: 'masked' or a MR_VARIANTS key"""
    if kind == 'masked':
        root, arm, meshes, extra = import_masked(at=(at[0], at[1], 0), name=name or 'masked')
    else:
        root, arm, meshes = import_mrman(kind, at=(at[0], at[1], 0), name=name)
        extra = None
    res = mocap.apply(arm, seq, start_frame=start_frame, heading=heading)
    return root, arm, meshes, res, extra


# ---------------------------------------------------------------- camera paths
def _ease(x, kind):
    x = min(1.0, max(0.0, x))
    if kind == 'out':          # fast start, soft landing (but never fully stops)
        return 0.82 * (1 - (1 - x) ** 3) + 0.18 * x
    if kind == 'inout':
        return 0.85 * (x * x * (3 - 2 * x)) + 0.15 * x
    return x


def _cr(p0, p1, p2, p3, u):
    p0, p1, p2, p3 = map(np.array, (p0, p1, p2, p3))
    return 0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3)


def cam_path(cam, keys, f0, f1, fps=30, roll_keys=None):
    """keys: list of (t, pos, target, lens, ease) - Catmull-Rom through the
    positions/targets, eased per segment; keyed on every frame (linear)"""
    ts = [k[0] for k in keys]
    for f in range(f0, f1 + 1):
        t = (f - 1) / fps
        i = max(0, min(len(keys) - 2, int(np.searchsorted(ts, t, side='right')) - 1))
        a, b = keys[i], keys[i + 1]
        u = _ease((t - a[0]) / (b[0] - a[0]), b[4])
        g = lambda j, k: keys[max(0, min(len(keys) - 1, j))][k]
        pos = _cr(g(i - 1, 1), a[1], b[1], g(i + 2, 1), u)
        da = (Vector(a[2]) - Vector(a[1])).normalized(); db = (Vector(b[2]) - Vector(b[1])).normalized()
        qa = da.to_track_quat('-Z', 'Y'); qb = db.to_track_quat('-Z', 'Y')
        lens = a[3] + (b[3] - a[3]) * u
        cam.location = pos
        q = qa.slerp(qb, u)
        cam.rotation_euler = q.to_euler()
        if roll_keys:
            r = np.interp(t, [k[0] for k in roll_keys], [k[1] for k in roll_keys])
            cam.rotation_euler.rotate_axis('Z', math.radians(r))
        cam.data.lens = lens
        cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_euler', frame=f)
        cam.data.keyframe_insert('lens', frame=f)
    for ad in (cam.animation_data, cam.data.animation_data):
        for fc in ad.action.fcurves:
            for k in fc.keyframe_points:
                k.interpolation = 'LINEAR'


def optimize(keep=('lamp_shade', 'screen', 'refl', 'moon', 'daysky', 'feed', 'frozen', 'office_screen', 'ph_screen')):
    """faster renders: emissive surfaces that are not real light sources (windows,
    beacons, LEDs, knobs) are not sampled as lights; adaptive sampling"""
    for m in bpy.data.materials:
        if not any(k in m.name.lower() for k in keep):
            try:
                m.cycles.emission_sampling = 'NONE'
            except Exception:
                pass
    sc = bpy.context.scene
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.03
    sc.cycles.diffuse_bounces = 2
    sc.cycles.glossy_bounces = 1
    sc.render.use_simplify = True
    sc.cycles.texture_limit_render = '1024'


def attach_keyed(obj, arm, canon, offset, frames):
    """keyframe obj so it rides with a bone (world matrix = bone @ offset) on the given frames"""
    b = bone(arm, canon)
    sc = bpy.context.scene
    for f in frames:
        sc.frame_set(f)
        obj.matrix_world = (arm.matrix_world @ b.matrix) @ offset
        obj.keyframe_insert('location', frame=f); obj.keyframe_insert('rotation_euler', frame=f)
