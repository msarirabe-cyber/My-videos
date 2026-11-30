"""Stills checkpoint for the copcar cast: full body front / 3-4 / side / back in a CMU idle pose,
face close-ups for every expression the video uses.
~/bvenv/bin/python stills_cast.py <idiot|officer> <in.blend> <outdir> [samples] [only,csv]"""
import bpy, sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "..", "mocap"))
import look_cast, mhlook, face, mocap, pose_cast
from mathutils import Vector, Quaternion

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
who, src, outd = args[0], args[1], args[2]
spp = int(args[3]) if len(args) > 3 else 48
only = args[4].split(",") if len(args) > 4 else None
os.makedirs(outd, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=src)
N = look_cast.CFG[who]["name"]
rig = bpy.data.objects[N + ".rig"]
seq = mocap.Sequence(fps=30); seq.add("idle_standing", start=0.0, end=4.0)
res = mocap.apply(rig, seq, start_frame=1, at=(0, 0), heading=0)
sc = bpy.context.scene
F = 20
sc.frame_set(F)


def upright(rig, bones=("Spine", "Spine1", "Spine2", "Neck", "neck02", "neck03", "Head")):
    """remove the sideways lean (rotation about the forward axis) of spine/neck/head on every keyed frame
    (owner 2026-11-29: posture straight, head level, never a sideways tilt)"""
    for bn in bones:
        pb = rig.pose.bones.get(bn)
        if pb is None:
            continue
        pb.rotation_mode = 'QUATERNION'
        fc = [rig.animation_data.action.fcurves.find(f'pose.bones["{bn}"].rotation_quaternion', index=i) for i in range(4)]
        if not all(fc):
            continue
        # bone-local forward axis for these rigs: the axis most aligned with world -Y in rest
        mat = (rig.matrix_world.to_3x3() @ pb.bone.matrix_local.to_3x3())
        axes = [mat.col[i].normalized() for i in range(3)]
        k = max(range(3), key=lambda i: abs(axes[i].dot(Vector((0, -1, 0)))))
        ax = Vector([1.0 if i == k else 0.0 for i in range(3)])
        frames = sorted({int(p.co.x) for p in fc[0].keyframe_points})
        for f in frames:
            q = Quaternion([fc[i].evaluate(f) for i in range(4)]).normalized()
            # swing-twist: twist about ax is the sideways lean -> drop it
            p = Vector((q.x, q.y, q.z)).project(ax)
            tw = Quaternion((q.w, p.x, p.y, p.z)).normalized()
            sw = q @ tw.inverted()
            for i in range(4):
                fc[i].keyframe_points.insert(f, sw[i], options={'FAST', 'REPLACE'})
    for fcu in rig.animation_data.action.fcurves:
        fcu.update()


upright(rig)
# mocap keys every bone: drop face-bone curves so the expressions are not overridden
_fb = set()
for u in face.load_units().values():
    _fb |= set(u)
_act = rig.animation_data.action
for fcu in list(_act.fcurves):
    if any(f'pose.bones["{b}"]' in fcu.data_path for b in _fb):
        _act.fcurves.remove(fcu)
pose_cast.relax_hands(rig)
sc.frame_set(F)
look_cast.apply(who)
mhlook.TEX = look_cast.mhlook.TEX
mhlook.stage(); mhlook.render_settings(720, 1280, spp)
sc.frame_set(F)
units = face.load_units()
rig0 = rig.matrix_world.copy()
head = rig.matrix_world @ rig.pose.bones["Head"].head
eyes = (rig.matrix_world @ rig.pose.bones["eye.L"].head + rig.matrix_world @ rig.pose.bones["eye.R"].head) / 2
hips = rig.matrix_world @ rig.pose.bones["Hips"].head
top = eyes.z + 0.12
mid = top / 2
shots = {
    "01_full_front": ((hips.x, hips.y - 4.6, mid + 0.15), (hips.x, hips.y, mid), 40, "neutral"),
    "02_full_34": ((hips.x - 3.0, hips.y - 3.5, mid + 0.25), (hips.x, hips.y, mid), 40, "neutral"),
    "03_full_side": ((hips.x, hips.y - 4.6, mid + 0.15), (hips.x, hips.y, mid), 40, "neutral", 90),
    "04_full_back": ((hips.x - 0.6, hips.y - 4.6, mid + 0.25), (hips.x, hips.y, mid), 40, "neutral", 180),
}
fwd = (eyes - head); fwd.z = 0; fwd.normalize()
side = fwd.cross(Vector((0, 0, 1)))
tgt = eyes + Vector((0, 0, -0.04))
EX = {"idiot": ["neutral", "sneaky", "disappointed", "grin", "shock", "defeated", "blink"],
      "idiot_home": ["neutral", "disappointed", "shock", "blink"],
      "officer": ["neutral", "warm_smile", "blink", "shock"]}[who]
for i, e in enumerate(EX):
    cam = tgt + fwd * 0.55 + side * 0.12 + Vector((0, 0, 0.02))
    shots[f"{10 + i:02d}_face_{e}"] = (tuple(cam), tuple(tgt), 50, e)
# side view of the face (glasses / ears / hair line)
shots["30_face_side"] = (tuple(tgt + fwd * 0.6 + side * 0.05), tuple(tgt + Vector((0, 0, 0.02))), 50, "neutral", 90)
if who == "officer":
    chest = rig.matrix_world @ rig.pose.bones["Spine2"].tail
    shots["31_badge_belt"] = (tuple(Vector((hips.x - 0.45, hips.y - 1.0, chest.z - 0.3))),
                              tuple(Vector((hips.x, hips.y, chest.z - 0.28))), 50, "neutral")
import math
for name, shot in shots.items():
    loc, t, lens, e = shot[:4]
    turn = shot[4] if len(shot) > 4 else 0
    if only and name not in only:
        continue
    # turn the whole character about the hips (so the camera stays in front of the backdrop)
    rig.matrix_world = (__import__("mathutils").Matrix.Translation(hips) @ __import__("mathutils").Matrix.Rotation(math.radians(turn), 4, 'Z')
                        @ __import__("mathutils").Matrix.Translation(-hips) @ rig0)
    face.set_expression(rig, e, units)
    mhlook.camera(loc, t, lens)
    sc.render.filepath = os.path.join(outd, f"{who}_{name}.png")
    bpy.ops.render.render(write_still=True)
    print("DONE", name, flush=True)
face.set_expression(rig, "neutral", units)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(outd, f"{who}_posed.blend"))
