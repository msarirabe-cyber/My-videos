"""iq30 scene 13 "6:00 PM - THE LIGHTS GO OUT" (voice scene13_lights_voice.mp3, 20.50 s). HARD CUTS between shots.
usage: python scene13.py -- OUT SHOT F0 F1 [MODE] [STEP]
1a (0.00-1.30) FOCUS the power plant: inside the plant's raised glass booth (control room) the operator mashes the
   console keys with a banana (left hand). Slow push-in.
1b (1.30-2.20) FOCUS the water plant: a worker stands on the walkway at a settling tank holding a fishing rod over the
   water. Slow side slide.
1c (2.20-3.60) FOCUS the control tower: in the tower's glass cab the controller takes a bite of a donut (drink_coffee
   hand-to-mouth) beside his swivel chair while the airliner circles outside. Slow pull-back.
1d (3.60-6.50) FOCUS the confused operator: close on his face as he stares at the blinking panel and scratches his
   head (comb_hair). Slow push-in.
2  (6.50-9.60) FOCUS the street lights: dusk street, the street lamps die one by one from far to near (tiny flicker),
   the windows follow; last one ~9.0. Camera pulls back ahead of the wave.
3  (9.60-11.20) FOCUS the skyline: Manhattan at dusk, the lit windows switch off in a sweep. Slow lateral drift.
4  (11.20-15.50) FOCUS the light switch: dark living room lit by the window: man 1 flips the switch up and down,
   man 2 studies it through a magnifier, man 3 pushes a lamp plug into a loaf of bread. Slow push-in that ends as a
   macro on man 1's finger on the switch (~14.1).
5  (15.50-20.50) FOCUS the sunset: a crowd on a hilltop watches the sun; ~18.6 it drops below the horizon, the sky
   turns deep blue, they gasp (small startle), one man reaches up as if flipping a switch. Slow rise from behind
   the crowd toward the horizon, moving on the last frame (voice ends 19.46)."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cast1215                                   # noqa - registers the 12-15 roles
from s10lib import *
import s10lib
import sets1215 as S
import props1215 as PR
import s13lib as L13
args = sys.argv[sys.argv.index('--') + 1:]
OUT, SHOT, F0, F1 = args[0], args[1], int(args[2]), int(args[3]); MODE = args[4] if len(args) > 4 else 'ps1'; STEP = int(args[5]) if len(args) > 5 else 1
S13 = {'1a': (0.00, 1.30), '1b': (1.30, 2.20), '1c': (2.20, 3.60), '1d': (3.60, 6.50), '2': (6.50, 9.60), '3': (9.60, 11.20),
       '4': (11.20, 15.50), '5': (15.50, 20.50)}
A0, A1 = shot_range(S13, SHOT, '5'); NF = A1 - A0 + 1
sc = new_scene(A0, A1)
others, chars, setm = [], [], []
RELAXED = {'Index': 20, 'Middle': 25, 'Ring': 30, 'Pinky': 35, 'Thumb': 8}

def hold(obj, a, side, off, extra=Matrix(), f_a=A0, f_b=A1, step=3):
    """object in the palm: Child Of the hand bone, fingers auto-wrapped, gap seated to 0-3 mm, logged for QA."""
    parts = [obj] + [c for c in obj.children_recursive if c.type == 'MESH']
    attach(obj, a, side, f_a, in_hand(a, side, f_a, off, 0, 0) @ extra)
    grip34.autogrip(a, side, parts, list(range(f_a, f_b + 1, step)) + [f_b])
    seat(obj, parts, a, side, f_a, f_b, sigma=0.6, passes=5)
    set_qa(grips=[[a.name, side, [p.name for p in parts], f_a, f_b]])
    others.extend(parts)
    return parts

def idle(role, at, heading, z, s0=0.5, more=()):
    items = [dict(clip='idle_standing', start=s0, end=s0 + NF / FPS + 0.4)] if not more else list(more)
    return Actor(role, items, A0, at, heading, z)

def osc(n, f0, base, amp, hz, axis=2, start=None, stop=None):
    """per-frame target: base + amp * |sin| bumps (mashing / flicking) between frames start..stop."""
    T = np.tile(np.array(base, float), (n, 1))
    for k in range(n):
        f = f0 + k
        if (start is None or f >= start) and (stop is None or f <= stop):
            T[k, axis] += amp * abs(math.sin(math.pi * hz * (f - f0) / FPS))
    return T

# ------------------------------------------------------------------ power plant control room
if SHOT in ('1a', '1d'):
    gh = None
    bpy.ops.mesh.primitive_plane_add(size=900, location=(0, 0, -0.01)); gnd = bpy.context.object
    from build import mat as _mat
    gnd.data.materials.append(_mat('gnd', (0.25, 0.27, 0.22), rough=0.9)); setm.append(gnd)
    h, ms = S.load_power_plant((0, 0, 0), 0, S.PP_SCALE); setm += ms; S.look_golden(); B = S.pp_booth(ms)
    z = B['floor']; x0, x1 = B['x']; y0, y1 = B['y']; yc = (y0 + y1) / 2
    con, btns = PR.make_console(); con.location = (x0 + 0.45, yc, z); con.rotation_euler.z = math.radians(90)
    PR.blink(btns, A0, A1, seed=3 if SHOT == '1a' else 7)
    ch = PR.make_swivel_chair(); ch.location = (x0 + 1.75, yc + 0.55, z); ch.rotation_euler.z = math.radians(-60)
    others += [o for o in [con, ch] + list(con.children_recursive) + list(ch.children_recursive) if o.type == 'MESH']
    lt = bpy.data.objects.new('ROOM', bpy.data.lights.new('ROOM', 'AREA')); sc.collection.objects.link(lt)
    lt.data.energy = 140; lt.data.size = 1.5; lt.data.color = (1.0, 0.9, 0.75); lt.location = ((x0 + x1) / 2, yc, B['ceil'] - 0.15)
    OP = (x0 + 1.06, yc)                                    # 6 cm back: the QA scan had his belly 2-3 cm into the desk edge
    if SHOT == '1a':
        op = idle('operator', OP, -90, z, 0.6)
        # left hand: banana mashing the desk keys (keys at x0+0.40, desk top z+0.785) - 3 bashes a second
        KEY = (x0 + 0.66, yc - 0.12, z + 0.93)
        op.reach('Left', A0, A1 + 6, osc(len(op.res.M), A0, KEY, 0.07, 3.0, start=A0 + 2), (-0.8, 0.0, -0.6), (0.0, 0.0, -1.0), 4)
        op.solve()
        ban = PR.make_banana('BANANA')
        hold(ban, op.a, 'Left', (0.0, 0.085, -0.03), Matrix.Rotation(math.radians(90), 4, 'Z'))
        faces.key(op.ms, A0, 'neutral'); faces.blinks(op.ms, A0, A1, FPS, seed=5)
        chars += op.ms + op.ex
        def camfn(f, uu):
            e = ease(uu)                                     # from the window side: his profile + the banana on the keys, slow push-in
            p = Vector((x0 + 1.75, y0 + 0.25, z + 1.7)).lerp(Vector((x0 + 1.55, y0 + 0.45, z + 1.6)), e)
            return p, Vector((x0 + 0.8, yc - 0.05, z + 1.3 - 0.06 * e)), 18 + 4 * e
    else:
        T_SC = 0.6
        op = Actor('operator', [dict(clip='idle_standing', start=0.6, end=0.6 + 0.8), dict(clip='comb_hair', start=0.6, end=3.0, blend=0.35),
                                dict(clip='idle_standing', start=3.0, end=3.0 + NF / FPS, blend=0.4)], A0, OP, -90, z)
        op.solve()
        ban = PR.make_banana('BANANA'); ban.location = (x0 + 0.62, yc + 0.35, z + 0.79); ban.rotation_euler.z = math.radians(70); others.append(ban)
        faces.key(op.ms, A0, 'sad'); faces.blinks(op.ms, A0, A1, FPS, base='sad', seed=9)
        chars += op.ms + op.ex
        hd = op.P()[:, op.res.T.map['Head']]; H = Vector(hd.mean(0))
        def camfn(f, uu):
            e = ease(uu)                                     # from beside the panel (lights in the foreground) onto his face
            p = Vector((x0 + 0.38, yc - 1.65, H.z + 0.12)).lerp(Vector((x0 + 0.45, yc - 1.2, H.z + 0.06)), e)
            return p, Vector((H.x - 0.1, H.y, H.z - 0.1)), 24 + 6 * e
    make_cam(camfn, A0, A1)

# ------------------------------------------------------------------ water plant
if SHOT == '1b':
    from build import mat as _mat
    bpy.ops.mesh.primitive_plane_add(size=900, location=(0, 0, -0.01)); g = bpy.context.object; g.data.materials.append(_mat('gnd', (0.25, 0.27, 0.22), rough=0.9)); setm.append(g)
    h, ms = S.load_water_plant(); setm += ms; S.look_golden()
    bpy.context.view_layer.update()
    WX, WY = -15.0, -38.9; z = L13.ground_at(WX, WY)
    print('WALK z', z)
    wk = idle('water_worker', (WX, WY), 180, z, 0.8)
    T_ = wk.res.T; P0 = wk.P()
    fw = np.array((0.0, 1.0, 0.0)); rt = np.array((1.0, 0.0, 0.0))     # faces +Y, his right = +X
    hips = P0[:, T_.map['Hips']]
    RH = hips + fw * 0.32 + rt * 0.12 + np.array((0, 0, 0.08)); LH = RH + fw * 0.3 + np.array((0, 0, 0.06)) - rt * 0.08
    wk.reach('Right', A0 - 10, A1 + 10, RH, (-0.6, 0.15, -0.75), (-0.2, 0.0, -1.0), 2)
    wk.reach('Left', A0 - 10, A1 + 10, LH, (0.6, 0.15, -0.75), (0.2, 0.0, -1.0), 2)
    wk.solve()
    rod = PR.make_fishing_rod('ROD')
    hold(rod, wk.a, 'Right', (-0.0, 0.08, -0.03), Matrix.Rotation(math.radians(-90), 4, 'Z') @ Matrix.Translation((0, -0.3, 0)))
    others += [o for o in rod.children_recursive]
    faces.key(wk.ms, A0, 'neutral'); faces.blinks(wk.ms, A0, A1, FPS, seed=2)
    chars += wk.ms + wk.ex
    def camfn(f, uu):
        e = ease(uu)                                         # side slide along the walkway
        p = Vector((WX + 3.2, WY - 2.4 + 1.4 * e, z + 1.9)); return p, Vector((WX + 0.2, WY + 1.3 + 1.0 * e, z + 0.9)), 26
    make_cam(camfn, A0, A1)

# ------------------------------------------------------------------ air traffic tower
if SHOT == '1c':
    from build import mat as _mat
    bpy.ops.mesh.primitive_plane_add(size=3000, location=(0, 0, -0.01)); g = bpy.context.object; g.data.materials.append(_mat('gnd', (0.3, 0.32, 0.3), rough=0.9)); setm.append(g)
    h, ms = S.load_tower((0, 0, 0), 0, 42); setm += ms; S.look_golden()
    C = S.tower_cab(ms); z = C['floor']; setm.append(bpy.data.objects['CAB_FLOOR'])
    con, btns = PR.make_console(width=1.6); con.location = (-1.6, 1.9, z); con.rotation_euler.z = math.radians(150); PR.blink(btns, A0, A1, seed=4)
    CX, CY = 0.2, 1.6
    # standing beside his swivel chair (still turning slowly - he just got off it), takes a bite of the donut
    ES = float(os.environ.get('EAT_S', '4.3'))
    ct = Actor('controller', [dict(clip='eating_dinner', start=ES, end=ES + NF / FPS + 0.4)], A0, (CX, CY), 35, z)
    ct.solve(); side = 'Left'
    ch = PR.make_swivel_chair(); ch.location = (1.15, 1.05, z)
    for f in range(A0, A1 + 1, 2):
        ch.rotation_euler.z = math.radians(20 + 260 * (1 - (1 - (f - A0) / (A1 - A0)) ** 1.6)); ch.keyframe_insert('rotation_euler', index=2, frame=f)
    others += [o for o in [con, ch] + list(con.children_recursive) + list(ch.children_recursive) if o.type == 'MESH']
    dn = PR.make_donut('DONUT')
    hold(dn, ct.a, side, (0.0, 0.09, -0.02), Matrix.Rotation(math.radians(90), 4, 'X'))
    faces.key(ct.ms, A0, 'smile'); faces.blinks(ct.ms, A0, A1, FPS, base='smile', seed=6)
    chars += ct.ms + ct.ex
    yk, yms = S.load_yak((0, 0, 0), 0, 36); others += yms
    yk['nose_off'] = math.radians(float(os.environ.get('YAK_NOSE', '90')))
    L13.circle_plane(yk, A0 - 4, A1 + 4, (0, 0, 0), float(os.environ.get("YAK_R", "110")), z + float(os.environ.get("YAK_DZ", "-4")), float(os.environ.get("YAK_A", "146")), -6)
    lt = bpy.data.objects.new('CAB', bpy.data.lights.new('CAB', 'AREA')); sc.collection.objects.link(lt)
    lt.data.energy = 150; lt.data.size = 2.0; lt.data.color = (1.0, 0.92, 0.8); lt.location = (0, 0, z + 3.0)
    H = Vector((CX, CY, z + 1.45))
    def camfn(f, uu):
        e = ease(uu)                                         # pull back from him (donut bite) to the cab, the spinning chair + the plane outside
        p = Vector((1.55, 0.25, z + 1.55)).lerp(Vector((2.55, -1.15, z + 1.55)), e)
        return p, H.lerp(Vector((-0.2, 2.4, z + 1.45)), e), 28 - 6 * e
    cam = make_cam(camfn, A0, A1)
    from bpy_extras.object_utils import world_to_camera_view
    for f in (A0, (A0 + A1) // 2, A1):
        sc.frame_set(f); bpy.context.view_layer.update(); print('YAKVIEW', f, tuple(round(x, 2) for x in world_to_camera_view(sc, cam, yk.matrix_world.translation)))

# ------------------------------------------------------------------ street: lights die one by one
if SHOT == '2':
    st, bld = build_street11(); setm += st + bld
    bg, sun_ = S.look_dusk(0.08)
    S.sky_fade(bg, [(A0, 0.08), (A1, 0.045)])
    sun_.data.energy = 0.18; sun_.data.keyframe_insert('energy', frame=A0); sun_.data.energy = 0.06; sun_.data.keyframe_insert('energy', frame=A1)
    X = ROAD_W / 2 + 0.45
    def t_off(y): return 6.85 + (42 - y) / 70.0 * 2.15
    lamps = []
    for i, y in enumerate(range(-24, 44, 9)):
        for sx in (1, -1):
            yy = y + (4.5 if sx < 0 else 0)
            lp, lens, Lg = PR.make_street_lamp('LAMP_%d_%d' % (i, sx)); lp.location = (sx * X, yy, CURB_H); lp.rotation_euler.z = math.radians(-90 if sx > 0 else 90)
            Lg.data.energy = 1500; PR.light_off(lens, [Lg], fr(t_off(yy)) + (i % 2), True, base=25.0, energy=1500.0)
            others += [lp] + [c for c in lp.children_recursive if c.type == 'MESH']; lamps.append(yy)
    print('LAST LAMP OFF', max(fr(t_off(y)) for y in lamps))
    L13.windows_wave(bld, [(fr(6.95), 46.0), (fr(9.15), -30.0)], 'Y', strength=1.4, density=0.6, color=(1.0, 0.6, 0.25))
    def camfn(f, uu):
        e = ease_out(uu)                                     # pulls back ahead of the wave, looking up the street
        return Vector((0.9, -4.0 - 12.0 * e, 2.0 + 0.8 * e)), Vector((0.0, 30.0 - 10 * e, 3.2)), 26
    make_cam(camfn, A0, A1)

# ------------------------------------------------------------------ Manhattan
if SHOT == '3':
    h, ms = S.load_nyc((0, 0, 0), 0, 300); setm += ms
    bg, sun_ = S.look_dusk(0.35); S.water_plane(z=132); sc.view_settings.exposure = -1.6
    S.sky_fade(bg, [(A0, 0.35), (A1, 0.22)])
    L13.windows_wave(ms, [(fr(9.75), -1900.0), (fr(10.9), 1900.0)], 'Y', strength=5.0, density=0.12, mode='city', voronoi_scale=90.0, lit_below=False)
    def camfn(f, uu):
        e = ease(uu)                                         # slow lateral drift along the skyline
        p = Vector((5200, -1100 + 500 * e, 190)); return p, Vector((0, -150 + 450 * e, 330)), 45
    cam = make_cam(camfn, A0, A1); cam.data.clip_end = 30000

# ------------------------------------------------------------------ dark living room: the switch
if SHOT == '4':
    hl, lm = S.load_living_room(); setm += lm
    bg, sun_ = S.look_dusk(0.1); sun_.data.energy = 0.12
    win = bpy.data.objects.new('WINLIGHT', bpy.data.lights.new('WINLIGHT', 'AREA')); sc.collection.objects.link(win)
    win.data.energy = 140; win.data.size = 3.0; win.data.color = (0.55, 0.62, 0.95); win.location = (-2.4, -2.6, 2.0)
    win.rotation_euler = (0, math.radians(-75), 0)
    fill = bpy.data.objects.new('FILL', bpy.data.lights.new('FILL', 'AREA')); sc.collection.objects.link(fill)
    fill.data.energy = 8; fill.data.size = 2.0; fill.data.color = (0.5, 0.55, 0.8); fill.location = (2.5, -2.2, 2.6)
    Z = float(os.environ.get('LRZ', '0.06'))
    # back wall (y = 0.10, faces -Y) left of the sofa: the switch; side table (top 0.65) with the room's own lamp
    SW = Vector((0.05, 0.096, 1.22))
    sw, piv = PR.make_switch('SWITCH'); sw.location = SW
    others += [sw] + [c for c in sw.children_recursive if c.type == 'MESH']
    T_SW = fr(14.1)
    # man 1: right index finger on the toggle, flicking it up and down (once a second)
    m1 = idle('switch_1', (0.02, -0.40), 180, Z, 0.4)
    TIP = float(os.environ.get('TIP', '0.165'))
    W1 = np.array(SW + Vector((-0.035 + 0.021, -(TIP + 0.012) - 0.052 + 0.031, 0.012)))   # +2.1/+3.1 cm: the mesh fingertip sits short of the end bone
    m1T = osc(len(m1.res.M), A0, W1, 0.03, 1.0, start=A0 + 10)
    m1.reach('Right', A0, A1 + 6, m1T, (0.0, 1.0, 0.05), (1.0, 0.0, 0.0), 8)
    m1.solve()
    for f in range(A0, A1 + 1, 6): finger_pose(m1.a, 'Right', f, {'Index': 4, 'Middle': 95, 'Ring': 100, 'Pinky': 100, 'Thumb': float(os.environ.get('THUMB', '65'))})
    finger_pose(m1.a, 'Right', A1, {'Index': 4, 'Middle': 95, 'Ring': 100, 'Pinky': 100, 'Thumb': float(os.environ.get('THUMB', '65'))})
    piv.rotation_mode = 'XYZ'
    for k, f in enumerate(range(A0, A1 + 1)):
        up = m1T[k, 2] - W1[2] > 0.015
        piv.rotation_euler.x = math.radians(-18 if up else 18); piv.keyframe_insert('rotation_euler', index=0, frame=f)
    for fc in piv.animation_data.action.fcurves:
        for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'
    ib = [b.name for b in m1.a.pose.bones if 'Index' in b.name and 'Right' in b.name]
    tipb = m1.a.pose.bones[sorted(ib)[-1]]
    for f in (A0 + 20, T_SW, A1 - 5):
        sc.frame_set(f); bpy.context.view_layer.update(); tp = m1.a.matrix_world @ tipb.tail; tg = SW + Vector((0, -0.017, 0.006))
        print('TIPERR', f, tipb.name, tuple(round(x, 3) for x in (tp - tg)))
    faces.key(m1.ms, A0, 'sad'); faces.blinks(m1.ms, A0, A1, FPS, base='sad', seed=11)
    # man 2: beside him, a magnifier (left hand) held between his eye and the switch
    m2 = idle('switch_2', (-0.63, -0.67), 147, Z, 2.0)        # moved 9 cm away: QA had his arm touching man 1 from f343
    m2.reach('Left', A0, A1 + 6, np.array(SW + Vector((-0.17, -0.30, 0.25))), (0.35, 0.55, 0.75), (0.85, -0.5, 0.0), 8)
    m2.solve()
    mg = PR.make_magnifier('MAGNIFIER')
    hold(mg, m2.a, 'Left', (0.0, 0.07, -0.025), Matrix.Rotation(math.radians(90), 4, 'Y'))
    faces.key(m2.ms, A0, 'neutral'); faces.blinks(m2.ms, A0, A1, FPS, seed=12)
    # man 3: at the side table, pushes a lamp plug into a loaf of bread (cord from the room's table lamp)
    br = PR.make_bread('BREAD'); br.location = (0.28, -1.42, 0.652); others.append(br)
    m3 = idle('switch_3', (0.86, -1.42), -90, Z, 3.0)
    BT = np.array((0.30, -1.42, 0.652 + 0.10 + 0.11))
    m3.reach('Right', A0, A1 + 6, osc(len(m3.res.M), A0, BT, 0.05, 0.9, start=A0 + 6), (-0.35, 0.0, -1.0), (-1.0, 0.0, 0.2), 8)
    m3.solve()
    lamp, plug, cm = PR.make_lamp('LAMP'); lamp.hide_render = True; lamp.hide_viewport = True
    for c in lamp.children_recursive:
        if c is not plug: c.hide_render = True; c.hide_viewport = True
    plug.parent = None
    pp = hold(plug, m3.a, 'Right', (0.0, 0.07, -0.02), Matrix.Rotation(math.radians(0), 4, 'Z'))
    cu = bpy.data.curves.new('CORD', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.004; cu.bevel_resolution = 1
    spl = cu.splines.new('BEZIER'); spl.bezier_points.add(2)
    sc.frame_set(A0); bpy.context.view_layer.update(); pe = plug.matrix_world.translation
    for bp, p in zip(spl.bezier_points, [(0.05, -1.24, 0.656), (0.18, -1.33, 0.658), tuple(pe)]):
        bp.co = p; bp.handle_left_type = bp.handle_right_type = 'AUTO'
    co = bpy.data.objects.new('CORD', cu); sc.collection.objects.link(co); co.data.materials.append(cm)
    hk = co.modifiers.new('hook', 'HOOK'); hk.object = plug; hk.vertex_indices_set([6, 7, 8]); hk.matrix_inverse = plug.matrix_world.inverted()
    others.append(co)
    faces.key(m3.ms, A0, 'neutral'); faces.blinks(m3.ms, A0, A1, FPS, seed=13)
    chars += m1.ms + m1.ex + m2.ms + m2.ex + m3.ms + m3.ex
    set_near([[m1.a.name, m2.a.name, A0, A1]])
    def camfn(f, uu):
        u = min(1.0, (f - A0) / max(1, T_SW - A0)); e = ease(u)    # push-in from the room (all three) to man 1's finger on the switch + man 2's magnifier
        p = Vector((-0.3, -2.8, 1.75)).lerp(Vector((0.95, -0.42, 1.5)), e) + Vector((0, 0, 0.3 * math.sin(math.pi * e))) + Vector((0.015, -0.03, 0)) * max(0, f - T_SW) / 24
        look = Vector((0.15, -0.9, 1.1)).lerp(Vector((-0.04, -0.12, 1.45)), e)
        return p, look, 20 + 2 * e
    if os.environ.get('DBG'):
        from bpy_extras.object_utils import world_to_camera_view
        dg = bpy.context.evaluated_depsgraph_get()
        for f in (A0 + 20, T_SW, A1 - 5):
            sc.frame_set(f); bpy.context.view_layer.update()
            best = None
            for m in m1.ms:
                ev = m.evaluated_get(dg); me = ev.to_mesh()
                for v in me.vertices:
                    w = ev.matrix_world @ v.co
                    if abs(w.x - SW.x) < 0.12 and abs(w.z - SW.z) < 0.12 and (best is None or w.y > best.y): best = w.copy()
                ev.to_mesh_clear()
            print('MESHTIP', f, tuple(round(x, 3) for x in best) if best else None, 'toggle', tuple(round(x, 3) for x in SW + Vector((0, -0.017, 0.006))))
    make_cam(camfn, A0, A1)

# ------------------------------------------------------------------ hilltop sunset
if SHOT == '5':
    T_GONE = fr(18.75)
    w, sk, bgw = L13.nishita([(A0, 3.2), (fr(18.4), 1.0), (fr(19.0), -1.6), (A1, -4.5)], float(os.environ.get('SUN_ROT', '0')), 0.14,
                              [(A0, 0.14), (fr(18.6), 0.13), (fr(19.4), 0.12), (A1, 0.12)], [(fr(18.6), 0.0), (fr(19.6), 1.0)])
    sk.sun_intensity = 0.25
    hill = L13.hill(); setm.append(hill)
    sn = S.sun_light((86, 0, 180), 2.2, (1.0, 0.55, 0.3))
    sn.data.keyframe_insert('energy', frame=fr(18.4)); sn.data.energy = 0.0; sn.data.keyframe_insert('energy', frame=fr(19.0))
    moon = S.sun_light((55, 0, 210), 0.0, (0.55, 0.65, 1.0), 'MOON'); moon.data.keyframe_insert('energy', frame=fr(18.6))
    moon.data.energy = 0.35; moon.data.keyframe_insert('energy', frame=fr(19.6))
    rim = S.sun_light((70, 0, 0), 0.6, (1.0, 0.7, 0.45), 'RIM')
    fill = S.sun_light((75, 0, 0), 0.5, (0.85, 0.6, 0.5), 'FILL')     # warm sky bounce on their backs
    fill.data.keyframe_insert('energy', frame=fr(18.6)); fill.data.energy = 0.25; fill.data.color = (0.5, 0.6, 0.9); fill.data.keyframe_insert('energy', frame=fr(19.6))
    crowd = [('sun_a', (-1.6, 0.4)), ('sun_b', (-0.55, -0.15)), ('sun_reach', (0.5, 0.25)), ('sun_c', (1.6, -0.1)), ('argue_b', (2.6, 0.5))]
    G = fr(18.85)
    acts = []
    for i, (role, xy) in enumerate(crowd):
        z = L13.ground_at(*xy); d = 0.08 * i                 # a beat apart (others react ~0.2 s after)
        lead = (G - A0) / FPS + d
        items = [dict(clip='idle_standing', start=0.4 + i * 0.7, end=0.4 + i * 0.7 + lead), dict(clip='surprised', start=4.38, end=4.95, blend=0.15),
                 dict(clip='idle_standing', start=6.0, end=6.0 + (A1 - G) / FPS + 0.4, blend=0.35)]
        ac = Actor(role, items, A0, xy, 180, z)
        if role == 'sun_reach':
            hip = ac.P()[:, ac.res.T.map['Hips']]
            UP = hip + np.array((0.12, 0.42, 1.18))
            T = osc(len(ac.res.M), A0, UP[0], 0.06, 1.6, start=fr(19.35))
            ac.reach('Right', fr(19.1), A1 + 8, T, (0.0, 0.45, 1.0), (0.0, 1.0, -0.2), 10)
        ac.solve(); acts.append(ac); chars += ac.ms + ac.ex
        faces.key(ac.ms, A0, 'neutral'); faces.key(ac.ms, G + 2 + i, 'shocked'); faces.key(ac.ms, G + 40 + i, 'neutral')
        faces.blinks(ac.ms, A0, G - 2, FPS, seed=20 + i)
        if role == 'sun_reach':
            for f in (fr(19.1), A1): finger_pose(ac.a, 'Right', f, {'Index': 3, 'Middle': 90, 'Ring': 95, 'Pinky': 95, 'Thumb': 30})
    def camfn(f, uu):
        e = ease(uu)                                         # rise from behind the crowd toward the horizon
        return Vector((0.3, -4.4 + 1.2 * e, 8.9 + 0.7 * e)), Vector((0.3, 30.0, 7.7 - 0.5 * e)), 30
    make_cam(camfn, A0, A1)

L13.eevee_glass()
ps1_set(setm)
if os.environ.get('ENGINE', 'CYCLES') == 'CYCLES': L13.finish_cycles(OUT, F0, F1, MODE, [], others, chars, STEP, int(os.environ.get('SAMPLES', '12')))
finish(OUT, F0, F1, MODE, [], others, chars, STEP)
