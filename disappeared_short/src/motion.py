"""Full-length motion for every 3D scene (scene-local frames start at 1).
Each builder returns dict(chars=[(label, arm, res, obstacles)], held=[(label, phone, arm, side, f0, f1)], frames=(1, N), cam_target=fn)"""
import bpy, math, sys, os, re
from mathutils import Vector
from common import *
import mocap, dutil, char, props

def _seq(items, in_place=0.0):
    s = mocap.Sequence(in_place=in_place)
    for it in items:
        s.add(*it[:1], **it[1]) if isinstance(it, tuple) else s.add(it)
    return s

def _loop(clip, frames, in_place=1.5, start=0.0, end=None, blend=0.5, speed=1.0):
    b = mocap.load_clip(clip); dur = (len(b.local) - 1) * b.frame_time
    e = dur if end is None else end
    seg = (e - start) * 30 / speed; n = max(1, math.ceil((frames + 30) / max(seg - blend * 30, 1)))
    s = mocap.Sequence(in_place=in_place)
    for i in range(n): s.add(clip, start=start, end=end, blend=blend, speed=speed)
    return s

def meshes_named(*prefixes):
    return [o for o in bpy.data.objects if o.type == 'MESH' and not o.hide_render and any(o.name.startswith(p) for p in prefixes)]

def objs_under(root_name):
    r = bpy.data.objects[root_name]; out = []
    def walk(o):
        for c in o.children:
            if c.type == 'MESH' and not c.hide_render: out.append(c)
            walk(c)
    walk(r); return out

# ---------------------------------------------------------------- scenes
def club(samples=16, res=(540, 960)):
    import sc_club
    N = 616   # 4.0 - 24.5 s
    d = sc_club.build(samples=samples, res=res)
    ha = d['hero']; hres = d['hero_res']
    dutil.fix_arm_overlap(ha, hres, segs=('torso',))
    dutil.settle(ha, hres, 0.0)
    chars = [('hero', ha, hres, [])]
    # dancers: each its own take, section and speed, enough repeats to cover the whole scene
    for nm, clip, st, sp, at, hd in (('D1', 'dance_macarena', 0.5, 0.95, (-2.4, 17.3), 20), ('D2', 'dance_2', 2.2, 1.0, (-3.85, 17.8), -30),
                                      ('D3', 'dance_lambada', 2.0, 1.1, (-2.3, 20.4), 10)):
        a = mocap.find_armature(bpy.data.objects[nm])
        r = mocap.apply(a, _loop(clip, N, start=st, end={'dance_2': 5.4, 'dance_lambada': 8.4}.get(clip), speed=sp), start_frame=1, at=at, heading=hd)
        dutil.settle(a, r, 0.0); chars.append((nm, a, r, []))
    g = bpy.data.objects['Girl']
    r = mocap.apply(g, _loop('dance_whirl', N, speed=0.9), start_frame=1, at=(-4.0, 21.3), heading=-20)
    dutil.settle(g, r, 0.0); chars.append(('Girl', g, r, []))
    club = [o for o in bpy.data.objects if o.type == 'MESH' and o.parent and o.parent.name == 'Club' and not o.hide_render and max(o.dimensions) < 6]
    out = []
    for lab, a, r, _ in chars:
        x, y = r.hips[0][0], r.hips[0][1]
        near = []
        for o in club:
            mn, mx = world_bounds([o])
            if mn[0] - 1.3 < x < mx[0] + 1.3 and mn[1] - 1.3 < y < mx[1] + 1.3 and mn[2] < 2.0: near.append(o)
        out.append((lab, a, r, near))
    return dict(d=d, chars=out, held=[], frames=(1, N))

def road(samples=16, res=(540, 960)):
    import sc_road
    d = sc_road.build(samples=samples, res=res, nframes=130)
    return dict(d=d, chars=[('hero', d['hero'], d['hero_res'], [])], held=[], frames=(1, 130))

def bed_phone(samples=16, res=(540, 960)):
    import sc_bed
    N = 348   # 28.4 - 40.0
    d = sc_bed.build(samples=samples, res=res)
    ha, parts, r = sc_bed.hero_lying_phone(seconds=N / 30 + 0.3)
    dutil.fix_arm_overlap(ha, r)
    dutil.steady_arm_fix(ha, r, 'Left', parts['Body'], [parts['Skin'], parts['Hair']])
    dutil.grip_phone(ha, 'Left', d['phone'], 1, N)
    sc_bed.light_mood(d, 'phone')
    sc_bed.fit_bedding(ha, r)
    obs = meshes_named('Mattress', 'Pillow', 'Duvet') + objs_under('Nightstand') + objs_under('BedFrame')
    return dict(d=d, chars=[('hero', ha, r, obs)], held=[('phone', d['phone'], ha, 'Left', 1, N)], frames=(1, N))

def wake(samples=16, res=(540, 960)):
    import sc_bed
    N = 76    # 40.0 - 42.5
    d = sc_bed.build(samples=samples, res=res)
    hr, ha, parts = char.import_hero('tee', 'Hero'); char.add_sad_face(parts).value = 0.8
    sc_bed.light_mood(d, 'morning')
    s = mocap.Sequence(in_place=1.5); s.add('get_up_side', start=1.2, end=3.8)
    r = mocap.apply(ha, s, start_frame=1, at=(sc_bed.BED.x - 0.03, sc_bed.BED.y - 0.12), heading=0)
    dutil.lift(ha, r, sc_bed.MATTRESS_TOP)
    dutil.fix_arm_overlap(ha, r)
    dutil.fix_hands_off(ha, r, parts['Body'], [parts['Skin'], parts['Hair']])
    mocap.fix_floor(ha, r)
    sc_bed.fit_bedding(ha, r)
    obs = meshes_named('Mattress', 'Pillow', 'Duvet') + objs_under('Nightstand') + objs_under('BedFrame')
    return dict(d=d, chars=[('hero', ha, r, obs)], held=[], frames=(1, N))

def mirror(mood='cold', samples=16, res=(540, 960)):
    import sc_bath
    N = 565 if mood == 'cold' else 570      # 42.5 - 61.3 / 89.0 - 108.0
    d = sc_bath.build(mood, samples=samples, res=res); ha = d['hero']
    s = mocap.Sequence(in_place=1.0)
    if mood == 'cold':
        # the hands reach the back of his head at 4.27 s of the take: start it at 2.9 s so that lands on 59.5 s (frame ~515)
        s.add('idle_still', start=0.3, end=11.2); s.add('idle_still', start=0.3, end=6.67, blend=0.6)
        s.add('put_on_pullover', start=3.3, end=4.75, blend=0.5); s.add('idle_still', start=0.3, end=3.0, blend=0.45)
    else:
        # calm, upright parts of the take only (its 5-6.5 s section tilts the head onto the shoulder)
        s.add('idle_still', start=0.3, end=4.8); s.add('idle_still', start=6.8, end=11.2, blend=0.6)
        s.add('idle_still', start=0.3, end=4.8, blend=0.6); s.add('idle_still', start=6.8, end=11.2, blend=0.6)
        s.add('idle_still', start=0.3, end=4.8, blend=0.6)
    r = mocap.apply(ha, s, start_frame=1, at=sc_bath.HERO_AT, heading=0)
    dutil.fix_arm_overlap(ha, r, segs=('torso',), max_deg=60)   # hands may touch the back of the head (hood)
    dutil.settle(ha, r, 0.0129)    # bathroom tiles are 1.3 cm above z=0
    if mood == 'cold':
        dutil.head_layer(ha, r, pitch=[(1, 24), (440, 26), (470, 0), (505, 0), (520, -14), (536, 0)]); d['sad'].value = 1.0
        sc_bath.set_hood(d, False, frame=1)
        # hood swaps while both hands are at the back of the head (measured below by check)
        import numpy as np
        P = mocap.target_fk(r.T, r.M, r.hips); T = r.T
        hz = np.minimum(P[:, T.map['LeftHand'], 2], P[:, T.map['RightHand'], 2]) - P[:, T.map['Head'], 2]
        win = range(495 - r.frames[0], min(len(hz), 540 - r.frames[0]))
        hf = max(win, key=lambda i: hz[i]) + r.frames[0]          # both hands highest above the head
        print('HOOD SWAP frame', hf, 'hands above head by', round(float(hz[hf - r.frames[0]]), 3), 'len', len(hz), 'marks', r.info.get('marks'))
        print('HZ', [round(float(hz[i]), 2) for i in range(400, len(hz), 6)])
        sc_bath.set_hood(d, False, frame=hf - 1); d['hood_frame'] = hf; sc_bath.set_hood(d, True, frame=hf)
        parts = d['parts']
        dutil.fix_hands_off(ha, r, parts['Body'], [parts['Skin'], parts['Hair'], d['hood_up']])
    else:
        dutil.head_layer(ha, r, pitch=[(1, 4)]); sc_bath.set_hood(d, True, frame=1)   # stands tall: chin level
    obs = [o for o in bpy.data.objects if o.type == 'MESH' and o.data.materials and o.data.materials[0] and
           o.data.materials[0].name.split('.')[0] in ('Cream_Ceramic', 'Gray6', 'Material_9', 'R4371-Mountain-Oak-dunkel-b')]
    return dict(d=d, chars=[('hero', ha, r, obs)], held=[], frames=(1, N))

def alarm_getup(samples=16, res=(540, 960)):
    import sc_bed
    N = 61    # 64.0 - 66.0 (clock insert + sitting up out of bed)
    d = sc_bed.build(samples=samples, res=res)
    sc_bed.clock_show(d['segs'], ' 559', frame=1); sc_bed.clock_show(d['segs'], ' 600', frame=20)
    sc_bed.light_mood(d, 'alarm')
    hr, ha, parts = char.import_hero('tee', 'Hero')
    s = mocap.Sequence(in_place=1.5); s.add('get_up_side', start=1.0, end=4.2, speed=1.15)
    r = mocap.apply(ha, s, start_frame=1, at=(sc_bed.BED.x - 0.03, sc_bed.BED.y - 0.12), heading=0)
    dutil.lift(ha, r, sc_bed.MATTRESS_TOP)
    dutil.fix_arm_overlap(ha, r)
    dutil.fix_hands_off(ha, r, parts['Body'], [parts['Skin'], parts['Hair']])
    mocap.fix_floor(ha, r)
    sc_bed.fit_bedding(ha, r)
    obs = meshes_named('Mattress', 'Pillow', 'Duvet') + objs_under('Nightstand') + objs_under('BedFrame')
    return dict(d=d, chars=[('hero', ha, r, obs)], held=[], frames=(1, N))

def city(samples=16, res=(540, 960)):
    import sc_out
    d = sc_out.build_city(samples=samples, res=res, nframes=186)
    dutil.settle(d['hero'], d['hero_res'], 0.0)
    return dict(d=d, chars=[('hero', d['hero'], d['hero_res'], [])], held=[], frames=(1, 186))

def fence(samples=16, res=(540, 960)):
    import sc_out
    N = 270   # 73.0 - 82.0
    d = sc_out.build_fence(samples=samples, res=res, nframes=N)
    ha = d['hero']
    s = mocap.Sequence(in_place=0.0); s.add('run_to_stop', start=0.0, end=1.7); s.add('idle_still', start=0.5, end=7.0, blend=0.4)
    s.add('walk', start=0.5, end=2.5, blend=0.5, turn=-30)
    r = mocap.apply(ha, s, start_frame=1, at=(-4.6, 1.0), heading=60)
    dutil.settle(ha, r, 0.0)
    lamp = objs_under('StreetLamp'); fen = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('modular_chainlink_fence_double') and not o.hide_render]
    return dict(d=d, chars=[('hero', ha, r, lamp + fen)], held=[], frames=(1, N))

def bed_night(samples=16, res=(540, 960)):
    import sc_bed
    N = 240   # 82.0 - 90.0
    d = sc_bed.build(samples=samples, res=res)
    hr, ha, parts = char.import_hero('hoodie', 'Hero')
    char.split_hood(parts, ha)
    sc_bed.light_mood(d, 'night')
    sc_bed.clock_show(d['segs'], '1130')
    d['phone'].rotation_euler = (math.radians(90), 0, math.radians(15)); d['screen_mat'].node_tree.nodes['Emission'].inputs[1].default_value = 0.0   # screen-down, off
    s = mocap.Sequence(in_place=1.5); s.add('lay_down', start=5.2, end=13.4)
    r = mocap.apply(ha, s, start_frame=1, at=(sc_bed.BED.x + 0.35, sc_bed.BED.y), heading=90)
    dutil.lift(ha, r, sc_bed.MATTRESS_TOP)
    dutil.fix_arm_overlap(ha, r, segs=('torso', 'head', 'l_thigh', 'r_thigh'))
    mocap.fix_floor(ha, r)
    print('FIT', dutil.fit_inside_x(ha, r, sc_bed.BED.x + sc_bed.HEAD_X, sc_bed.BED.x + sc_bed.FOOT_X))
    sc_bed.fit_bedding(ha, r, f_ref=r.frames[1], back=True)
    obs = meshes_named('Mattress', 'Pillow', 'Duvet') + objs_under('Nightstand') + objs_under('BedFrame')
    return dict(d=d, chars=[('hero', ha, r, obs)], held=[], frames=(1, N))

def leave(samples=16, res=(540, 960)):
    """66.0 - 68.2 s: he gets out of bed and walks out of the room (hoodie on, fast purposeful walk)"""
    import sc_bed
    N = 67
    d = sc_bed.build(samples=samples, res=res)
    hr, ha, parts = char.import_hero('hoodie', 'Hero')
    hd = char.split_hood(parts, ha)
    sc_bed.light_mood(d, 'morning')
    light('AREA', (sc_bed.BED.x + 2.6, sc_bed.BED.y - 0.8, 1.5), 70, (0.8, 0.85, 0.95), 1.5, rot=(0, math.radians(-90), 0), name='RoomFill')   # he stays readable walking out
    s = mocap.Sequence(); s.add('walk', start=0.6, end=3.4)
    r = mocap.apply(ha, s, start_frame=1, at=(sc_bed.BED.x + 0.2, sc_bed.BED.y - 0.80), heading=90)
    dutil.settle(ha, r, sc_bed.FLOOR)
    obs = meshes_named('Mattress', 'Pillow', 'Duvet') + objs_under('Nightstand') + objs_under('BedFrame')
    return dict(d=d, chars=[('hero', ha, r, obs)], held=[], frames=(1, N))

SCENES = {'leave': leave, 'club': club, 'road': road, 'bed_phone': bed_phone, 'wake': wake, 'mirror_cold': lambda **k: mirror('cold', **k),
          'alarm_getup': alarm_getup, 'city': city, 'fence': fence, 'bed_night': bed_night, 'mirror_gold': lambda **k: mirror('warm', **k)}
