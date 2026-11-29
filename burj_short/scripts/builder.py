"""burj_short construction worker ("builder").

    import sys; sys.path.insert(0, '<repo>/burj_short/scripts'); import builder
    root, arm, meshes = builder.make_builder('Builder')
    objs = builder.beat_dig(at=(0, 0), heading=0, f_start=1, f_jump=60, f_end=120)
    objs = builder.beat_oven(at=(0, 0), heading=0, f_start=1, f_end=120)
    objs = builder.beat_sad(at=(0, 0), heading=0, f_start=1, f_sit=20, f_phone=150, f_end=240)

Cool Man copy, 1.80 m, orange hi-vis vest with grey reflective bands, dark work
trousers, brown boots, yellow hard hat. Body motion = CMU mocap only (mocap.py).
Each beat_* makes its own copy, visible only in [f_start, f_end].
`at` = (x, y) or (x, y, z) (z = ground height), heading in degrees
(0 = faces -Y toward the camera, 90 = faces +X i.e. profile).
Returns the list of all objects of that copy (root, armature, meshes, props).
No side effects at import time.
"""
import os, sys, math
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
for p in (os.path.join(REPO, 'walmart_short', 'scripts'), os.path.join(REPO, 'mocap')):
    if p not in sys.path:
        sys.path.insert(0, p)

ORANGE = (0.95, 0.28, 0.02)
TROUSERS = (0.035, 0.035, 0.04)
BOOTS = (0.10, 0.05, 0.022)
YELLOW = (0.95, 0.68, 0.02)


# ------------------------------------------------------------------ materials
def _vest_bands(mat):
    """mix two light-grey reflective horizontal bands into the top (object Z)"""
    nt = mat.node_tree
    b = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]
    base = b.inputs['Base Color']
    src = base.links[0].from_socket if base.links else None
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Generated'], sep.inputs['Vector'])
    # generated Z of the top mesh: 0 = hem, 1 = neck. bands at ~0.30 and ~0.62
    mx = None
    for lo, hi in ((0.26, 0.34), (0.58, 0.66)):
        a = nt.nodes.new('ShaderNodeMath'); a.operation = 'GREATER_THAN'; a.inputs[1].default_value = lo
        c = nt.nodes.new('ShaderNodeMath'); c.operation = 'LESS_THAN'; c.inputs[1].default_value = hi
        nt.links.new(sep.outputs['Z'], a.inputs[0]); nt.links.new(sep.outputs['Z'], c.inputs[0])
        m = nt.nodes.new('ShaderNodeMath'); m.operation = 'MULTIPLY'
        nt.links.new(a.outputs[0], m.inputs[0]); nt.links.new(c.outputs[0], m.inputs[1])
        if mx is None:
            mx = m
        else:
            s = nt.nodes.new('ShaderNodeMath'); s.operation = 'MAXIMUM'
            nt.links.new(mx.outputs[0], s.inputs[0]); nt.links.new(m.outputs[0], s.inputs[1]); mx = s
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'
    nt.links.new(mx.outputs[0], mix.inputs['Factor'])
    if src is not None:
        nt.links.new(src, mix.inputs[6])
    else:
        mix.inputs[6].default_value = tuple(base.default_value)
    mix.inputs[7].default_value = (0.62, 0.64, 0.66, 1.0)
    nt.links.new(mix.outputs[2], base)


def _hardhat(arm, head_pts):
    import bpy
    import chars
    p = head_pts
    top = p[:, 2].max()
    p = p[p[:, 2] > top - 0.24]
    cx, cy = (p[:, 0].max() + p[:, 0].min()) / 2, (p[:, 1].max() + p[:, 1].min()) / 2
    r = 0.5 * max(p[:, 0].max() - p[:, 0].min(), (p[:, 1].max() - p[:, 1].min()) * 0.92) + 0.012
    zb = top - 0.085 * (r / 0.1)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=r, location=(cx, cy, zb))
    dome = bpy.context.object; dome.name = 'HardHatDome'
    me = dome.data
    import bmesh
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -1e-4], context='VERTS')
    bm.to_mesh(me); bm.free()
    dome.scale = (1.0, 1.12, 1.0 * (top + 0.025 - zb) / r)
    sol = dome.modifiers.new('sol', 'SOLIDIFY'); sol.thickness = 0.006
    dome.modifiers.new('sub', 'SUBSURF').levels = 1
    # ridge on top
    bpy.ops.mesh.primitive_cube_add(size=1, location=(cx, cy, top + 0.026))
    ridge = bpy.context.object; ridge.name = 'HardHatRidge'
    ridge.scale = (0.022, r * 1.9, 0.014)
    bv = ridge.modifiers.new('bev', 'BEVEL'); bv.width = 0.006; bv.segments = 4
    # brim (wider at front -Y)
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=r * 1.22, depth=0.007,
                                        location=(cx, cy - r * 0.10, zb + 0.002))
    brim = bpy.context.object; brim.name = 'HardHatBrim'
    brim.scale = (1.0, 1.18, 1.0)
    bv = brim.modifiers.new('bev', 'BEVEL'); bv.width = 0.003; bv.segments = 3
    mat, _ = chars._bsdf('HardHatYellow', YELLOW, 0.22, spec=0.6)
    for o in (dome, ridge, brim):
        o.data.materials.append(mat)
        for f in o.data.polygons:
            f.use_smooth = True
        chars._parent_to_bone(o, arm, chars._bone(arm, 'Head'))
    return [dome, ridge, brim]


def make_builder(name='Builder'):
    """-> (root, arm, meshes) standing at the origin, facing -Y, feet on z=0"""
    import bpy
    import chars
    root, arm, meshes, new = chars._import(chars.COOL)
    root.name = name
    keep = []
    for o in meshes:
        mn = o.data.materials[0].name if o.data.materials else ''
        if 'Glasses' in mn:
            bpy.data.objects.remove(o, do_unlink=True); continue
        keep.append(o)
        m = o.data.materials[0].copy(); o.data.materials[0] = m
        if 'Outfit_Top' in mn:
            chars._tint_textured(m, ORANGE, rough=0.7); m.name = f'{name}_Vest'
            try:
                _vest_bands(m)
            except Exception as e:      # bands are optional
                print('vest bands skipped:', e)
        elif 'Outfit_Bottom' in mn:
            chars._tint_textured(m, TROUSERS, rough=0.85); m.name = f'{name}_Trousers'
        elif 'Footwear' in mn:
            chars._tint_textured(m, BOOTS, rough=0.55); m.name = f'{name}_Boots'
    chars._normalize(root, arm, keep, 1.80)
    head = [o for o in keep if any(k in o.data.materials[0].name for k in ('Skin', 'Hair', 'Head'))] or keep
    extras = _hardhat(arm, chars._points(head))
    return chars._finish(root, arm, keep, extras)


# ------------------------------------------------------------------ props
def _mat(name, color, rough, metal=0.0):
    import chars
    return chars._bsdf(name, color, rough, metal=metal)[0]


def make_shovel(name='Shovel'):
    """real-size shovel, built along local +Z: z=0 = D-grip end, blade at z~1.2"""
    import bpy
    wood = _mat(name + '_Wood', (0.42, 0.25, 0.11), 0.6)
    steel = _mat(name + '_Steel', (0.35, 0.36, 0.38), 0.35, metal=1.0)
    blk = _mat(name + '_Grip', (0.03, 0.03, 0.03), 0.5)
    parts = []
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.017, depth=1.05, location=(0, 0, 0.11 + 0.525))
    shaft = bpy.context.object; shaft.data.materials.append(wood); parts.append(shaft)
    # D-grip: torus half + crossbar
    bpy.ops.mesh.primitive_torus_add(major_radius=0.06, minor_radius=0.012, location=(0, 0, 0.07),
                                     rotation=(math.pi / 2, 0, 0))
    d = bpy.context.object; d.scale = (1.0, 1.0, 1.0); d.data.materials.append(blk); parts.append(d)
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.015, depth=0.11, location=(0, 0, 0.02),
                                        rotation=(0, math.pi / 2, 0))
    bar = bpy.context.object; bar.data.materials.append(blk); parts.append(bar)
    # socket + blade
    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.032, radius2=0.019, depth=0.14, location=(0, 0, 1.18))
    sock = bpy.context.object; sock.rotation_euler.x = math.pi; sock.data.materials.append(steel); parts.append(sock)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0.012, 1.40))
    blade = bpy.context.object; blade.scale = (0.23, 0.004, 0.29); blade.data.materials.append(steel)
    bm_ = blade.modifiers.new('bend', 'SIMPLE_DEFORM'); bm_.deform_method = 'BEND'; bm_.angle = math.radians(25)
    bm_.deform_axis = 'Z'
    bv = blade.modifiers.new('bev', 'BEVEL'); bv.width = 0.002; bv.segments = 2
    parts.append(blade)
    for o in parts:
        for f in o.data.polygons:
            f.use_smooth = True
    bpy.ops.object.select_all(action='DESELECT')
    for o in parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active = shaft
    bpy.ops.object.join()
    sh = bpy.context.object; sh.name = name
    return sh


def make_phone(name='Phone'):
    """7 x 15 cm black rounded phone, screen = soft plain glow. local: screen faces +Z"""
    import bpy
    bpy.ops.mesh.primitive_cube_add(size=1)
    body = bpy.context.object; body.name = name
    body.scale = (0.07, 0.15, 0.008)
    bpy.ops.object.transform_apply(scale=True)
    bv = body.modifiers.new('bev', 'BEVEL'); bv.width = 0.008; bv.segments = 6
    body.data.materials.append(_mat(name + '_Black', (0.01, 0.01, 0.012), 0.25))
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0.0042))
    scr = bpy.context.object; scr.name = name + '_Screen'; scr.scale = (0.062, 0.135, 1)
    m = bpy.data.materials.new(name + '_Glow'); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.55, 0.7, 0.9, 1)
    b.inputs['Emission Color'].default_value = (0.55, 0.7, 0.9, 1)
    b.inputs['Emission Strength'].default_value = 1.5
    scr.data.materials.append(m)
    scr.parent = body
    return body, scr


# ------------------------------------------------------------------ helpers
def _top(o):
    while o.parent is not None:
        o = o.parent
    return o


def _all_objs(root):
    return [root] + list(root.children_recursive)


def _visible_range(objs, f0, f1):
    for o in objs:
        for f, hide in ((f0 - 1, True), (f0, False), (f1 + 1, True)):
            if f < 0:
                continue
            o.hide_render = hide; o.hide_viewport = hide
            o.keyframe_insert('hide_render', frame=f); o.keyframe_insert('hide_viewport', frame=f)
        if o.animation_data and o.animation_data.action:
            for fc in o.animation_data.action.fcurves:
                if fc.data_path in ('hide_render', 'hide_viewport'):
                    for k in fc.keyframe_points:
                        k.interpolation = 'CONSTANT'


def _xyz(at):
    return (at[0], at[1], at[2] if len(at) > 2 else 0.0)


def _apply(arm, seq, at, heading, f_start):
    import mocap
    x, y, z = _xyz(at)
    _top(arm).location = (x, y, z)        # Cool Man glTF: move the rig to `at` first (mocap.apply quirk)
    import bpy; bpy.context.view_layer.update()
    res = mocap.apply(arm, seq, start_frame=f_start, at=(x, y), heading=heading, floor_z=z)
    try:
        mocap.fix_floor(arm, res)
    except Exception as e:
        print('fix_floor:', e)
    return res


def _check(arm, res, obstacles=()):
    import mocap
    try:
        return mocap.check(arm, res, obstacles=list(obstacles), every=6, verbose=True)
    except Exception as e:
        print('mocap.check failed:', e)


def _hand_world(arm, canon):
    import chars
    pb = arm.pose.bones[chars._bone(arm, canon)]
    mw = arm.matrix_world
    return np.array(mw @ pb.head), np.array(mw @ pb.tail)


def _bake_between_hands(obj, arm, f0, f1, grip_offset=0.03):
    """key obj each frame: grip end at the right hand, shaft through the left hand"""
    import bpy
    from mathutils import Vector, Matrix
    sc = bpy.context.scene
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        rh, rt = _hand_world(arm, 'RightHand')
        lh, lt = _hand_world(arm, 'LeftHand')
        r = (rh + rt) / 2; l = (lh + lt) / 2
        d = l - r
        n = np.linalg.norm(d)
        d = d / n if n > 1e-4 else np.array([0, 0, -1.0])
        z = Vector(d)
        up = Vector((0, 0, 1)) if abs(z.z) < 0.95 else Vector((1, 0, 0))
        x = up.cross(z).normalized(); y = z.cross(x)
        R = Matrix((x, y, z)).transposed().to_4x4()
        obj.matrix_world = Matrix.Translation(Vector(r) - z * grip_offset) @ R
        obj.keyframe_insert('location', frame=f); obj.keyframe_insert('rotation_euler', frame=f)


# ------------------------------------------------------------------ beats
def beat_dig(at, heading, f_start, f_jump, f_end, name='BuilderDig'):
    import mocap
    root, arm, meshes = make_builder(name)
    fps = 30
    seq = mocap.Sequence(fps)
    dig_len = max(0.5, (f_jump - f_start) / fps)
    seq.add('dig', start=1.0, end=1.0 + dig_len + 0.4)
    seq.add('surprised', start=4.3, end=5.6, blend=0.3)
    rest = max(0.5, (f_end - f_jump) / fps - 1.3 + 0.6)
    seq.add('idle_still', start=0.0, end=rest, blend=0.4)
    res = _apply(arm, seq, at, heading, f_start)
    shovel = make_shovel(name + '_Shovel')
    _bake_between_hands(shovel, arm, f_start, min(f_end, f_jump + 4))
    # after the jump he drops the shovel: leave it lying on the ground
    import bpy
    from mathutils import Euler
    x, y, z = _xyz(at)
    f_drop = min(f_end, f_jump + 12)
    for f in range(f_jump + 5, f_drop + 1):
        bpy.context.scene.frame_set(f)
    shovel.location = (x + 0.5, y - 0.3, z + 0.02)
    shovel.rotation_euler = Euler((math.pi / 2, 0, math.radians(heading + 80)))
    shovel.keyframe_insert('location', frame=f_drop); shovel.keyframe_insert('rotation_euler', frame=f_drop)
    _check(arm, res)
    objs = _all_objs(root) + [shovel]
    _visible_range(objs, f_start, f_end)
    return objs


def beat_oven(at, heading, f_start, f_end, name='BuilderOven'):
    import mocap, bpy
    import chars
    root, arm, meshes = make_builder(name)
    fps = 30
    total = (f_end - f_start) / fps + 0.5
    seq = mocap.Sequence(fps)
    seq.add('idle_still', start=0.0, end=0.8)
    t = 0.8
    while t < total:                    # slow hand fanning near the face
        seq.add('wave_hello', start=0.3, end=2.2, speed=0.7, blend=0.4)
        t += 1.9 / 0.7 - 0.4
    res = _apply(arm, seq, at, heading, f_start)
    _check(arm, res)
    objs = _all_objs(root)
    _visible_range(objs, f_start, f_end)
    return objs


def beat_sad(at, heading, f_start, f_sit, f_phone, f_end, name='BuilderSad'):
    import mocap, bpy
    import chars
    root, arm, meshes = make_builder(name)
    fps = 30
    seq = mocap.Sequence(fps)
    seq.add('idle_still', start=0.0, end=max(0.4, (f_sit - f_start) / fps + 0.2))
    sit_len = max(1.0, (f_end - f_sit) / fps + 0.5)
    seq.add('sit_ground', start=0.0, end=sit_len, blend=0.4)
    res = _apply(arm, seq, at, heading, f_start)
    _check(arm, res)
    phone, scr = make_phone(name + '_Phone')
    # phone in the right hand from f_phone (hidden before)
    hb = chars._bone(arm, 'RightHand')
    bpy.context.scene.frame_set(f_phone)
    h, t = _hand_world(arm, 'RightHand')
    phone.location = tuple((h + t) / 2)
    chars._parent_to_bone(phone, arm, hb)
    objs = _all_objs(root)
    _visible_range([o for o in objs if o not in (phone, scr)], f_start, f_end)
    _visible_range([phone, scr], f_phone, f_end)
    return objs
