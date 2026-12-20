import bpy, sys, os, json
sys.path.insert(0, '/tmp/work/burp/scripts')
import bz_jake, bz_layout as L
P = json.loads(os.environ.get('P', '{}'))
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.fps = 24; sc.frame_start, sc.frame_end = 1, L.LAST
out = {}; bz_jake.build_jake(out, P)
arm = out['arm']
for f in range(1, L.LAST + 1, 12):
    sc.frame_set(f)
    h = arm.matrix_world @ arm.pose.bones['CC_Base_Hip'].head; hd = arm.matrix_world @ arm.pose.bones['CC_Base_Head'].head
    print('T', round((f - 1) / 24, 2), [round(v, 2) for v in h], 'head', [round(v, 2) for v in hd])
bpy.ops.wm.save_as_mainfile(filepath='/tmp/work/burp/jake/jake_test.blend')
