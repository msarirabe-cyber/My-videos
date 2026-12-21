"""test: which stretch clip brings the left hand to the left shoulder (Rocketbox woman). Writes low-res frames."""
import bpy, sys, os, math
REPO = '/home/user/My-videos/'
sys.path[:0] = [REPO + 'one_in_a_million_short/scripts', REPO + 'mocap']
import om_common as C, om_cast, mocap
from mathutils import Vector as V
a = sys.argv[sys.argv.index('--') + 1:]
clip, t0, t1, out = a[0], float(a[1]), float(a[2]), a[3]
bpy.ops.wm.read_factory_settings(use_empty=True)
cam = C.render_setup(360, 640, 8); sc = bpy.context.scene
C.sunny_world()
bpy.ops.mesh.primitive_plane_add(size=20)
rig, body = om_cast.load_woman(height=1.68, name='W', red=False)
seq = mocap.Sequence(fps=24); seq.add(clip, start=t0, end=t1)
res = mocap.apply(rig, seq, start_frame=1, at=(0, 0), heading=0.0)
n = int((t1 - t0) * 24)
os.makedirs(out, exist_ok=True)
for f in range(1, n, 6):
    sc.frame_set(f); bpy.context.view_layer.update()
    sh = rig.matrix_world @ rig.pose.bones['LeftArm'].head; hd = rig.matrix_world @ rig.pose.bones['LeftHand'].head
    print('F', f, round(t0 + (f - 1) / 24, 2), 'hand-shoulder', round((sh - hd).length, 3), flush=True)
    C.aim(cam, V((0.9, -2.2, 1.45)), V((0.05, 0, 1.25)), 40)
    sc.render.filepath = f'{out}/{clip}_{f:04d}.png'; bpy.ops.render.render(write_still=True)
os._exit(0)
