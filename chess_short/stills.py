"""Checkpoint 1 stills. python stills.py -- room|castle|props"""
import sys; sys.path.insert(0, '/home/user/chess_work')
import bpy, math, random, os
from mathutils import Vector
import lib_c_sets as S, lib_c_people as CP, lib_c_props as PR, lib_c_anim as AN, lib_people as P, mocap

which = sys.argv[-1]
OUT = '/home/user/chess_work/stills/'; os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; coll = sc.collection
AN.render_setup(sc, 'still')
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); coll.objects.link(cam); sc.camera = cam
cam.data.clip_start = 0.01; cam.data.clip_end = 1e5


def shot(loc, tgt, lens, fn, res=(720, 1280), frame=None):
    if frame: sc.frame_set(frame)
    cam.location = loc; cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = lens
    sc.render.resolution_x, sc.render.resolution_y = res; sc.render.filepath = OUT + fn; bpy.ops.render.render(write_still=True)
    print('STILL', fn)


def idle(ch, at, heading, clip='idle_still', start=0.5, floor=0.15, seed=0):
    seq = mocap.Sequence(30); seq.add(clip, start=start, end=start + 3.0)
    res = AN.apply_at(ch, seq, at=at, heading=heading, floor_z=floor)
    CP.blink_track(ch, 1, 90, seed=seed)
    return res


if which == 'room':
    S.world(sc, 0.7, sun_dir=(0.85, 0, 2.6), sun_energy=5); R = S.throne_room(coll); S.room_lights(sc, coll)
    cs = S.chess_set(coll, (0, 6.6, 0.15), 0)
    S.treasure(coll, Vector((2.7, 10.9, 0.687))); S.treasure(coll, Vector((-2.7, 10.9, 0.687)), seed=5)
    for k, (x, y) in enumerate([(3.4, 10.4), (-3.4, 10.4), (3.6, 11.6), (-3.6, 11.6)]):
        S.gltf_prop(coll, f'Vase{k}', S.PH + ('brass_vase_02/brass_vase_02.gltf' if k % 2 else 'brass_pot_01/brass_pot_01.gltf'), (x, y, 0.687), k, 1.6)
    king = CP.make_king(coll)
    seq = mocap.Sequence(30); seq.add('get_up_from_chair', start=0.0, end=0.5, hold=3.0)
    rk = AN.apply_at(king, seq, at=(0, 13.1), heading=0, floor_z=0.687)
    d = AN.seat_on(king['arm'], rk, 20, 1.13, (0, 13.12), back_y=13.37)
    AN.footstool(king['arm'], coll, 20, 0.687, CP.brocade('Cushion', (0.35, 0.02, 0.03), (1, 0.75, 0.3), 60, 0.4))
    CP.blink_track(king, 1, 90, seed=3)
    inv = CP.make_inventor(coll)
    idle(inv, (0.0, 5.85), 180, seed=1)
    sv = [CP.make_servant(coll, i) for i in range(3)]
    for i, (ch, at, hd) in enumerate(zip(sv, [(-1.6, 8.2), (1.7, 8.0), (2.4, 6.2)], [130, 220, 250])):
        idle(ch, at, hd, seed=10 + i)
    sc.frame_set(30)
    shot((0.0, 1.2, 2.1), (0, 9.5, 1.5), 22, 'room_wide.png')
    shot((0.9, 10.0, 1.75), (0, 13.1, 1.5), 40, 'king_throne.png')
    shot((1.2, 4.2, 1.6), (0, 6.2, 1.0), 35, 'inventor_table.png')
    # characters lineup (same models, standing on the hall floor)
    for i, ch in enumerate([inv] + sv):
        AN.top_of(ch['arm']).location.x += 0
    # rice on the empty board
    for o in cs['pieces']: o.hide_render = True
    rnd = random.Random(4)
    for i, n in enumerate([1, 2, 4, 8, 16, 32, 64]):
        PR.grains(coll, f'g{i}', PR.grains_on_square(cs['square'](i), n, rnd=rnd), rnd)
    sq0 = cs['square'](0)
    shot(sq0 + Vector((0.16, -0.30, 0.22)), sq0 + Vector((0.11, 0.03, 0.0)), 50, 'board_rice.png')

if which == 'lineup':
    S.world(sc, 0.7, sun_dir=(0.85, 0, 2.6), sun_energy=5); R = S.throne_room(coll); S.room_lights(sc, coll)
    chars = [CP.make_inventor(coll), CP.make_king(coll)] + [CP.make_servant(coll, i) for i in range(3)]
    for i, ch in enumerate(chars):
        idle(ch, ((i - 2) * 0.95, 2.0), 0, seed=i)
    sc.frame_set(30)
    shot((0, -4.2, 1.2), (0, 2.0, 0.95), 32, 'characters.png', res=(1280, 720))
    shot((-1.9, 0.9, 1.65), (-1.9, 2.0, 1.55), 60, 'inventor_face.png', res=(720, 720))
    shot((-0.95, 0.9, 1.65), (-0.95, 2.0, 1.55), 60, 'king_face.png', res=(720, 720))

if which == 'castle':
    S.world(sc, 0.9, sun_dir=(0.95, 0.0, 2.3), sun_energy=4.5)
    C = S.castle(coll)
    shot((70, -95, 60), (0, 0, 5), 32, 'castle_aerial.png')
    if 'aerial' in sys.argv: sys.exit(0)
    root, bed, gate, bo = PR.dump_truck(coll)
    root.location = (0, 3.5, 0); root.rotation_euler = (0, 0, math.pi)      # backed in, rear toward the centre
    bed.rotation_euler = (math.radians(-45), 0, 0); gate.rotation_euler = (math.radians(30), 0, 0)
    h = PR.heap_mesh('RiceMountain', coll, Vector((0, -2.5, 0.03)), 4.2, 2.2, seed=2)
    PR.scatter_grains_on(h, 20000)
    shot((-9, -9, 2.2), (0, 0, 2.2), 24, 'courtyard_truck.png')

if which == 'props':
    S.world(sc, 0.9, sun_dir=(0.9, 0.0, 2.2), sun_energy=4)
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=30)
    P.new_obj('floor', bm, S.pbr_mat('Marble', 'floor_tiles_02', 0.6, (1.0, 0.96, 0.9), 0.6), coll)
    sp = PR.spoon(coll); sp.location = (-0.42, -0.25, 0.0015); sp.rotation_euler = (0, 0, 0.5)
    PR.heap_mesh('SpoonRice', coll, sp.location + Vector((0, 0, 0.004)), 0.032, 0.02)
    s = PR.sack(coll); s.location = (0.75, 1.1, 0)
    j = PR.glass_jar(coll); j.location = (-0.2, 0.25, 0)
    for k in range(5): PR.note_bundle(coll, f'nb{k}', 10, (-0.2 + random.uniform(-0.02, 0.02), 0.25 + random.uniform(-0.01, 0.01), 0.006 + k * 0.006), random.uniform(-0.5, 0.5))
    PR.note_bundle(coll, 'nbOut', 10, (0.05, -0.05, 0.0), 0.3)
    hg, top, bot, stream = PR.hourglass(coll); hg.location = (0.15, 0.1, 0)
    rnd = random.Random(3)
    for k in range(40):
        r = 0.09 * math.sqrt(rnd.random()); a = rnd.random() * 6.28
        PR.coin(coll, f'c{k}', (-0.25 + r * math.cos(a), -0.2 + r * math.sin(a), 0.0014 + 0.0028 * rnd.randint(0, 3)), (rnd.uniform(-.1, .1), rnd.uniform(-.1, .1), rnd.uniform(0, 6)))
    shot((0.05, -1.75, 0.75), (0.15, 0.4, 0.25), 32, 'props.png', res=(1280, 720))
    for o in list(coll.objects):
        if o.type == 'MESH': o.hide_render = True
    e, amt = PR.earth(coll, 'Earth', 1.0, 0.5); e.location = (0, 0, 0); e.rotation_euler = (0.3, 0, 2.2)
    sun = bpy.data.objects['Sun']; sun.rotation_euler = (math.radians(70), 0, math.radians(-30))
    sc.world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.0
    shot((0, -3.6, 0.3), (0, 0, 0), 50, 'earth_rice.png', res=(720, 720))
