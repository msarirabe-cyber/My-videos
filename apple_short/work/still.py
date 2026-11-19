import sys, os, bpy, time, importlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shots
t0 = time.time()
shot, frame, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
w, h = (int(sys.argv[4]), int(sys.argv[5])) if len(sys.argv) > 5 else (540, 960)
spp = int(sys.argv[6]) if len(sys.argv) > 6 else 24
S = shots.build_version(shot)
s = S['scene'] if isinstance(S, dict) else S
s.render.resolution_x, s.render.resolution_y = w, h
s.cycles.samples = spp
s.frame_set(frame)
if os.environ.get('NOBLUR'): s.render.use_motion_blur = False
if os.environ.get('CAM'):
    from mathutils import Vector
    c = S['char']; base = c.ctrl.matrix_world
    a, b, l = os.environ['CAM'].split(':')
    cam = s.camera; cam.animation_data_clear(); tgt = cam.constraints[0].target; tgt.animation_data_clear()
    cam.data.animation_data_clear()
    cam.location = base @ Vector(map(float, a.split(','))); tgt.location = base @ Vector(map(float, b.split(','))); cam.data.lens = float(l)
    s.render.use_motion_blur = False
s.render.filepath = out
print('BUILD', time.time() - t0, flush=True)
bpy.ops.render.render(write_still=True)
print('RENDER', time.time() - t0)
