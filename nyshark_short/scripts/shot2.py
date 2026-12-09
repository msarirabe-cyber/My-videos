"""SHOT 2 (f79-101, 3.25-4.20 s) FOCUS: the shark. Underwater: it rockets straight at the camera out of the blue fog,
jaws opening, fills the frame in under a second; the camera pulls back slightly as it arrives; jaws snap at the end."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nylib import *
MODE = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else 'blend'
F0, F1 = SHOTS[2]; OUT = X + '/shot2'
sc = new_scene(F0, F1)
env = underwater_set(center=(0, 12, 0), seed=2)
arm, ms = load_shark('SHARK', 6.0)
# Bite: mouth opens over f79-95 (action 1-24), holds, snaps shut at the end (action 25-33)
bm_ = masked_action('Shark Bite').name
shark_clips(arm, [(bm_, F0, 21, 25, 4 / 23.0, 0)])   # owner 2026-12-09: jaws already wide open from the first frame, no stop
# root path: from the fog straight at the lens and on into it (no braking, owner 2026-12-09)
def root(f):
    u = ((f - F0) / (F1 - F0)) ** 1.15                 # keeps coming (slightly accelerating) - straight into the lens
    y = 15.0 + (1.2 - 15.0) * u
    return Vector((0.15 * (1 - u), y, -0.55 + 0.9 * (1 - u)))
for f in range(F0, F1 + 1):
    arm.location = root(f); arm.rotation_euler = (math.radians(-6 * (1 - ease((f - F0) / 17))), 0, math.radians(3 * math.sin(f * 0.6)))
    arm.keyframe_insert('location', frame=f); arm.keyframe_insert('rotation_euler', frame=f)
def cam(f):
    v = ease((f - F0) / (F1 - F0))
    return Vector((0.0, -0.9 * v, -0.75)), Vector((0.0, 8.0, 0.05 - 0.1 * v)), 24.0
make_cam(cam, F0, F1)
fill = bpy.data.objects.new('FILL', bpy.data.lights.new('FILL', 'AREA')); sc.collection.objects.link(fill)
fill.data.energy = 450; fill.data.size = 4; fill.data.color = (0.8, 1.0, 0.95); fill.location = (0.5, -1.5, -1.5)
fill.rotation_euler = (Vector((0, 6, 0)) - fill.location).to_track_quat('-Z', 'Y').to_euler()
underwater_comp(fog=(0.05, 0.30, 0.34), start=1.5, depth=30.0)
if MODE == 'blend':
    sc.frame_start, sc.frame_end = F0, F1; bpy.ops.wm.save_as_mainfile(filepath=OUT + '.blend')
else:
    fl = None if MODE == 'final' else [int(x) for x in MODE.split(',')]
    render_frames(OUT, F0, F1, samples=16, frames=fl)
os._exit(0)
