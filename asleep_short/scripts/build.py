"""Builds the whole asleep_short scene (all 16 shots, one continuous camera) into the current Blender session.
    import build; build.build()          -> returns dict with scene objects
Times are seconds on the voice (Whisper word times, see SHOTLIST.md); frame = round(t*30)+1."""
import bpy, sys, os, math
import numpy as np
from mathutils import Vector, Matrix, Euler
sys.path.insert(0, os.path.dirname(__file__))
import shotlib as L
from shotlib import chars, mocap, S, P

FPS = 30
END_T = 23.5
N_FRAMES = int(round(END_T * FPS))


def F(t):
    return int(round(t * FPS)) + 1


# shot start times (word timing)
SHOTS = [0.00, 0.78, 1.72, 3.82, 4.78, 5.34, 6.16, 7.36, 8.46, 10.00, 11.04, 13.14, 14.48, 17.08, 18.62, 20.54, END_T]

ACTORS = []


# ------------------------------------------------------------------ generic helpers
def key_visible(objs, t_on, t_off):
    """visible only in [t_on, t_off) (render + viewport), constant keys"""
    for o in objs:
        for f, v in ((1, True), (F(t_on), False), (F(t_off), True)):
            if f < 1: continue
            o.hide_render = v; o.hide_viewport = v
            o.keyframe_insert('hide_render', frame=f); o.keyframe_insert('hide_viewport', frame=f)
        if t_on <= 0:
            o.hide_render = False; o.hide_viewport = False
            o.keyframe_insert('hide_render', frame=1); o.keyframe_insert('hide_viewport', frame=1)
        if o.animation_data and o.animation_data.action:
            for fc in o.animation_data.action.fcurves:
                for k in fc.keyframe_points: k.interpolation = 'CONSTANT'


def actor_objs(c):
    out = list(c.meshes)
    for o in bpy.data.objects:
        if o.parent == c.arm and o.parent_type == 'BONE':
            out.append(o)
    return [o for o in out if not (o.hide_render and o.name.endswith(('Hair', 'Glasses')))]


def char_visible(c, t_on, t_off):
    objs = [o for o in actor_objs(c) if not o.get('always_hidden')]
    key_visible(objs, t_on, t_off)


def make(kind, name=None):
    before = set(bpy.data.objects)
    c = getattr(chars, 'make_' + kind)()
    # objects hidden by the builder (hair under hats, glasses) stay hidden forever
    for o in bpy.data.objects:
        if o not in before and o.hide_render:
            o['always_hidden'] = 1
    ACTORS.append(c)
    return c


def shift_to(res, f, joint_name, xy):
    """move the holder so `joint_name` is at xy (world) on local frame f"""
    p = L.joint(res, joint_name, f)
    res.holder.matrix_world = Matrix.Translation((xy[0] - p[0], xy[1] - p[1], 0)) @ res.holder.matrix_world
    bpy.context.view_layer.update()


def bone_world(c, name, frame):
    bpy.context.scene.frame_set(frame)
    b = c.arm.pose.bones[chars.find_bone(c.arm, name)]
    return c.arm.matrix_world @ b.matrix


def key_matrix(obj, frame, mw):
    obj.matrix_world = mw
    obj.keyframe_insert('location', frame=frame); obj.keyframe_insert('rotation_euler', frame=frame)
    obj.keyframe_insert('scale', frame=frame)


def linear_keys(obj):
    if obj.animation_data and obj.animation_data.action:
        for fc in obj.animation_data.action.fcurves:
            if fc.data_path in ('location', 'rotation_euler', 'scale'):
                for k in fc.keyframe_points: k.interpolation = 'LINEAR'


def ease(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def face_keys(c, keys):
    """keys: list of (t, {shape: value})"""
    for t, vals in keys:
        chars.set_face(c, frame=F(t), **vals)


def kid_keys(c, keys):
    for t, vals in keys:
        chars.kid_face(c, frame=F(t), **vals)


def breathing(res, f0, f1, period=3.6, deg=1.6, bone='Spine2'):
    """slow breathing layer on top of a held mocap pose (chest rises and falls)"""
    T = res.T
    i = T.map.get(bone)
    if i is None: return
    for f in range(max(0, f0), min(len(res.M), f1)):
        a = math.radians(deg) * 0.5 * (1 - math.cos(2 * math.pi * (f - f0) / (period * FPS)))
        R = mocap.rot_axis('X', -a)
        res.M[f, i] = R @ res.M[f, i] if False else res.M[f, i] @ R
    mocap.write_action(T, res.M, res.hips, res.frames[0], res.action.name)


def blink_keys(c, t0, t1, every=3.3, kind='cool'):
    t = t0 + 0.7
    while t < t1 - 0.3:
        if kind == 'cool':
            face_keys(c, [(t - 0.07, dict(eyesClosed=0)), (t, dict(eyesClosed=1)), (t + 0.07, dict(eyesClosed=0))])
        else:
            kid_keys(c, [(t - 0.07, dict(eyeBlinkLeft=0, eyeBlinkRight=0)), (t, dict(eyeBlinkLeft=1, eyeBlinkRight=1)),
                         (t + 0.07, dict(eyeBlinkLeft=0, eyeBlinkRight=0))])
        t += every * (0.8 + 0.4 * ((int(t * 7) % 5) / 5))


# ------------------------------------------------------------------ the set
def build_set():
    R = S.build_room(); S.build_walls(); win = S.build_window(); S.build_stairs(); S.build_outside()
    car, carparts = S.place_police_car()
    key_visible([o for o in carparts if o.type == 'MESH'], 16.5, END_T + 1)
    return R, car


def build_lights(R):
    scn = bpy.context.scene
    N = S.lights_night(scn)
    night_world = scn.world
    D = S.lights_day(scn, inside=True)
    day_world = scn.world
    # one world mixing night and day
    w = bpy.data.worlds.new('world_mix'); scn.world = w; w.use_nodes = True
    nt = w.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputWorld')
    bn = nt.nodes.new('ShaderNodeBackground'); bn.inputs[0].default_value = (0.012, 0.02, 0.05, 1); bn.inputs[1].default_value = 1.0
    sky = nt.nodes.new('ShaderNodeTexSky'); sky.sky_type = 'NISHITA'
    sky.sun_elevation = math.radians(18); sky.sun_rotation = math.radians(75); sky.sun_intensity = 0.35
    bd = nt.nodes.new('ShaderNodeBackground'); nt.links.new(sky.outputs[0], bd.inputs[0]); bd.inputs[1].default_value = 0.35
    mx = nt.nodes.new('ShaderNodeMixShader'); mx.name = 'daymix'
    nt.links.new(bn.outputs[0], mx.inputs[1]); nt.links.new(bd.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs[0])
    # lamp shade glow
    shade = []
    for m in R['Object_8'].data.materials:
        b = m.node_tree.nodes.get('Principled BSDF')
        if b:
            b.inputs['Emission Color'].default_value = (1.0, 0.65, 0.35, 1); shade.append(b)
    t0, t1 = 12.0, 13.1        # moonlight -> morning sunlight (story beat)
    def k(data, attr, v0, v1, idx=None):
        for t, v in ((t0, v0), (t1, v1)):
            setattr(data, attr, v); data.keyframe_insert(attr, frame=F(t))
    k(mx.inputs[0], 'default_value', 0.0, 1.0)
    for name, o in N.items():
        if name in ('world',): continue
        e = o.data.energy
        k(o.data, 'energy', e, 0.0)
    for name, o in D.items():
        if name in ('world',): continue
        e = o.data.energy
        k(o.data, 'energy', 0.0, e)
    for b in shade:
        k(b.inputs['Emission Strength'], 'default_value', 1.5, 0.0)
    # rim lights (separate the characters from the background)
    rims = [L.rim((4.2, 0.0, 2.3), (2.4, -0.8, 0.9), 40, (0.55, 0.68, 1.0), 0.8, 'rim_couch'),
            L.rim((0.8, -3.6, 2.4), (2.0, -4.1, 1.3), 30, (0.55, 0.68, 1.0), 0.6, 'rim_tv'),
            L.rim((2.6, -3.3, 1.6), (3.22, -3.02, 0.3), 45, (0.55, 0.68, 1.0), 0.5, 'rim_bag'),
            L.rim((-0.6, 0.0, 2.6), (-1.65, -0.9, 1.4), 0, (1.0, 0.92, 0.8), 0.8, 'rim_stairs')]
    for r in rims[:3]:
        e = r.data.energy
        k(r.data, 'energy', e, e * 2.0)
        r.data.color = (0.55, 0.68, 1.0)
    k(rims[3].data, 'energy', 0.0, 70.0)
    return N, D


# ------------------------------------------------------------------ actors
def couch_lie(c, start_t, center=(1.95, -0.80), seat=0.635):
    seq = mocap.Sequence()
    seq.add('lay_down', start=9.3, end=11.0, speed=1.6)
    seq.add('lay_down', start=11.0, end=12.6, blend=0.2, hold=16.0)
    res = L.apply(c, seq, start_frame=F(start_t))
    f = len(res.M) - 1 - int(16 * FPS)
    head = L.joint(res, 'Head', f); feet = (L.joint(res, 'LeftFoot', f) + L.joint(res, 'RightFoot', f)) / 2
    d = head - feet
    ang = math.degrees(math.atan2(d[1], d[0]))
    res.holder.matrix_world = Matrix.Rotation(math.radians(-ang), 4, 'Z') @ res.holder.matrix_world
    bpy.context.view_layer.update()
    head = L.joint(res, 'Head', f); feet = (L.joint(res, 'LeftFoot', f) + L.joint(res, 'RightFoot', f)) / 2
    mid = (head + feet) / 2
    # lowest body point on the lying frame rests on the seat
    bpy.context.scene.frame_set(res.frames[0] + f)
    pts = chars.mesh_points([o for o in c.meshes if not o.hide_render])
    res.holder.matrix_world = Matrix.Translation((center[0] - mid[0], center[1] - mid[1], seat - pts[:, 2].min() + 0.004)) @ res.holder.matrix_world
    bpy.context.view_layer.update()
    res.lie_f = f
    return res


def build_actors(R, tv, bag, laptop, pillow, cuffs, watch, extras):
    scn = bpy.context.scene
    A = {}
    # ---- BW: sneaks in through the window (shots 1-2)
    bw = make('burglar'); A['bw'] = bw
    seq = mocap.Sequence(); seq.add('walk_sneaky_2', start=4.3, end=9.0, speed=1.1)
    res = L.apply(bw, seq, heading=-90, start_frame=1)
    shift_to(res, F(1.20) - 1, 'Hips', (4.90, S.WIN_Y[0] / 2 + S.WIN_Y[1] / 2))
    bw.res = res
    face_keys(bw, [(0.0, dict(eyesHalf=0.45, smile=0.55, eyesClosed=0, mouthOpen=0))])
    char_visible(bw, 0.0, 2.5)

    # ---- BF: flash-forward, asleep on the couch (shot 3)
    bf = make('burglar'); A['bf'] = bf
    rf = couch_lie(bf, -40.0)       # whole motion before the video: held lying pose
    face_keys(bf, [(1.5, dict(eyesClosed=1, mouthOpen=0.3))])
    snore(bf, 1.6, 4.0)
    char_visible(bf, 1.6, 4.05)

    # ---- BT: lifts the TV off the stand with both hands (shot 4)
    bt = make('burglar'); A['bt'] = bt
    seq = mocap.Sequence(); seq.add('idle_still', start=0.3, end=4.0)
    res = L.apply(bt, seq, at=(1.98, -4.05), heading=0, start_frame=F(3.3))
    bt.res = res
    tv_on = Matrix.Translation((1.98, -4.62, 0.77)) @ Matrix.Rotation(math.pi, 4, 'Z')
    half = 0.97 / 2 - 0.01
    def tvmat(t):
        a = ease((t - 4.22) / 0.38)
        return Matrix.Translation((0, 0.20 * a, 0.13 * a)) @ tv_on
    grips = {}
    for t in np.arange(3.3, 5.3, 1 / FPS):
        m = tvmat(t)
        grips[round(t, 3)] = m
    # IK hands onto the TV sides (reach 3.85-4.15, keep through the lift)
    f0 = F(3.86) - res.frames[0]; f1 = F(5.2) - res.frames[0]
    T_ = res.T
    Pk = mocap.target_fk(T_, res.M, res.hips)
    for side, sx in (('Left', -1), ('Right', 1)):
        cur = Pk[:, T_.map[side + 'Hand']]
        goal = cur.copy()
        for f in range(len(res.M)):
            t = (f + res.frames[0] - 1) / FPS
            m = tvmat(t)
            # grip point: middle of the TV side edge, from behind the wrist
            gp = m @ Vector((-sx * half * -1, -0.01, 0.09 + 0.565 * 0.5))     # TV turned 180; his left = world +x
            w = ease((t - 3.86) / 0.32) * (1 - ease((t - 5.05) / 0.3))
            goal[f] = cur[f] * (1 - w) + L.to_local(res, np.array(gp)) * w
        res.M = mocap.arm_ik(T_, res.M, res.hips, side, goal, Pk)
        Pk = mocap.target_fk(T_, res.M, res.hips)
    mocap.write_action(T_, res.M, res.hips, res.frames[0], res.action.name)
    for t in np.arange(0, 5.3, 1 / FPS):
        key_matrix(tv, F(t), tvmat(t))
    # after the shot the TV sits on the floor near the couch with the loot (moved while off camera)
    key_matrix(tv, F(13.3), Matrix.Translation((0.62, -1.62, 0.02)) @ Matrix.Rotation(math.radians(200), 4, 'Z'))
    linear_keys(tv)
    face_keys(bt, [(3.3, dict(eyesHalf=0.3, smile=0.3))])
    char_visible(bt, 3.55, 5.0)

    # ---- BL: crouches, slides the laptop into the bag, stands up with the bag, sees the couch, falls in love,
    #      bag slips (shots 5-8)
    bl = make('burglar'); A['bl'] = bl
    seq = mocap.Sequence()
    seq.add('place_object', start=6.6, end=7.65, hold=0.75)
    seq.add('place_object', start=7.65, end=8.45, blend=0.15)
    seq.add('idle_still', start=0.8, end=4.5, blend=0.4)
    t_start = 5.05 - (7.6 - 6.6)
    res = L.apply(bl, seq, heading=-148, start_frame=F(t_start))
    bl.res = res
    bag_xy = (3.22, -3.02)
    f_set = F(5.05) - res.frames[0]
    shift_to(res, f_set, 'LeftHand', (bag_xy[0] - 0.02, bag_xy[1] + 0.02))
    bag_open = Vector((bag_xy[0], bag_xy[1], 0.36))
    # left hand into the bag opening while bent down, then gripping the handles to lift the bag
    T_ = res.T; Pk = mocap.target_fk(T_, res.M, res.hips)
    cur = Pk[:, T_.map['LeftHand']]; goal = cur.copy()
    handle = Vector((bag_xy[0], bag_xy[1], 0.45))
    for f in range(len(res.M)):
        t = (f + res.frames[0] - 1) / FPS
        w_in = ease((t - 4.80) / 0.25) * (1 - ease((t - 5.75) / 0.25))
        w_h = ease((t - 5.75) / 0.25) * (1 - ease((t - 6.2) / 0.2))
        tgt = bag_open + Vector((0, 0, 0.05 * ease((t - 5.05) / 0.3)))
        g = cur[f] * (1 - w_in - w_h) + L.to_local(res, np.array(tgt)) * w_in + L.to_local(res, np.array(handle)) * w_h
        # carrying: hold the bag a little away from the leg
        w_c = ease((t - 6.05) / 0.3) * (1 - ease((t - 8.12) / 0.15))
        left_w = np.array([-0.85, -0.53, 0.0]) * 0.22
        g = g + (L.to_local(res, left_w) - L.to_local(res, np.zeros(3))) * w_c
        goal[f] = g
    res.M = mocap.arm_ik(T_, res.M, res.hips, 'Left', goal, Pk)
    mocap.write_action(T_, res.M, res.hips, res.frames[0], res.action.name)
    face_keys(bl, [(4.5, dict(eyesHalf=0.35, smile=0.3, eyesClosed=0, mouthOpen=0)),
                   (7.42, dict(eyesHalf=0.35, smile=0.3)), (7.75, dict(eyesHalf=0.75, smile=1.0))])
    char_visible(bl, 4.6, 8.75)
    # bag: on the floor (open, with the loot) -> in his right hand from 6.2 -> slips at 8.12, lands 8.42
    bag_floor = Matrix.Translation((bag_xy[0], bag_xy[1], 0.02)) @ Matrix.Rotation(math.radians(-148 + 90), 4, 'Z')
    drop_t, land_t = 8.12, 8.42
    hand_last = None
    for f in range(F(0), F(END_T) + 1):
        t = (f - 1) / FPS
        if t < 6.2:
            m = bag_floor
        elif t < drop_t:
            hm = bone_world(bl, 'LeftHand', f)
            p = hm.to_translation()
            m = Matrix.Translation(p + Vector((0, 0, -0.45))) @ Matrix.Rotation(math.radians(-148 + 90), 4, 'Z')
            w = ease((t - 6.2) / 0.15)
            if w < 1:
                m = Matrix.Translation(bag_floor.to_translation().lerp(m.to_translation(), w)) @ m.to_3x3().to_4x4()
            hand_last = m
        elif t < land_t:
            u = (t - drop_t) / (land_t - drop_t)
            p0 = hand_last.to_translation()
            p = Vector((p0.x - 0.08 * u, p0.y - 0.05 * u, p0.z + (0.02 - p0.z) * u * u))
            m = Matrix.Translation(p) @ hand_last.to_3x3().to_4x4() @ Matrix.Rotation(math.radians(-10 * u), 4, 'X')
        else:
            u = min(1.0, (t - land_t) / 0.25)
            p0 = hand_last.to_translation()
            p = Vector((p0.x - 0.08, p0.y - 0.05, 0.02))
            m = Matrix.Translation(p) @ hand_last.to_3x3().to_4x4() @ Matrix.Rotation(math.radians(-10 + 4 * math.sin(u * math.pi)), 4, 'X')
        if f % 1 == 0:
            key_matrix(bag, f, m)
    linear_keys(bag)
    # laptop: in his right hand (held upright by its edge) -> slides into the bag
    for f in range(F(4.3), F(5.6)):
        t = (f - 1) / FPS
        hm = bone_world(bl, 'LeftHand', f)
        p = hm.to_translation()
        held = Matrix.Translation(p + Vector((0, 0, -0.13))) @ Matrix.Rotation(math.radians(-148 + 90), 4, 'Z') @ Matrix.Rotation(math.radians(55), 4, 'Y')
        key_matrix(laptop, f, held)
    inbag = Matrix.Translation((bag_xy[0], bag_xy[1], 0.16)) @ Matrix.Rotation(math.radians(-148 + 90), 4, 'Z') @ Matrix.Rotation(math.radians(55), 4, 'Y')
    key_matrix(laptop, F(5.6), inbag)
    key_matrix(laptop, 1, laptop.matrix_world) if False else None
    linear_keys(laptop)
    # the laptop rides in the bag afterwards
    key_visible([laptop] + list(laptop.children), 4.3, 6.15)

    # ---- BC: on the couch: lies back, checks his watch, eyes close, hugs the pillow, deep sleep, cuffed (shots 9-16)
    bc = make('burglar'); A['bc'] = bc
    res = couch_lie(bc, 8.40)
    bc.res = res
    # watch on his left wrist
    lw = bone_world(bc, 'LeftHand', F(9.0))
    watch.matrix_world = lw @ Matrix.Translation((0, -0.02, 0)) @ Matrix.Rotation(math.radians(90), 4, 'X')
    mw = watch.matrix_world.copy()
    watch.parent = bc.arm; watch.parent_type = 'BONE'; watch.parent_bone = chars.find_bone(bc.arm, 'LeftForeArm')
    bpy.context.view_layer.update(); watch.matrix_world = mw
    # arm IK: watch check (9.45-9.95), then both hands hug the pillow (10.1 ->)
    f_lie = F(9.45) - res.frames[0]
    head = L.joint(res, 'Head', f_lie)
    chest = (L.joint(res, 'Spine1', f_lie) + L.joint(res, 'Spine2', f_lie)) / 2
    T_ = res.T; Pk = mocap.target_fk(T_, res.M, res.hips)
    up = np.array([0, 0, 1.0])
    watch_pt = head + np.array([-0.05, -0.28, 0.12])
    hugL = chest + np.array([-0.14, -0.22, 0.16]); hugR = chest + np.array([-0.14, 0.14, 0.20])
    for side, hug in (('Left', hugL), ('Right', hugR)):
        cur = Pk[:, T_.map[side + 'Hand']]; goal = cur.copy()
        for f in range(len(res.M)):
            t = (f + res.frames[0] - 1) / FPS
            g = cur[f]
            if side == 'Left':
                w = ease((t - 9.40) / 0.25) * (1 - ease((t - 9.90) / 0.25))
                g = g * (1 - w) + L.to_local(res, watch_pt) * w
            wh = ease((t - 10.10) / 0.35)
            g = g * (1 - wh) + L.to_local(res, hug) * wh
            goal[f] = g
        res.M = mocap.arm_ik(T_, res.M, res.hips, side, goal, Pk)
        Pk = mocap.target_fk(T_, res.M, res.hips)
    mocap.write_action(T_, res.M, res.hips, res.frames[0], res.action.name)
    breathing(res, F(11.0) - res.frames[0], len(res.M), period=2.2, deg=1.5)
    face_keys(bc, [(8.4, dict(eyesHalf=0.6, smile=0.8, eyesClosed=0, mouthOpen=0)),
                   (9.45, dict(eyesHalf=0.2, smile=0.3, eyesClosed=0)),
                   (9.95, dict(eyesHalf=0.2, eyesClosed=0)), (10.15, dict(eyesClosed=1.0, eyesHalf=0)),
                   (10.2, dict(smile=0.3)), (10.5, dict(smile=1.0)), (11.0, dict(smile=0.6, mouthOpen=0))])
    snore(bc, 11.1, END_T, smile=0.4)
    char_visible(bc, 8.40, END_T + 1)
    # the pillow: leaning on the couch back -> pulled onto his chest
    p_mw0 = pillow.matrix_world.copy()
    _, rq, sc = p_mw0.decompose()
    start = Matrix.Translation((2.25, -0.42, 0.95)) @ Matrix.Rotation(math.radians(-12), 4, 'X') @ rq.to_matrix().to_4x4() @ Matrix.Diagonal((*sc, 1))
    hugm = Matrix.Translation(Vector(chest) + Vector((-0.14, -0.05, 0.17))) @ Matrix.Rotation(math.radians(30), 4, 'X') @ rq.to_matrix().to_4x4() @ Matrix.Diagonal((*sc, 1))
    pillow.parent = None
    for t in np.arange(0, END_T + 0.05, 1 / FPS):
        a = ease((t - 10.08) / 0.4)
        loc = start.to_translation().lerp(hugm.to_translation(), a) + Vector((0, 0, 0.08 * math.sin(a * math.pi)))
        rot = start.to_quaternion().slerp(hugm.to_quaternion(), a)
        if 9.9 < t < 10.9 or t < 0.04 or abs(t - END_T) < 0.04:
            key_matrix(pillow, F(t), Matrix.Translation(loc) @ rot.to_matrix().to_4x4() @ Matrix.Diagonal((*sc, 1)))
    linear_keys(pillow)
    # cuffs: one ring on each wrist + chain, appear when clicked (19.80)
    for side, ring in (('Left', cuffs[0]), ('Right', cuffs[1])):
        hm = bone_world(bc, side + 'Hand', F(19.8))
        ring.matrix_world = hm @ Matrix.Translation((0, -0.02, 0))
        mw = ring.matrix_world.copy()
        ring.parent = bc.arm; ring.parent_type = 'BONE'; ring.parent_bone = chars.find_bone(bc.arm, side + 'ForeArm')
        bpy.context.view_layer.update(); ring.matrix_world = mw
    ch = cuffs[2]
    cl = ch.constraints.new('COPY_LOCATION'); cl.target = cuffs[1]
    st = ch.constraints.new('STRETCH_TO'); st.target = cuffs[0]; st.rest_length = 0.1
    key_visible(list(cuffs) + [o for r in cuffs for o in r.children], 19.80, END_T + 1)

    # ---- family: dad, mom, kid at the foot of the stairs (shots 12-16)
    xs = (S.STAIR_X[0] + S.STAIR_X[1]) / 2
    shock = 15.30
    fam = {}
    # dad steps into the living room and stretches; mom on the bottom step, kid behind her - all facing the couch
    for kind, x, y, z, hd, clip, t_c in (('dad', -0.62, -0.62, 0.038, 82, 'stretch_yawn', 13.25),
                                         ('mom', -1.62, -1.17, 0.238, 78, 'idle_still', 13.0),
                                         ('kid', -1.70, -1.45, 0.438, 74, 'idle_still', 13.1)):
        c = make(kind); fam[kind] = c; A[kind] = c
        seq = mocap.Sequence()
        if clip == 'stretch_yawn':
            seq.add('stretch_yawn', start=0.0, end=2.4)
            seq.add('idle_still', start=2.4, end=2.4 + max(0.3, shock - 0.15 - (t_c + 2.4)), blend=0.35)
        else:
            seq.add('idle_still', start=0.5, end=0.5 + max(0.5, shock - 0.15 - t_c))
        if kind != 'mom':
            seq.add('surprised', start=4.30, end=5.05, blend=0.15)
        seq.add('idle_still', start=5.0, end=12.0, blend=0.45)
        res = L.apply(c, seq, at=(x, y), heading=hd, floor_z=z, start_frame=F(t_c))
        c.res = res
        char_visible(c, 12.9, END_T + 1)
    face_keys(fam['dad'], [(13.0, dict(mouthOpen=0, eyesHalf=0.5)), (13.9, dict(mouthOpen=1.0)), (14.4, dict(mouthOpen=0.0, eyesHalf=0.3)),
                           (shock - 0.05, dict(mouthOpen=0, eyesHalf=0.2)), (shock + 0.15, dict(mouthOpen=0.9, eyesHalf=0)), (16.5, dict(mouthOpen=0.4))])
    kid_keys(fam['kid'], [(13.4, dict(jawOpen=0, eyeSquintLeft=0.4, eyeSquintRight=0.4)), (13.9, dict(jawOpen=0.75)), (14.5, dict(jawOpen=0)),
                          (shock + 0.05, dict(jawOpen=0, eyeWideLeft=0, eyeWideRight=0, eyeSquintLeft=0, eyeSquintRight=0)),
                          (shock + 0.25, dict(jawOpen=0.6, eyeWideLeft=1, eyeWideRight=1, browInnerUp=1)), (17.0, dict(jawOpen=0.3))])

    # ---- cops: outside walking from the car (shot 14), inside kneeling to cuff him (shots 15-16)
    co = make('cop'); A['co'] = co
    seq = mocap.Sequence(); seq.add('idle_still', start=0.5, end=0.9); seq.add('walk', start=0.3, end=4.5, blend=0.4, speed=0.85)
    res = L.apply(co, seq, at=(15.6, -4.2), heading=-90, start_frame=F(16.9))
    co.res = res
    char_visible(co, 16.8, 19.0)
    ci = make('cop'); A['ci'] = ci
    seq = mocap.Sequence(); seq.add('kneel', start=0.1, end=4.6); seq.add('idle_still', start=0.5, end=4.0, blend=0.4)
    res = L.apply(ci, seq, at=(2.40, -1.88), heading=180, start_frame=F(18.85))
    ci.res = res
    shift_to(res, F(19.8) - res.frames[0], 'Hips', (2.38, -1.80))
    # hands to the burglar's wrists at the click
    T_ = res.T; Pk = mocap.target_fk(T_, res.M, res.hips)
    for side, other in (('Right', 'Right'), ('Left', 'Left')):
        cur = Pk[:, T_.map[side + 'Hand']]; goal = cur.copy()
        for f in range(len(res.M)):
            t = (f + res.frames[0] - 1) / FPS
            w = ease((t - 19.35) / 0.4) * (1 - ease((t - 20.25) / 0.4))
            if w > 0:
                fr = f + res.frames[0]
                mid = (bone_world(bc, 'LeftHand', fr).to_translation() + bone_world(bc, 'RightHand', fr).to_translation()) / 2
                wp = mid + Vector((0.08 if side == 'Right' else -0.08, -0.07, 0.05))   # each hand stays on its own side
                goal[f] = cur[f] * (1 - w) + L.to_local(res, np.array(wp)) * w
        res.M = mocap.arm_ik(T_, res.M, res.hips, side, goal, Pk)
        Pk = mocap.target_fk(T_, res.M, res.hips)
    mocap.write_action(T_, res.M, res.hips, res.frames[0], res.action.name)
    char_visible(ci, 18.7, END_T + 1)
    return A


def snore(c, t0, t1, period=1.7, smile=0.0):
    """snoring: mouth opens on the in-breath (loud snore), relaxes on the out-breath"""
    t = t0
    keys = []
    while t < t1:
        keys += [(t, dict(mouthOpen=0.35, eyesClosed=1)), (t + period * 0.55, dict(mouthOpen=1.0)), (t + period * 0.9, dict(mouthOpen=0.45))]
        t += period
    face_keys(c, keys)


# ------------------------------------------------------------------ camera
def cam_keys():
    """(t, location, target, lens) - the one continuous camera. Catmull-Rom through the keys."""
    K = [
        # 1  This IDIOT - tight on the sneaky face at the window (from inside), creeping in
        (0.00, (4.02, -2.28, 1.33), (4.90, -2.15, 1.24), 45),
        (0.62, (3.86, -2.30, 1.40), (4.60, -2.36, 1.16), 38),
        # 2  broke into a house - pull back to reveal him climbing in through the window
        (1.25, (3.05, -1.85, 1.45), (4.40, -2.45, 0.95), 30),
        (1.60, (2.90, -1.78, 1.47), (4.30, -2.45, 0.92), 29),
        # 3  fell ASLEEP on the couch - glide to the couch (flash-forward), slow push on his face
        (2.12, (2.55, -2.35, 1.30), (2.40, -0.80, 0.85), 30),
        (3.60, (2.62, -1.95, 1.18), (2.55, -0.82, 0.88), 34),
        # 4  He grabbed the TV - glide to the TV stand, side view as he lifts it
        (4.12, (3.20, -3.45, 1.38), (1.98, -4.30, 1.20), 28),
        (4.62, (3.12, -3.55, 1.34), (1.98, -4.25, 1.25), 29),
        # 5  the laptop - macro from the side: hand + laptop into the bag
        (5.00, (2.72, -3.40, 0.72), (3.22, -3.02, 0.40), 30),
        (5.30, (2.76, -3.36, 0.70), (3.22, -3.02, 0.38), 32),
        # 6  and other stuff - crane up to top-down on the full bag
        (5.75, (2.55, -3.48, 1.50), (3.20, -3.02, 0.22), 30),
        (6.05, (2.52, -3.50, 1.58), (3.20, -3.02, 0.22), 30),
        # 7  when he saw the couch - over his right shoulder, push toward the couch in lamp light
        (6.40, (3.80, -4.30, 1.65), (2.00, -0.85, 0.80), 28),
        (6.75, (4.27, -3.82, 1.72), (2.00, -0.85, 0.80), 28),
        (7.20, (4.13, -3.67, 1.70), (2.00, -0.85, 0.80), 31),
        # 8  fell in love - in front of his face (dreamy), then down with the falling bag
        (7.36, (4.45, -3.25, 1.68), (3.57, -3.37, 1.57), 34),
        (7.52, (4.05, -2.75, 1.62), (3.57, -3.37, 1.57), 38),
        (7.72, (3.15, -2.70, 1.62), (3.57, -3.37, 1.55), 42),
        (8.08, (3.13, -2.68, 1.60), (3.55, -3.37, 1.52), 44),
        (8.45, (2.75, -3.00, 0.95), (3.09, -3.63, 0.15), 34),
        # 9  decided to take a five-minute nap - rise from the bag to the couch, lateral dolly
        (9.00, (2.15, -2.35, 1.25), (2.30, -0.82, 0.85), 30),
        (9.85, (2.55, -2.20, 1.25), (2.55, -0.82, 0.92), 30),
        # 10 with his new girlfriend - push in on the hug
        (10.55, (2.95, -1.85, 1.25), (2.55, -0.82, 0.95), 32),
        (10.95, (2.98, -1.78, 1.23), (2.57, -0.82, 0.95), 33),
        # 11 deep sleep - pull back and rise; light on the wall turns to morning
        (12.0, (2.70, -2.55, 1.75), (2.10, -0.60, 1.10), 28),
        (13.0, (2.55, -2.80, 1.95), (1.95, -0.50, 1.20), 26),
        # 12 the family woke up - glide to the stairs: dad stretching, mom and kid behind (they face +x, camera in front)
        (13.75, (1.05, -1.55, 1.95), (-1.15, -1.00, 1.38), 28),
        (14.40, (1.10, -1.35, 1.95), (-1.15, -1.00, 1.40), 29),
        # 13 found a burglar SNORING - push on their shocked faces, then turn with their look to the couch
        (15.20, (1.05, -1.12, 1.92), (-1.20, -1.05, 1.45), 32),
        (15.85, (0.95, -1.10, 1.90), (-1.20, -1.05, 1.45), 34),
        (16.55, (0.55, -2.30, 1.52), (2.20, -0.85, 0.85), 28),
        (17.00, (0.50, -2.25, 1.48), (2.30, -0.85, 0.85), 30),
        # 14 police didn't need to chase him - out through the window: car + cop walking calmly
        (17.65, (4.20, -2.45, 0.95), (12.0, -3.6, 0.9), 30),
        (18.00, (5.20, -2.45, 1.05), (14.5, -4.0, 0.95), 32),
        (18.50, (5.70, -2.50, 1.10), (14.0, -4.1, 0.95), 34),
        # 15 still snoring on the couch - back in through the window, cop cuffs him
        (18.80, (4.75, -2.45, 1.15), (2.40, -1.15, 0.95), 30),
        (19.05, (3.95, -2.45, 1.40), (2.40, -1.15, 0.95), 28),
        (19.60, (3.30, -2.35, 1.45), (2.35, -1.15, 1.00), 28),
        (20.35, (3.15, -2.25, 1.42), (2.35, -1.12, 0.98), 30),
        # 16 Comment your idiot story - slow rise over the couch, keeps moving to the end
        (21.40, (2.60, -1.75, 2.20), (2.20, -0.85, 0.75), 30),
        (22.60, (1.90, -1.20, 2.75), (2.10, -0.80, 0.70), 28),
        (23.50, (1.62, -1.05, 2.85), (2.00, -0.78, 0.68), 27),
    ]
    return K


def catmull(P, t, T):
    """centripetal-free uniform-in-time Catmull-Rom with non-uniform knot times"""
    n = len(T)
    i = max(0, min(n - 2, np.searchsorted(T, t) - 1))
    i0, i1, i2, i3 = max(0, i - 1), i, i + 1, min(n - 1, i + 2)
    t1, t2 = T[i1], T[i2]
    u = (t - t1) / (t2 - t1) if t2 > t1 else 0.0
    u = min(1.0, max(0.0, u))
    p1, p2 = P[i1], P[i2]
    m1 = (P[i2] - P[i0]) / (T[i2] - T[i0]) * (t2 - t1) if i2 != i0 else np.zeros_like(p1)
    m2 = (P[i3] - P[i1]) / (T[i3] - T[i1]) * (t2 - t1) if i3 != i1 else np.zeros_like(p1)
    # damp tangents to avoid overshoot
    m1 *= 0.75; m2 *= 0.75
    h00 = 2 * u ** 3 - 3 * u ** 2 + 1; h10 = u ** 3 - 2 * u ** 2 + u; h01 = -2 * u ** 3 + 3 * u ** 2; h11 = u ** 3 - u ** 2
    return h00 * p1 + h10 * m1 + h01 * p2 + h11 * m2


def build_camera(cam):
    K = cam_keys()
    T = np.array([k[0] for k in K])
    LOC = np.array([k[1] for k in K], float); TGT = np.array([k[2] for k in K], float); LENS = np.array([k[3] for k in K], float)
    DIR = TGT - LOC; DIR /= np.linalg.norm(DIR, axis=1)[:, None]      # look direction is interpolated, not the target point
    for f in range(1, N_FRAMES + 2):
        t = (f - 1) / FPS
        loc = catmull(LOC, t, T); lens = catmull(LENS[:, None], t, T)[0]
        dv = catmull(DIR, t, T)
        cam.location = loc
        d = Vector(dv)
        q = d.to_track_quat('-Z', 'Y')
        cam.rotation_euler = q.to_euler('XYZ', cam.rotation_euler)
        cam.data.lens = lens
        cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_euler', frame=f)
        cam.data.keyframe_insert('lens', frame=f)
    for fc in list(cam.animation_data.action.fcurves) + list(cam.data.animation_data.action.fcurves):
        for k in fc.keyframe_points: k.interpolation = 'LINEAR'
    cam.data.clip_start = 0.03


# ------------------------------------------------------------------ everything
def build(res=(720, 1280), samples=12):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    ACTORS.clear()
    scn, cam = L.scene(res=res, samples=samples)
    scn.frame_start, scn.frame_end = 1, N_FRAMES
    scn.cycles.use_adaptive_sampling = True; scn.cycles.adaptive_threshold = 0.05
    scn.render.use_persistent_data = True
    R, car = build_set()
    N, D = build_lights(R)
    tv = P.make_tv(); tv.name = 'TV'
    bag = P.make_duffel(); bag.name = 'duffel_bag'
    # loot inside the bag (visible through the open zipper): jewelry box, remote, phone, tablet
    loot = []
    jb = P.make_jewelry_box(); jb.location = (-0.12, 0.0, 0.03); jb.rotation_euler = (0, 0, 0.2); loot.append(jb)
    rm = P.make_remote(); rm.location = (0.12, 0.05, 0.27); rm.rotation_euler = (0.2, 0, 1.2); loot.append(rm)
    ph = P.make_phone(); ph.location = (0.16, -0.06, 0.26); ph.rotation_euler = (-0.15, 0.1, 0.4); loot.append(ph)
    tb = P.make_tablet(); tb.location = (0.0, 0.04, 0.28); tb.rotation_euler = (0.1, 0.25, 1.57); loot.append(tb)
    for o in loot:
        o.parent = bag
    laptop = P.make_laptop(); laptop.name = 'laptop'
    pillow = P.pillow_from_room(R, near=(0.0, -2.35))
    watch = P.make_watch()
    cuffs = cuff_parts()
    A = build_actors(R, tv, bag, laptop, pillow, cuffs, watch, loot)
    # the window fill light sits right at the window where he climbs in: it overexposed his black jacket
    # (looked light blue). Exclude him from that one light (Cycles light linking); the room is unchanged.
    coll = bpy.data.collections.new('fill_exclude')
    for o in actor_objs(A['bw']):
        coll.objects.link(o)
    N['fill'].light_linking.receiver_collection = coll
    for item in coll.collection_objects:
        item.light_linking.link_state = 'EXCLUDE'
    build_camera(cam)
    return dict(scn=scn, cam=cam, R=R, A=A, tv=tv, bag=bag, laptop=laptop, pillow=pillow, cuffs=cuffs, N=N, D=D)


def cuff_parts():
    steel = S.mat('cuff_steel', (0.7, 0.7, 0.72), 0.18, 1.0)
    rings = []
    for k in range(2):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.048, minor_radius=0.009, major_segments=40, minor_segments=10)
        r = bpy.context.object; r.name = f'cuff_ring_{k}'
        r.rotation_euler = (math.pi / 2, 0, 0); bpy.ops.object.transform_apply(rotation=True)
        r.data.materials.append(steel); rings.append(r)
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0.045, 0, 0))
        b = bpy.context.object; b.scale = (0.02, 0.016, 0.045); b.data.materials.append(steel)
        bv = b.modifiers.new('b', 'BEVEL'); bv.width = 0.003; bv.segments = 2
        b.parent = r
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.004, depth=0.1, location=(0, 0.05, 0), rotation=(math.pi / 2, 0, 0))
    ch = bpy.context.object; ch.name = 'cuff_chain'; ch.data.materials.append(steel)
    bpy.ops.object.transform_apply(location=True, rotation=True)
    # chain along +Y for stretch-to
    return rings + [ch]
