"""Test stills of the album set: closed, cover opening, spread 1, page flipping, spread 2/3.
usage: python test_album.py -- <out_dir> [res_x res_y samples] [frames]"""
import bpy, sys, os, math, time
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = args[0] if args else '/mnt/project-files/bokito_video/wip'
RX, RY, SPP = (int(args[1]), int(args[2]), int(args[3])) if len(args) >= 4 else (1920, 1080, 32)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
import album
album.make_prints()
A = album.build((0, 0, 0.75))
album.look(sc)
album.open_cover(1, 40)
album.flip_page(1, 55, 95)
album.flip_page(2, 110, 150)
sc.frame_start, sc.frame_end = 1, 170
sc.render.resolution_x, sc.render.resolution_y = RX, RY; sc.cycles.samples = SPP
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 40; cam.data.clip_start = 0.01
tgt = A['album_center']
SHOTS = [(1, 'closed', (0.12, -0.42, 0.42), A['album_center_closed']), (18, 'cover_opening', (0.0, -0.5, 0.4), tgt),
         (48, 'spread1', (0.0, -0.42, 0.6), tgt), (72, 'page_flipping', (-0.05, -0.5, 0.36), tgt),
         (100, 'spread2', (0.0, -0.42, 0.6), tgt), (160, 'spread3', (0.0, -0.42, 0.6), tgt)]
only = args[4].split(',') if len(args) >= 5 else None
for i, (f, what, off, t) in enumerate(SHOTS, 1):
    if only and what not in only: continue
    sc.frame_set(f)
    cam.location = t + Vector(off)
    cam.rotation_euler = (t - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = f'{OUT}/set_album_{i}_{what}.png'
    t0 = time.time(); bpy.ops.render.render(write_still=True)
    print('WROTE', sc.render.filepath, round(time.time() - t0, 1), 's', flush=True)
sys.stdout.flush(); os._exit(0)
