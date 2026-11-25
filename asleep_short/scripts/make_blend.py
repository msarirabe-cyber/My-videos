"""build the scene and save it: python make_blend.py <out.blend>"""
import bpy, sys, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
t = time.time()
import build
d = build.build()
print('BUILD_TIME', time.time() - t)
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(sys.argv[-1]), compress=False)
print('SAVED')
