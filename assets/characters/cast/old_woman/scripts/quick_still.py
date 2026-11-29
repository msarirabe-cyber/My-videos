"""quick look test: ~/bpyenv/bin/python quick_still.py -- in.blend outdir outfit [samples] [frame]"""
import bpy, sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "..", "..", "mocap"))
a = sys.argv[sys.argv.index("--") + 1:]
src, outd, outfit = a[0], a[1], a[2]
spp = int(a[3]) if len(a) > 3 else 24
os.makedirs(outd, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=src)
import mocap, mhlook, face, look_old_woman as L, outfits, posefix
from mathutils import Vector
rig = bpy.data.objects["OldWoman.rig"]
L.apply()
outfits.set_outfit(outfit)
seq = mocap.Sequence(fps=30); seq.add("idle_still", start=0.0, end=8.0)
res = posefix.apply_clean(rig, seq)
sc = bpy.context.scene
FR = posefix.best_front_frame(rig, res); print("FRAME", FR, posefix.head_yaw_deg(rig))
sc.frame_set(FR)
mhlook.stage(); mhlook.render_settings(540, 960, spp)
eyes = (rig.matrix_world @ rig.pose.bones["eye.L"].head + rig.matrix_world @ rig.pose.bones["eye.R"].head) / 2
hips = rig.matrix_world @ rig.pose.bones["Hips"].head
mid = eyes.z / 2 + 0.05
for nm, loc, tgt, lens, turn in [("front", (0, -4.2, mid + 0.1), (0, 0, mid), 40, 0),
                                 ("side", (0, -4.2, mid + 0.1), (0, 0, mid), 40, 90),
                                 ("face", (0.1, eyes.y - 0.55, eyes.z + 0.01), (eyes.x, eyes.y, eyes.z - 0.03), 50, 0)]:
    rig.rotation_euler.z = math.radians(turn); sc.frame_set(FR)
    mhlook.camera(loc, tgt, lens)
    sc.render.filepath = os.path.join(outd, f"q_{outfit}_{nm}.png")
    bpy.ops.render.render(write_still=True)
rig.rotation_euler.z = 0
