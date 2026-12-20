"""render the set test stills (540x960, 32 spp, denoised) -> /tmp/work/burp/test_set2/  (args after --: still keys; --save keeps a .blend)"""
import bpy, sys, time, math
from mathutils import Vector
sys.path.insert(0, '/tmp/work/burp/scripts')
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.scene.render.engine = 'CYCLES'
import bz_set
OUT = '/tmp/work/burp/test_set2'
t0 = time.time(); out = bz_set.build_set(); t1 = time.time()
print('BUILD %.1fs' % (t1 - t0))
sc = bpy.context.scene
CAMS = {'a_doorway': ((-3.5, 4.0, 1.4), (0.6, 6.0, 1.0), 24), 'b_behind_head': ((0, 1.2, 0.35), (0, -8, 0.8), 24),
        'c_fall_view': ((0.2, 2.0, 7.5), (0, 0, 0), 24), 'd_stop_spot': ((-2.5, 0.5, 1.0), (-0.5, 2.6, 0.4), 24)}
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
only = [a for a in args if a in CAMS] or list(CAMS)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.sensor_width = 35.0; cam.data.sensor_fit = 'AUTO'
for k in only:
    loc, tgt, f = CAMS[k]
    cam.location = loc; cam.data.lens = f
    cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = f'{OUT}/{k}.png'
    t = time.time(); c = time.process_time(); bpy.ops.render.render(write_still=True); print('RENDER %s wall %.1fs cpu %.1fs' % (k, time.time() - t, time.process_time() - c), flush=True)
if '--save' in args: bpy.ops.wm.save_as_mainfile(filepath=f'{OUT}/set_test.blend')
