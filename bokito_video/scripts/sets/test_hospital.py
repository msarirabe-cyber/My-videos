"""Test stills for the hospital set: builds it at the origin, adds look(), renders 4 stills (1920x1080, Cycles 32 spp,
denoise) from where the story's camera will be, straight into /mnt/project-files/bokito_video/wip/.
Run: /root/bvenv/bin/python test_hospital.py [--draft] [--only N]"""
import bpy, sys, os, math, time
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import hospital as HS
args = sys.argv[1:]
DRAFT = '--draft' in args
ONLY = int(args[args.index('--only') + 1]) if '--only' in args else None
OUT = '/mnt/project-files/bokito_video/wip/' if not DRAFT else '/tmp/hs_draft/'
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
t0 = time.time(); S = HS.build((0, 0, 0)); HS.look(sc); print('build s', round(time.time() - t0, 1))
pil, hip, tab = S['bed_pillow'], S['bed_hip'], S['bedside_table_top']
foot = S['bed_axis'][1]
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.clip_start = 0.02; cam.data.clip_end = 2000
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 8 if DRAFT else 32; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = (960, 540) if DRAFT else (1920, 1080)
sc.render.use_motion_blur = False
shots = [
    ('foot_of_bed', foot + Vector((0.35, -2.2, 1.05)), pil + Vector((0.0, -0.3, -0.05)), 24),          # reporters' view: bed, pillow, window light
    ('room_wide', S['door'] + Vector((-0.6, 0.6, 1.6)), hip + Vector((-0.4, 0.3, 0.0)), 16),             # from the door: whole room
    ('bedside_table', tab + Vector((0.75, -0.65, 0.35)), tab + Vector((0.0, 0.0, 0.1)), 35),             # the photo frame on the table
    ('monitor_side', S['monitor'].matrix_world.translation + Vector((0.6, -1.5, 1.4)), pil + Vector((0.3, 0.0, 0.3)), 24),
]
for i, (name, loc, tgt, lens) in enumerate(shots, 1):
    if ONLY and i != ONLY: continue
    cam.location = loc; cam.rotation_euler = (tgt - loc).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = lens
    sc.render.filepath = f'{OUT}set_hospital_{i}_{name}.png'
    t = time.time(); bpy.ops.render.render(write_still=True); print('RENDER', name, round(time.time() - t, 1), 's')
sys.stdout.flush(); os._exit(0)
