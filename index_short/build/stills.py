"""Checkpoint 1: stills of characters, horses, set and key props."""
import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, lib, numpy as np
OUT = sys.argv[-1]; os.makedirs(OUT, exist_ok=True)
ONLY = os.environ.get('ONLY', '')
RES = (720, 1280)


def render(name, samples=48):
    bpy.context.scene.cycles.samples = samples
    bpy.context.scene.render.filepath = os.path.join(OUT, name + '.png')
    bpy.ops.render.render(write_still=True)


def base(engine='CYCLES', res=RES):
    lib.clear(); lib.sky(); lib.setup_render(engine, res, 48)
    return lib.camera()


# 1. face portrait of the smart guy (for the gold tags) + characters lineup
if not ONLY or 'chars' in ONLY:
    cam = base()
    lib.racetrack(); stand = lib.grandstand()
    y = stand['apron_y']; z = stand['apron_z']
    sg = lib.smart_guy(at=(0, y, z), heading=180)
    lib.pose_idle(sg, 0.5, heading=180)
    dudes = []
    for i, x in enumerate((-2.6, -1.3, 1.3, 2.6)):
        d = lib.rich_dude(i, at=(x, y - 0.3 * abs(x), z), heading=180)
        lib.pose_idle(d, 1.0 + i * 3.0, heading=180)
        dudes.append(d)
    bpy.context.scene.frame_set(1)
    lib.top_hat(dudes[1]); lib.cigar(dudes[0])
    for k, d in enumerate(dudes):
        t = lib.ticket(f'Ticket{k}', f'WIN #{(3, 7, 12, 5)[k]}')
        lib.in_hand(d, t, 'Right', frame=1)
    b = lib.binoculars('Bino'); lib.in_hand(dudes[2], b, 'Left', frame=1, along=0.02)
    # portrait for the tag
    hd = sg['arm'].matrix_world @ sg['arm'].pose.bones[lib.bone_name(sg['arm'], 'Head')].head
    bpy.context.scene.render.resolution_x = bpy.context.scene.render.resolution_y = 512
    lib.look(cam, (hd.x - 0.05, hd.y + 0.8, hd.z + 0.08), (hd.x, hd.y, hd.z + 0.07), 75)
    render('face_portrait', 32)
    bpy.context.scene.render.resolution_x, bpy.context.scene.render.resolution_y = RES
    lib.look(cam, (0, y + 7.5, 1.35), (0, y - 0.3, 1.0), 30)
    render('01_characters')
    lib.look(cam, (0.0, y + 2.4, 1.6), (0, y, 1.25), 45)
    render('01b_smart_guy')
    lib.look(cam, (-1.9, y + 2.8, 1.5), (-1.9, y - 0.5, 1.3), 40)
    render('01c_rich_dudes_close')
    for ch in [sg] + dudes:
        r = lib.mocap.check(ch['arm'], ch['res'], every=5)
    bpy.context.scene.frame_set(1)
    hp = lib.part_points(dudes[1], ['Head'])
    print('HAT GAP cm', round((bpy.data.objects['RichB_brim'].matrix_world.translation.z - 0.006 - hp[np.linalg.norm(hp[:, :2] - np.array(bpy.data.objects['RichB_hat'].matrix_world.translation[:2]), axis=1) < 0.09][:, 2].max()) * 100, 1))

# 2. horses: 5 coats standing + galloping horse with jockey
if not ONLY or 'horses' in ONLY:
    cam = base()
    lib.racetrack()
    coats = list(lib.COATS)
    for i, cn in enumerate(coats):
        h = lib.import_horse(f'H{i}', cn)
        h['root'].location = (-6 + i * 3.0, 4, 0)
        h['root'].rotation_euler = (0, 0, math.radians(90))
        h['arm'].animation_data.action = bpy.data.actions.get('Take 001_Skeleton')
    bpy.context.scene.frame_set(int(150 * 30 / 24))
    hg = lib.import_horse('HG', 'chestnut')
    lib.setup_gallop(hg, 0.3, None, (1, 120))
    j = lib.rider(hg, (0.05, 0.25, 0.75), 'JockeyA', frame=1)
    lib.helmet(j, (0.05, 0.25, 0.75))
    hg['root'].location = (0, -1.5, 0)
    bpy.context.scene.frame_set(1)
    lib.look(cam, (0, -14, 3.0), (0, 1.5, 1.2), 30)
    render('02_horses')
    lib.look(cam, (4.0, -4.5, 2.0), (0, -1.5, 1.4), 40)
    render('02b_jockey_close')

# 3. set wide + 4. betting window
if not ONLY or 'set' in ONLY:
    cam = base()
    lib.racetrack(); lib.grandstand(); lib.finish_line(60)
    lib.scoreboard((10, 2 * lib.TRACK['radius'] + 40, 0))
    lib.starting_gate(-115)
    booth = lib.betting_window((-50, -30.4, 0.0))
    lib.look(cam, (-60, -160, 95), (0, 30, 0), 26)
    render('03_set_wide', 32)
    lib.look(cam, (-100, -22, 4.0), (-115, 0, 1.8), 30)
    render('03b_starting_gate', 32)
    lib.look(cam, (12, -24, 3.2), (10, 190, 22), 30)
    render('03c_scoreboard', 32)
    lib.look(cam, (-48.6, -24.8, 1.75), (-50, -30.4, 1.7), 32)
    render('04_betting_window', 32)

# 5. props
if not ONLY or 'props' in ONLY:
    cam = base()
    lib.box('Ground', (60, 60, 0.02), (0, 0, -0.01), lib.mat('Paving', (0.72, 0.70, 0.66), 0.8))
    lib.box('Backdrop', (6, 0.1, 4), (0, 1.2, 2), lib.mat('BoothGreen', (0.04, 0.22, 0.12), 0.45))
    lib.box('Table', (1.4, 0.8, 0.04), (0, 0, 0.9), lib.mat('Felt', (0.02, 0.16, 0.07), 0.9))
    lib.box('TableBase', (1.2, 0.6, 0.88), (0, 0, 0.44), lib.mat('BoothGreen', (0.04, 0.22, 0.12), 0.45))
    t = lib.ticket('T1', 'WIN #7', scale=2.2); t.location = (-0.36, -0.12, 0.921); t.rotation_euler = (0, 0, 0.25)
    st = lib.ticket_stack('Stack', 80); st.location = (-0.12, 0.08, 0.92 + 0.048 + 0.001); st.scale = (1.8, 1.8, 1)
    tag = lib.gold_tag('Tag', os.path.join(OUT, 'face_portrait.png'))
    tag.location = (0.17, -0.12, 0.925); tag.rotation_euler = (math.radians(-90), 0, 0.2)
    tag2 = lib.gold_tag('Tag2', os.path.join(OUT, 'face_portrait.png')); tag2.location = (0.30, -0.02, 1.012); tag2.rotation_euler = (math.radians(-10), 0, 0)
    lib.box('TagStand', (0.05, 0.03, 0.005), (0.30, -0.015, 0.9225), lib.gold_mat())
    f = lib.gold_folder('Folder'); f.location = (0.45, 0.05, 0.937); f.rotation_euler = (0, 0, -0.2)
    lib.look(cam, (-0.05, -1.0, 1.75), (-0.02, -0.02, 0.93), 34)
    bpy.context.scene.render.resolution_x, bpy.context.scene.render.resolution_y = 720, 900
    render('05_props')
    bpy.context.scene.render.resolution_x, bpy.context.scene.render.resolution_y = RES
    for o in list(bpy.data.objects):
        if o.type == 'MESH': bpy.data.objects.remove(o)
    lib.racetrack()
    h = lib.import_horse('HC', 'gray'); lib.setup_gallop(h, 0.0, None, (1, 60))
    lib.company_cloth(h, 'TECH CO', (0.05, 0.22, 0.60), 'HC')
    j = lib.rider(h, (0.9, 0.75, 0.1), 'JockeyB', frame=1); lib.helmet(j, (0.9, 0.75, 0.1))
    pie = lib.pie_chart('Pie', 40, 1.1)
    for p in pie:
        p.location = (-0.5, 3.5, 3.6); p.rotation_euler = (0, math.radians(-75), 0)
    bpy.context.scene.frame_set(1)
    lib.look(cam, (5.2, 0.6, 1.9), (0, 0.9, 2.2), 32)
    render('05b_company_horse_pie')
