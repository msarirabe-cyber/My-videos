"""Mary Reeser Short shots. usage: python reeser_shots.py SCENE OUTDIR FIRST LAST SAMPLES W H   (global frames, 30 fps)
SCENE: AB (room -> out of the window -> bird's-eye), CDE (hallway -> door -> room -> slipper), F (newspaper), GH (candle + outro)
env: ONLY=g1,g2  QC=1 (checks only)  LIST=1"""
import bpy, sys, os, math, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector, Matrix
import numpy as np

a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
SCENE, OUT = a[0], a[1]; FIRST, LAST = int(a[2]), int(a[3]); SPP = int(a[4]); RES = (int(a[5]), int(a[6]))
FPS = 30; T = lambda g: (g - 1) / FPS
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
from reeser_set import *
from reeser_env import exterior, flake_gn, noise_mat, box_obj, link, candle, obj_bounds, support_z, RW, settle
import bmesh


def ss(a_, b_, x):
    t = min(1.0, max(0.0, (x - a_) / (b_ - a_))); return t * t * (3 - 2 * t)


def catmull(keys, t):
    """keys: [(t, loc, tgt, lens)] -> smooth (C1) interpolation in time"""
    ts = [k[0] for k in keys]
    if t <= ts[0]: return keys[0][1:]
    if t >= ts[-1]: return keys[-1][1:]
    i = max(0, min(len(keys) - 2, next(j for j in range(len(ts) - 1) if ts[j] <= t <= ts[j + 1])))
    k0 = keys[max(0, i - 1)]; k1 = keys[i]; k2 = keys[i + 1]; k3 = keys[min(len(keys) - 1, i + 2)]
    u = (t - k1[0]) / (k2[0] - k1[0])
    out = []
    for f in range(1, 4):
        p0, p1, p2, p3 = k0[f], k1[f], k2[f], k3[f]
        if isinstance(p1, (int, float)):
            out.append(p1 + (p2 - p1) * (u * u * (3 - 2 * u)))
            continue
        p0, p1, p2, p3 = Vector(p0), Vector(p1), Vector(p2), Vector(p3)
        # centripetal-ish tangents scaled by segment duration (keeps speed continuous across keys)
        d1 = (p2 - p0) * ((k2[0] - k1[0]) / max(1e-6, k2[0] - k0[0])) if k0 is not k1 else (p2 - p1)
        d2 = (p3 - p1) * ((k2[0] - k1[0]) / max(1e-6, k3[0] - k1[0])) if k3 is not k2 else (p2 - p1)
        h00 = 2 * u ** 3 - 3 * u ** 2 + 1; h10 = u ** 3 - 2 * u ** 2 + u; h01 = -2 * u ** 3 + 3 * u ** 2; h11 = u ** 3 - u ** 2
        out.append(p1 * h00 + d1 * h10 + p2 * h01 + d2 * h11)
    return out


def key_camera(cam, keys, first, last, roll_fn=None):
    for g in range(first, last + 1):
        t = T(g); loc, tgt, lens = catmull(keys, t)
        aim(cam, loc, tgt, roll_fn(t) if roll_fn else 0.0); cam.data.lens = lens
        cam.keyframe_insert('location', frame=g); cam.keyframe_insert('rotation_euler', frame=g); cam.data.keyframe_insert('lens', frame=g)


def hide_until(objs, t_show=None, t_hide=None, first=1, last=1266):
    for o in objs:
        for g in range(first, last + 1):
            t = T(g); h = (t_show is not None and t < t_show) or (t_hide is not None and t >= t_hide)
            if g == first or h != o.hide_render:
                o.hide_render = h; o.keyframe_insert('hide_render', frame=g)


# ============================================================ A + B: one continuous camera
def scene_AB():
    S = build_set(); X = exterior()
    for o in S['hall']['objs'] + S['hall']['lamps']: o.hide_render = True
    for o in bpy.data.objects:
        if o.name.startswith(('Hall', 'Runner', 'Wainscot', 'ChairRail')): o.hide_render = True
    L = interior_light(1.0)
    flake_gn(S['fig'])
    c, f, sd = S['chair_c'], S['fwd'], S['side']
    s = S['slipper'].matrix_world.translation.copy()
    fig = c + Vector((0, 0, 0.88))
    wy, wx = WIN['y'], RX0; wz = 1.08
    bc = Vector((X['off'].x + 0.18 * BSCALE, X['off'].y - 0.18 * BSCALE, X['ground_z'] + 4.5))      # building centre
    keys = [
        (0.0, c + f * 0.95 - sd * 1.15 + Vector((0, 0, 1.22)), fig, 30),
        (1.5, c + f * 1.05 - sd * 0.95 + Vector((0, 0, 1.17)), fig + Vector((0, 0, -0.02)), 31),
        (2.9, c + f * 1.12 - sd * 0.75 + Vector((0, 0, 1.08)), fig + f * 0.12 + Vector((0, 0, -0.08)), 32),
        (4.2, s - sd * 0.6 - f * 0.05 + Vector((0, 0, 0.42)), s + Vector((0, 0, 0.04)), 38),
        (5.3, s - sd * 0.3 - f * 0.1 + Vector((0, 0, 0.13)), s + Vector((0, 0, 0.03)), 48),
        (6.2, s - sd * 0.85 - f * 0.25 + Vector((0, 0, 0.55)), s + Vector((0, 0, 0.12)), 34),
        (7.2, c - sd * 1.05 - f * 1.0 + Vector((0, 0, 1.15)), c + f * 0.45 + Vector((0, 0, 0.55)), 26),
        (8.0, Vector((wx + 0.75, wy - 0.12, wz)), c + f * 0.2 + Vector((0, 0, 0.7)), 24),
        (8.55, Vector((wx - 0.35, wy, wz + 0.02)), c + Vector((0, 0, 0.8)), 24),
        (9.4, Vector((wx - 5.0, wy - 1.0, 4.5)), Vector((wx, wy, 1.6)), 24),
        (10.6, Vector((wx - 13.0, wy - 6.5, 17.0)), bc + Vector((2.0, 0, 0)), 24),
        (11.0, Vector((wx - 14.0, wy - 7.0, 18.2)), bc + Vector((2.0, 0, 0)), 24),
    ]
    cam = cam_obj(30); key_camera(cam, keys, FIRST, LAST, lambda t: 0.03 * math.sin(t * 0.9) * (1 - ss(5.0, 6.0, t)))
    return dict(cam=cam, S=S, X=X)


# ============================================================ C + D + E: hallway -> knob -> door opens -> room -> shelf -> slipper (one camera)
def scene_CDE():
    from reeser_chars import Landlady, skirt_pokes
    from reeser_anim import body_pose, hold_telegram_left, place_telegram, grip_knob_right, _ease
    from reeser_env import telegram
    from chars import remap
    from keith_crowd import walk
    from keith_chars import snap_h
    S = build_set()
    L = interior_light(1.0)
    hall = S['hall']; hx0 = hall['x0']
    R = S['R']; door = R['door']; ko = R['knob_out']
    bpy.context.view_layer.update()
    kball = ko.matrix_world @ Vector((0.062, 0, 0))
    # door: closed until 16.45, swings ~78 deg into the room by 17.05 (creak), then settles a touch further
    door.rotation_mode = 'XYZ'
    for g in range(FIRST, LAST + 1):
        t = T(g); door.rotation_euler = (0, 0, math.radians(78 * _ease((t - 16.45) / 0.6) + 4 * _ease((t - 17.05) / 1.5)))
        door.keyframe_insert('rotation_euler', frame=g)
    LL = Landlady(); env = telegram()
    env.rotation_mode = 'XYZ'
    # path: walk south along the hall, turn to the door, stand; hand on the knob; yank; step back
    yaw_s = 0.0; yaw_d = -math.pi / 2
    stand = Vector((kball.x + 0.27, kball.y - 0.22, 0)); back = Vector((kball.x + 0.7, kball.y - 0.38, 0))
    P0 = Vector((hx0 + 0.75, 0.75, 0)); P1 = Vector((hx0 + 0.7, kball.y + 0.15, 0))
    stride = 1.18; dist = 0.0; prev = None; track = {}
    rx = (hall['x0'] + hall['x1']) / 2
    hfloor = lambda x, y: 0.0032 if abs(x - rx) < 0.43 else 0.0012
    for g in range(FIRST, LAST + 1):
        t = T(g)
        if t < 13.05:
            u = (t - 10.45) / (13.05 - 10.45); pos = P0.lerp(P1, u); yaw = yaw_s; w = 0.85 * min(1.0, (t - 10.35) / 0.25 + 0.6) * (1 - _ease((t - 12.75) / 0.35) * 0.5)
        elif t < 13.65:
            u = _ease((t - 13.05) / 0.6); pos = P1.lerp(stand, u); yaw = yaw_s + (yaw_d - yaw_s) * u; w = 0.5 * (1 - u)
        elif t < 15.9:
            pos = stand.copy(); yaw = yaw_d; w = 0.0
        else:
            u = _ease((t - 15.9) / 0.6); pos = stand.lerp(back, u); yaw = yaw_d + 0.25 * u; w = 0.35 * math.sin(math.pi * min(1, (t - 15.9) / 0.6))
        if prev is not None: dist += (pos - prev).length
        prev = pos.copy()
        phi = 2 * math.pi * dist / stride
        look = (0.0, 0.05) if t < 12.6 else ((0.0, 0.3) if t < 15.5 else (0.25 * _ease((t - 15.5) / 0.3), 0.18))
        pose, drop = body_pose(LL, phi, w, t, look)
        pose = remap(pose, LL.map); pose['yaw'] = yaw; pose['loc'] = pos - LL.hips_xy()
        snap_h(LL.P, pose, LL.feet, hfloor)                                # height first, then the hands are solved at that height
        if t >= 13.3:                                                       # right hand first: it sets the lean the left arm rides on
            k = _ease((t - 13.85) / 1.25); yk = _ease((t - 15.45) / 0.35)
            grip_knob_right(LL, pose, yaw, kball, k, yank=yk)
        hold_telegram_left(LL, pose, yaw, t, near=_ease((t - 13.0) / 0.6) * (1 - _ease((t - 16.0) / 0.6)))
        if t >= 13.8 and t < 15.6:
            from reeser_anim import resolve_knob_contact
            resolve_knob_contact(LL, pose, kball, frame=g)
        else:
            LL.P.apply(pose, frame=g)
        tpos = place_telegram(LL, env, g)
        hp = LL.arm.matrix_world @ LL.arm.pose.bones['Hips'].head
        track[g] = (hp.copy(), tpos.copy())
    # skirt follows her legs exactly: bake a per-frame point cache (legs never poke through)
    from reeser_chars import bake_skirt_cache
    bake_skirt_cache(LL, FIRST, LAST, os.path.join(RW, f'skirt_{FIRST}_{LAST}.pc2'))
    S['landlady'] = LL; S['telegram'] = env; S['kball'] = kball
    # ---------------- camera
    tg = lambda t: None
    c, f, sd = S['chair_c'], S['fwd'], S['side']; s = S['slipper'].matrix_world.translation.copy()
    hx = hx0 + 0.75
    # walking alongside: camera ahead and to her left side (east wall side), sampled from her actual path
    keys = []
    for tk in (10.45, 10.9, 11.35, 11.8, 12.25, 12.7, 13.05):
        gk = max(FIRST, min(LAST, int(round(tk * FPS)) + 1)); hp, tp = track[gk]
        tel = 1.0 - min(1.0, abs(tk - 13.0) / 0.6)                        # 'telegram' at 12.85-13.5: frame the envelope
        tgt = (hp + Vector((0, 0, 0.32))).lerp(tp, tel)
        loc = Vector((min(hall['x1'] - 0.18, hp.x + 0.85 - 0.25 * tel), hp.y - 0.85 + 0.25 * tel, 1.42 - 0.3 * tel))
        keys.append((tk, loc, tgt, 28 + 6 * tel))
    keys += [
        (13.55, Vector((hall['x1'] - 0.3, kball.y + 0.42, 1.22)), kball + Vector((0, -0.1, 0.05)), 40),
        (13.9, kball + Vector((0.3, 0.24, -0.15)), kball + Vector((0, 0, -0.01)), 46),
        (15.2, kball + Vector((0.27, 0.22, -0.17)), kball + Vector((0.0, -0.01, -0.015)), 48),
        (15.9, kball + Vector((0.48, 0.3, 0.16)), kball + Vector((0.05, -0.08, 0.02)), 40),
        (16.6, Vector((hx0 + 0.42, -2.55, 1.4)), Vector((RX1 - 0.5, DOOR['y'], 1.3)), 26),
        (17.15, Vector((RX1 + 0.05, DOOR['y'] + 0.12, 1.5)), Vector((RX1 - 2.0, DOOR['y'] + 0.2, 1.25)), 22),
        (18.7, Vector((RX1 - 1.0, DOOR['y'] + 0.2, 1.55)), Vector((RX0 + 1.0, -2.2, 1.15)), 20),
        (21.6, c + f * 1.45 + sd * 0.25 + Vector((0, 0, 1.2)), c + Vector((0, 0, 0.72)), 26),
        (22.6, Vector((1.6, -3.3, 1.5)), Vector((1.9, 0.0, 1.25)), 20),
        (23.4, Vector((1.35, -2.2, 1.5)), Vector((-1.5, 0.05, 1.45)), 20),
        (23.75, Vector((1.0, -3.0, 1.58)), Vector((0.2, -5.1, 1.55)), 26),
        (24.15, Vector((0.6, -4.15, 1.66)), Vector((0.27, -5.06, 1.68)), 34),
        (24.6, s + Vector((0.25, -0.95, 0.75)), s + Vector((0, 0, 0.03)), 32),
        (25.3, s + Vector((0.08, -0.5, 0.3)), s + Vector((0, 0, 0.03)), 40),
        (26.5, s + Vector((-0.12, -0.42, 0.12)), s + Vector((0, 0, 0.03)), 45),
        (27.7, s + Vector((-0.3, -0.26, 0.1)), s + Vector((0, 0, 0.03)), 45),
        (28.0, s + Vector((-0.34, -0.2, 0.1)), s + Vector((0, 0, 0.03)), 45),
    ]
    cam = cam_obj(28); key_camera(cam, keys, FIRST, LAST, lambda t: 0.02 * math.sin(t * 1.1))
    # knob screen position for the heat-shimmer pass in the compositor
    from bpy_extras.object_utils import world_to_camera_view
    kp = {}
    for g in range(FIRST, min(LAST, 500) + 1):
        sc.frame_set(g); bpy.context.view_layer.update(); v = world_to_camera_view(sc, cam, ko.matrix_world @ Vector((0.062, 0, 0)))
        kp[g] = (round(v.x, 4), round(v.y, 4), round(v.z, 3))
    json.dump(kp, open(os.path.join(OUT, 'knob_screen.json'), 'w'))
    if os.environ.get('QC'):
        import qc
        bad = []
        for g in range(FIRST, min(LAST, 520) + 1, int(os.environ.get('QC_STEP', '1'))):
            sc.frame_set(g); bpy.context.view_layer.update(); n, worst, arm_in = skirt_pokes(LL)
            if n > 3 or worst > 0.006 or arm_in > 10: bad.append((g, n, worst, arm_in))
        print('SKIRT_QC', bad)
    return dict(cam=cam, S=S)


# ============================================================ F: the newspaper on the landlady's doorstep
def scene_F():
    S = build_set()
    for o in [S['fig']] + S['piles']: o.hide_render = True
    L = interior_light(0.8)
    hall = S['hall']; x1 = hall['x1']; dy = -5.0
    mat_m = noise_mat('Coir', (0.3, 0.2, 0.09), (0.42, 0.3, 0.14), scale=90, rough=1.0, bump=0.4)
    mat_o = box_obj('DoorMat', (x1 - 0.45, dy, 0.011), (0.66, 0.9, 0.022), mat_m, bevel=0.004)
    paper = newspaper_obj()
    pz = 0.022 + 0.004
    paper.matrix_world = Matrix.Translation((x1 - 0.45, dy - 0.01, pz)) @ Matrix.Rotation(math.radians(-84), 4, 'Z')
    settle(paper)
    # camera: slow sideways glide across the headline, slightly descending
    pc = Vector((x1 - 0.43, dy, pz))
    head = paper.matrix_world @ Vector((0, 0.16, 0))                          # headline area (upper part of the page)
    hc = paper.matrix_world @ Vector((0, 0.2, 0))                               # middle of the headline block
    keys = [(27.55, hc + Vector((-0.62, -0.2, 0.62)), hc + Vector((0.0, -0.05, 0)), 30),
            (29.3, hc + Vector((-0.6, 0.0, 0.6)), hc, 30),
            (31.15, hc + Vector((-0.58, 0.2, 0.58)), hc + Vector((0.0, 0.05, 0)), 31)]
    cam = cam_obj(32); key_camera(cam, keys, FIRST, LAST, lambda t: 0.04)
    return dict(cam=cam, S=S, paper=paper)


def newspaper_obj():
    """a broadsheet front page lying on the mat, with a soft curl"""
    png = os.path.join(RW, 'newspaper.png')
    w, h = 0.42, 0.42 * 2800 / 2048
    bm = bmesh.new(); nu, nv = 24, 32; vs = []
    uvl = bm.loops.layers.uv.new()
    for j in range(nv + 1):
        row = []
        for i in range(nu + 1):
            u, v = i / nu, j / nv; x = (u - 0.5) * w; y = (v - 0.5) * h
            z = 0.012 * (1 - math.cos(math.pi * u)) * 0.5 + 0.006 * math.sin(math.pi * v) * (abs(u - 0.5) < 0.02) + 0.004 * (v ** 3)
            row.append(bm.verts.new((x, y, z)))
        vs.append(row)
    for j in range(nv):
        for i in range(nu):
            f = bm.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))
            for l, (a_, b_) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))): l[uvl].uv = (a_ / nu, b_ / nv)
    me = bpy.data.meshes.new('Newspaper'); bm.to_mesh(me); bm.free()
    for f in me.polygons: f.use_smooth = True
    m = bpy.data.materials.new('Newsprint'); m.use_nodes = True; nt = m.node_tree
    tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = bpy.data.images.load(png)
    nt.links.new(tx.outputs[0], nt.nodes['Principled BSDF'].inputs['Base Color']); nt.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.9
    me.materials.append(m)
    o = bpy.data.objects.new('Newspaper', me); link(o)
    so = o.modifiers.new('S', 'SOLIDIFY'); so.thickness = 0.002
    return o


# ============================================================ G + H: candle burning down, pull back to the ash figure; outro + subscribe
def scene_GH():
    S = build_set()
    for o in S['hall']['objs'] + S['hall']['lamps']: o.hide_render = True
    L = interior_light(0.7)
    flake_gn(S['fig'])
    O = S['O']; tb_lo, tb_hi = obj_bounds(O['Object_20'])
    tc = (tb_lo + tb_hi) / 2
    cpos = Vector((tc.x + 0.19, tc.y - 0.24, 0)); cpos.z = support_z(cpos.x, cpos.y, 1.0, ignore=('CandleBody', 'CandleSaucer'))
    C = candle(cpos, FIRST, LAST, t_burn=(31.0, 42.2), h0=0.17, h1=0.095)
    settle(C['saucer'])
    c, f, sd = S['chair_c'], S['fwd'], S['side']
    # subscribe button next to the chair (pops at "subscribe")
    btn = subscribe_button(c - sd * 0.5 + f * 0.7 + Vector((0, 0, 1.2)))
    top = lambda t: cpos + Vector((0, 0, 0.17 + (0.095 - 0.17) * min(1, max(0, (t - 31.0) / 11.2)) + 0.02))
    fig = c + Vector((0, 0, 0.85)); mid = c.lerp(cpos, 0.45) + Vector((0, 0, 0.72))
    keys = [(30.85, top(31.0) + Vector((0.2, -0.12, 0.03)), top(31.0) + Vector((0, 0, -0.01)), 60),
            (32.4, top(32.4) + Vector((0.34, -0.2, 0.06)), top(32.4) + Vector((0, 0, -0.03)), 50),
            (34.0, cpos + Vector((1.25, 0.45, 0.7)), cpos.lerp(fig, 0.4), 28),
            (35.6, c + f * 1.9 + sd * 0.75 + Vector((0, 0, 1.1)), mid, 24),
            (38.5, c + f * 2.0 + sd * 0.35 + Vector((0, 0, 1.15)), mid - sd * 0.1, 24),
            (42.4, c + f * 1.85 + sd * 0.0 + Vector((0, 0, 1.2)), mid - sd * 0.18, 24)]
    cam = cam_obj(50); key_camera(cam, keys, FIRST, LAST, lambda t: 0.02 * math.sin(t * 0.8))
    # put the button beside the chair where the moving camera keeps it in frame (left side, upper-middle) at 37.6 s
    gref = max(FIRST, min(LAST, int(37.6 * FPS) + 1)); sc.frame_set(gref); bpy.context.view_layer.update()
    cm = cam.matrix_world; d_ = (c - cm.translation).length * 0.85
    fr = cam.data.view_frame(scene=sc)                       # camera-space frame corners (z = -1 plane)
    xs = [v.x for v in fr]; ys = [v.y for v in fr]
    px = min(xs) + 0.52 * (max(xs) - min(xs)); py = min(ys) + 0.8 * (max(ys) - min(ys))
    ray = (cm.to_3x3() @ Vector((px, py, fr[0].z))).normalized()
    bloc = cm.translation + ray * d_
    btn.location = bloc
    for g in range(FIRST, LAST + 1):
        btn.location = bloc + Vector((0, 0, 0.012 * math.sin(T(g) * 2.2))); btn.keyframe_insert('location', frame=g)
    for g in range(FIRST, LAST + 1):                       # button faces the camera
        sc.frame_set(g); bpy.context.view_layer.update()
        d = cam.matrix_world.translation - btn.matrix_world.translation; d.z = 0
        btn.rotation_euler = (0, 0, math.atan2(d.y, d.x) + math.pi / 2); btn.keyframe_insert('rotation_euler', frame=g)
    return dict(cam=cam, S=S, candle=C, button=btn)


def subscribe_button(loc, t_pop=36.95):
    """red rounded SUBSCRIBE button (plane + text), scales in with a little overshoot and bobs"""
    root = bpy.data.objects.new('Subscribe', None); link(root); root.location = loc
    bpy.ops.mesh.primitive_plane_add(size=1.0); pl = bpy.context.object; pl.name = 'SubBtn'; pl.scale = (0.62, 0.17, 1)
    pl.rotation_euler = (math.pi / 2, 0, 0); bv = pl.modifiers.new('B', 'BEVEL'); bv.affect = 'VERTICES'; bv.width = 0.06; bv.segments = 8
    m = bpy.data.materials.new('SubRed'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.6, 0.0, 0.0, 1); b.inputs['Emission Color'].default_value = (0.85, 0.01, 0.01, 1); b.inputs['Emission Strength'].default_value = 0.9
    pl.data.materials.append(m); pl.parent = root
    bpy.ops.object.text_add(); tx = bpy.context.object; tx.name = 'SubText'; tx.data.body = 'SUBSCRIBE'; tx.data.align_x = 'CENTER'; tx.data.align_y = 'CENTER'
    tx.data.size = 0.1; tx.data.extrude = 0.002
    try: tx.data.font = bpy.data.fonts.load('/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf')
    except Exception: pass
    wm = bpy.data.materials.new('SubWhite'); wm.use_nodes = True; wb = wm.node_tree.nodes['Principled BSDF']
    wb.inputs['Base Color'].default_value = (1, 1, 1, 1); wb.inputs['Emission Color'].default_value = (1, 1, 1, 1); wb.inputs['Emission Strength'].default_value = 2.0
    tx.data.materials.append(wm); tx.rotation_euler = (math.pi / 2, 0, 0); tx.location = (0, -0.006, 0); tx.parent = root
    for g in range(FIRST, LAST + 1):
        t = T(g); u = (t - t_pop) / 0.3
        s_ = 0.0 if u < 0 else (min(1.0, u) * (1 + 0.25 * math.sin(math.pi * min(1.0, u))) if u < 1 else 1.0)
        s_ *= 1 + 0.03 * math.sin(t * 5.0) if u > 1 else 1
        root.scale = (max(1e-4, s_),) * 3; root.keyframe_insert('scale', frame=g)
        root.location = loc + Vector((0, 0, 0.012 * math.sin(t * 2.2))); root.keyframe_insert('location', frame=g)
        root.hide_render = s_ < 1e-3; root.keyframe_insert('hide_render', frame=g)
        for ch in (pl, tx):
            ch.hide_render = s_ < 1e-3; ch.keyframe_insert('hide_render', frame=g)
    return root


SCENES = {'AB': scene_AB, 'CDE': scene_CDE, 'F': scene_F, 'GH': scene_GH}
info = SCENES[SCENE]()
if os.environ.get('FOOTSCREEN'):
    # screen-space outline of the visible part of the foot (above the slipper opening) for the compositor's blur
    from bpy_extras.object_utils import world_to_camera_view
    sc.render.resolution_x, sc.render.resolution_y = RES; sc.render.resolution_percentage = 100
    fo = info['S'].get('foot'); cam = info['cam']; res = {}
    def hull(P):
        P = sorted(set(P))
        if len(P) < 3: return P
        cr = lambda o, a_, b_: (a_[0] - o[0]) * (b_[1] - o[1]) - (a_[1] - o[1]) * (b_[0] - o[0])
        lo, up = [], []
        for q in P:
            while len(lo) >= 2 and cr(lo[-2], lo[-1], q) <= 0: lo.pop()
            lo.append(q)
        for q in reversed(P):
            while len(up) >= 2 and cr(up[-2], up[-1], q) <= 0: up.pop()
            up.append(q)
        return lo[:-1] + up[:-1]
    ex = fo['exposed_x']
    for g in range(FIRST, LAST + 1):
        sc.frame_set(g); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
        fe = fo.evaluated_get(dg); me = fe.to_mesh(); M = fo.matrix_world
        P = []; n_in = 0
        for v in me.vertices:
            if v.co.x > ex: continue
            q = world_to_camera_view(sc, cam, M @ v.co)
            if q.z <= 0: continue
            P.append((round(q.x, 4), round(1 - q.y, 4)))
            if 0 <= q.x <= 1 and 0 <= q.y <= 1 and v.index % 3 == 0:
                w = M @ v.co; o_ = cam.matrix_world.translation; d_ = w - o_; dist = d_.length
                hit, hl, hn, hi, hob, hm = sc.ray_cast(dg, o_, d_.normalized(), distance=dist - 0.004)
                if not hit or hob.name.startswith(('SlipperFoot', 'Flake')): n_in += 1
        fe.to_mesh_clear()
        if n_in: res[g] = dict(n=n_in, hull=hull(P))
    json.dump(res, open(os.path.join(OUT, 'foot_screen.json'), 'w'))
    print('FOOTSCREEN', SCENE, len(res), 'frames', sorted(res)[:1], sorted(res)[-1:] if res else None)
    sys.exit(0)
if os.environ.get('QC'):
    import reeser_qc as Q
    dg = bpy.context.evaluated_depsgraph_get(); ob = bpy.data.objects
    rest = [n for n in ('Slipper', 'AshFigure', 'CandleSaucer', 'Vase', 'Clock', 'MeltedPlastic', 'DoorMat', 'Newspaper') if n in ob and not ob[n].hide_render]
    props = [o for o in ob if o.type == 'MESH' and not o.hide_render and o.name.startswith(
        ('DoorLeaf', 'DoorPanel', 'KnobOut', 'Casing', 'HallPaperW', 'Wainscot', 'ChairRail', 'HallWallE', 'WallE', 'Runner', 'Telegram', 'SubBtn', 'AshFigure', 'Object_13', 'Object_20'))]
    LLq = info['S'].get('landlady')
    step = int(os.environ.get('QC_STEP', '1')); issues = []; log = []
    from reeser_chars import skirt_pokes
    for g in range(FIRST, LAST + 1, step):
        sc.frame_set(g); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
        if g == FIRST or g % 30 == 0:
            for n in rest:
                gap = Q.lowest_gap(ob[n], dg)
                if gap is not None and (gap > 0.004 or gap < -0.025): issues.append((g, 'rest', n, round(gap, 4)))
                if g == FIRST: log.append(('rest', n, round(gap or 0, 4)))
        ci = Q.camera_inside(info['cam'], dg, None)
        if ci: issues.append((g, 'camera_inside_geometry', ci))
        if LLq and not LLq.meshes[0].hide_render:
            V, _ = Q.world_mesh(LLq.meshes[0], dg)
            fz = min(v.z for v in V)
            if fz < -0.006 or fz > 0.012: issues.append((g, 'feet_height', round(fz, 4)))
            for pr in props:
                if pr.name.startswith('Telegram'): continue
                n_ = Q.overlap(LLq.meshes[0], pr, dg) + Q.overlap(LLq.skirt, pr, dg)
                if n_: issues.append((g, 'intersect', 'Landlady', pr.name, n_))
            n, worst, arm_in = skirt_pokes(LLq)
            if n > 3 or worst > 0.006 or arm_in > 10: issues.append((g, 'skirt', n, worst, arm_in))
            kb = info['S']['kball']; Vn = np.array(V); dk = np.linalg.norm(Vn - np.array(kb), axis=1)
            if (dk < 0.0295).any():
                vb = getattr(LLq, '_vbone', None); ii = int(np.argmin(dk))
                issues.append((g, 'hand_in_knob', int((dk < 0.0295).sum()), round(0.03 - float(dk.min()), 4), vb[ii] if vb else ''))
            tel = ob['Telegram']; ti = Q.overlap(LLq.meshes[0], tel, dg)
            arm = LLq.arm; W_ = arm.matrix_world
            Mi = tel.matrix_world.inverted(); VL = np.array([tuple(Mi @ v) for v in V])
            ins = int(((np.abs(VL[:, 0]) < 0.095) & (np.abs(VL[:, 1]) < 0.05) & (np.abs(VL[:, 2]) < 0.002)).sum())
            under = int(((np.abs(VL[:, 0]) < 0.095) & (np.abs(VL[:, 1]) < 0.05) & (VL[:, 2] < -0.002) & (VL[:, 2] > -0.02)).sum())
            if ins > 12 or under < 20: issues.append((g, 'telegram_grip', ins, under))
        if 'button' in info:
            for nm in ('SubBtn',):
                for tgt in ('AshFigure', 'Object_13', 'Object_20'):
                    if not ob[nm].hide_render and Q.overlap(ob[nm], ob[tgt], dg): issues.append((g, 'intersect', nm, tgt))
    json.dump(dict(scene=SCENE, frames=[FIRST, LAST, step], rest=log, issues=issues), open(os.path.join(OUT, f'qc_{SCENE}.json'), 'w'), indent=0)
    from collections import Counter
    print('QC', SCENE, 'issues', len(issues), dict(Counter(i[1] for i in issues)))
    sys.exit(0)
render_setup(RES, SPP)
sc.render.use_motion_blur = False
ONLY = [int(x) for x in os.environ['ONLY'].split(',')] if os.environ.get('ONLY') else None
for g in range(FIRST, LAST + 1):
    if ONLY and g not in ONLY: continue
    fn = os.path.join(OUT, f'g{g:04d}.jpg')
    if os.path.exists(fn): continue
    sc.frame_set(g); sc.render.filepath = fn
    import time; t0 = time.time(); bpy.ops.render.render(write_still=True); print('FRAME', g, round(time.time() - t0, 1), flush=True)
print('DONE', SCENE)
