"""baseline render time of the OLD set (bz_set_v1 + old layout) on the new test cameras"""
import bpy, sys, time
from mathutils import Vector
sys.path.insert(0, '/tmp/work/burp/scripts')
import bz_layout_v1_story; sys.modules['bz_layout'] = bz_layout_v1_story
bpy.ops.wm.read_factory_settings(use_empty=True)
import bz_set_v1 as S
t0 = time.time(); S.build_set(); print('BUILD %.1fs' % (time.time() - t0))
sc = bpy.context.scene
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.sensor_width = 35.0
for k, (loc, tgt, f) in {'b_behind_head': ((0, 1.2, 0.35), (0, -8, 0.8), 24), 'a_doorway': ((-3.5, 4.0, 1.4), (0.6, 6.0, 1.0), 24)}.items():
    cam.location = loc; cam.data.lens = f
    cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = f'/tmp/work/burp/test_set2/baseline_{k}.png'
    t = time.time(); c = time.process_time(); bpy.ops.render.render(write_still=True); print('RENDER %s wall %.1fs cpu %.1fs' % (k, time.time() - t, time.process_time() - c), flush=True)
