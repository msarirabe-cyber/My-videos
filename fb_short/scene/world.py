"""Scene assembly: render settings, sets, lights (night/day states), monitor material."""
import bpy, math, os, json
from mathutils import Vector
import sets

HERE = os.path.dirname(os.path.abspath(__file__))
SCREEN_DIR = os.path.join(HERE, '..', 'work', 'screen')
FPS = 24


def render_setup(w, h, samples=16):
    s = bpy.context.scene
    s.render.fps = FPS
    s.render.engine = 'CYCLES'
    s.cycles.device = 'CPU'
    s.cycles.samples = samples
    s.cycles.use_adaptive_sampling = True
    s.cycles.adaptive_threshold = 0.05
    s.cycles.use_denoising = True
    s.cycles.denoiser = 'OPENIMAGEDENOISE'
    s.cycles.max_bounces = 4
    s.cycles.diffuse_bounces = 2
    s.cycles.glossy_bounces = 2
    s.cycles.transmission_bounces = 4
    s.cycles.transparent_max_bounces = 4
    s.cycles.caustics_reflective = False
    s.cycles.caustics_refractive = False
    s.cycles.blur_glossy = 1.0
    s.cycles.sample_clamp_indirect = 4.0
    s.render.use_motion_blur = False          # HARD RULE 10
    s.render.resolution_x = w
    s.render.resolution_y = h
    s.render.resolution_percentage = 100
    s.render.film_transparent = False
    s.view_settings.view_transform = 'AgX'
    s.view_settings.look = 'AgX - Medium High Contrast' if 'AgX - Medium High Contrast' in [i.identifier for i in bpy.types.ColorManagedViewSettings.bl_rna.properties['look'].enum_items] else 'None'
    s.render.image_settings.file_format = 'PNG'
    s.render.use_persistent_data = True


def world_nodes():
    """World = mix(night gradient, day sky) by a keyed 'day' value."""
    w = bpy.data.worlds.new('world')
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputWorld')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    # night: deep blue gradient, slightly brighter at horizon
    rn = nt.nodes.new('ShaderNodeValToRGB')
    rn.color_ramp.elements[0].position = 0.5
    rn.color_ramp.elements[0].color = (0.02, 0.035, 0.09, 1)
    rn.color_ramp.elements[1].position = 0.75
    rn.color_ramp.elements[1].color = (0.006, 0.012, 0.035, 1)
    nt.links.new(sep.outputs['Z'], rn.inputs[0])
    # stars
    vor = nt.nodes.new('ShaderNodeTexVoronoi')
    vor.inputs['Scale'].default_value = 400
    nt.links.new(tc.outputs['Generated'], vor.inputs['Vector'])
    st = nt.nodes.new('ShaderNodeMapRange')
    st.inputs['From Min'].default_value = 0.0
    st.inputs['From Max'].default_value = 0.035
    st.inputs['To Min'].default_value = 1.0
    st.inputs['To Max'].default_value = 0.0
    nt.links.new(vor.outputs['Distance'], st.inputs[0])
    starsadd = nt.nodes.new('ShaderNodeMix')
    starsadd.data_type = 'RGBA'
    starsadd.blend_type = 'ADD'
    nt.links.new(st.outputs[0], starsadd.inputs['Factor'])
    nt.links.new(rn.outputs[0], starsadd.inputs[6])
    starsadd.inputs[7].default_value = (0.5, 0.55, 0.7, 1)
    # day sky gradient
    rd = nt.nodes.new('ShaderNodeValToRGB')
    rd.color_ramp.elements[0].position = 0.5
    rd.color_ramp.elements[0].color = (0.75, 0.85, 1.0, 1)
    rd.color_ramp.elements[1].position = 0.8
    rd.color_ramp.elements[1].color = (0.25, 0.5, 0.95, 1)
    nt.links.new(sep.outputs['Z'], rd.inputs[0])
    mix = nt.nodes.new('ShaderNodeMix')
    mix.data_type = 'RGBA'
    mix.name = 'daymix'
    nt.links.new(starsadd.outputs[2], mix.inputs[6])
    nt.links.new(rd.outputs[0], mix.inputs[7])
    bg = nt.nodes.new('ShaderNodeBackground')
    bg.name = 'bg'
    nt.links.new(mix.outputs[2], bg.inputs['Color'])
    nt.links.new(bg.outputs[0], out.inputs[0])
    return w


def light(name, kind, loc, energy, color, size=0.2, rot=None, spot=None):
    ld = bpy.data.lights.new(name, kind)
    ld.energy = energy
    ld.color = color
    if kind == 'AREA':
        ld.size = size
    elif kind in ('POINT', 'SPOT'):
        ld.shadow_soft_size = size
    if spot:
        ld.spot_size = spot
        ld.spot_blend = 0.6
    o = bpy.data.objects.new(name, ld)
    bpy.context.scene.collection.objects.link(o)
    o.visible_camera = False
    o.visible_glossy = False
    o.visible_transmission = False
    o.location = loc
    if rot:
        o.rotation_euler = rot
    return o


LIGHTS = {}


def lights():
    # moon (night key) and sun (day key)
    LIGHTS['moon'] = light('moon', 'SUN', (0, 0, 10), 0.25, (0.55, 0.68, 1.0), rot=(math.radians(55), 0, math.radians(200)))
    LIGHTS['moon'].data.angle = math.radians(2)
    LIGHTS['sun'] = light('sun', 'SUN', (0, 0, 10), 0.0, (1.0, 0.93, 0.82), rot=(math.radians(40), math.radians(10), math.radians(-30)))
    LIGHTS['sun'].data.angle = math.radians(3)
    # street lamps
    for i, (x, y, z) in enumerate(sets.LAMPS):
        LIGHTS['street%d' % i] = light('street%d' % i, 'SPOT', (x, y, z), 900, (1.0, 0.62, 0.3), size=0.15, spot=math.radians(110))
    # porch light
    LIGHTS['porch'] = light('porch', 'POINT', (-1.25, -0.4, 2.3), 40, (1.0, 0.7, 0.4), size=0.1)
    # living room: floor lamp (warm), monitor glow (blue), ceiling (day fill)
    LIGHTS['floorlamp'] = light('floorlamp', 'POINT', (-4.7, 6.4, 1.6), 120, (1.0, 0.68, 0.38), size=0.15)
    d = sets.DESK
    LIGHTS['monitor'] = light('monitor_glow', 'AREA', (d['x'] + 0.3, d['y'], d['top'] + 0.38), 12, (0.45, 0.62, 1.0), size=0.38,
                              rot=(0, math.radians(90), 0))
    LIGHTS['bedlamp'] = light('bedlamp', 'POINT', (3.2, 6.6, 1.0), 25, (1.0, 0.68, 0.38), size=0.1)
    LIGHTS['bedfill'] = light('bedfill', 'AREA', (1.6, 5.0, 2.55), 0, (0.55, 0.68, 1.0), size=2.0)
    # moonlight through the living-room window (fills the burglar inside)
    LIGHTS['winmoon'] = light('winmoon', 'AREA', (-4.0, 0.4, 1.5), 25, (0.5, 0.65, 1.0), size=1.2, rot=(math.radians(-90), 0, 0))
    LIGHTS['ceil_day'] = light('ceil_day', 'AREA', (-3.0, 3.5, 2.6), 0, (1.0, 0.95, 0.88), size=3.5)
    LIGHTS['ceil_day_bed'] = light('ceil_day_bed', 'AREA', (3.0, 4.5, 2.6), 0, (1.0, 0.95, 0.88), size=3.0)
    ox, oy = sets.APT['ox'], sets.APT['oy']
    LIGHTS['apt_ceil'] = light('apt_ceil', 'AREA', (ox, oy, 2.55), 0, (1.0, 0.95, 0.88), size=3.0)
    LIGHTS['apt_door'] = light('apt_doorlight', 'AREA', (ox + 1.1, oy - 1.2, 1.75), 0, (1.0, 0.97, 0.9), size=1.5, rot=(math.radians(-90), 0, 0))


STATES = {
    # name: (world day mix, world strength, {light: energy})
    'night': (0.0, 3.5, dict(moon=2.6, sun=0, porch=120, floorlamp=320, monitor=30, bedlamp=80, bedfill=70, winmoon=90,
                             ceil_day=0, ceil_day_bed=0, apt_ceil=0, apt_door=0, street=900)),
    'day': (1.0, 1.0, dict(moon=0, sun=4.0, porch=0, floorlamp=0, monitor=6, bedlamp=0, bedfill=0, winmoon=0,
                           ceil_day=250, ceil_day_bed=200, apt_ceil=160, apt_door=70, street=0)),
}


def set_state(name, frame=None):
    day, strength, en = STATES[name]
    w = bpy.context.scene.world
    mix = w.node_tree.nodes['daymix']
    bg = w.node_tree.nodes['bg']
    mix.inputs['Factor'].default_value = day
    bg.inputs['Strength'].default_value = strength
    if frame is not None:
        mix.inputs['Factor'].keyframe_insert('default_value', frame=frame)
        bg.inputs['Strength'].keyframe_insert('default_value', frame=frame)
    for k, o in LIGHTS.items():
        key = 'street' if k.startswith('street') else k
        if key in en:
            o.data.energy = en[key]
            if frame is not None:
                o.data.keyframe_insert('energy', frame=frame)
    # neighbor lit windows + moon/lamp emitters
    for mname, (ne, de) in {'win_lit': (1.2, 0.0), 'win_lit_dim': (0.6, 0.0), 'sodium': (20, 0.0), 'moon': (6, 0.0),
                            'lampshade': (2.5, 0.0)}.items():
        m = bpy.data.materials.get(mname)
        if m:
            b = m.node_tree.nodes['Principled BSDF']
            b.inputs['Emission Strength'].default_value = ne if name == 'night' else de
            if frame is not None:
                b.inputs['Emission Strength'].keyframe_insert('default_value', frame=frame)


def constant_interp_all():
    """Make every fcurve on lights/world/materials step (state changes happen on cuts)."""
    def fix(idb):
        ad = getattr(idb, 'animation_data', None)
        if ad and ad.action:
            for l in ad.action.layers:
                for st in l.strips:
                    for cb in st.channelbags:
                        for fc in cb.fcurves:
                            for k in fc.keyframe_points:
                                k.interpolation = 'CONSTANT'
    for coll in (bpy.data.lights, bpy.data.worlds):
        for i in coll:
            fix(i)
            if getattr(i, 'node_tree', None):
                fix(i.node_tree)
    for m in bpy.data.materials:
        if m.node_tree:
            fix(m.node_tree)


SCREEN = {}


def screen_material(screen_obj):
    """Emission material; 'state' value: 0-5 login pages, 6 = profile (scroll via 'scroll' px)."""
    m = bpy.data.materials.new('screen_mat')
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    uv = nt.nodes.new('ShaderNodeTexCoord')
    st = nt.nodes.new('ShaderNodeValue')
    st.name = 'state'
    sc = nt.nodes.new('ShaderNodeValue')
    sc.name = 'scroll'
    W, HV, HT = 1024, 794, 2200

    def tex(path, ext='EXTEND'):
        t = nt.nodes.new('ShaderNodeTexImage')
        t.image = bpy.data.images.load(path)
        t.extension = ext
        t.interpolation = 'Cubic'
        return t
    color = None
    for k in range(6):
        t = tex(os.path.join(SCREEN_DIR, 'login_%d.png' % k))
        nt.links.new(uv.outputs['UV'], t.inputs['Vector'])
        if color is None:
            color = t.outputs['Color']
            continue
        cmp = nt.nodes.new('ShaderNodeMath')
        cmp.operation = 'GREATER_THAN'
        cmp.inputs[1].default_value = k - 0.5
        nt.links.new(st.outputs[0], cmp.inputs[0])
        mx = nt.nodes.new('ShaderNodeMix')
        mx.data_type = 'RGBA'
        nt.links.new(cmp.outputs[0], mx.inputs['Factor'])
        nt.links.new(color, mx.inputs[6])
        nt.links.new(t.outputs['Color'], mx.inputs[7])
        color = mx.outputs[2]
    # profile page with scroll
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(uv.outputs['UV'], sep.inputs[0])
    vexpr = nt.nodes.new('ShaderNodeMath')   # v*HV/HT
    vexpr.operation = 'MULTIPLY'
    vexpr.inputs[1].default_value = HV / HT
    nt.links.new(sep.outputs['Y'], vexpr.inputs[0])
    off = nt.nodes.new('ShaderNodeMath')     # (HT-HV-scroll)/HT
    off.operation = 'MULTIPLY_ADD'
    off.inputs[1].default_value = -1.0 / HT
    off.inputs[2].default_value = (HT - HV) / HT
    nt.links.new(sc.outputs[0], off.inputs[0])
    vsum = nt.nodes.new('ShaderNodeMath')
    vsum.operation = 'ADD'
    nt.links.new(vexpr.outputs[0], vsum.inputs[0])
    nt.links.new(off.outputs[0], vsum.inputs[1])
    comb = nt.nodes.new('ShaderNodeCombineXYZ')
    nt.links.new(sep.outputs['X'], comb.inputs['X'])
    nt.links.new(vsum.outputs[0], comb.inputs['Y'])
    prof = tex(os.path.join(SCREEN_DIR, 'profile.png'))
    nt.links.new(comb.outputs[0], prof.inputs['Vector'])
    # fixed header with LOG OUT
    hv = nt.nodes.new('ShaderNodeMath')
    hv.operation = 'MULTIPLY_ADD'
    hv.inputs[1].default_value = HV / 64.0
    hv.inputs[2].default_value = -(HV - 64) / 64.0
    nt.links.new(sep.outputs['Y'], hv.inputs[0])
    hcomb = nt.nodes.new('ShaderNodeCombineXYZ')
    nt.links.new(sep.outputs['X'], hcomb.inputs['X'])
    nt.links.new(hv.outputs[0], hcomb.inputs['Y'])
    head = tex(os.path.join(SCREEN_DIR, 'header.png'), 'CLIP')
    nt.links.new(hcomb.outputs[0], head.inputs['Vector'])
    hm = nt.nodes.new('ShaderNodeMix')
    hm.data_type = 'RGBA'
    nt.links.new(head.outputs['Alpha'], hm.inputs['Factor'])
    nt.links.new(prof.outputs['Color'], hm.inputs[6])
    nt.links.new(head.outputs['Color'], hm.inputs[7])
    cmp = nt.nodes.new('ShaderNodeMath')
    cmp.operation = 'GREATER_THAN'
    cmp.inputs[1].default_value = 5.5
    nt.links.new(st.outputs[0], cmp.inputs[0])
    fin = nt.nodes.new('ShaderNodeMix')
    fin.data_type = 'RGBA'
    nt.links.new(cmp.outputs[0], fin.inputs['Factor'])
    nt.links.new(color, fin.inputs[6])
    nt.links.new(hm.outputs[2], fin.inputs[7])
    em = nt.nodes.new('ShaderNodeEmission')
    em.name = 'emit'
    em.inputs['Strength'].default_value = 1.0
    nt.links.new(fin.outputs[2], em.inputs['Color'])
    nt.links.new(em.outputs[0], out.inputs[0])
    screen_obj.data.materials.clear()
    screen_obj.data.materials.append(m)
    SCREEN.update(mat=m, state=st, scroll=sc)
    return m


def set_screen(state, scroll=0.0, frame=None):
    SCREEN['state'].outputs[0].default_value = state
    SCREEN['scroll'].outputs[0].default_value = scroll
    if frame is not None:
        SCREEN['state'].outputs[0].keyframe_insert('default_value', frame=frame)
        SCREEN['scroll'].outputs[0].keyframe_insert('default_value', frame=frame)


def build_sets():
    sets.exterior()
    sets.house('house', 0.0, 0.0, siding=(0.78, 0.76, 0.66), interior=True)
    sash, door = sets.interior()
    sets.apartment()
    world_nodes()
    lights()
    scr = bpy.data.objects['screen']
    screen_material(scr)
    return dict(sash=sash, door=door, screen=scr)


def cam(name='cam', lens=28):
    c = bpy.data.objects.new(name, bpy.data.cameras.new(name))
    bpy.context.scene.collection.objects.link(c)
    c.data.lens = lens
    c.data.sensor_width = 36
    c.data.clip_start = 0.02
    c.data.clip_end = 400
    bpy.context.scene.camera = c
    return c


def look_at(obj, target, roll=0.0):
    d = Vector(target) - obj.location
    q = d.to_track_quat('-Z', 'Y')
    obj.rotation_mode = 'QUATERNION'
    obj.rotation_quaternion = q
    if roll:
        from mathutils import Quaternion
        obj.rotation_quaternion = q @ Quaternion((0, 0, 1), roll)
