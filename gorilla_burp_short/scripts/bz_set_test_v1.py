"""render the 4 set test stills (540x960, 32 spp, denoised) -> /tmp/work/burp/test_set/"""
import bpy, sys, time, math
from mathutils import Vector
sys.path.insert(0, '/tmp/work/burp/scripts')
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.scene.render.engine = 'CYCLES'
import bz_set
t0 = time.time(); out = bz_set.build_set(); t1 = time.time()
print('BUILD %.1fs' % (t1 - t0))
sc = bpy.context.scene
CAMS = {'a_fall_view': ((0.2, 2.0, 7.5), (0, 0, 0), 24), 'b_ground_ring': ((0, 1.2, 0.35), (-0.6, -14, 1.2), 24),
        'c_overhead': ((-0.6, -0.3, 9.0), (-0.6, -0.35, 0), 24), 'd_reveal': ((-0.6, 0.6, 1.3), (-1, -14, 1), 30)}
only = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else list(CAMS)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.sensor_width = 35.0; cam.data.sensor_fit = 'AUTO'
if '--save' in sys.argv: pass
for k in only:
    if k not in CAMS: continue
    loc, tgt, f = CAMS[k]
    cam.location = loc; cam.data.lens = f
    d = Vector(tgt) - Vector(loc)
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = f'/tmp/work/burp/test_set/{k}.png'
    t = time.time(); bpy.ops.render.render(write_still=True); print('RENDER %s %.1fs' % (k, time.time() - t))
bpy.ops.wm.save_as_mainfile(filepath='/tmp/work/burp/test_set/set_test.blend')
