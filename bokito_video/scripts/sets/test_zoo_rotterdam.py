"""Test stills for zoo_rotterdam: builds the set at the origin, adds look(), renders 4 stills (1920x1080, Cycles 32, denoise)
from where the camera will be in the story, saving each to /mnt/project-files/bokito_video/wip/ as soon as it renders.
Usage: /root/bvenv/bin/python test_zoo_rotterdam.py [scale_percent] [only_shot_numbers...]"""
import bpy, sys, os, time, math
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import zoo_kit as K, zoo_rotterdam as Z
OUT = os.environ.get('SET_OUT', '/mnt/project-files/bokito_video/wip')
args = sys.argv[1:]; pct = int(args[0]) if args else 100; only = [int(a) for a in args[1:]]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
t0 = time.time(); r = Z.build((0, 0, 0)); Z.look(sc); print('BUILD s', round(time.time() - t0, 1))
K.render_settings(sc); sc.render.resolution_percentage = pct
SHOTS = [  # (n, what, cam location, look-at, lens)
    (1, 'path_to_glass', (0.6, -12.7, 1.6), (0.0, -8.0, 0.9), 30),
    (2, 'island_side_at_glass', (1.6, -6.6, 1.1), (-0.2, -10.6, 1.25), 26),
    (3, 'moat_narrow_point', (14.5, -13.6, 3.6), (9.6, -7.8, -0.6), 26),
    (4, 'wide_overview', (-7.5, -13.6, 8.0), (3.0, -4.0, 0.0), 22),
]
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.clip_start = 0.01
for n, what, loc, at, lens in SHOTS:
    if only and n not in only: continue
    cam.location = loc; cam.data.lens = lens
    cam.rotation_euler = (Vector(at) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    path = f'{OUT}/set_zoo_rotterdam_{n}_{what}.png'; sc.render.filepath = path
    t = time.time(); bpy.ops.render.render(write_still=True); print('RENDERED', path, round(time.time() - t, 1), 's', flush=True)
sys.stdout.flush(); os._exit(0)
