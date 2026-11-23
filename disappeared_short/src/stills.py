"""Checkpoint 1: one still per scene at the matching reference moment (540x960).
usage: python stills.py <name> <outdir>"""
import bpy, sys, os, math, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from mathutils import Vector
import mocap, dutil, char, props

name, OUT = sys.argv[-2], sys.argv[-1]
os.makedirs(OUT, exist_ok=True)
S = 32
def head_pos(arm):
    b = [x for x in arm.pose.bones if re.fullmatch(r'(mixamorig:)?Head(_\d+)?', x.name)][0]
    return arm.matrix_world @ b.head
def step_to(f):
    sc = bpy.context.scene
    for i in range(1, f + 1, 3): sc.frame_set(i)
    sc.frame_set(f)

if name == 's02_club_outside':
    import sc_club
    d = sc_club.build(samples=S); cam = d['cam']; step_to(90)
    cam.data.lens = 22; look(cam, (-1.4, 3.2, 1.9), (-1.6, 12, 2.75))
    render_still(f'{OUT}/{name}.png')

elif name == 's03_party':
    import sc_club
    d = sc_club.build(samples=S); cam = d['cam']; step_to(240)
    h = head_pos(d['hero'])
    cam.data.lens = 30; look(cam, (h.x + 0.25, h.y - 1.6, h.z - 0.15), (h.x, h.y, h.z - 0.35))
    render_still(f'{OUT}/{name}.png')

elif name == 's04_road':
    import sc_road
    d = sc_road.build(samples=S); cam = d['cam']; step_to(60)
    h = hips_pos(d['hero'])
    cam.data.lens = 24; look(cam, (h.x + 1.2, h.y - 8.5, 1.6), (h.x + 1.2, h.y, 2.4))
    render_still(f'{OUT}/{name}.png')

elif name in ('s05_bed_phone', 's06_wake', 's09_alarm', 's11_bed_night'):
    import sc_bed
    d = sc_bed.build(samples=S); cam = d['cam']; NS = d['nightstand']
    if name == 's05_bed_phone':
        ha, parts, res = sc_bed.hero_lying_phone(seconds=11)
        dutil.grip_phone(ha, 'Left', d['phone'], 1, 340)
        world((0.004, 0.005, 0.01), 1.0)
        light('POINT', (NS.x - 0.2, NS.y - 0.3, 1.6), 12, (1.0, 0.55, 0.25), 0.2, name='WarmLamp')
        step_to(150); p = d['phone'].matrix_world.translation; h = head_pos(ha)
        light('POINT', p + (h - p) * 0.35, 1.2, (0.55, 0.7, 1.0), 0.04, name='ScreenGlow')
        cam.data.lens = 28; look(cam, (h.x + 0.75, h.y - 1.1, h.z + 0.35), ((h.x + p.x) / 2 + 0.05, (h.y + p.y) / 2, (h.z + p.z) / 2 - 0.05))
        render_still(f'{OUT}/{name}.png')
    elif name == 's06_wake':
        hr, ha, parts = char.import_hero('tee', 'Hero'); char.add_sad_face(parts).value = 0.8
        seq = mocap.Sequence(in_place=1.5); seq.add('get_up_side', start=0.6, end=3.2)
        res = mocap.apply(ha, seq, start_frame=1, at=(sc_bed.BED.x - 0.03, sc_bed.BED.y - 0.12), heading=0)
        dutil.lift(ha, res, sc_bed.MATTRESS_TOP)
        world((0.35, 0.38, 0.42), 0.5)
        light('AREA', (-2.4, 0.3, 1.8), 220, (0.75, 0.82, 0.95), 1.6, rot=(0, math.radians(-75), 0), name='Window')
        step_to(62); h = head_pos(ha)
        cam.data.lens = 26; look(cam, (h.x + 1.5, h.y - 1.7, 1.3), (h.x + 0.4, h.y, 0.95))
        render_still(f'{OUT}/{name}.png')
    elif name == 's09_alarm':
        sc_bed.clock_show(d['segs'], ' 600')
        world((0.15, 0.17, 0.22), 0.4)
        light('AREA', (-2.4, 0.3, 1.8), 120, (0.75, 0.82, 0.95), 1.6, rot=(0, math.radians(-75), 0), name='Window')
        c = d['clock'].matrix_world.translation
        light('POINT', c + Vector((0, -0.15, 0.03)), 0.6, (1, 0.1, 0.05), 0.02, name='ClockGlow')
        cam.data.lens = 45; look(cam, (c.x + 0.05, c.y - 0.55, c.z + 0.12), (c.x, c.y, c.z))
        render_still(f'{OUT}/{name}.png')
    else:
        hr, ha, parts = char.import_hero('hoodie', 'Hero')
        char.split_hood(parts, ha).hide_render = False
        seq = mocap.Sequence(in_place=1.5); seq.add('lay_down', start=5.2, end=9.0)
        res = mocap.apply(ha, seq, start_frame=1, at=(sc_bed.BED.x + 0.35, sc_bed.BED.y), heading=90)
        dutil.lift(ha, res, sc_bed.MATTRESS_TOP)
        world((0.01, 0.014, 0.03), 1.0)
        light('AREA', (-2.4, 0.3, 1.8), 40, (0.45, 0.55, 0.9), 1.6, rot=(0, math.radians(-75), 0), name='Moon')
        light('POINT', (NS.x - 0.2, NS.y - 0.3, 1.5), 20, (1.0, 0.55, 0.25), 0.2, name='WarmLamp')
        ph = d['phone']; ph.location = (NS.x - 0.05, NS.y + 0.05, 0.62 + 0.004); ph.rotation_euler = (math.radians(-90), 0, math.radians(15))
        step_to(30); h = hips_pos(ha)
        cam.data.lens = 24; look(cam, (h.x + 0.9, h.y - 2.4, 1.4), (h.x - 0.3, h.y, 0.85))
        render_still(f'{OUT}/{name}.png')

elif name in ('s07_mirror_cold', 's12_mirror_gold'):
    import sc_bath
    cold = name == 's07_mirror_cold'
    d = sc_bath.build('cold' if cold else 'warm', samples=S); cam = d['cam']; ha = d['hero']
    seq = mocap.Sequence(in_place=1.0); seq.add('stand_still', start=0.5, end=8)
    res = mocap.apply(ha, seq, start_frame=1, at=sc_bath.HERO_AT, heading=0)
    if cold:
        dutil.head_layer(ha, res, pitch=[(1, 24)]); d['sad'].value = 1.0; sc_bath.set_hood(d, False)
    else:
        dutil.head_layer(ha, res, pitch=[(1, 8)]); d['sad'].value = 0.0; sc_bath.set_hood(d, True)
        for n, e in (('CeilingWarm', 6), ('SconceL', 3), ('SconceR', 3)): bpy.data.objects[n].data.energy = e
    step_to(60); h = hips_pos(ha)
    cam.data.lens = 24; look(cam, (h.x, 2.2, 1.55), (h.x, h.y, 1.32))
    render_still(f'{OUT}/{name}.png')

elif name == 's09_city_run':
    import sc_out
    d = sc_out.build_city(samples=S); cam = d['cam']; step_to(80)
    h = hips_pos(d['hero'])
    cam.data.lens = 24; look(cam, (h.x + 0.6, h.y - 5.2, 1.3), (h.x + 0.8, h.y, 2.8))
    render_still(f'{OUT}/{name}.png')

elif name == 's10_fence':
    import sc_out
    d = sc_out.build_fence(samples=S); cam = d['cam']; step_to(120)
    h = head_pos(d['hero'])
    cam.data.lens = 26; look(cam, (h.x + 1.2, h.y - 3.2, 1.55), (h.x + 0.1, h.y, 1.25))
    render_still(f'{OUT}/{name}.png')

elif name == 'x_characters':
    sys.path.insert(0, os.path.join(REPO, 'mocap', 'examples'))
    import people
    clear(); render_setup((1280, 720), 'CYCLES', S); world((0.55, 0.57, 0.62), 0.9)
    props.bevel_box('Floor', (30, 30, 0.1), (0, 0, -0.05), mat('floor', (0.3, 0.3, 0.3), 0.8), 0.01)
    light('SUN', (0, 0, 10), 3, (1, 0.97, 0.92), 0.05, rot=(math.radians(50), 0, math.radians(20)))
    xs = [-2.6, -1.3, 0.0]
    for (st, up), x in zip((('tee', False), ('hoodie', False), ('hoodie', True)), xs):
        hr, ha, parts = char.import_hero(st, f'H{x}')
        if st == 'hoodie':
            hd = char.split_hood(parts, ha)
            if up: hd.hide_render = True; char.hood_up(parts, ha, parts['Outfit_Top'].data.materials[0])
        seq = mocap.Sequence(in_place=1.0); seq.add('stand_still', start=0.5, end=3)
        mocap.apply(ha, seq, start_frame=1, at=(x, 0), heading=0)
    for (n, sh, tr, beard), x in zip((('D1', (0.25, 0.3, 0.45), (0.5, 0.5, 0.55), True), ('D2', (0.6, 0.25, 0.2), (0.3, 0.3, 0.3), False), ('D3', (0.2, 0.35, 0.25), (0.7, 0.65, 0.55), True)), (1.3, 2.4, 3.5)):
        r, a = people.import_mrman(n, sh, tr, beard=beard)
        seq = mocap.Sequence(in_place=1.0); seq.add('stand_still', start=0.5, end=3); mocap.apply(a, seq, start_frame=1, at=(x, 0), heading=0)
    g, ga = people.import_girl()
    seq = mocap.Sequence(in_place=1.0); seq.add('stand_still', start=0.5, end=3); mocap.apply(ga, seq, start_frame=1, at=(4.6, 0), heading=0)
    step_to(40)
    cam = camera(lens=24); cam.data.sensor_fit = 'HORIZONTAL'; cam.data.sensor_width = 36
    look(cam, (1.0, -9.5, 1.3), (1.0, 0, 0.95)); render_still(f'{OUT}/{name}.png')

elif name == 'x_phone_grip':
    clear(); render_setup((540, 960), 'CYCLES', S); world((0.5, 0.52, 0.56), 0.8)
    light('AREA', (0.6, -1.2, 2.2), 150, (1, 0.97, 0.92), 1.0, rot=(math.radians(40), 0, math.radians(20)))
    hr, ha, parts = char.import_hero('tee', 'Hero')
    seq = mocap.Sequence(in_place=1.0); seq.add('look_at_device', start=2, end=6); mocap.apply(ha, seq, start_frame=1, at=(0, 0), heading=0)
    ph, scr, sm = props.phone(); dutil.grip_phone(ha, 'Right', ph, 1, 120)
    step_to(60); p = ph.matrix_world.translation
    cam = camera(lens=50); look(cam, (p.x + 0.25, p.y - 0.55, p.z + 0.25), (p.x, p.y, p.z + 0.05)); render_still(f'{OUT}/{name}.png')
    look(cam, (p.x - 0.35, p.y - 0.45, p.z + 0.05), (p.x, p.y, p.z + 0.02)); render_still(f'{OUT}/{name}_b.png')
    h = [b for b in ha.pose.bones if re.fullmatch(r'(mixamorig:)?Head(_\d+)?', b.name)][0]; hp = ha.matrix_world @ h.head
    cam.data.lens = 35; look(cam, (p.x + 0.9, p.y - 1.4, hp.z + 0.1), (p.x, p.y + 0.05, (p.z + hp.z) / 2)); render_still(f'{OUT}/{name}_c.png')

elif name == 'x_props':
    import sc_bed, sets
    clear(); render_setup((540, 960), 'CYCLES', S); world((0.02, 0.02, 0.03), 1.0)
    props.bevel_box('Table', (1.2, 0.6, 0.04), (0, 0, 0.98), mat('wood', (0.25, 0.16, 0.09), 0.5), 0.005)
    clock, segs = sc_bed.alarm_clock((-0.15, 0, 1.0 + 0.0375), math.radians(-15)); sc_bed.clock_show(segs, ' 600')
    ph, scr, sm = props.phone(); ph.location = (0.15, -0.02, 1.0 + 0.004); ph.rotation_euler = (math.radians(-90), 0, math.radians(10))
    light('AREA', (0, -0.6, 1.8), 30, (1, 0.95, 0.9), 0.6, rot=(math.radians(40), 0, 0))
    t, m, g = sets.neon_sign(loc=(0, 0.25, 1.45), size=0.07)
    cam = camera(lens=40); look(cam, (0.0, -0.9, 1.35), (0, 0.05, 1.12)); render_still(f'{OUT}/{name}.png')
