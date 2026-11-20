"""Scene E (15.9 - 21.6 s):
E1 square ten: a servant's hand brings a level spoon of rice beside square 10 on "spoonful";
E2 square twenty: the pile on square 20; on "big sack" two servants drag a huge sack (both hands, leaning back);
E3 square thirty: a dump truck reverses into the palace courtyard and tips a mountain of rice ("whole truck")."""
from lib_c_scene import *
import lib_anim as LA, numpy as np

quality, only = args()
F, wn = SH.F, SH.wn
part = [a for a in sys.argv if a in ('E12', 'E3')]
part = part[0] if part else 'E12'
Z = Vector((0, 0, 1))

if part == 'E12':
    f0, f1 = SH.SHOTS['E1'][0], SH.SHOTS['E2'][1]
    sc, coll = new_scene(quality, f0 - 10, f1)
    R, cs = room(sc, coll, treasure=False, pieces=False)
    sq = cs['square']
    # rice already on the first squares (doubling), small heaps from square 8 on
    for i in range(0, 7):
        PR.grains(coll, f'G{i}', PR.grains_on_square(sq(i), 2 ** i, rnd=random.Random(100 + i)), random.Random(i))
    for i in range(7, 21):
        n = 2 ** i; r = min(0.029, 0.010 + 0.0025 * (i - 7)); h = min(0.11, 0.004 * (1.32 ** (i - 7)))
        if i >= 19: r = 0.03; h = 0.012 * (i - 17) ** 1.4
        heap = PR.heap_mesh(f'H{i}', coll, sq(i), r if i < 19 else 0.03 + 0.05 * (i - 18), h, seg=48, rings=16, seed=i)
        PR.scatter_grains_on(heap, int(min(1500, 60 + 30 * (i - 7) ** 2)), seed=i)
    # ---------------------------------------------------------- E1: the spoon
    s10 = sq(9); T_SPOON = F(wn('spoonful', 17.24))
    sv = CP.make_servant(coll, 1); arm = sv['arm']
    seq = mocap.Sequence(30); seq.add('idle_still', start=1.0, end=5.0)
    AN.apply_at(sv, seq, at=(0.62, 6.35), heading=-90, floor_z=0.15, start_frame=f0 - 10)       # standing at the +x side, facing -x
    clear_of(sv, cs['table_meshes'], list(range(f0 - 10, f1, 4))); ground_fix(sv, f0 - 10, f1)
    sp = PR.spoon(coll); sp.rotation_euler = (0, 0, math.pi)      # handle toward the servant (+x)
    PR.heap_mesh('SpoonRice', coll, Vector((0, 0, 0.004)), 0.031, 0.017, seg=32, rings=10).parent = sp
    rest = s10 + Vector((0.075, -0.055, 0.055))            # beside square 10, level, bowl hovering over the board
    start = rest + Vector((0.32, -0.05, 0.12))
    for f in range(f0 - 10, f1 + 1):
        k = min(1.0, max(0.0, (f - (T_SPOON - 14)) / 14.0)); k = 1 - (1 - k) ** 3
        sp.location = start.lerp(rest, k) + Z * (0.004 * math.sin(f * 0.2) * (1 - k * 0.7))
        sp.keyframe_insert('location', frame=f)
    sp.hide_render = True; sp.keyframe_insert('hide_render', frame=f0 - 10)
    sp.hide_render = False; sp.keyframe_insert('hide_render', frame=T_SPOON - 15)
    for ch_ in sp.children:
        ch_.hide_render = True; ch_.keyframe_insert('hide_render', frame=f0 - 10); ch_.hide_render = False; ch_.keyframe_insert('hide_render', frame=T_SPOON - 15)
    HANDLE = Vector((-0.16, 0.0, 0.022))                  # grip point on the handle (spoon local)

    def grip_spoon(f):
        g = sp.matrix_world @ HANDLE
        ax = (sp.matrix_world.to_3x3() @ Vector((1, 0, 0))).normalized()
        L, Fw = P.body_frame(arm)
        P.grip_bar(arm, 'Right', g, ax, -Z * 0.3 + Fw * 0.2, Fw * 0.2 - Z, P.wpos(arm, C.pb(arm, 'RightArm')) - L * 0.4 - Z * 0.3,
                   SGN['Right'], amount=0.9, iters=5, fixed_roll=GR.get('roll'), out=GR)
    GR = {}
    AN.overlay(arm, list(range(T_SPOON - 26, SH.SHOTS['E1'][1] + 1)), AN.ease_window(T_SPOON - 15, SH.SHOTS['E1'][1], 4), grip_spoon,
               [b for b in AN.ARM_BONES if b.startswith('Right')] + [b for b in AN.FINGERS if b.startswith('Right')])
    CP.blink_track(sv, f0 - 10, f1, seed=40)
    # ---------------------------------------------------------- E2: two servants drag the big sack toward the table
    sa = CP.make_servant(coll, 0); scc = CP.make_servant(coll, 2)
    T_SACK = F(wn('sack', 19.12))
    dr = []
    for ch_, x in ((sa, -0.42), (scc, 0.42)):
        s_ = mocap.Sequence(30); s_.add('drag_heavy', start=3.4, end=5.6)
        r_ = AN.apply_at(ch_, s_, at=(0, 0), heading=0, floor_z=0.15, start_frame=SH.SHOTS['E2'][0] - 4)
        dr.append((ch_, r_, x))
    # measure the clip's travel and facing, then place both so they back up toward the table (+y), side by side
    ch0, r0, _ = dr[0]
    fa, fb = SH.SHOTS['E2'][0], SH.SHOTS['E2'][1]
    def hips_xy(ch_, f):
        bpy.context.scene.frame_set(f); return P.wpos(ch_['arm'], C.pb(ch_['arm'], 'Hips'))
    p_a, p_b = hips_xy(ch0, fa), hips_xy(ch0, fb)
    move = (p_b - p_a); move.z = 0
    ang = math.atan2(move.cross(Vector((0, 1, 0))).z, move.dot(Vector((0, 1, 0))))        # travel -> +y
    for ch_, r_, x in dr:
        top = AN.top_of(ch_['arm'])
        top.matrix_world = Matrix.Rotation(ang, 4, 'Z') @ top.matrix_world
        bpy.context.view_layer.update()
        pa = hips_xy(ch_, fa)
        top.location += Vector((x - pa.x, 4.0 - pa.y, 0)); bpy.context.view_layer.update()
        ground_fix(ch_, fa - 4, fb)
    # sack: its upper body follows the hands, bottom slides on the floor behind
    sack = PR.sack(coll); sack.rotation_mode = 'XYZ'
    for f in range(fa - 4, fb + 1):
        sc.frame_set(f)
        hands = [P.palm_center(ch_['arm'], s)[0] for ch_, _, _ in dr for s in ('Left', 'Right')]
        top_c = sum(hands, Vector()) / 4
        L_ = (dr[1][0]['arm'].matrix_world.translation - dr[0][0]['arm'].matrix_world.translation)
        Fw_ = Vector((0, -1, 0))                         # sack lies toward -y (away from the servants' backs)
        tilt = math.radians(48)
        hgt = 0.95 * 0.80
        base = Vector((top_c.x, top_c.y - math.sin(tilt) * hgt - 0.30, 0.15))
        sack.location = base; sack.rotation_euler = (-tilt, 0, 0)
        sack.keyframe_insert('location', frame=f); sack.keyframe_insert('rotation_euler', frame=f)
    for ch_, r_, x in dr:
        a_ = ch_['arm']
        def fist_both(f, a_=a_):
            for s in ('Left', 'Right'): P.fist(a_, s, 0.85, SGN[s])
        AN.overlay(a_, list(range(fa - 4, fb + 1)), lambda f: 1.0, fist_both, AN.FINGERS)
        CP.blink_track(ch_, fa - 4, fb, seed=50)
    # ---------------------------------------------------------- camera
    cam = LA.Cam(sc); cam.cam.data.clip_start = 0.005
    cam.cam.data.dof.use_dof = True; cam.cam.data.dof.aperture_fstop = 4.0
    dof = bpy.data.objects.new('Dof', None); coll.objects.link(dof); cam.cam.data.dof.focus_object = dof
    a, b = SH.SHOTS['E1']
    cam.key(a, s10 + Vector((0.05, -0.42, 0.22)), s10 + Vector((0.03, 0.0, 0.01)), 45)
    cam.key(b - 1, s10 + Vector((0.12, -0.30, 0.15)), s10 + Vector((0.05, -0.02, 0.02)), 50)
    cam.cut(b - 1)
    s20 = sq(19)
    a, b = SH.SHOTS['E2']
    sc.frame_set(T_SACK); tc = sack.matrix_world @ Vector((0, 0, 0.5))
    cam.key(a, s20 + Vector((-0.10, -0.35, 0.25)), s20 + Vector((0, 0, 0.03)), 40)
    cam.key(T_SACK - 10, s20 + Vector((-0.12, -0.42, 0.33)), s20 + Vector((0, 0, 0.04)), 40)
    cam.key(T_SACK - 2, Vector((1.6, 2.6, 1.3)), tc, 26)       # whip down to the sack being dragged
    cam.key(b - 1, Vector((1.7, 3.3, 1.15)), tc + Vector((0, 0.3, 0)), 26)
    cam.finish()
    for f, p in [(SH.SHOTS['E1'][0], s10), (SH.SHOTS['E2'][0] - 1, s10), (SH.SHOTS['E2'][0], s20), (T_SACK - 10, s20), (T_SACK - 2, tc), (fb, tc)]:
        dof.location = p; dof.keyframe_insert('location', frame=f)
    LA.set_interp(dof, {SH.SHOTS['E2'][0] - 1}, 'CONSTANT')
    render_shots(sc, ['E1', 'E2'], quality, only)

else:
    # ---------------------------------------------------------- E3: dump truck in the courtyard
    f0, f1 = SH.SHOTS['E3']
    sc, coll = new_scene(quality, f0 - 5, f1)
    S.world(sc, 0.9, sun_dir=(0.95, 0.0, 2.3), sun_energy=4.5); Cs = S.castle(coll)
    root, bed, gate, bo = PR.dump_truck(coll)
    T_TRUCK = F(wn('truck', 20.96))
    # reverses in from an arch on the -y side (truck faces -y, rear toward +y ... we rotate so the rear points to the centre)
    root.rotation_euler = (0, 0, math.pi)              # cab toward +y? (rear toward -y) -> rotate so rear faces the centre
    p_out = Vector((0, -7.6, 0)); p_in = Vector((0, -2.2, 0))
    root.rotation_euler = (0, 0, 0)                    # cab at -y, rear (+y) faces the courtyard centre
    ARR = T_TRUCK - 4
    for f in range(f0 - 5, f1 + 1):
        k = min(1.0, max(0.0, (f - (f0 + 6)) / (ARR - (f0 + 6)))); k = 1 - (1 - k) ** 2.2
        root.location = p_out.lerp(p_in, k); root.keyframe_insert('location', frame=f)
    TIP0 = ARR - 2
    for f in range(TIP0, f1 + 1):
        k = min(1.0, (f - TIP0) / 14.0); k = k * k * (3 - 2 * k)
        bed.rotation_euler = (math.radians(-48 * k), 0, 0); bed.keyframe_insert('rotation_euler', frame=f)
        gate.rotation_euler = (math.radians(35 * min(1, k * 2)), 0, 0); gate.keyframe_insert('rotation_euler', frame=f)
    bed.rotation_euler = (0, 0, 0); bed.keyframe_insert('rotation_euler', frame=TIP0 - 1)
    gate.rotation_euler = (0, 0, 0); gate.keyframe_insert('rotation_euler', frame=TIP0 - 1)
    # rice: load in the bed (heap mesh parented), pouring stream and a growing mountain behind the truck
    load = PR.heap_mesh('Load', coll, Vector((0, 0, 0)), 1.2, 0.9, seg=48, rings=16, seed=3); load.parent = bo
    load.location = (0, -2.7, 0.1); load.scale = (1.0, 2.1, 1.0)
    mount = PR.heap_mesh('RiceMount', coll, Vector((0, 0, 0.03)), 4.5, 2.4, seed=5)
    PR.scatter_grains_on(mount, 30000, seed=5)
    stream = PR.heap_mesh('Stream', coll, Vector((0, 0, 0)), 0.9, 2.6, seg=32, rings=10, seed=9)
    for f in range(f0 - 5, f1 + 1):
        k = max(0.0, min(1.0, (f - (TIP0 + 6)) / max(1, f1 - 4 - (TIP0 + 6)))) ** 0.8
        sc.frame_set(f)
        rear = root.matrix_world @ Vector((0, 2.3, 0))
        mount.location = Vector((rear.x, rear.y + 3.0 * (0.4 + 0.6 * k), 0)); mount.scale = (0.25 + 0.75 * k, 0.25 + 0.75 * k, max(0.001, k))
        mount.keyframe_insert('location', frame=f); mount.keyframe_insert('scale', frame=f)
        load.scale = (1.0, 2.1, max(0.05, 1 - k)); load.keyframe_insert('scale', frame=f)
        on = 1.0 if f >= TIP0 + 6 else 0.0
        stream.location = Vector((rear.x, rear.y + 0.8, 0)); stream.rotation_euler = (0, 0, 0)
        stream.scale = (0.45 * on + 1e-3, 0.45 * on + 1e-3, 1.0 * on + 1e-3)
        stream.keyframe_insert('location', frame=f); stream.keyframe_insert('scale', frame=f)
    cam = LA.Cam(sc)
    cam.key(f0, Vector((-5.5, 6.5, 2.0)), Vector((4.0, 1.0, 1.2)), 24)               # the empty courtyard (truck out of frame)
    cam.key(T_TRUCK - 12, Vector((-5.8, 6.6, 2.4)), Vector((2.5, -0.5, 1.4)), 24)     # swings toward the entrance as it backs in
    cam.key(T_TRUCK, Vector((-6.5, 6.8, 3.0)), Vector((0, -2.5, 1.6)), 22)
    cam.key(f1 - 1, Vector((-8.0, 7.5, 4.6)), Vector((0, -1.0, 1.4)), 22)
    cam.finish()
    render_shots(sc, ['E3'], quality, only)
