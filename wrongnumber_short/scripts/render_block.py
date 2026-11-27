"""render frames of a block: python render_block.py -- BLOCK f_a f_b [--res 720x1280] [--samples N] [--out DIR] [--save]"""
import bpy, sys, os, importlib, time
sys.path.insert(0, '/home/user/My-videos/wrongnumber_short/scripts')
import lib, cam
a = sys.argv[sys.argv.index('--') + 1:]
block, fa, fb = a[0], int(a[1]), int(a[2])
res = (720, 1280); samples = 16; out = '/home/user/My-videos/wrongnumber_short/work/frames/'
if '--res' in a: res = tuple(int(x) for x in a[a.index('--res') + 1].split('x'))
if '--samples' in a: samples = int(a[a.index('--samples') + 1])
if '--out' in a: out = a[a.index('--out') + 1]
os.makedirs(out, exist_ok=True)
B = importlib.import_module('block_' + block)
t0 = time.time()
D = B.build()
K = B.camera_keys(D)
camo = cam.build(K, fa, fb)
lib.render_setup(res, samples)
sc = bpy.context.scene
if '--save' in a:
    bpy.ops.wm.save_as_mainfile(filepath='/home/user/My-videos/wrongnumber_short/work/%s.blend' % block)
print('BUILD', round(time.time() - t0, 1), 's')
for f in range(fa, fb + 1):
    t1 = time.time()
    sc.frame_set(f)
    sc.render.filepath = out + 'f%04d.png' % f
    bpy.ops.render.render(write_still=True)
    print('FRAME', f, round(time.time() - t1, 1), 's', flush=True)
