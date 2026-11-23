"""Scenes 2-3: The Last Exit - outside (4.0-9.5 s) and the party inside (9.5-24 s)"""
import bpy, math, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'mocap'))
from mathutils import Vector
from common import *
import sets, props, char, people, mocap, dutil

HERO_AT = (-1.28, 14.0)

def build(part='ext', engine='CYCLES', res=(540, 960), samples=24):
    clear(); s = render_setup(res, engine, samples)
    world((0.004, 0.007, 0.02), 1.0)
    root, objs = sets.build_club()
    names = {o.name: o for o in objs}
    # replace painted windows with real frames + glass
    fm = mat('window_wood', (0.16, 0.05, 0.03), 0.55); gm = props.glass_mat()
    for wn, (x0, x1) in (('Plane.051', (0.62, 2.22)), ('Plane.052', (-7.38, -5.78)), ('Plane.053', (-2.08, -0.48))):
        names[wn].hide_render = True; names[wn].hide_viewport = True
        props.window_unit('Win' + wn[-2:], x0, x1, 1.14, 2.50, 11.99, fm, gm, (1, 1))
    # cover the old shop name above the door with a plain dark board
    props.bevel_box('DoorBoard', (2.1, 0.04, 0.42), (-3.8, 11.84, 2.72), mat('board_dark', (0.06, 0.03, 0.02), 0.6), 0.01)
    # street + sidewalk
    asphalt = mat('asphalt', (0.035, 0.035, 0.04), 0.35)
    nt = asphalt.node_tree; n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 60
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.3
    nt.links.new(n.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], nt.nodes['Principled BSDF'].inputs['Normal'])
    rv = nt.nodes.new('ShaderNodeMapRange'); nt.links.new(n.outputs['Fac'], rv.inputs[0]); rv.inputs[3].default_value = 0.15; rv.inputs[4].default_value = 0.55
    nt.links.new(rv.outputs[0], nt.nodes['Principled BSDF'].inputs['Roughness'])
    props.bevel_box('Street', (80, 30, 0.2), (0, -6.56, -0.25), asphalt, 0.01)
    props.bevel_box('Sidewalk', (80, 3.3, 0.15), (0, 10.31, -0.075), mat('concrete', (0.12, 0.12, 0.12), 0.7), 0.02)
    props.bevel_box('Curb', (80, 0.18, 0.17), (0, 8.555, -0.09), mat('curb', (0.16, 0.16, 0.16), 0.6), 0.02)
    # neighbouring dark buildings so the club doesn't float in space
    try:
        r2, o2 = import_asset('assets/buildings/old_apartment_building/Old_Apartment_Building.usdz', 'Apts')
        for o in o2:
            if o.type == 'MESH' and o.data.materials and o.data.materials[0].name.startswith('glass'): o.hide_render = True
        r2.scale = (0.05, 0.05, 0.05); r2.location = (-34, 30, 0); r2.rotation_euler.z = math.radians(0)
    except Exception as e:
        print('apts', e)
    # moon + night light
    moon = bpy.data.objects.new('Moon', None)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=9, location=(60, 300, 120)); mo = bpy.context.object; mo.name = 'MoonDisc'
    mo.data.materials.append(emission_mat('moon', (0.85, 0.9, 1.0), 6.0)); mo.visible_shadow = False
    light('SUN', (0, 0, 10), 0.18, (0.5, 0.62, 1.0), 0.01, rot=(math.radians(60), 0, math.radians(200)), name='Moonlight')
    # rim/back light from the street (cool) + warm lamp at the door
    light('POINT', (-3.8, 11.2, 3.2), 60, (1.0, 0.65, 0.35), 0.15, name='DoorLamp')
    props.bevel_box('DoorLampBox', (0.18, 0.12, 0.25), (-3.8, 11.88, 3.25), emission_mat('lampglow', (1.0, 0.7, 0.4), 8), 0.01)
    # party light inside
    light('POINT', (-1.5, 17, 3.4), 250, (0.55, 0.15, 1.0), 0.4, name='PartyPurple')
    light('POINT', (-4.0, 22, 3.4), 250, (1.0, 0.1, 0.2), 0.4, name='PartyRed')
    light('SPOT', (-1.28, 12.6, 3.7), 180, (0.75, 0.55, 1.0), 0.15, rot=None, name='HeroKey', spot=(40, 0.6))
    aim_obj(bpy.data.objects['HeroKey'], (HERO_AT[0], HERO_AT[1], 1.4))
    light('SPOT', (-0.2, 17.0, 3.0), 300, (0.4, 0.5, 1.0), 0.1, name='HeroRim', spot=(35, 0.5))
    aim_obj(bpy.data.objects['HeroRim'], (HERO_AT[0], HERO_AT[1], 1.4))
    # dim the bar's own bright fixtures
    for o in objs:
        if o.type == 'MESH':
            for ms in o.material_slots:
                if ms.material and 'EMIT' in ms.material.name:
                    b = ms.material.node_tree.nodes.get('Principled BSDF')
                    if b: b.inputs['Emission Strength'].default_value = min(b.inputs['Emission Strength'].default_value, 0.6)
    t, nm, glow = sets.neon_sign(loc=(-2.6, 11.75, 4.55), size=0.42)
    sets.flicker(nm, glow, 1, 800)
    # mirror ball + lasers
    ball = props.mirror_ball((-2.5, 19.0, 3.3))
    ball.rotation_euler = (0, 0, 0); ball.keyframe_insert('rotation_euler', frame=1)
    ball.rotation_euler = (0, 0, math.radians(360)); ball.keyframe_insert('rotation_euler', frame=721)
    for fc in ball.animation_data.action.fcurves:
        for k in fc.keyframe_points: k.interpolation = 'LINEAR'
    beams, lm = props.laser_rig((-5.2, 28, 3.6), [(-1 + i * 0.9, 13.5, 0.4 + (i % 3) * 0.9) for i in range(-2, 4)], (0.1, 1.0, 0.25), 'LaserG', 0.003, 5)
    beams2, lm2 = props.laser_rig((2.6, 28, 3.6), [(-4 + i * 0.9, 13.5, 0.6 + (i % 2) * 1.2) for i in range(-1, 4)], (1.0, 0.05, 0.4), 'LaserP', 0.003, 5)
    for i, b in enumerate(beams + beams2):   # slow sweep
        b.keyframe_insert('rotation_euler', frame=1)
        b.rotation_euler.z += math.radians(14 if i % 2 else -14); b.keyframe_insert('rotation_euler', frame=200)
        b.rotation_euler.z -= math.radians(14 if i % 2 else -14); b.keyframe_insert('rotation_euler', frame=400)
        b.rotation_euler.z += math.radians(14 if i % 2 else -14); b.keyframe_insert('rotation_euler', frame=600)
    # hero: blue tee, slumped standing (mocap 'mope' then 'mope_2')
    hr, ha, parts = char.import_hero('tee', 'Hero')
    char.add_sad_face(parts).value = 1.0
    seq = mocap.Sequence(in_place=1.0); seq.add('sad', start=0.0, end=11.0); seq.add('stand_still', start=0.5, end=12.0, blend=0.6)
    hres = mocap.apply(ha, seq, start_frame=1, at=HERO_AT, heading=0)
    dutil.head_layer(ha, hres, pitch=[(1, 26), (300, 30), (700, 28)])
    # dancers in the dark behind him
    dancers = []
    for nm_, sh, tr, clip, at, hd, beard in (('D1', (0.25, 0.3, 0.45), (0.5, 0.5, 0.55), 'dance_twist', (-2.4, 17.3), 20, True),
                                              ('D2', (0.6, 0.25, 0.2), (0.3, 0.3, 0.3), 'dance_2', (-3.85, 17.8), -30, False),
                                              ('D3', (0.2, 0.35, 0.25), (0.7, 0.65, 0.55), 'dance_lambada', (-2.3, 20.4), 10, True)):
        r, a = people.import_mrman(nm_, sh, tr, beard=beard)
        sq = mocap.Sequence(in_place=1.5); sq.add(clip); sq.add(clip, blend=0.5); sq.add(clip, blend=0.5)
        mocap.apply(a, sq, start_frame=1, at=at, heading=hd); dancers.append(a)
    g, ga = people.import_girl()
    sq = mocap.Sequence(in_place=1.5); sq.add('dance_whirl'); sq.add('dance_whirl', blend=0.5)
    mocap.apply(ga, sq, start_frame=1, at=(-4.0, 21.3), heading=-20)
    cam = camera(lens=30)
    return dict(cam=cam, hero=ha, hero_res=hres)
