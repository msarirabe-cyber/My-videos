"""SCENE 8 "12 PM - the richest man" (20.2 s, 606 frames, 30 fps). One street (Buildings both sides) holds the
stage (x=-45), market stall (x=0), nail-salon line (x=+28) and floating guy (x=+52); launch pad far away (y=+420).
SH1 f1-156   0.00-5.20 stage: richest man walks to the mic (2.8), spreads arms (4.3); push from behind reporters' phones. FOCUS him
SH2 f157-282 5.20-9.40 close on his grin; dream bubble at 6.4 (guy eats toe fungus, floats to Mars at 8.4); lateral drift face->bubble
SH3 f283-360 9.40-12.0 vendor stacks gold coins; tower bursts through the stall roof at 11.0-11.24; pull-back
SH4 f361-435 12.0-14.5 barefoot line holding their shoes outside the nail salon; lateral dolly along the line
SH5 f436-477 14.5-15.9 launch pad: rocket lowered onto its side, workers walk away; wide pull-back
SH6 f478-606 15.9-20.2 guy gulps toe fungus (17.8), belly inflates, floats up (18.6), crowd cheers; tilt up to the end"""
import sys, os, math, random
sys.path.insert(0, '/home/user/My-videos/iq30_video/scripts68')
sys.path.insert(0, '/home/user/My-videos/mocap')
import bpy, numpy as np
from mathutils import Vector, Matrix
from common import *
import mocap, sets as S, props68 as P, cast as C, toeprops as T, richman as R
import scene6 as S6, scene6b as B
from scene6 import sec, FPS, cam_path

SH = [(1, 156), (157, 282), (283, 360), (361, 435), (436, 477), (478, 606)]
END = 606
SKIN = (0.80, 0.57, 0.46)


def seq(items):
    s = mocap.Sequence(FPS)
    for it in items:
        c, a, b, bl, sp = it[:5]
        s.add(c, start=a, end=b, blend=bl, speed=sp, turn=it[5] if len(it) > 5 else 0.0)
    return s


def run(arm, f0, items, at, heading, floor_z=0.0, name='a', pad_to=None):
    r = mocap.apply(arm, seq(items), start_frame=f0, at=at, heading=heading, floor_z=floor_z, name=name)
    M, hips = r.M, r.hips
    if pad_to and len(M) < pad_to:
        M = np.concatenate([M, np.repeat(M[-1:], pad_to - len(M), 0)])
        hips = np.concatenate([hips, np.repeat(hips[-1:], pad_to - len(hips), 0)])
    M = S6.upright(r.T, M, hips)
    return S6.finish(arm, r.T, M, hips, f0, name, floor_z=floor_z)


def face_swap(mesh, paths, keys):
    """Texture-swap expressions: paths {name: png}, keys [(frame, name)] (constant)."""
    m = mesh.data.materials[0]
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    base = next(n for n in nt.nodes if n.type == 'TEX_IMAGE')
    uvn = base.inputs['Vector'].links[0].from_node if base.inputs['Vector'].links else None
    names = list(paths)
    val = nt.nodes.new('ShaderNodeValue')
    cur = None
    for i, n in enumerate(names):
        t = nt.nodes.new('ShaderNodeTexImage')
        t.image = bpy.data.images.load(paths[n], check_existing=True)
        t.interpolation = 'Closest'
        if uvn:
            nt.links.new(uvn.outputs[0], t.inputs['Vector'])
        if cur is None:
            cur = t.outputs['Color']
            continue
        cmp_ = nt.nodes.new('ShaderNodeMath')
        cmp_.operation = 'COMPARE'
        cmp_.inputs[1].default_value = float(i)
        cmp_.inputs[2].default_value = 0.1
        nt.links.new(val.outputs[0], cmp_.inputs[0])
        mx = nt.nodes.new('ShaderNodeMix')
        mx.data_type = 'RGBA'
        nt.links.new(cmp_.outputs[0], mx.inputs[0])
        nt.links.new(cur, mx.inputs[6])
        nt.links.new(t.outputs['Color'], mx.inputs[7])
        cur = mx.outputs[2]
    nt.links.new(cur, bsdf.inputs['Base Color'])
    o = val.outputs[0]
    for f, n in [(1, names[0])] + keys:
        o.default_value = names.index(n)
        o.keyframe_insert('default_value', frame=f)
    for fc in nt.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = 'CONSTANT'


def key_hidden(objs, visible):
    """visible = (f0, f1): hidden outside it (render + viewport)."""
    for o in objs:
        for f, h in ((1, True), (visible[0], False), (visible[1] + 1, True)):
            if f < 1:
                continue
            o.hide_render = h
            o.keyframe_insert('hide_render', frame=f)


def children_all(o):
    out = [o]
    for c in o.children:
        out += children_all(c)
    return out


def marker(sc, f, cam):
    m = sc.timeline_markers.new('c%d' % f, frame=f)
    m.camera = cam


def build():
    sc = reset()
    sc.render.fps = FPS
    sc.frame_start, sc.frame_end = 1, END
    daylight(1.0, sun_rot=(math.radians(48), 0, math.radians(-30)), sky_str=0.7)
    bld, road = S.street(length=150.0)
    # nail salon on the far side at x=+25: remove the buildings it replaces
    sal_root, sal = S.salon()
    sal_root.rotation_euler.z = 0
    sal_root.location = (25.0, 7.5 + 5.19, 0.0)
    gaps = []
    par = {}
    for o in bld:
        par.setdefault(o.parent, []).append(o)
    for p, ch in par.items():
        if p is None or p.location.y < 0:
            continue
        mn_, mx_ = S.bounds(ch)
        if mx_.x > 22.0 and mn_.x < 28.0:          # only buildings the salon actually overlaps
            for o in ch:
                o.hide_render = True
                o.hide_viewport = True
            gaps.append((mn_.x, mx_.x, p, ch))

    # fill what the removed buildings leave beside the salon with x-squeezed copies of a removed building
    if gaps:
        A = min(g[0] for g in gaps)
        Bx = max(g[1] for g in gaps)
        src_p, src_ch = gaps[0][2], gaps[0][3]
        smn, smx = S.bounds(src_ch) if False else (None, None)
        for x0, x1 in ((A, 22.15), (27.85, Bx)):
            if x1 - x0 < 0.4:
                continue
            np_ = bpy.data.objects.new('Filler', None)
            sc.collection.objects.link(np_)
            for o in src_ch:
                c = o.copy()
                sc.collection.objects.link(c)
                c.parent = np_
                c.hide_render = c.hide_viewport = False
            w0 = gaps[0][1] - gaps[0][0]
            np_.location = ((x0 + x1) / 2, src_p.location.y, 0)
            np_.scale = ((x1 - x0) / w0, 1, 1)

    # ================= SHOT 1-2: stage, reporters, richest man =================
    sx, sy = -45.0, 2.5
    stg = bpy.data.objects.new('Stage', None)
    sc.collection.objects.link(stg)
    for p in P.stage():
        p.parent = stg
    stg.location = (sx, sy, 0)
    pod_root, pod = S.podium(loc=(sx, sy + 0.6, 0.7))
    arm, mesh, _ = R.build(tile='neutral')
    tiles = {t: R.bake_face(mesh, R.suit_texture(), t) for t in ('neutral', 'smile', 'grin', 'blink')}
    R.set_tex(mesh, tiles['neutral']) if hasattr(R, 'set_tex') else None
    face_swap(mesh, tiles, [(sec(1.6), 'blink'), (sec(1.6) + 4, 'neutral'), (sec(3.0), 'smile'), (sec(4.3), 'grin'),
                            (sec(5.6), 'smile'), (sec(7.0), 'blink'), (sec(7.0) + 4, 'smile'), (sec(8.4), 'grin')])
    stand = Vector((sx, sy + 1.15))
    items = [('walk', 0.4, 2.7, 0.3, 1.0), ('idle', 0.5, 1.9, 0.5, 1.0, -90), ('cheer', 1.0, 3.0, 0.4, 1.0),
             ('idle', 0.5, 6.2, 0.5, 1.0)]
    start = (sx - 2.9, sy + 1.15)
    r0 = mocap.apply(arm, seq(items), start_frame=1, at=start, heading=90, floor_z=0.7, name='rich_probe')
    k_arr = int(2.6 * FPS)
    off = stand - Vector(r0.hips[k_arr][:2])
    rr = run(arm, 1, items, (start[0] + off.x, start[1] + off.y), 90, floor_z=0.7, name='rich', pad_to=SH[1][1])
    steady_head(rr, 1.0)

    # reporters on the road in front of the stage, phones up
    phones = []
    rep = [(C.CAST[1], (sx - 1.8, -1.6)), (C.CAST[2], (sx - 0.6, -2.1)), (C.CAST[4], (sx + 0.7, -1.8)),
           (C.CAST[6], (sx + 1.9, -2.3)), (C.CAST[7], (sx - 2.9, -2.6))]
    for k, (ent, at) in enumerate(rep):
        a, m = C.make(ent, loc=(at[0], at[1], 0))
        rb, T_ = B.compose(a, 1, SH[1][1], at, 180, [('idle_still', 1.0 + k * 0.7, 1.0 + k * 0.7 + 9.6, 0.3, 1.0)],
                           overrides=[('Right', [('look_at_device', 1.8, 7.0, 0.3, 1.0), ('look_at_device', 3.0, 7.0, 0.5, 1.0)])],
                           name='rep%d' % k)
        B.write(rb, T_, 1, 'rep%d' % k)
        sc.frame_set(1)
        pnt, rbn = B.hand_point(a, 'Right', 1, along=0.75)
        ph = P.phone('RepPhone%d' % k, loc=tuple(pnt + Vector((0, 0.01, 0.06))))
        bpy.context.view_layer.update()
        B.attach(ph, a, rbn, 1)
        # flash bulb on the back of the phone: white pops of 2 frames
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.006, location=tuple(pnt + Vector((0.02, 0.016, 0.12))))
        fb = bpy.context.object
        fm = mat('Flash%d' % k, (1, 1, 1), emit=((1, 1, 1), 0.0))
        fb.data.materials.append(fm)
        fb.parent = ph
        fb.matrix_parent_inverse = ph.matrix_world.inverted()
        L = bpy.data.lights.new('FlashL%d' % k, 'POINT')
        L.energy = 0
        lo = bpy.data.objects.new('FlashL%d' % k, L)
        sc.collection.objects.link(lo)
        lo.parent = fb
        em = fm.node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
        rnd = random.Random(k)
        for t0 in sorted(rnd.uniform(0.3, 4.9) for _ in range(3)):
            f = sec(t0)
            for ff, e in ((f - 1, 0), (f, 1), (f + 2, 0)):
                em.default_value = 60 * e
                em.keyframe_insert('default_value', frame=ff)
                L.energy = 120 * e
                L.keyframe_insert('energy', frame=ff)
        for x in (fm.node_tree, L):
            for fc in x.animation_data.action.fcurves:
                for kp in fc.keyframe_points:
                    kp.interpolation = 'CONSTANT'
        key_hidden([a, m, ph, fb], (1, SH[1][1]))
        phones.append(ph)
    key_hidden(children_all(arm) + [mesh], (1, SH[1][1]))

    # cameras 1-2
    sc.frame_set(sec(4.3))
    hd = arm.matrix_world @ arm.pose.bones['mixamorig:Head'].head
    c1 = camera((0, 0, 0), (0, 0, 0), lens=30, name='Cam1')
    cam_path(c1, [(1, (sx - 1.2, -4.2, 1.6), (sx - 1.0, sy + 1.2, 1.9), 30),
                  (sec(2.8), (sx - 0.6, -3.0, 1.75), (sx - 0.1, sy + 1.15, 2.1), 32),
                  (SH[0][1], (sx - 0.2, -1.9, 1.95), (sx, sy + 1.15, 2.15), 35)])
    marker(sc, 1, c1)
    c2 = camera((0, 0, 0), (0, 0, 0), lens=45, name='Cam2')
    # camera along the way his face actually points (mid-shot), so the face reads frontal
    Pf_ = mocap.target_fk(rr.T, rr.M, rr.hips)
    kq = sec(7.0) - 1
    l_ = Pf_[kq, rr.T.map['LeftUpLeg']] - Pf_[kq, rr.T.map['RightUpLeg']]
    l_[2] = 0
    fw = np.cross(l_, [0, 0, 1.0])
    fw = Vector(fw / np.linalg.norm(fw))
    fw = Vector((0, -1, 0))   # measured: his face points straight at the audience (-Y) through shot 2
    sd_ = Vector((-fw.y, fw.x, 0))
    fc = Vector((Pf_[kq, rr.T.map['Head']][0], Pf_[kq, rr.T.map['Head']][1], hd.z + 0.02))
    # follow the face: every 2 frames read the head position and the way the face points (head bone +Z),
    # smooth them, and keep the camera in front of the face (slow drift toward the bubble side)
    hp, hf = [], []
    for f in range(SH[1][0], SH[1][1] + 1):
        sc.frame_set(f)
        pb = arm.pose.bones['mixamorig:Head']
        m = arm.matrix_world @ pb.matrix
        hp.append(np.array(m.translation))
        z = np.array(m.to_3x3().col[2])
        z[2] = 0
        hf.append(z / (np.linalg.norm(z) + 1e-9))
    hp = mocap.smooth(np.array(hp), 6.0)
    hf = mocap.smooth(np.array(hf), 10.0)
    hf /= np.linalg.norm(hf, axis=1, keepdims=True)
    tgt = bpy.data.objects.new('Cam2_tgt', None)
    sc.collection.objects.link(tgt)
    tc = c2.constraints.new('TRACK_TO')
    tc.target = tgt
    tc.track_axis = 'TRACK_NEGATIVE_Z'
    tc.up_axis = 'UP_Y'
    n2 = len(hp)
    for k in range(0, n2, 2):
        u = k / (n2 - 1)
        f_ = Vector(hf[k])
        sd_ = Vector((-f_.y, f_.x, 0))
        if sd_.x < 0:
            sd_ = -sd_
        head = Vector(hp[k]) + Vector((0, 0, 0.09))
        c2.location = head + f_ * (0.9 + 0.15 * u) + sd_ * (0.05 + 0.1 * u) + Vector((0, 0, 0.03))
        c2.keyframe_insert('location', frame=SH[1][0] + k)
        tgt.location = head + sd_ * (0.14 + 0.12 * u)
        tgt.keyframe_insert('location', frame=SH[1][0] + k)
    c2.data.lens = 38
    marker(sc, SH[1][0], c2)
    # dream bubble beside him (image sequence of dream8)
    bub = S6.dream_bubble(REPO + '/iq30_video/scripts68/_src/dream8/d_0001.png', Vector(hp[60]), c2, sec(6.35), sec(9.33),
                          radius=0.26, offset=(0.55, -0.15, 0.22))
    # the thought bubble lives in the camera's view (upper right, beside his head), not in the set
    bub.constraints.clear()
    bub.parent = c2
    bub.location = (0.17, 0.06, -0.62)
    bub.rotation_euler = (0, 0, 0)
    for o in bub.children:
        o.scale = (0.42, 0.42, 0.42)
        o.location = o.location * 0.42
        if not o.name.startswith(('BubbleDisc', 'Torus')):   # thought puffs trail toward his head (left, down)
            o.location.x = -abs(o.location.x) - 0.03
    disc = next(o for o in bub.children if o.name.startswith('BubbleDisc'))
    tex = next(n for n in disc.data.materials[0].node_tree.nodes if n.type == 'TEX_IMAGE')
    tex.image.source = 'SEQUENCE'
    tex.image_user.frame_duration = 91
    tex.image_user.frame_start = sec(6.35) - 2
    tex.image_user.use_auto_refresh = True

    # ================= SHOT 3: market stall, coin tower bursts through the roof =================
    stall, tiles_ = P.market_stall('Stall', loc=(0.0, -6.2, 0.15))
    ctop = 0.15 + 0.99
    coin = P.coin('Tower', (0.0, -6.35, ctop + 0.0011 * 2.4))
    coin.scale = (2.4, 2.4, 2.4)   # big 6 cm gold coins (cartoon), so the stack reads as coins
    ar = coin.modifiers.new('arr', 'ARRAY')
    ar.use_relative_offset = False
    ar.use_constant_offset = True
    ar.constant_offset_displace = (0, 0, 0.0022)
    for f, n in ((1, 1), (SH[2][0], 8), (sec(10.6), 60), (sec(10.95), 200), (sec(11.24), 430), (SH[2][1], 640)):
        ar.count = n
        ar.keyframe_insert('count', frame=f)
    for i in range(6):  # surrounding stacks (vendor has been stacking)
        a_ = i * math.pi / 3
        cc = P.coin('Stack%d' % i, (0.075 * math.cos(a_), -6.35 + 0.075 * math.sin(a_), ctop + 0.0011 * 2.4))
        cc.scale = (2.4, 2.4, 2.4)
        am = cc.modifiers.new('arr', 'ARRAY')
        am.use_relative_offset = False
        am.use_constant_offset = True
        am.constant_offset_displace = (0, 0, 0.0022)
        for f, n in ((1, 4), (SH[2][0], 6 + 3 * i), (sec(10.9), 20 + 5 * i)):
            am.count = n
            am.keyframe_insert('count', frame=f)
    for i in range(2):  # loose coins on the counter
        P.coin('Loose%d' % i, (0.25 + 0.03 * i, -6.15, ctop + 0.0011), (0, 0, i))
    ridge = next(o for o in stall.children if o.name.startswith('Stall_ridge'))
    fly = [t for t in tiles_ if abs((t.matrix_world.translation.x)) < 0.45] + [ridge]
    rnd = random.Random(3)
    fb_ = sec(11.12)
    for t in fly:
        p0 = t.location.copy()   # local to the stall root (no rotation) - same axes as world
        v = Vector((rnd.uniform(-1.6, 1.6), rnd.uniform(-1.2, 1.2), rnd.uniform(3.5, 5.5)))
        w = Vector((rnd.uniform(-9, 9), rnd.uniform(-9, 9), rnd.uniform(-6, 6)))
        r0e = t.rotation_euler.copy()
        for f in range(1, END + 1, 1):
            if f < fb_:
                if f in (1, fb_ - 1):
                    t.location = p0
                    t.keyframe_insert('location', frame=f)
                    t.keyframe_insert('rotation_euler', frame=f)
                continue
            dt = (f - fb_) / FPS
            t.location = p0 + v * dt + Vector((0, 0, -4.9 * dt * dt))
            t.rotation_euler = (r0e.x + w.x * dt, r0e.y + w.y * dt, r0e.z + w.z * dt)
            t.keyframe_insert('location', frame=f)
            t.keyframe_insert('rotation_euler', frame=f)
            if f > SH[2][1] + 2:
                break
    # vendor behind the counter, frantic two-hand stacking, panics at the burst
    va, vm = C.make(C.CAST[9], loc=(0.0, -6.95, 0.15))
    rv, Tv = B.compose(va, SH[2][0], SH[2][1] - SH[2][0] + 1, (0.0, -6.95), 180,
                       [('two_hand_work', 1.0, 1.0 + 2.0 * 1.3, 0.3, 1.3), ('surprised', 4.4, 5.2, 0.25, 1.0)],
                       floor_z=0.15, name='vendor')
    B.write(rv, Tv, SH[2][0], 'vendor', floor_z=0.15)
    B.face_track(vm, 'm02', [(SH[2][0], 'neutral'), (sec(10.9), 'confused')], blinks=[sec(9.9)])
    c3 = camera((0, 0, 0), (0, 0, 0), lens=35, name='Cam3')
    cam_path(c3, [(SH[2][0], (0.6, -4.4, 1.55), (0.0, -6.4, 1.35), 38),
                  (sec(10.8), (0.9, -3.4, 1.8), (0.0, -6.4, 1.9), 32),
                  (SH[2][1], (1.6, -0.4, 2.5), (0.0, -6.3, 2.6), 26)])
    marker(sc, SH[2][0], c3)

    # ================= SHOT 4: barefoot line outside the nail salon, holding shoes =================
    line = []
    door_x = 25.0 - 1.2
    body_of = [C.CAST[2], C.CAST[3], C.CAST[4], C.CAST[5], C.CAST[0], C.CAST[7], C.CAST[10]]
    for k, ent in enumerate(body_of):
        rec = dict(ent[2])
        rec['shoes'] = SKIN
        e2 = (ent[0] + '_bare', ent[1], rec, ent[3], ent[4])
        at = (door_x + 1.0 + k * 0.85, 6.3 + 0.12 * math.sin(k * 1.7))
        a, m = C.make(e2, loc=(at[0], at[1], 0.15))
        rb, T_ = B.compose(a, SH[3][0], SH[3][1] - SH[3][0] + 1, at, -90,
                           [('idle_standing', 0.4 * k, 0.4 * k + 2.8, 0.3, 1.0)], floor_z=0.15, name='line%d' % k)
        B.write(rb, T_, SH[3][0], 'line%d' % k, floor_z=0.15)
        sc.frame_set(SH[3][0])
        pnt, bn = B.hand_point(a, 'Right', SH[3][0], along=0.8)
        for j in range(2):
            sh = shoe('Shoe%d_%d' % (k, j), color=[(0.85, 0.85, 0.82), (0.2, 0.25, 0.45), (0.5, 0.15, 0.12)][k % 3])
            sh.rotation_euler = (math.radians(95), 0, math.radians(-90 + 12 * j))
            sh.location = pnt + Vector((0.0, 0.03 * (j - 0.5), -0.02))
            bpy.context.view_layer.update()
            B.attach(sh, a, bn, SH[3][0])
            key_hidden([sh], (SH[3][0], SH[3][1]))
        key_hidden([a, m], (SH[3][0], SH[3][1]))
        line.append(a)
    c4 = camera((0, 0, 0), (0, 0, 0), lens=32, name='Cam4')
    cam_path(c4, [(SH[3][0], (door_x + 7.0, 2.6, 1.5), (door_x + 5.6, 6.3, 1.3), 32),
                  (SH[3][1], (door_x + 2.2, 2.5, 1.55), (door_x + 0.2, 6.6, 1.5), 32)])
    marker(sc, SH[3][0], c4)

    # ================= SHOT 5: launch pad =================
    lp = Vector((0, 420, 0))
    bpy.ops.mesh.primitive_plane_add(size=600, location=(0, 420, -0.6))
    bpy.context.object.data.materials.append(mat('Field', (0.25, 0.38, 0.15), rough=0.95))
    rk_root, rk = S.rocket(loc=tuple(lp), height=28.0)
    tw = P.launch_tower(height=34.0, loc=(lp.x - 13.2, lp.y, 0))
    piv = bpy.data.objects.new('RocketPivot', None)
    sc.collection.objects.link(piv)
    mn, mx = S.bounds([o for o in rk if o.type == 'MESH'])
    piv.location = (mx.x, lp.y, 0)
    bpy.context.view_layer.update()
    rk_root.parent = piv
    rk_root.matrix_parent_inverse = piv.matrix_world.inverted()
    for f, ang in ((1, 0), (SH[4][0], 0), (SH[4][1], 0)):
        piv.rotation_euler = (0, 0, 0)
    a0, a1 = SH[4][0] + 3, SH[4][1] + 10
    rmesh = [o for o in rk if o.type == 'MESH']
    piv.rotation_euler.y = 0
    piv.keyframe_insert('rotation_euler', index=1, frame=1)
    piv.keyframe_insert('location', index=2, frame=1)
    for f in range(a0, a1 + 1):
        u = (f - a0) / (a1 - a0)
        piv.rotation_euler.y = math.radians(90) * (u * u * (3 - 2 * u))
        piv.location.z = 0
        bpy.context.view_layer.update()
        lowz = min((o.matrix_world @ v.co).z for o in rmesh for v in list(o.data.vertices)[::7])
        piv.location.z = -lowz            # lowered by the tower arm: always resting on the pad, never floating
        piv.keyframe_insert('rotation_euler', index=1, frame=f)
        piv.keyframe_insert('location', index=2, frame=f)
    for k in range(3):
        at = (lp.x - 4 + 3.5 * k, lp.y - 9 - 1.5 * k)
        a, m = C.make(C.CAST[10], loc=(at[0], at[1], 0))
        rw = run(a, SH[4][0], [('walk', 0.3 + 0.3 * k, 0.3 + 0.3 * k + 1.6, 0.3, 1.0)], at, 0, name='worker%d' % k,
                 pad_to=SH[4][1] - SH[4][0] + 1)
        key_hidden([a, m], (SH[4][0], SH[4][1]))
    c5 = camera((0, 0, 0), (0, 0, 0), lens=30, name='Cam5')
    cam_path(c5, [(SH[4][0], (lp.x + 18, lp.y - 34, 3.0), (lp.x, lp.y, 9.0), 30),
                  (SH[4][1], (lp.x + 24, lp.y - 46, 5.0), (lp.x + 3, lp.y, 7.0), 30)])
    marker(sc, SH[4][0], c5)

    # ================= SHOT 6: the floating guy =================
    fx = 52.0
    fa, fm = C.make(C.CAST[11], loc=(fx, 0.0, 0.0))
    t0 = SH[5][0]
    n6 = END - t0 + 1
    rf, Tf = B.compose(fa, t0, n6, (fx, 0.0), 0, [('idle_still', 2.0, 2.0 + n6 / FPS + 0.3, 0.3, 1.0)],
                       overrides=[('Left', [('look_at_device', 1.6, 1.6 + n6 / FPS + 0.3, 0.3, 1.0)]),
                                  ('Right', [('idle_still', 2.0, 2.0 + 1.0, 0.3, 1.0), ('drink_coffee', 1.2, 1.2 + n6 / FPS, 0.4, 1.0)])],
                       name='floater')
    B.palm_up(Tf, rf, 'Left', 0, n6)
    B.write(rf, Tf, t0, 'floater')
    S6.hand_grip(fa, curl=22)
    sc.frame_set(t0)
    pnt, lb = B.hand_point(fa, 'Left', t0)
    bw = T.bowl('FloatBowl', r=0.1, h=0.06)
    bw.location = pnt + Vector((0, 0, 0.012))
    bits = [bw]
    for k in range(10):
        c, parts = T.fungus_chunk('FC%d' % k, seed=70 + k, size=0.03)
        ang = k * 2.4
        rr_ = 0.055 * math.sqrt((k % 5 + 1) / 5)
        c.location = pnt + Vector((math.cos(ang) * rr_, math.sin(ang) * rr_, 0.045 + 0.015 * (k // 5)))
        bits.append(c)
    bpy.context.view_layer.update()
    for o in bits:
        B.attach(o, fa, lb, t0)
    # the big bite on the fork-free fingers: chunk in the right hand 17.3-17.9
    big, _ = T.fungus_chunk('BigBite', seed=99, size=0.04)
    pr, rbn = B.hand_point(fa, 'Right', sec(17.5), along=1.0)
    big.location = pr
    bpy.context.view_layer.update()
    B.attach(big, fa, rbn, sec(17.5))
    for f, s in ((1, 0.0), (sec(17.2), 0.0), (sec(17.25), 1.0), (sec(17.85), 1.0), (sec(17.9), 0.0)):
        big.scale = (max(s, 1e-4),) * 3
        big.keyframe_insert('scale', frame=f)
    B.face_track(fm, 'hs', [(t0, 'neutral'), (sec(17.9), 'chew'), (sec(18.1), 'neutral'), (sec(18.3), 'chew'),
                            (sec(18.6), 'blink')], blinks=[sec(16.6)])
    # belly inflates like a balloon (bone scale across the trunk, not along it), then he floats up
    for bn in ('mixamorig:Spine1', 'mixamorig:Spine2', 'mixamorig:LeftUpLeg', 'mixamorig:RightUpLeg'):
        fa.data.bones[bn].inherit_scale = 'NONE'
    for bn, mxs in (('mixamorig:Spine', 1.8), ('mixamorig:Spine1', 1.6)):
        pb = fa.pose.bones[bn]
        for f, s in ((1, 1.0), (sec(17.95), 1.0), (sec(18.55), mxs), (END, mxs)):
            pb.scale = (s, 1.0, s)
            pb.keyframe_insert('scale', frame=f)
    for f, z in ((1, 0.0), (sec(18.6), 0.0), (END, 6.5)):
        fa.location.z = z
        fa.keyframe_insert('location', index=2, frame=f)
    fcz = fa.animation_data.action.fcurves.find('location', index=2)
    for kp in fcz.keyframe_points:
        kp.interpolation = 'SINE'
        kp.easing = 'EASE_IN'
    key_hidden([fa, fm] + bits + [big], (t0, END))
    # cheering crowd around him (react 0.2 s after he lifts off)
    for k, (ent, at) in enumerate([(C.CAST[1], (fx - 2.2, 1.6)), (C.CAST[3], (fx - 1.0, 2.4)), (C.CAST[6], (fx + 1.2, 2.3)),
                                   (C.CAST[7], (fx + 2.4, 1.4))]):
        a, m = C.make(ent, loc=(at[0], at[1], 0))
        rc, Tc = B.compose(a, t0, n6, at, (at[0] - fx) * -12,
                           [('idle_still', 2.0 + k, 2.0 + k + 2.8, 0.3, 1.0), ('cheer', 1.0 + 0.1 * k, 4.6, 0.4, 1.0)], name='cheer%d' % k)
        B.write(rc, Tc, t0, 'cheer%d' % k)
        key_hidden([a, m], (t0, END))
    c6 = camera((0, 0, 0), (0, 0, 0), lens=32, name='Cam6')
    cam_path(c6, [(t0, (fx + 0.6, -3.6, 1.5), (fx, 0, 1.35), 34),
                  (sec(18.6), (fx + 0.5, -4.2, 1.6), (fx, 0, 1.5), 32),
                  (END, (fx + 0.4, -6.0, 2.4), (fx, 0, 1.2 + 6.5), 28)])
    marker(sc, t0, c6)
    sc.camera = c1
    return sc


def steady_head(r, w=0.8):
    """Neck/head follow the chest (keep 1-w of the mocap's own head turn) - he faces his audience/the camera."""
    T_ = r.T
    ch = T_.j('Spine2') if T_.j('Spine2') is not None else T_.j('Spine1')
    for bn in ('Neck', 'Head'):
        i = T_.j(bn)
        for k in range(len(r.M)):
            r.M[k, i] = mocap.slerp_mats(r.M[k:k + 1, i], r.M[k:k + 1, ch], np.array([[w]]))[0] if False else _slerp(r.M[k, i], r.M[k, ch], w)
    r.action = mocap.write_action(T_, r.M, r.hips, r.frames[0], r.action.name)


def _slerp(A, B, w):
    qa, qb = mocap.mat_to_quat(A[None])[0], mocap.mat_to_quat(B[None])[0]
    if (qa * qb).sum() < 0:
        qb = -qb
    q = qa * (1 - w) + qb * w
    q /= np.linalg.norm(q)
    return mocap.quat_to_mat(q[None])[0]


def shoe(name, color=(0.85, 0.85, 0.82)):
    """Sneaker ~28 cm: a foot-shaped upper (fabric) on a white rubber sole slab, laces as small bars."""
    up = T.make_foot(name, with_leg=False, voxel=0.004)
    up.scale = (1.12, 1.08, 1.05)
    up.data.materials[0] = mat(name + 'Fab', color, rough=0.8)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0.11, 0.008))
    so = bpy.context.object
    so.scale = (0.11, 0.27, 0.016)
    b = so.modifiers.new('b', 'BEVEL')
    b.width = 0.006
    b.segments = 3
    so.data.materials.append(mat(name + 'Sole', (0.95, 0.95, 0.93), rough=0.6))
    so.parent = up
    so.matrix_parent_inverse = up.matrix_world.inverted()
    return up


if __name__ == '__main__':
    build()
    bpy.ops.wm.save_as_mainfile(filepath=REPO + '/iq30_video/scripts68/_src/scene8.blend')
    print('SAVED')
