"""Checkpoint 1 stills for the Adar Short. usage: python stills.py OUT_DIR [--samples N] [--only a,b]"""
import os, sys, math, time
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(REPO, 'shorts_common'))
import bpy
from mathutils import Vector, Matrix
import kit, lib
from kit import fwd, left
import adar_sets as st, adar_chars as ac, poses
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
OUT = argv[0] if argv else os.path.join(REPO, 'outputs', 'stills_adar')
SAMPLES = int(argv[argv.index('--samples') + 1]) if '--samples' in argv else 24
ONLY = argv[argv.index('--only') + 1].split(',') if '--only' in argv else None
os.makedirs(OUT, exist_ok=True)
t0 = time.time()
F = 1

def want(*names): return ONLY is None or any(n in ONLY for n in names)

def render(name, eye, tgt, lens, res=(540, 960)):
    s = bpy.context.scene
    cam = s.camera
    cam.location = eye; cam.rotation_euler = lib.look_rot(Vector(eye), Vector(tgt)); cam.data.lens = lens
    s.render.resolution_x, s.render.resolution_y = res
    s.render.filepath = os.path.join(OUT, name + '.png'); bpy.ops.render.render(write_still=True)
    print('STILL', name, round(time.time() - t0, 1), flush=True)

def new_scene():
    s = kit.setup_render(False); s.frame_set(F)
    s.cycles.samples = SAMPLES
    cam = lib.camera('Still', 35); cam.data.clip_end = 2000; s.camera = cam
    return s

# ------------------------------------------------------------ 1. the two boys at 13 (calendar land)
if want('boys', 'babies', 'calendar', 'blocks'):
    s = new_scene()
    st.calendar_land()
    b1 = ac.make_boy(1); b2 = ac.make_boy(2)
    yaw = 0.0                                                   # facing the camera (-y)
    for a, x, yw in ((b1, -0.42, math.radians(8)), (b2, 0.42, math.radians(-8))):
        kit.stand(a, Vector((x, 0, 0)), yw); kit.arms_hang(a, yw, swingL=0.05, swingR=-0.04, curl=0.35)
        a.look(fwd(yw) + Vector((0, 0, 0.02))); a.shape(F, mouthSmile=0.35)
        a.commit(F); a.finalize()
    s.frame_set(F); bpy.context.view_layer.update()
    ac.add_kippah(b1); ac.add_kippah(b2)
    # babies in their bassinets, side by side (behind the boys, out of their shot)
    bs1 = st.Bassinet('bas1', Vector((-0.42, 6.0, 0)), yaw=math.pi / 2, trim=ac.BLUE)
    bs2 = st.Bassinet('bas2', Vector((0.42, 6.0, 0)), yaw=math.pi / 2, trim=ac.ORANGE)
    by1 = ac.make_baby(1); by2 = ac.make_baby(2)
    bs1.lay(by1); bs2.lay(by2)
    # month blocks and the giant pages (further back)
    B = st.month_blocks()
    for k, x in (('SHEVAT', -2.25), ('ADAR1', -0.75), ('ADAR', 0.75), ('NISAN', 2.25)):
        B[k].root.location = (x, 14.0, 0)
    kit.keyed_visibility(B['ADAR'].labels['ADAR'], [(0, 0)]); kit.keyed_visibility(B['ADAR'].labels['ADAR2'], [(1, 10)])
    p1 = st.Page('pg1', 'ADAR I', 30, 3, Vector((-1.75, 22.0, 0)), st.GOLD, (0.25, 0.12, 0.0))
    p2 = st.Page('pg2', 'ADAR II', 29, 5, Vector((1.75, 22.0, 0)), (0.98, 0.98, 0.98), (0.08, 0.1, 0.25))
    p1.mark(21, st.BLUE_MARK, F, 'BOY 1'); p2.mark(2, st.ORANGE_MARK, F, 'BOY 2')
    pm = st.Page('pgm', 'ADAR', 29, 3, Vector((0.0, 30.0, 0)), (0.14, 0.38, 0.5), (1, 1, 1))
    pm.mark(2, st.ORANGE_MARK, F, 'BOY 2'); pm.mark(21, st.BLUE_MARK, F, 'BOY 1')
    s.frame_set(F)
    print('BUILD', round(time.time() - t0, 1), flush=True)
    if want('boys'):
        render('a1_boys_at_13_full', (0, -3.6, 1.05), (0, 0, 0.88), 34)
        render('a2_boys_at_13_faces', (0, -1.6, 1.52), (0, 0, 1.47), 55, res=(960, 540))
        for k, a in (('1', b1), ('2', b2)):
            hp = a.root.matrix_world @ a.P('head') + Vector((0, 0, 0.07))
            render(f'a5_boy{k}_portrait', hp + Vector((0.12, -0.62, 0.02)), hp + Vector((0, 0, -0.02)), 60, res=(540, 540))
        if ONLY and 'dbg' in ONLY:
            for k, a in (('1', b1), ('2', b2)):
                hp = a.root.matrix_world @ a.P('head') + Vector((0, 0, 0.08))
                render(f'd{k}_head_top', hp + Vector((0.25, -0.45, 0.45)), hp, 60, res=(540, 540))
                render(f'd{k}_head_back', hp + Vector((-0.3, 0.55, 0.3)), hp, 60, res=(540, 540))
    if want('babies'):
        render('a3_babies', (0, 4.95, 1.25), (0, 6.0, 0.62), 40, res=(960, 540))
        for k, by in (('1', by1), ('2', by2)):
            hp = by.head_world()
            render(f'a4_baby{k}_face', hp + Vector((0.0, -0.3, 0.4)), hp + Vector((0, -0.03, 0)), 55, res=(540, 540))
    if want('blocks'):
        render('b1_month_blocks', (0.0, 8.6, 1.4), (0, 14.0, 0.9), 30)
    if want('calendar'):
        render('b2a_calendar_adar1', (-1.75, 16.9, 1.85), (-1.75, 22.0, 1.75), 30)
        render('b2b_calendar_adar2', (1.75, 16.9, 1.85), (1.75, 22.0, 1.75), 30)
        render('b3_calendar_merged', (0.6, 25.2, 1.8), (0, 30.0, 1.7), 30)

# ------------------------------------------------------------ 2. the shul
if want('shul'):
    s = new_scene()
    lib.world_color((0.9, 0.85, 0.75), 0.4)
    sh = st.shul()
    b1 = ac.make_boy(1); b2 = ac.make_boy(2)
    yaw = math.pi                                     # facing the aron (+y)
    bim = sh['bimah']
    # Boy 2 on the bimah, behind the reading table? -> in front of it, facing the aron, turned a little to the camera
    y2 = math.radians(-12)
    kit.stand(b2, Vector((bim.x - 0.1, bim.y - 0.35, bim.z)), y2); kit.arms_hang(b2, y2, curl=0.35)
    b2.commit(F - 1)                                  # reference pose (arms down) for fitting the tallit
    kit.stand(b2, Vector((bim.x - 0.1, bim.y - 0.35, bim.z)), y2)
    book_rot = (Matrix.Rotation(y2, 3, 'Z') @ Matrix.Rotation(math.radians(-55), 3, 'X'))
    b2.sync(F)
    # book in front of the chest
    F2, L2 = fwd(y2), left(y2)
    root, objs, (W, H, T) = st.siddur('siddur')
    bc = b2.root.matrix_world @ (b2.P('chest') + F2 * 0.32 + Vector((0, 0, -0.1)))
    root.location = bc; root.rotation_euler = book_rot.to_euler()
    bpy.context.view_layer.update()
    # convert to character space for the pose engine
    Ri = b2.root.matrix_world.inverted()
    poses.hold_book(b2, y2, Ri @ bc, Ri.to_3x3() @ book_rot, W)
    b2.look((F2 + Vector((0, 0, -0.45))).normalized()); b2.shape(F, mouthSmile=0.4)
    b2.commit(F); b2.finalize()
    # Boy 1 seated on the front bench (left side), facing the bimah
    seat = [p for sd, r, p in sh['seats'] if sd == -1 and r == 0][0]
    poses.sit(b1, seat + Vector((0.6, 0, 0)), math.radians(170))
    b1.look(fwd(math.radians(170)) + Vector((0.2, 0, 0.1))); b1.commit(F); b1.finalize()
    s.frame_set(F - 1); bpy.context.view_layer.update()
    st.tallit(b2, 'tallit')
    s.frame_set(F); bpy.context.view_layer.update()
    ac.add_kippah(b1); ac.add_kippah(b2)
    print('BUILD', round(time.time() - t0, 1), flush=True)
    render('c1_shul', (2.6, -5.6, 2.3), (0, 1.5, 1.1), 22)
    tg = (bim.x - 0.1, bim.y - 0.35, bim.z + 1.1)
    render('c3_book', (0.35, -0.4, 1.7), tg, 45)
    if ONLY and 'dbg' in ONLY:
        render('c4_side', (1.4, 0.75, 1.6), tg, 45); render('c5_back', (-0.2, 2.4, 1.8), tg, 45); render('c6_pov', (-0.05, 0.85, 2.1), (bim.x - 0.15, 0.45, 1.4), 45)
    render('c2_shul_bimah', (0.9, -1.5, 1.75), (bim.x - 0.1, bim.y - 0.35, bim.z + 1.15), 40)
print('TOTAL', round(time.time() - t0, 1), flush=True)
