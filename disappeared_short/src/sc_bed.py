"""Bedroom: scenes 5 (phone in bed, night), 6 (wakes up, grey morning), 9a (6:00 alarm, gets up),
11 (sits on the bed, phone down on the nightstand, lies down, sleeps)"""
import bpy, math, sys, os
from mathutils import Vector
from common import *
import sets, props, char, mocap, dutil

FLOOR = 0.1625                            # the apartment's floor is 16 cm above z=0
BED = Vector((-0.55, -0.75, FLOOR))      # bed centre on the floor (head end at -X)
RAIL = 0.503                            # top of the frame's side rails above its base
MATTRESS_TOP = FLOOR + RAIL + 0.002 + 0.16
MCX = 0.055             # mattress centre offset: it lies between the head and foot boards
HEAD_X, FOOT_X = -0.95, 1.03   # free space between the boards (relative to BED.x)
BED_LEN = 1.07          # frame stretched to a standard 2.1 m long bed

def mattress_and_sheets():
    fab = bpy.data.materials.new('sheet'); fab.use_nodes = True; nt = fab.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.42, 0.45, 0.52, 1); b.inputs['Roughness'].default_value = 0.9; b.inputs['Sheen Weight'].default_value = 0.5
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 300
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.1
    nt.links.new(n.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    # mattress: soft rounded slab sitting on the frame's springs (frame top ~0.45 m)
    m = props.bevel_box('Mattress', (1.92, 0.84, 0.16), (BED.x + MCX, BED.y, MATTRESS_TOP - 0.08), mat('mattress', (0.75, 0.75, 0.72), 0.85), 0.05, 5)
    # fitted sheet = mattress cover (slightly bigger, same shape) + duvet folded back at the foot
    s = props.bevel_box('Sheet', (1.925, 0.845, 0.161), (BED.x + MCX, BED.y, MATTRESS_TOP - 0.0795), fab, 0.05, 5)
    duvet = props.bevel_box('Duvet', (0.42, 0.92, 0.07), (BED.x + 0.80, BED.y, MATTRESS_TOP + 0.038), mat('duvet', (0.13, 0.16, 0.24), 0.95), 0.03, 4)
    sub = duvet.modifiers.new('sub', 'SUBSURF'); sub.levels = 2; sub.render_levels = 2
    pil = props.bevel_box('Pillow', (0.36, 0.60, 0.17), (BED.x - 0.66, BED.y - 0.18, MATTRESS_TOP + 0.087), fab, 0.06, 5)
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
    # the living-room coffee table and pouf are baked into one big room mesh: delete those faces
    import bmesh
    for o in objs:
        if o.type != 'MESH' or o.hide_render: continue
        M = o.matrix_world; bm = bmesh.new(); bm.from_mesh(o.data)
        kill = [f for f in bm.faces if all(-1.75 < (M @ v.co).x < -0.15 and -1.55 < (M @ v.co).y < 0.75 and 0.163 < (M @ v.co).z < 0.80 for v in f.verts)]
        if kill:
            bmesh.ops.delete(bm, geom=kill, context='FACES'); bm.to_mesh(o.data)
        bm.free()
    fr, fo = import_asset('assets/props/ph_old_bed_frame/old_bed_frame.gltf', 'BedFrame')
    fr.location = BED; fr.rotation_euler.z = math.radians(90); fr.scale = (1.0, BED_LEN, 1.0)   # 2.1 m long bed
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
    NS = Vector((BED.x - 0.80, BED.y - 0.78, FLOOR)); nr.location = NS
    clock, segs = alarm_clock((NS.x + 0.08, NS.y - 0.02, NS.z + 0.6155 + 0.0376), math.radians(-20))
    ph, scr, scrm = props.phone(); ph.location = (NS.x - 0.05, NS.y + 0.05, NS.z + 0.6155 + 0.0040); ph.rotation_euler = (math.radians(-90), 0, math.radians(15))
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

def fit_bedding(arm, res, f_ref=None, back=False):
    """put the pillow under his head and the folded duvet beyond his feet (from the actual mocap pose),
    then let the pillow compress where his head/arm presses on it (soft pillow, keyed per frame)"""
    import numpy as np
    from mocap import body_meshes, _eval_points
    scn = bpy.context.scene; f0, f1 = res.frames
    f_ref = f_ref or f0
    meshes = body_meshes(arm)
    scn.frame_set(f_ref); dg = bpy.context.evaluated_depsgraph_get()
    import re
    hb = [b for b in arm.pose.bones if re.fullmatch(r'(mixamorig:)?Head(_\d+)?', b.name)][0]
    head = arm.matrix_world @ hb.head
    pil = bpy.data.objects['Pillow']; duv = bpy.data.objects['Duvet']
    L, Wd, H = 0.30, 0.56, 0.16
    pil.location = (head.x - (0.13 if back else 0.06), head.y, MATTRESS_TOP + 0.002 + H / 2)
    pil.scale = (L / pil.dimensions.x * pil.scale.x, Wd / pil.dimensions.y * pil.scale.y, 1)
    bpy.context.view_layer.update()
    # feet: farthest body point toward +X over the whole clip
    fmax = -9
    for f in range(f0, f1 + 1, 3):
        scn.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
        fmax = max(fmax, _eval_points(meshes, dg, step=4)[:, 0].max())
    bed_end = BED.x + MCX + 0.96
    room = bed_end - (fmax + 0.03)
    if room < 0.22:
        duv.hide_render = True; duv.hide_viewport = True
    else:
        w = min(0.42, room); duv.location.x = bed_end - w / 2
        duv.scale.x = w / 0.42
    # soft pillow: top never above the lowest body point resting over it
    h0 = pil.dimensions.z; base = MATTRESS_TOP
    for f in range(f0, f1 + 1):
        scn.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
        P = _eval_points(meshes, dg, step=1)
        x0, x1 = pil.location.x - L / 2, pil.location.x + L / 2; y0, y1 = pil.location.y - Wd / 2, pil.location.y + Wd / 2
        m = (P[:, 0] > x0) & (P[:, 0] < x1) & (P[:, 1] > y0) & (P[:, 1] < y1) & (P[:, 2] > base)
        top = base + h0
        if m.any(): top = min(top, P[m, 2].min() - 0.002)
        top = max(top, base + 0.025)
        hz = top - base
        pil.scale.z = hz / h0; pil.location.z = base + hz / 2
        pil.keyframe_insert('scale', index=2, frame=f); pil.keyframe_insert('location', index=2, frame=f)
    return pil, duv

def light_mood(d, mood):
    """bedroom lighting: 'phone' (dark night, warm lamp, blue screen glow), 'morning' (grey window light),
    'alarm' (dim dawn), 'night' (moonlight + small warm lamp). Window is on the -X wall."""
    NS = d['nightstand']
    win_rot = (0, math.radians(-75), 0)
    if mood == 'phone':
        world((0.012, 0.015, 0.028), 1.0)
        light('POINT', (NS.x - 0.1, NS.y - 0.2, 1.5), 14, (1.0, 0.55, 0.25), 0.2, name='WarmLamp')
        light('AREA', (BED.x - 1.8, BED.y + 0.4, 1.9), 45, (0.45, 0.55, 0.9), 1.5, rot=win_rot, name='Moon')
        g = light('POINT', (0, 0, 0), 1.6, (0.55, 0.7, 1.0), 0.05, name='ScreenGlow')
        g.parent = d['phone']; g.location = (0, -0.12, 0)
    elif mood == 'morning':
        world((0.30, 0.33, 0.38), 0.45)
        light('AREA', (BED.x - 1.8, BED.y + 0.3, 1.9), 260, (0.75, 0.82, 0.95), 1.8, rot=win_rot, name='Window')
    elif mood == 'alarm':
        world((0.14, 0.16, 0.22), 0.5)
        light('AREA', (BED.x - 1.8, BED.y + 0.3, 1.9), 200, (0.7, 0.78, 0.95), 1.8, rot=win_rot, name='Window')
        c = d['clock'].matrix_world.translation
        light('POINT', c + Vector((0, -0.15, 0.03)), 0.6, (1, 0.1, 0.05), 0.02, name='ClockGlow')
    else:
        world((0.012, 0.016, 0.032), 1.0)
        light('AREA', (BED.x - 1.8, BED.y + 0.3, 1.9), 70, (0.45, 0.55, 0.9), 1.8, rot=win_rot, name='Moon')
        light('POINT', (NS.x - 0.1, NS.y - 0.2, 1.5), 22, (1.0, 0.55, 0.25), 0.2, name='WarmLamp')
