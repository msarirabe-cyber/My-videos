"""Stills for friend_man. ~/bpyenv/bin/python stills_friend.py -- <in.blend> <outdir> <spp> <shots,csv|all> [outfit]
shots: full_front full_34 full_side full_back face_<expression> face_side ..."""
import bpy, sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import addon_utils
addon_utils.enable("bl_ext.user_default.mpfb", default_set=True)
args = sys.argv[sys.argv.index("--") + 1:]
src, outd, spp, shots_arg = args[0], args[1], int(args[2]), args[3]
outfit = args[4] if len(args) > 4 else "casual"
W, H = (int(x) for x in (args[5].split("x") if len(args) > 5 else ("720", "1280")))
os.makedirs(outd, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=src)
import fm_tools, mhlook, face, look_friend, face_friend
from mathutils import Vector, Matrix
look_friend.mhlook.TEX = mhlook.TEX
rig = fm_tools.rig()
look_friend.set_outfit_grounded(outfit)
fm_tools.idle_pose()
sc = bpy.context.scene
mhlook.stage(); mhlook.render_settings(W, H, spp)
sc.render.film_transparent = False
units = face.load_units()
F = 20
sc.frame_set(F)
rig0 = rig.matrix_world.copy()
pb = rig.pose.bones
head = rig.matrix_world @ pb["Head"].head
eyes = (rig.matrix_world @ pb["eye.L"].head + rig.matrix_world @ pb["eye.R"].head) / 2
hips = rig.matrix_world @ pb["Hips"].head
top = eyes.z + 0.12
mid = top / 2
fwd = (eyes - head); fwd.z = 0; fwd.normalize()
side = fwd.cross(Vector((0, 0, 1)))
tgt = eyes + Vector((0, 0, -0.035))
shots = {
    "full_front": ((hips.x, hips.y - 4.6, mid + 0.15), (hips.x, hips.y, mid), 40, "neutral", 0),
    "full_34": ((hips.x - 3.0, hips.y - 3.5, mid + 0.25), (hips.x, hips.y, mid), 40, "neutral", 0),
    "full_side": ((hips.x, hips.y - 4.6, mid + 0.15), (hips.x, hips.y, mid), 40, "neutral", 90),
    "full_back": ((hips.x - 0.6, hips.y - 4.6, mid + 0.25), (hips.x, hips.y, mid), 40, "neutral", 180),
    "face_side": (tuple(tgt + fwd * 0.6), tuple(tgt + Vector((0, 0, 0.02))), 50, "neutral", 90),
    "face_back": (tuple(tgt + fwd * 0.6 + Vector((0, 0, 0.12))), tuple(tgt + Vector((0, 0, 0.04))), 50, "neutral", 160),
    "face_top": (tuple(tgt + fwd * 0.35 + Vector((0, 0, 0.45))), tuple(tgt + Vector((0, 0, 0.06))), 50, "neutral", 0),
}
for e in list(face_friend.EXPRESSIONS):
    cam = tgt + fwd * 0.55 + side * 0.12 + Vector((0, 0, 0.02))
    shots["face_" + e] = (tuple(cam), tuple(tgt), 50, e, 0)
    shots["front_" + e] = (tuple(tgt + fwd * 0.42 + Vector((0, 0, 0.01))), tuple(tgt + Vector((0, 0, 0.015))), 70, e, 0)
want = list(shots) if shots_arg == "all" else shots_arg.split(",")
for name in want:
    loc, t, lens, e, turn = shots[name]
    rig.matrix_world = Matrix.Translation(hips) @ Matrix.Rotation(math.radians(turn), 4, 'Z') @ Matrix.Translation(-hips) @ rig0
    face_friend.set_expression(rig, e, units=units)
    mhlook.camera(loc, t, lens)
    sc.render.filepath = os.path.join(outd, f"{outfit}_{name}.png")
    bpy.ops.render.render(write_still=True)
    print("DONE", name, flush=True)
