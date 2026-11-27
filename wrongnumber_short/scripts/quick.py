"""quick low-res check render of chosen frames of a block: quick.py -- BLOCK out_dir f1,f2,f3..."""
import bpy, sys, os, importlib
sys.path.insert(0, '/home/user/My-videos/wrongnumber_short/scripts')
import lib, cam
a = sys.argv[sys.argv.index('--') + 1:]
B = importlib.import_module('block_' + a[0]); out = a[1]; frames = [int(x) for x in a[2].split(',')]
res = tuple(int(x) for x in a[3].split('x')) if len(a) > 3 else (360, 640)
os.makedirs(out, exist_ok=True)
D = B.build(); K = B.camera_keys(D)
cam.build(K, min(frames), max(frames))
lib.render_setup(res, 8)
sc = bpy.context.scene
for f in frames:
    sc.frame_set(f); sc.render.filepath = out + '/f%04d.png' % f
    bpy.ops.render.render(write_still=True)
    print('FRAME', f, flush=True)
