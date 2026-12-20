"""Test stills for the road_truck set: builds it at the origin, adds look(), renders 4 stills (1920x1080, Cycles 32 spp,
denoise) from where the story's camera will be, straight into /mnt/project-files/bokito_video/wip/.
Run: /root/bvenv/bin/python test_road_truck.py [--draft] [--only N]"""
import bpy, sys, os, math, time
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import road_truck as RT
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
DRAFT = '--draft' in args
ONLY = int(args[args.index('--only') + 1]) if '--only' in args else None
OUT = '/mnt/project-files/bokito_video/wip/' if not DRAFT else '/tmp/rt_draft/'
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
t0 = time.time(); S = RT.build((0, 0, 0)); RT.look(sc); print('build s', round(time.time() - t0, 1))
truck, car = S['truck'].matrix_world.translation, S['car'].matrix_world.translation
seat = S['driver_seat']; crate = S['crate'].matrix_world.translation
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.clip_start = 0.05; cam.data.clip_end = 5000
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 8 if DRAFT else 32; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = (960, 540) if DRAFT else (1920, 1080)
sc.render.use_motion_blur = False
shots = [
    ('chase', car + Vector((0.0, -8.0, 1.8)), car + Vector((0.0, 14.0, 1.5)), 28),                    # behind the car, truck + crate ahead
    ('truck_side', crate + Vector((-9.5, -3.0, -0.6)), crate + Vector((0.0, 1.5, 0.2)), 24),            # truck and crate from the verge
    ('windshield', seat + Vector((0.35, 4.4, 1.05)), seat + Vector((0.0, 0.0, 0.45)), 40),              # between truck and car, looking back in at the driver's seat
    ('aerial', car + Vector((-18.0, -24.0, 16.0)), car + Vector((0.0, 12.0, 0.0)), 24),                  # wide: road through the fields
]
for i, (name, loc, tgt, lens) in enumerate(shots, 1):
    if ONLY and i != ONLY: continue
    cam.location = loc; cam.rotation_euler = (tgt - loc).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = lens
    sc.render.filepath = f'{OUT}set_road_truck_{i}_{name}.png'
    t = time.time(); bpy.ops.render.render(write_still=True); print('RENDER', name, round(time.time() - t, 1), 's')
sys.stdout.flush(); os._exit(0)
