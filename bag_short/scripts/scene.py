"""Builds the whole bag_short world on the Whisper timeline (30 fps, frame 1 = 0.00 s).
Characters (one copy per place, hidden when off camera), sets, props, lights, mocap."""
import sys, os, math, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
from mathutils import Vector, Matrix
import lib, mocap
from lib import W

FPS = 30
def F(t): return int(round(t * FPS)) + 1          # seconds -> frame

JAIL_AT = (40.0, 0.0, 0.0)
LAB_AT = Vector((46.5, 0.0, 0.0))

# where things stand (world metres)
COUNTER_Y = W(0, 16.75).y               # till / Jamie at the counter
JAMIE_CTR = (W(7.0, 0).x, COUNTER_Y)    # customer side of the counter
CASHIER = (W(9.05, 0).x, COUNTER_Y)     # behind the counter
DOOR_X = W(6.19, 0).x
SHOP_FRONT_Y = W(0, 14.17).y


def vis(objs, ranges):
    """keyframe hide_render: visible only inside frame ranges [(a,b),..]
    (hide_viewport is not animated - that crashes frame_set in bpy)"""
    for o in objs:
        o.hide_render = True; o.keyframe_insert('hide_render', frame=1)
        for a, b in ranges:
            o.hide_render = False; o.keyframe_insert('hide_render', frame=max(a, 1))
            o.hide_render = True; o.keyframe_insert('hide_render', frame=b + 1)
        for fc in o.animation_data.action.fcurves:
            for k in fc.keyframe_points: k.interpolation = 'CONSTANT'


def char_objs(ch):
    return [o for o in ch.objs if o.name in bpy.data.objects]


def apply_seq(ch, items, at, heading):
    seq = mocap.Sequence(FPS)
    for it in items:
        clip, a, b = it[:3]; kw = it[3] if len(it) > 3 else {}
        seq.add(clip, start=a, end=b, **kw)
    # mocap.apply places a turned rig correctly only when the rig already stands near `at`
    # (otherwise the start point comes out rotated about the origin): move it there first
    if ch.arm.animation_data: ch.arm.animation_data.action = None
    for pb in ch.arm.pose.bones:
        pb.location = (0, 0, 0); pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = (1, 0, 0, 0)
    bpy.context.view_layer.update()
    h = lib.bone_head(ch.arm, 'Hips')
    ch.root.location += Vector((at[0] - h.x, at[1] - h.y, 0))
    bpy.context.view_layer.update()
    res = mocap.apply(ch.arm, seq, start_frame=1, at=at, heading=heading, name=ch.name + '_act')
    ch.res = res
    return res


def idle(total, first=0.4, blend=0.5):
    out = []; a = first
    while total > 0.05:
        d = min(total, 10.6 - a); out.append(('idle_still', a, a + d, dict(blend=blend))); total -= d; a = 0.6
    return out


def end_pos(res):
    return res.hips[-1]


def breathe_bag(bag, t0, t1):
    """bag crinkles in and out with each breath (~3.5 s): the wrinkle textures drift
    and the bag swells ~3% on the in-breath"""
    for nm in ('folds', 'crinkle'):
        emp = bpy.data.objects[bag['tex_' + nm]]
        for f in range(F(t0), F(t1) + 1, 6):
            t = (f - 1) / FPS
            ph = math.sin(2 * math.pi * t / 3.4)
            emp.location = emp.location  # keep
            emp.scale = Vector((1, 1, 1)) * (1 + 0.04 * ph)
            emp.rotation_euler = (0.02 * ph, 0.0, 0.03 * math.sin(2 * math.pi * t / 2.3))
            emp.keyframe_insert('scale', frame=f); emp.keyframe_insert('rotation_euler', frame=f)
    s0 = bag.scale.copy()
    for f in range(F(t0), F(t1) + 1, 6):
        t = (f - 1) / FPS
        k = 1 + 0.03 * max(0, math.sin(2 * math.pi * t / 3.4))
        bag.scale = s0 * k; bag.keyframe_insert('scale', frame=f)


def crumpled_bag(ch, col):
    """a scrunched-up clear bag held in the right hand"""
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=0.055)
    o = bpy.context.object; o.name = 'CrumpledBag'; lib.link(o, col)
    tx = bpy.data.textures.new('crumple', 'VORONOI'); tx.noise_scale = 0.02
    d = o.modifiers.new('crumple', 'DISPLACE'); d.texture = tx; d.strength = 0.03
    o.scale = (1.0, 0.8, 1.25)
    o.data.materials.append(lib.bag_material())
    # a loose handle flap sticking out
    h = lib.handle_loop(Vector((0, 0, 0)), 1, col); h.data.materials.append(lib.bag_material())
    h.parent = o; h.location = (0.0, 0.0, -0.03); h.scale = (0.8, 0.8, 0.8)
    hand = ch.arm.pose.bones[lib.bone_name(ch.arm, 'RightHand')]
    o.parent = ch.arm; o.parent_type = 'BONE'; o.parent_bone = hand.name
    o.location = (0.0, -0.02, 0.0)          # in the palm (bone space: +Y along the hand)
    return o


def build(stills=False):
    lib.clear()
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 1, F(24.5)
    sc.render.fps = FPS
    SET = lib.coll('set'); CH = lib.coll('chars'); BAG = lib.coll('bag'); PROPS = lib.coll('props')
    JAILC = lib.coll('jailset'); LIGHTS = lib.coll('lights')
    # ---------------- sets
    gas_root, gas = lib.load_gas(SET)
    lib.gas_lights(LIGHTS)
    for o in gas:
        if o.name.startswith(('Pack_lighters', 'Gadgets', 'Management_003')): o.hide_render = True; o.hide_viewport = True
    lib.night_world(0.6)
    jroot, jobjs, jb = lib.load_jail(JAILC, JAIL_AT)
    street_lamps(SET)
    # ---------------- props in the shop
    till_root, drawer = lib.till(Vector((W(8.02, 0).x, COUNTER_Y, W(0, 0, 1.235).z)), math.radians(-90), PROPS)
    bottles = []
    cols = [(0.10, 0.30, 0.10), (0.35, 0.18, 0.05), (0.12, 0.25, 0.10), (0.30, 0.15, 0.05)]
    for i in range(4):
        bottles.append(lib.bottle(f'Bottle{i}', Vector((W(8.25, 0).x, COUNTER_Y + 0.42 + i * 0.085, W(0, 0, 1.235).z)), PROPS, cols[i]))
    cctv = lib.cctv_camera(Vector((8.36, 13.1, 2.4)), math.radians(-90), PROPS, tilt=-30)
    monitor_img = os.path.join(lib.WORK, 'cctv_frame.png')
    mon = lib.monitor(Vector((6.72, 14.78, W(0, 0, 1.235).z)), math.radians(90), PROPS,
                      monitor_img if os.path.exists(monitor_img) else None)
    # ---------------- jail / lab props
    lab_bench(LAB_AT, PROPS)
    dome = lib.brain_dome(LAB_AT + Vector((0, 0, 0.92)), PROPS)
    lab_lights(LAB_AT, LIGHTS)
    jail_lights(jb, LIGHTS)

    # ---------------- characters
    chars = {}
    j1 = lib.load_cool('jamie', 'JamieShop', col=CH)
    apply_seq(j1, [('point', 0.9, 4.6), ('idle_still', 0.5, 4.0, dict(blend=0.5))], JAMIE_CTR, 90)
    sc.frame_set(1); bag1 = lib.plastic_bag(j1, BAG); breathe_bag(bag1, 0, 6)
    chars['jamie_shop'] = j1

    ca = lib.load_girl('Cashier', col=CH)
    apply_seq(ca, [('idle_still', 0.5, 1.6), ('scared', 1.8, 4.2, dict(blend=0.4)), ('idle_still', 1.0, 3.0, dict(blend=0.5))], CASHIER, 0)   # this FBX rig's heading is 90 deg off the glTF one: 0 faces -X
    chars['cashier'] = ca

    # outside: walking up to the shop, side by side (Jamie right, friend left)
    walk_t0, walk_t1 = 5.3, 8.5
    j2 = lib.load_cool('jamie', 'JamieWalk', col=CH)
    fr = lib.load_cool('friend', 'Friend', col=CH)
    walk_dur = walk_t1 - walk_t0
    for ch, x, extra in ((j2, DOOR_X + 0.42, []), (fr, DOOR_X - 0.42,
                         [('shrug', 0.0, 2.3, dict(blend=0.5, turn=-45)), ('idle_still', 2.0, 9.0, dict(blend=0.5))])):
        items = [('idle_still', 0.2, 0.2 + walk_t0, dict(blend=0.3)), ('walk', 0.2, 0.2 + walk_dur, dict(blend=0.4))]
        if ch is fr:
            items += [('idle_still', 0.5, 2.9, dict(blend=0.5))] + extra
        else:
            items += [('idle_still', 0.5, 10.5, dict(blend=0.5))]
        r = apply_seq(ch, items, (x, 0.0), 180)
        # shift so they stop ~0.9 m in front of the shop glass
        end = r.hips[F(walk_t1 + 0.6) - 1]
        shift = Vector((x - end[0], (SHOP_FRONT_Y - 0.95) - end[1], 0))
        r = apply_seq(ch, items, (x + shift.x, 0.0 + shift.y), 180)
    sc.frame_set(F(9.0)); bag2 = lib.plastic_bag(j2, BAG); breathe_bag(bag2, 4.5, 14.0)
    sc.frame_set(F(9.0)); lib.scarf(fr, CH)
    chars['jamie_walk'] = j2; chars['friend'] = fr

    de = lib.load_cool('detective', 'Detective', col=CH)
    apply_seq(de, idle(13.4)[:1] + [('idle_still', 0.5, 3.4, dict(blend=0.5)), ('point', 1.0, 4.0, dict(blend=0.4)), ('idle_still', 1.0, 6.0, dict(blend=0.5))],
              (7.62, 14.62), -90)
    chars['detective'] = de

    jc = (jb[0] + jb[1]) / 2
    j3 = lib.load_cool('jamie', 'JamieJail', col=CH)
    apply_seq(j3, [('sad', 0.2, 2.3)] + idle(22.5), (jc.x - 0.2, jc.y + 0.95), 180)
    crumpled_bag(j3, BAG)
    chars['jamie_jail'] = j3
    po = lib.load_cool('police', 'Police', col=CH)
    lib.remove_hood(po)
    apply_seq(po, idle(24.6), (jc.x + 1.05, jb[1].y + 0.85), 10)
    sc.frame_set(1); lib.police_cap(po, CH)
    cuffs = lib.handcuffs(Vector((0, 0, 0)), PROPS)
    hip = po.arm.pose.bones[lib.bone_name(po.arm, 'Hips')]
    cuffs.parent = po.arm; cuffs.parent_type = 'BONE'; cuffs.parent_bone = hip.name
    # on the back of the belt, clear of the hands
    sc.frame_set(1); hp = lib.bone_head(po.arm, 'Hips'); fw = lib._head_frame(po.arm)[3]
    cuffs.parent = None; cuffs.location = hp - fw * 0.17 + Vector((0, 0, -0.02))
    cuffs.rotation_euler = (math.radians(90), 0, math.atan2(fw.y, fw.x) + math.radians(90))
    lib.parent_keep(cuffs, po.arm, hip.name)
    chars['police'] = po

    so = lib.load_cool('scientist', 'Scientist', col=CH)
    apply_seq(so, idle(16.0) + [('binoculars', 1.0, 4.4, dict(blend=0.4)), ('idle_still', 1.0, 6.0, dict(blend=0.5))],
              (LAB_AT.x + 0.15, LAB_AT.y - 0.58), 180)
    mag = lib.magnifier(PROPS); mag.scale = (1.8, 1.8, 1.8)   # big reading magnifier, readable on a phone
    rh = so.arm.pose.bones[lib.bone_name(so.arm, 'RightHand')]
    mag.parent = so.arm; mag.parent_type = 'BONE'; mag.parent_bone = rh.name
    # lens between his eye and the brain: handle in the hand, axis pointing at the dome
    sc.frame_set(F(17.3)); rhp = so.arm.matrix_world @ rh.tail
    dome_c = LAB_AT + Vector((0, 0, 1.06)); eye = lib.bone_head(so.arm, 'Head') + Vector((0, 0, 0.08))
    lens_c = eye + (dome_c - eye) * 0.25
    mag.parent = None; mag.location = rhp
    mag.rotation_euler = (lens_c - rhp).to_track_quat('Z', 'Y').to_euler()
    lib.parent_keep(mag, so.arm, rh.name)
    chars['scientist'] = so

    spans = {'jamie_shop': [(F(0), F(6.2))], 'cashier': [(F(0), F(6.2))],
             'jamie_walk': [(F(4.4), F(13.8))], 'friend': [(F(4.4), F(13.8))],
             'detective': [(F(12.8), F(15.2))],
             'jamie_jail': [(F(14.2), F(24.5))], 'police': [(F(14.2), F(16.6))],
             'scientist': [(F(15.4), F(19.2))]}
    # heads straight on every frame they are seen (no sideways tilt, natural nod range)
    head_range = {'jamie_jail': (22.0, 40.0), 'scientist': (22.0, 44.0)}
    for k, r in spans.items():
        a, b = r[0]
        lib.level_head(chars[k], max(1, a - 3), min(sc.frame_end, b + 3), head_range.get(k, (22.0, 32.0)))
    # each character only exists in its own shots (with everything attached to it)
    def family(ch):
        # objects hidden on purpose (glasses on some copies, glTF bone-shape spheres) stay hidden
        out = set(o for o in char_objs(ch) if not o.hide_render)
        for o in bpy.data.objects:
            p = o.parent
            while p is not None:
                if (p == ch.arm or p in out) and not o.hide_render: out.add(o); break
                p = p.parent
        return list(out)
    for k, r in spans.items():
        vis(family(chars[k]), r)
    bpy.context.view_layer.update()
    return dict(sc=sc, colls=dict(set=SET, chars=CH, bag=BAG, props=PROPS, jail=JAILC, lights=LIGHTS),
                chars=chars, bags=(bag1, bag2), till=till_root, drawer=drawer, cctv=cctv, monitor=mon,
                dome=dome, jail_bounds=jb, magnifier=mag)


def street_lamps(col):
    pole = lib.mat('LampPole', (0.18, 0.19, 0.2), 0.45, 0.8)
    head = lib.mat('LampHead', (0.05, 0.05, 0.05), 0.4, 0.5)
    glow = lib.mat('SodiumGlow', (1.0, 0.6, 0.25), 0.3, emit=(1.0, 0.55, 0.2), estr=25)
    for x in (-6.0, 6.0, 18.0):
        y = -12.2
        p = lib.lathe('StreetLampPole', [(0.0, 0), (0.09, 0), (0.07, 0.4), (0.055, 6.0), (0.0, 6.0)], pole, col, 16, loc=(x, y, 0))
        arm = lib.cube('StreetLampArm', (x, y - 0.6, 5.95), (0.06, 1.25, 0.06), pole, col, 0.01)
        hd = lib.cube('StreetLampHead', (x, y - 1.2, 5.88), (0.28, 0.55, 0.12), head, col, 0.03)
        gl = lib.cube('StreetLampGlass', (x, y - 1.2, 5.815), (0.24, 0.48, 0.02), glow, col, 0.005)
        d = bpy.data.lights.new('Sodium', 'SPOT'); d.energy = 1800; d.color = (1.0, 0.62, 0.3); d.spot_size = math.radians(110); d.spot_blend = 0.6
        d.shadow_soft_size = 0.2
        o = bpy.data.objects.new('Sodium', d); col.objects.link(o); o.location = (x, y - 1.2, 5.7)


def lab_bench(at, col):
    top = lib.mat('BenchTop', (0.10, 0.10, 0.11), 0.3)
    steel = lib.mat('BenchSteel', (0.6, 0.62, 0.64), 0.35, 1.0)
    lib.cube('LabBenchTop', at + Vector((0, 0, 0.9)), (1.6, 0.75, 0.04), top, col, 0.006)
    for sx in (-0.74, 0.74):
        for sy in (-0.32, 0.32):
            lib.cube('LabBenchLeg', at + Vector((sx, sy, 0.44)), (0.045, 0.045, 0.88), steel, col, 0.004)
    lib.cube('LabBenchShelf', at + Vector((0, 0, 0.18)), (1.5, 0.66, 0.025), steel, col, 0.004)
    # a few lab things: flasks
    gm = lib.mat('Flask', (0.85, 0.95, 1.0), 0.05); gm.node_tree.nodes['Principled BSDF'].inputs['Transmission Weight'].default_value = 1
    for i, (dx, dy) in enumerate(((-0.55, 0.12), (-0.42, 0.2), (0.5, 0.15))):
        lib.lathe(f'Flask{i}', [(0.0, 0), (0.05, 0), (0.055, 0.02), (0.05, 0.07), (0.02, 0.13), (0.016, 0.2), (0.0, 0.2)], gm, col, 24,
                  loc=at + Vector((dx, dy, 0.92)))
    # floor + back wall of the lab corner (dark, out of focus behind)
    lib.cube('LabFloor', at + Vector((0, 0.5, -0.01)), (5.0, 5.0, 0.02), lib.mat('LabFloor', (0.2, 0.21, 0.23), 0.5), col, 0)


def lab_lights(at, col):
    d = bpy.data.lights.new('LabLamp', 'SPOT'); d.energy = 260; d.color = (1.0, 0.85, 0.65); d.spot_size = math.radians(60); d.shadow_soft_size = 0.15
    o = bpy.data.objects.new('LabLamp', d); col.objects.link(o); o.location = at + Vector((0.2, -0.3, 2.3))
    o.rotation_euler = (math.radians(8), 0, 0)
    d = bpy.data.lights.new('LabRim', 'AREA'); d.energy = 140; d.color = (0.45, 0.6, 1.0); d.size = 1.0
    o = bpy.data.objects.new('LabRim', d); col.objects.link(o); o.location = at + Vector((-0.6, 1.4, 1.9))
    o.rotation_euler = (Vector((0, 0, 1.1)) + at - o.location).to_track_quat('-Z', 'Y').to_euler()


def jail_lights(jb, col):
    c = (jb[0] + jb[1]) / 2
    d = bpy.data.lights.new('JailBulb', 'POINT'); d.energy = 120; d.color = (1.0, 0.82, 0.6); d.shadow_soft_size = 0.05
    o = bpy.data.objects.new('JailBulb', d); col.objects.link(o); o.location = (c.x, c.y + 0.6, jb[1].z - 0.35)
    d = bpy.data.lights.new('JailMoon', 'AREA'); d.energy = 260; d.color = (0.45, 0.6, 1.0); d.size = 1.2
    o = bpy.data.objects.new('JailMoon', d); col.objects.link(o); o.location = (c.x - 0.8, jb[0].y + 0.9, 2.6)
    o.rotation_euler = (Vector((c.x, c.y, 1.0)) - o.location).to_track_quat('-Z', 'Y').to_euler()
    d = bpy.data.lights.new('JailFront', 'AREA'); d.energy = 160; d.color = (0.9, 0.85, 1.0); d.size = 2.0
    o = bpy.data.objects.new('JailFront', d); col.objects.link(o); o.location = (c.x + 0.6, jb[1].y + 2.5, 2.2)
    o.rotation_euler = (Vector((c.x, c.y, 1.2)) - o.location).to_track_quat('-Z', 'Y').to_euler()
