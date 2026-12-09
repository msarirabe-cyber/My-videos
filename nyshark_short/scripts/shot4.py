"""SHOT 4 (f160-186, 6.64-7.75 s) FOCUS: the shark. It shoots in VERY FAST from the side of the frame, swerves and stops
right at the camera, unbothered (mouth closed, slow idle). Camera whip-follows it in (pan from the left)."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nylib import *
MODE = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else 'blend'
F0, F1 = SHOTS[4]; OUT = X + '/shot4'
sc = new_scene(F0, F1)
env = underwater_set(center=(0, 10, -1), seed=11)
arm, ms = load_shark('SHARK', 6.0)
sw = masked_action('Shark Swim', drop=('Main Control',)).name
idl = masked_action('Idle.001', drop=('Main Control',)).name
shark_clips(arm, [(sw, F0, 1, 80, 2.6, 0), (idl, F0 + 16, 1, 200, 0.8, 6)])
P = [Vector(p) for p in ((-17.0, 9.0, 0.6), (-5.0, 9.5, 0.2), (2.4, 5.2, -0.1), (0.4, 3.3, -0.35))]
def bez(u):
    a, b, c, d = P; m = 1 - u
    return a * m ** 3 + b * 3 * m * m * u + c * 3 * m * u * u + d * u ** 3
NU = lambda f: ease_out((f - F0) / 18.0, 2.0)
for f in range(F0, F1 + 1):
    u = NU(f); p = bez(u); q = bez(min(1, u + 0.02)) - bez(max(0, u - 0.02))
    th = math.atan2(q.x, -q.y) if q.length > 1e-3 else 0.0
    if u > 0.9: th = th + (math.radians(22) - th) * ease((u - 0.9) / 0.1)
    bank = -28 * math.sin(math.pi * min(1, u / 0.95)) * (1 if u < 0.95 else 0)
    # nose direction (0,-1,0) rotated by th; root offset so the head bone (y -1.3 local) follows the path
    arm.location = p + Vector((math.sin(th), -math.cos(th), 0)) * -1.3 + Vector((0, 0, 0.02 * math.sin(f * 0.3)))
    arm.rotation_euler = (0, math.radians(bank), th)
    arm.keyframe_insert('location', frame=f); arm.keyframe_insert('rotation_euler', frame=f)
# camera: whip-follow (look lags the head a little, quick pan), slight dolly in
H = []
for f in range(F0, F1 + 1):
    sc.frame_set(f); H.append(np.array(arm.matrix_world @ arm.pose.bones['Head'].head))
H = mocap.smooth(np.array(H), 1.5)
def cam(f):
    i = f - F0; v = ease(i / (F1 - F0)); h = Vector(H[max(0, i - 1)])
    pos = Vector((-0.6 + 0.6 * v, -1.2 + 0.4 * v, -0.4))
    return pos, h + Vector((0, 0, 0.15)), 24.0, 0.0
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
