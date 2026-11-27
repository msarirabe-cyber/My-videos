"""Stills for the stills checkpoint: full body front + 3/4, face close-ups x4 expressions.
~/bvenv/bin/python stills.py <in.blend> <outdir> [scale_percent] [samples]"""
import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", "mocap"))
import look, face, mocap
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
src, outd = args[0], args[1]
pct = int(args[2]) if len(args) > 2 else 100
spp = int(args[3]) if len(args) > 3 else 128
only = args[4].split(",") if len(args) > 4 else None
os.makedirs(outd, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=src)
rig = bpy.data.objects["MH_Man.rig"]
seq = mocap.Sequence(fps=30); seq.add("idle_standing", start=0.5, end=4.0)
res = mocap.apply(rig, seq, start_frame=1, at=(0, 0), heading=0)
sc = bpy.context.scene
sc.frame_set(45)
look.apply_look(); look.stage(); look.render_settings(1080, 1920, spp)
sc.render.resolution_percentage = pct
units = face.load_units()
head = rig.matrix_world @ rig.pose.bones["Head"].head
eyes = (rig.matrix_world @ rig.pose.bones["eye.L"].head + rig.matrix_world @ rig.pose.bones["eye.R"].head) / 2
print("HEAD", tuple(round(x, 3) for x in head), "EYES", tuple(round(x, 3) for x in eyes))
shots = {
    "01_full_front": ((0.0, -4.6, 1.05), (0, 0, 0.9), 40, "neutral"),
    "02_full_three_quarter": ((-3.0, -3.5, 1.15), (0, 0, 0.9), 40, "neutral"),
}
from mathutils import Vector
fwd = (eyes - head); fwd.z = 0; fwd.normalize()
side = fwd.cross(Vector((0, 0, 1)))          # points to the character's right (screen left)
tgt = eyes + Vector((0, 0, -0.045))
for i, e in enumerate(["neutral", "shocked", "laughing", "sad"]):
    # wide lens (24 mm) close to the face, a little from the key-light side
    cam = tgt + fwd * 0.36 + side * 0.035 + Vector((0, 0, 0.025))
    shots[f"{3 + i:02d}_face_{e}"] = (tuple(cam), tuple(tgt), 24, e)
for name, (loc, tgt, lens, e) in shots.items():
    if only and name not in only:
        continue
    face.set_expression(rig, e, units)
    look.camera(loc, tgt, lens)
    sc.render.filepath = os.path.join(outd, name + ".png")
    bpy.ops.render.render(write_still=True)
    print("DONE", name)
face.set_expression(rig, "neutral", units)
