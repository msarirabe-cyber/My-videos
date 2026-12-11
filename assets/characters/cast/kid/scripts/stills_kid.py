"""Stills for the kid: turnaround (front / 3-4 / side / back) per outfit, expression close-ups.
~/bpyenv/bin/python stills_kid.py -- <kid.blend> <outdir> <what: turn|expr> [samples] [res]
Pose: the kid's own idle_stand (CMU 113_21 standing still, retargeted, upright, relaxed hands) - never T/A-pose.
Character turned (not the camera) for side/back views."""
import bpy, sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "..", "..", "mocap"))
import numpy as np
from mathutils import Vector, Matrix
import mocap, mocap_patch, kidmotion, look_kid, mhlook, face_kid, rig_kid
mocap_patch.install(mocap); kidmotion.install(mocap)

a = sys.argv[sys.argv.index("--") + 1:]
src, outd, what = a[0], a[1], a[2]
spp = int(a[3]) if len(a) > 3 else 32
W = int(a[4]) if len(a) > 4 else 720
os.makedirs(outd, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=src)
rig = bpy.data.objects["Kid.rig"]
for _pb in rig.pose.bones:
    _pb.rotation_mode = 'QUATERNION'
look_kid.apply()
act = bpy.data.actions.get("kid__idle_stand")
if act is None:
    seq = mocap.Sequence(fps=30); seq.add("idle_still", start=0.0, end=4.0)
    res = mocap.apply(rig, seq, start_frame=1, at=(0, 0), heading=0)
    res.M = kidmotion.upright(mocap, res.T, res.M, res.hips)
    mocap.write_action(res.T, res.M, res.hips, 1, "pose")
    kidmotion.strip_bones(rig, face_kid.face_bones())
    kidmotion.relax_fingers(rig, 1)
else:
    rig.animation_data_create(); rig.animation_data.action = act
    kidmotion.strip_bones(rig, face_kid.face_bones())
# stills: a calm idle frame, head level and facing forward (small head turns are allowed on top of mocap)
kidmotion.strip_bones(rig, ["Neck", "neck02", "neck03", "Head"])
for bn in ["Neck", "neck02", "neck03", "Head"]:
    rig.pose.bones[bn].rotation_quaternion = (1, 0, 0, 0)
sc = bpy.context.scene
F = 240
sc.frame_set(F)
mhlook.stage()
sc.frame_set(F)
rig0 = rig.matrix_world.copy()
hips = rig.matrix_world @ rig.pose.bones["Hips"].head
mid = 0.66


def turn(deg):
    rig.matrix_world = Matrix.Translation(Vector((hips.x, hips.y, 0))) @ Matrix.Rotation(math.radians(deg), 4, 'Z') @ \
        Matrix.Translation(-Vector((hips.x, hips.y, 0))) @ rig0
    bpy.context.view_layer.update()


def shot(path, loc, tgt, lens):
    mhlook.camera(loc, tgt, lens)
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("DONE", path, flush=True)


if what == "turn":
    mhlook.render_settings(W // 2, W, spp)
    face_kid.set_controls(rig, {})
    outfits = a[5].split(",") if len(a) > 5 else list(look_kid.OUTFITS)
    for o in outfits:
        look_kid.set_outfit(o, rig)
        for name, deg in (("front", 0), ("34", -35), ("side", 90), ("back", 180)):
            turn(deg)
            shot(os.path.join(outd, f"turn_{o}_{name}.png"), (hips.x, hips.y - 3.4, mid + 0.12), (hips.x, hips.y, mid), 40)
    turn(0)
elif what == "expr":
    mhlook.render_settings(W, W, spp)
    look_kid.set_outfit(look_kid.DEFAULT_OUTFIT, rig)
    E = (rig.matrix_world @ rig.pose.bones["eye.L"].head + rig.matrix_world @ rig.pose.bones["eye.R"].head) / 2
    fw = (rig.matrix_world.to_3x3() @ rig.pose.bones["Head"].matrix.to_3x3() @ Vector((0, 0, 1))); fw.z = 0; fw.normalize()
    sd = fw.cross(Vector((0, 0, 1)))
    names = a[5].split(",") if len(a) > 5 else ["neutral", "smile", "big_smile", "shock", "sad", "angry", "disgusted",
                                                 "blink", "talk_open", "look_left", "look_right"]
    for n in names:
        c = face_kid.EXPRESSIONS[n] if n in face_kid.EXPRESSIONS else {n: 1.0}
        face_kid.set_controls(rig, c)
        shot(os.path.join(outd, f"expr_{n}.png"), tuple(E + fw * 0.48 + sd * 0.05 + Vector((0, 0, 0.01))), (E.x, E.y, E.z - 0.04), 60)
    face_kid.set_controls(rig, {})
