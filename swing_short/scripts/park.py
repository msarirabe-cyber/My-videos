"""swing_short park set.

Layout (metres, Z up; the swing hangs at the origin, beam along X):
  - mulch play area (r ~6 m) around the swing set; climbing frame at (-6.5, 2.5)
  - concrete path along X at y = -4.5 (friends leave / worker arrives on it)
  - asphalt road along X at y = -13 (ambulance)
  - street lamps along the path, trees behind (y > 8) and at the sides
    import park; info = park.build(light='evening'|'night'|'morning')
"""
import os, math, random
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
import sys
sys.path.insert(0, HERE)
import props  # noqa: E402

PH = props.PH
PATH_Y, ROAD_Y = -4.5, -13.0


def _tex_mat(name, tex, scale=1.0, rough_mul=1.0, tint=(1, 1, 1), disp=0.0):
    import bpy
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links; b = N['Principled BSDF']
    tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (scale, scale, scale)
    L.new(tc.outputs['Object'], mp.inputs['Vector'])
    def img(suffix, color=True):
        n = N.new('ShaderNodeTexImage')
        n.image = bpy.data.images.load(os.path.join(PH, f'{tex}_{suffix}.jpg'), check_existing=True)
        if not color:
            n.image.colorspace_settings.name = 'Non-Color'
        L.new(mp.outputs['Vector'], n.inputs['Vector'])
        return n
    d = img('diff'); r = img('rough', False); nn = img('nor_gl', False)
    mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1
    L.new(d.outputs['Color'], mx.inputs['A']); mx.inputs['B'].default_value = (*tint, 1)
    L.new(mx.outputs['Result'], b.inputs['Base Color'])
    mr = N.new('ShaderNodeMath'); mr.operation = 'MULTIPLY'; mr.inputs[1].default_value = rough_mul
    L.new(r.outputs['Color'], mr.inputs[0]); L.new(mr.outputs[0], b.inputs['Roughness'])
    nm = N.new('ShaderNodeNormalMap'); L.new(nn.outputs['Color'], nm.inputs['Color']); L.new(nm.outputs['Normal'], b.inputs['Normal'])
    return m


def _plane(name, size, loc, mat, rot_z=0.0, z=0.0):
    import bpy
    bpy.ops.mesh.primitive_plane_add(size=1, location=(loc[0], loc[1], z))
    o = bpy.context.object; o.name = name; o.scale = (size[0], size[1], 1); o.rotation_euler.z = rot_z
    o.data.materials.append(mat)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return o


def _disc(name, r, loc, mat, z):
    import bpy
    bpy.ops.mesh.primitive_circle_add(vertices=96, radius=r, fill_type='NGON', location=(loc[0], loc[1], z))
    o = bpy.context.object; o.name = name; o.data.materials.append(mat)
    return o


def _instance(src_root, loc, rot_z=0.0, scale=1.0, name=None):
    """linked duplicate of an imported hierarchy (meshes share data)"""
    import bpy
    root = bpy.data.objects.new(name or src_root.name + '_i', None)
    bpy.context.scene.collection.objects.link(root)
    def dup(o, parent):
        c = o.copy(); bpy.context.scene.collection.objects.link(c)
        c.parent = parent
        for ch in o.children:
            dup(ch, c)
    for ch in src_root.children:
        dup(ch, root)
    root.location = loc; root.rotation_euler.z = rot_z; root.scale = (scale,) * 3
    return root


def lights(kind):
    """kind: 'evening' (low warm sun + blue sky), 'night' (moonlight + lamps on),
    'morning' (bright daylight)"""
    import bpy
    scn = bpy.context.scene
    w = bpy.data.worlds.new('Sky'); scn.world = w; w.use_nodes = True
    nt = w.node_tree; N = nt.nodes; L = nt.links
    env = N.new('ShaderNodeTexEnvironment')
    hdr = 'evening_road_01_puresky' if kind in ('evening', 'night') else 'kloofendal_48d_partly_cloudy_puresky'
    env.image = bpy.data.images.load(os.path.join(PH, hdr + '.exr'), check_existing=True)
    L.new(env.outputs['Color'], N['Background'].inputs['Color'])
    N['Background'].inputs['Strength'].default_value = {'evening': 0.9, 'night': 0.035, 'morning': 1.0}[kind]
    sun = bpy.data.objects.new('Sun', bpy.data.lights.new('Sun', 'SUN')); scn.collection.objects.link(sun)
    if kind == 'evening':
        sun.data.energy = 2.2; sun.data.color = (1.0, 0.72, 0.45); sun.rotation_euler = (math.radians(76), 0, math.radians(-120))
    elif kind == 'night':
        sun.data.energy = 0.10; sun.data.color = (0.55, 0.68, 1.0); sun.rotation_euler = (math.radians(50), 0, math.radians(30))
    else:
        sun.data.energy = 3.6; sun.data.color = (1.0, 0.95, 0.88); sun.rotation_euler = (math.radians(48), 0, math.radians(-140))
    sun.data.angle = math.radians(1.5)
    return sun


def build(light='evening', ambulance=True, climber=True, trees=True, seat_color=(0.80, 0.55, 0.03)):
    import bpy
    from mathutils import Vector
    random.seed(7)
    info = {}
    grass = _tex_mat('Grass', 'aerial_grass_rock', scale=0.35, tint=(0.62, 0.85, 0.45))
    mulch = _tex_mat('Mulch', 'brown_mud_leaves_01', scale=0.35)
    conc = _tex_mat('Path', 'concrete_floor_worn_001', scale=0.4)
    asph = _tex_mat('Road', 'asphalt_02', scale=0.3)
    _plane('Ground', (160, 160), (0, 0), grass, z=0.0)
    _disc('PlayArea', 6.5, (-1.5, 0.5), mulch, z=0.004)
    _plane('Path', (70, 2.2), (0, PATH_Y), conc, z=0.008)
    # side path from the main path to the play area
    _plane('PathLink', (1.6, 3.6), (3.2, PATH_Y + 2.6), conc, z=0.007)
    _plane('Road', (200, 7.0), (0, ROAD_Y), asph, z=0.006)
    curb = props._mat('Curb', (0.55, 0.55, 0.53), 0.8, noise=0.1, nscale=40, bump=0.1)
    for sy in (-1, 1):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, ROAD_Y + sy * 3.6, 0.07))
        c = bpy.context.object; c.name = 'Curb'; c.scale = (200, 0.22, 0.14); c.data.materials.append(curb)
        bv = c.modifiers.new('b', 'BEVEL'); bv.width = 0.02; bv.segments = 2
    # swing set (+ bucket) at the origin
    sw = props.swing_set(at=(0, 0, 0), seat_color=seat_color)
    info['swing'] = sw
    if climber:
        cr, cms = props.import_gltf(props.CLIMBER, 'Climber')
        bpy.context.view_layer.update()
        pts = np.concatenate([props._world_pts(o) for o in cms])
        cr.location = (-6.8 - (pts[:, 0].min() + pts[:, 0].max()) / 2, 3.0 - (pts[:, 1].min() + pts[:, 1].max()) / 2, -pts[:, 2].min())
        cr.rotation_euler.z = 0
        info['climber'] = cr
    # street lamps along the path (lit at night)
    lr, lms = props.ph('street_lamp_01')
    lamps = [lr]
    lr.location = (-7.0, PATH_Y - 1.4, 0)
    for x in (7.0, 21.0, -21.0):
        lamps.append(_instance(lr, (x, PATH_Y - 1.4, 0)))
    info['lamps'] = lamps
    if light == 'night':
        for L in lamps:
            p = Vector(L.location) + Vector((0, 0, 3.55))
            ld = bpy.data.lights.new('Lamp', 'POINT'); ld.energy = 260; ld.color = (1.0, 0.72, 0.42); ld.shadow_soft_size = 0.15
            lo = bpy.data.objects.new('LampLight', ld); bpy.context.scene.collection.objects.link(lo); lo.location = p
    # picnic table + bench at the side
    pt, _ = props.ph('wooden_picnic_table'); pt.location = (7.5, 3.0, 0); pt.rotation_euler.z = math.radians(15)
    if trees:
        t1, _ = props.ph('island_tree_01'); t2, _ = props.ph('island_tree_02')
        t1.location = (-14, 12, 0); t2.location = (11, 14, 0)
        spots = [(-24, 18), (-4, 20), (5, 24), (20, 20), (28, 9), (-30, 6), (-16, -8), (16, -8), (-34, 22), (34, 26)]
        for i, (x, y) in enumerate(spots):
            _instance(t1 if i % 2 else t2, (x, y, 0), rot_z=random.uniform(0, 6.28), scale=random.uniform(0.85, 1.3))
    if ambulance:
        ar, ams = props.import_gltf(props.AMBULANCE, 'Ambulance')
        for o in list(ams):
            if o.name.startswith('shd') or any(m and 'SHD' in m.name for m in o.data.materials):
                bpy.data.objects.remove(o, do_unlink=True)
        bpy.context.view_layer.update()
        ams = [o for o in bpy.data.objects if o.type == 'MESH' and _under(o, ar)]
        pts = np.concatenate([props._world_pts(o) for o in ams])
        ext = pts.max(0) - pts.min(0)
        info['amb_raw_ext'] = ext.tolist()
        # model is real size (6.7 m long along Y); park it on the road heading +X
        c = (pts.min(0) + pts.max(0)) / 2
        ar.location = (-c[0], -c[1], -pts[:, 2].min())
        bpy.context.view_layer.update()
        amb = bpy.data.objects.new('AmbulanceCar', None); bpy.context.scene.collection.objects.link(amb)
        ar.parent = amb
        amb.location = (4.0, ROAD_Y + 1.6, 0.0)
        amb.rotation_euler.z = math.radians(-90)   # check: front toward +X
        info['ambulance'] = amb
    sun = lights(light)
    info['sun'] = sun
    return info


def _under(o, root):
    p = o.parent
    while p is not None:
        if p == root:
            return True
        p = p.parent
    return False
