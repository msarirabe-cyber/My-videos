"""Test stills of effects.py.
usage: python test_effects.py -- <part> <out_dir> [res_x res_y samples]
  part = eyes    : Yvonne close-up, hearts in her eyes (after the pop) + clearance check against her face
         dream   : the dream picture (Yvonne and Bokito staring at each other, hearts in her eyes, hearts floating
                   between them) -> saved as bokito_video/album_photos/../dream/dream_staring.png too
         bubble  : Yvonne with the dream bubble over her head (uses the dream picture)
         splash  : a water surface, the splash at 3 moments"""
import bpy, sys, os, math, time
from mathutils import Vector
REPO = '/home/user/My-videos/'
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), REPO + 'bokito_video/scripts', REPO + 'gorilla_burp_short/scripts']
args = sys.argv[sys.argv.index('--') + 1:]
PART, OUT = args[0], args[1]
RX, RY, SPP = (int(args[2]), int(args[3]), int(args[4])) if len(args) >= 5 else (1920, 1080, 32)
DREAM = '/mnt/project-files/bokito_video/dream/dream_staring.png'
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
import effects


def render(path, f):
    sc.frame_set(f); sc.render.filepath = path; t0 = time.time()
    bpy.ops.render.render(write_still=True); print('WROTE', path, round(time.time() - t0, 1), 's', flush=True)


def basic_look(world=(0.5, 0.55, 0.6), strength=0.6):
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP; sc.cycles.use_denoising = not os.environ.get('NODENOISE')
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.render.resolution_x, sc.render.resolution_y = RX, RY; sc.render.use_motion_blur = False
    if world:
        w = bpy.data.worlds.new('w'); w.use_nodes = True; sc.world = w
        w.node_tree.nodes['Background'].inputs[0].default_value = (*world, 1); w.node_tree.nodes['Background'].inputs[1].default_value = strength


def area(name, loc, tgt, energy, size, col=(1, 1, 1)):
    d = bpy.data.lights.new(name, 'AREA'); d.energy = energy; d.size = size; d.color = col
    o = bpy.data.objects.new(name, d); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(tgt) - o.location).to_track_quat('-Z', 'Y').to_euler(); return o


def camera(loc, tgt, lens):
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.lens = lens; cam.data.clip_start = 0.01; cam.location = loc
    cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return cam


def yvonne_with_face(expr='loving_stare'):
    import bk_cast
    Y = bk_cast.yvonne(); bk_cast.ak_face(Y['ms'], bk_cast.EXPR[expr], frame=1); return Y


if PART == 'eyes':
    basic_look((0.45, 0.5, 0.55), 0.5)
    Y = yvonne_with_face()
    arm, body = Y['arm'], Y['ms'][0]
    eyes = effects.rb_eyes(arm, body)
    hs = effects.heart_eyes(eyes, 5, None, body=body, rig=arm, bone='Head', size_k=1.1)
    fc = (eyes[0][0] + eyes[1][0]) / 2
    area('key', fc + Vector((-0.6, -0.9, 0.35)), fc, 60, 0.8, (1, 0.95, 0.9)); area('fill', fc + Vector((0.7, -0.8, 0.0)), fc, 25, 1.0)
    area('rim', fc + Vector((0.3, 0.8, 0.5)), fc, 40, 0.6)
    gap, inside = effects.check_clear(hs, body, [5, 9, 13, 20, 40], forward=eyes[0][1])
    print('CLEAR min gap %.4f m, inside: %s' % (gap, inside), flush=True)
    camera(fc + Vector((0.16, -0.42, 0.02)), fc + Vector((0, 0, -0.03)), 85)
    render(f'{OUT}/set_effects_1_heart_eyes_popping.png', 9)
    render(f'{OUT}/set_effects_2_heart_eyes.png', 22)

elif PART == 'dream':
    import bz_set, bk_cast
    if os.environ.get('NOSET'):
        bz_set.h = lambda x, y: 0.0; basic_look()
    else:
        S = bz_set.build_set(dense_grass=False)
    sc.render.resolution_x, sc.render.resolution_y = RX, RY; sc.cycles.samples = SPP
    sc.view_settings.look = 'AgX - Medium High Contrast'
    Y = yvonne_with_face('loving_stare'); arm, body = Y['arm'], Y['ms'][0]
    P0 = Vector((-2.6, 3.0, 0)); arm.location = arm.location + P0 + Vector((0, 0, bz_set.h(P0.x, P0.y)))   # the rig's origin is at the hips
    arm.rotation_euler[2] += math.radians(90)              # faces +X (toward the gorilla)
    G = bk_cast.gorilla(1.0); ga = G['arm']
    for im in bpy.data.images:
        if im.name.startswith('Image_0'): im.colorspace_settings.name = 'sRGB'
    P1 = Vector((-0.95, 3.0, 0)); ga.location = P1 + Vector((0, 0, bz_set.h(P1.x, P1.y)))
    ga.rotation_euler[2] += math.radians(-90)              # faces -X (toward Yvonne)
    bpy.context.view_layer.update()
    eyes = effects.rb_eyes(arm, body)
    effects.heart_eyes(eyes, 1, None, body=body, rig=arm, bone='Head', size_k=1.3)
    fy = (eyes[0][0] + eyes[1][0]) / 2
    gface = P1 + Vector((-0.45, 0, 1.55))
    hs = effects.heart_stream(fy + Vector((0.12, 0, 0)), gface, 1, 60, n=6, size=0.06)
    mid = (fy + gface) / 2
    print('POS yvonne eyes', fy, 'gorilla face', gface, 'arm', arm.location, 'g', ga.location, flush=True)
    camera(mid + Vector((0.3, -3.0, -0.1)), mid + Vector((0.3, 0, -0.3)), 40)
    os.makedirs(os.path.dirname(DREAM), exist_ok=True)
    render(DREAM, 40)
    render(f'{OUT}/set_effects_3_dream_picture_staring.png', 40)

elif PART == 'bubble':
    basic_look((0.42, 0.5, 0.6), 0.8)
    Y = yvonne_with_face('dreamy_smile'); arm, body = Y['arm'], Y['ms'][0]
    head = arm.matrix_world @ arm.data.bones['Head'].head_local
    area('key', head + Vector((-1.0, -1.4, 0.6)), head, 140, 1.2, (1, 0.96, 0.9)); area('rim', head + Vector((0.5, 1.2, 0.8)), head, 80, 0.8)
    cam = camera(head + Vector((-0.2, -1.9, 0.25)), head + Vector((0.22, 0, 0.3)), 45)
    parts = effects.dream_bubble(DREAM, head + Vector((0.5, -0.05, 0.5)), 0.28, 10, 60, cam, tail_to=head + Vector((0.13, -0.05, 0.17)))
    render(f'{OUT}/set_effects_4_dream_bubble_growing.png', 12)
    render(f'{OUT}/set_effects_5_dream_bubble.png', 30)

elif PART == 'splash':
    basic_look(None)
    import bz_set
    sun, w = bz_set.sky_and_sun(); sc.view_settings.look = 'AgX - Medium High Contrast'
    # test water: a big plane with gentle ripples, dark green moat water
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=200, y_subdivisions=200, size=14, location=(0, 0, 0))
    wat = bpy.context.active_object; wat.name = 'test_water'
    dp = wat.modifiers.new('rip', 'DISPLACE'); tx = bpy.data.textures.new('rip', 'CLOUDS'); tx.noise_scale = 0.6; dp.texture = tx; dp.strength = 0.03
    for p in wat.data.polygons: p.use_smooth = True
    m = bpy.data.materials.new('moat'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.03, 0.06, 0.03, 1); b.inputs['Roughness'].default_value = 0.12
    b.inputs['Transmission Weight'].default_value = 0.0; b.inputs['Coat Weight'].default_value = 0.5
    wat.data.materials.append(m)
    # stone edge behind for scale
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 4.0, 0.15)); ed = bpy.context.active_object; ed.scale = (14, 1, 0.5)
    em = bpy.data.materials.new('stone'); em.use_nodes = True; em.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.35, 0.33, 0.3, 1)
    ed.data.materials.append(em)
    objs = effects.water_splash((0, 0, 0.0), 10, size=1.0, water=wat)
    sc.frame_start = 1
    camera((1.0, -7.5, 1.6), (0, 0, 0.9), 35)
    for f, what in ((12, 'impact'), (16, 'sheet_up'), (24, 'falling'), (55, 'foam')):
        for ff in range(1, f + 1): sc.frame_set(ff)      # step the particle sim
        render(f'{OUT}/set_effects_6_splash_{f - 10:02d}f_{what}.png', f)
sys.stdout.flush(); os._exit(0)
