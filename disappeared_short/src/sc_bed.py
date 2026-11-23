"""Bedroom: scenes 5 (phone in bed, night), 6 (wakes up, grey morning), 9a (6:00 alarm, gets up),
11 (sits on the bed, phone down on the nightstand, lies down, sleeps)"""
import bpy, math, sys, os
from mathutils import Vector
from common import *
import sets, props, char, mocap, dutil

BED = Vector((-1.15, 0.25, 0.0))       # bed centre on the floor (head end at -X)
MATTRESS_TOP = 0.56

def mattress_and_sheets():
    fab = bpy.data.materials.new('sheet'); fab.use_nodes = True; nt = fab.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.42, 0.45, 0.52, 1); b.inputs['Roughness'].default_value = 0.9; b.inputs['Sheen Weight'].default_value = 0.5
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 300
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.1
    nt.links.new(n.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    # mattress: soft rounded slab sitting on the frame's springs (frame top ~0.45 m)
    m = props.bevel_box('Mattress', (1.96, 0.88, 0.16), (BED.x, BED.y, 0.48), mat('mattress', (0.75, 0.75, 0.72), 0.85), 0.05, 5)
    # fitted sheet = mattress cover (slightly bigger, same shape) + duvet folded back at the foot
    s = props.bevel_box('Sheet', (1.97, 0.89, 0.161), (BED.x, BED.y, 0.481), fab, 0.05, 5)
    duvet = props.bevel_box('Duvet', (0.42, 0.96, 0.07), (BED.x + 0.74, BED.y, MATTRESS_TOP + 0.03), mat('duvet', (0.13, 0.16, 0.24), 0.95), 0.03, 4)
    sub = duvet.modifiers.new('sub', 'SUBSURF'); sub.levels = 2; sub.render_levels = 2
    pil = props.bevel_box('Pillow', (0.36, 0.60, 0.17), (BED.x - 0.66, BED.y - 0.18, MATTRESS_TOP + 0.075), fab, 0.06, 5)
    ps = pil.modifiers.new('sub', 'SUBSURF'); ps.levels = 2; ps.render_levels = 2
    return m, s, duvet, pil

def alarm_clock(loc, rot_z):
    """small black digital clock with red 7-segment digits (built in code)"""
    body = props.bevel_box('Clock', (0.15, 0.065, 0.075), loc, mat('clockbody', (0.015, 0.015, 0.017), 0.35), 0.008, 4)
    body.rotation_euler.z = rot_z
    red = emission_mat('clock_red', (1.0, 0.04, 0.02), 9.0)
    dark = mat('clock_glass', (0.01, 0.005, 0.005), 0.08)
    face = props.bevel_box('ClockFace', (0.12, 0.004, 0.05), (0, -0.0325, 0.004), dark, 0.002, 2); face.parent = body
    segs = {}
    # 7-segment layout per digit, digit size 0.022 x 0.036
    def seg(name, cx, cz, w, h):
        o = props.bevel_box(name, (w, 0.002, h), (cx, -0.0352, cz), red, 0.0006, 1); o.parent = body; return o
    xs = [-0.040, -0.016, 0.016, 0.040]
    S = {'a': (0, 0.015, 0.014, 0.003), 'b': (0.008, 0.0075, 0.003, 0.013), 'c': (0.008, -0.0075, 0.003, 0.013),
         'd': (0, -0.015, 0.014, 0.003), 'e': (-0.008, -0.0075, 0.003, 0.013), 'f': (-0.008, 0.0075, 0.003, 0.013), 'g': (0, 0, 0.014, 0.003)}
    for di, x in enumerate(xs):
        for k, (dx, dz, w, h) in S.items():
            segs[(di, k)] = seg(f'Seg{di}{k}', x + dx, 0.004 + dz, w, h)
    for dz in (0.008, 0.0):
        seg('Colon', 0, 0.004 + dz - 0.004, 0.003, 0.003)
    return body, segs

DIG = {'0': 'abcdef', '1': 'bc', '2': 'abdeg', '3': 'abcdg', '4': 'bcfg', '5': 'acdfg', '6': 'acdefg', '7': 'abc', '8': 'abcdefg', '9': 'abcdfg', ' ': ''}

def clock_show(segs, text, frame=None):
    """text like ' 559' / ' 600' (4 chars, leading blank)"""
    for di, ch in enumerate(text):
        on = DIG[ch]
        for k in 'abcdefg':
            o = segs[(di, k)]; o.hide_render = k not in on
            if frame is not None: o.keyframe_insert('hide_render', frame=frame)

def build(scene='night', engine='CYCLES', res=(540, 960), samples=24):
    clear(); render_setup(res, engine, samples)
    root, objs = import_asset('assets/buildings/modern_apartment_interior/Modern_apartment_interior.usdz', 'Apartment')
    root.scale = (0.01, 0.01, 0.01)
    hide = {'Material3.010', 'Material3.009', 'Material3.025', 'Material3.020', 'Material3.017', 'Material3', 'Material3.023', 'Material3.024', 'Material3.018'}
    for o in objs:
        if o.name in hide: o.hide_render = True; o.hide_viewport = True
    bpy.context.view_layer.update()
    fr, fo = import_asset('assets/props/ph_old_bed_frame/old_bed_frame.gltf', 'BedFrame')
    fr.location = BED; fr.rotation_euler.z = math.radians(90)
    for o in fo:            # repaint the rusty hospital frame a plain matte black
        if o.type == 'MESH':
            for ms in o.material_slots:
                b = ms.material.node_tree.nodes.get('Principled BSDF')
                mx = ms.material.node_tree.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'
                mx.inputs['Factor'].default_value = 1; mx.inputs['B'].default_value = (0.12, 0.12, 0.13, 1)
                l = list(b.inputs['Base Color'].links)
                if l: ms.material.node_tree.links.new(l[0].from_socket, mx.inputs['A'])
                ms.material.node_tree.links.new(mx.outputs['Result'], b.inputs['Base Color'])
    mattress_and_sheets()
    nr, no = import_asset('assets/props/ph_painted_wooden_nightstand/painted_wooden_nightstand.gltf', 'Nightstand')
    NS = Vector((BED.x - 0.75, BED.y - 0.78, 0)); nr.location = NS
    clock, segs = alarm_clock((NS.x + 0.08, NS.y - 0.02, 0.62 + 0.0375), math.radians(-20))
    ph, scr, scrm = props.phone()
    cam = camera(lens=30)
    return dict(cam=cam, clock=clock, segs=segs, phone=ph, screen_mat=scrm, nightstand=NS)

def hand_bone(arm, side='Right'):
    import re
    return [b.name for b in arm.pose.bones if re.fullmatch(rf'(mixamorig:)?{side}Hand(_\d+)?', b.name)][0]

def hold_phone(ph, arm, side='Right', offset=(0.0, 0.09, 0.03), rot=(0, 0, 0)):
    """phone parented to the hand bone (bone space: +Y along the hand)"""
    ph.parent = arm; ph.parent_type = 'BONE'; ph.parent_bone = hand_bone(arm, side)
    ph.location = offset; ph.rotation_euler = [math.radians(r) for r in rot]

def phone_face(ph, arm):
    """keep the screen turned to his face (the phone stays in the hand)"""
    import re
    c = ph.constraints.new('DAMPED_TRACK'); c.target = arm
    c.subtarget = [b.name for b in arm.pose.bones if re.fullmatch(r'(mixamorig:)?Head(_\d+)?', b.name)][0]
    c.track_axis = 'TRACK_NEGATIVE_Y'
    return c

def hero_lying_phone(start=1, seconds=12.0, style='tee'):
    hr, ha, parts = char.import_hero(style, 'Hero')
    sad = char.add_sad_face(parts); sad.value = 0.7
    seq = mocap.Sequence(in_place=2.0); seq.add('get_up_side', start=0.0, end=1.3, speed=1.3 / seconds)
    res = mocap.apply(ha, seq, start_frame=start, at=(BED.x - 0.03, BED.y - 0.12), heading=0)
    dutil.lift(ha, res, MATTRESS_TOP)
    return ha, parts, res
