"""Stills for cast/woman: full-body views in a calm CMU idle pose (never T/A-pose) for every outfit,
and face close-ups for every expression.
~/bpyenv/bin/python stills_woman.py -- <in.blend> <outdir> <spp> <res_w> <shotset> [outfit]
shotset: turn (front/34/side/back) | outfits (front+back of every outfit) | faces | one name"""
import bpy, sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import common, look_woman, mhlook, face, mocap, pose_cast, outfits, expressions
from mathutils import Vector, Matrix

a = sys.argv[sys.argv.index("--") + 1:]
src, outd, spp, W, shotset = a[0], a[1], int(a[2]), int(a[3]), a[4]
outfit = a[5] if len(a) > 5 else "casual"
os.makedirs(outd, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=src)
rig = common.rig()
sc = bpy.context.scene
if not (rig.animation_data and rig.animation_data.action and rig.animation_data.action.name.endswith("idle_stand")):
    seq = mocap.Sequence(fps=30); seq.add("idle_standing", start=0.0, end=4.0)
    mocap.apply(rig, seq, start_frame=1, at=(0, 0), heading=0)
    common.upright(rig)
    common.strip(rig, common.face_bones())
    pose_cast.relax_hands(rig)
else:
    # use a copy of the idle without its face keys (blinks) so the expressions below are not overridden
    act = rig.animation_data.action.copy()
    rig.animation_data.action = act
    common.strip(rig, common.face_bones())
# the stills use the idle frame where she stands most upright (neck right above the feet, CLAUDE 10.10)
def _lean():
    P = lambda b: rig.matrix_world @ rig.pose.bones[b].head
    feet = (P("LeftFoot") + P("RightFoot")) / 2
    return abs((P("Neck") - feet).y) + abs((P("Neck") - feet).x) * 0.5
F, best = 20, 1e9
for _f in range(5, int(rig.animation_data.action.frame_range[1]) - 5, 3):
    sc.frame_set(_f)
    if _lean() < best:
        best, F = _lean(), _f
print("STILL_FRAME", F, round(best, 3), flush=True)
sc.frame_set(F)
look_woman.apply()
mhlook.stage(); mhlook.render_settings(W, int(W * 16 / 9), spp)
sc.frame_set(F)
units = face.load_units()
rig0 = rig.matrix_world.copy()
P = lambda b: rig.matrix_world @ rig.pose.bones[b].head
head = P("Head"); eyes = (P("eye.L") + P("eye.R")) / 2; hips = P("Hips")
mid = (eyes.z + 0.12) / 2
fwd = (eyes - head); fwd.z = 0; fwd.normalize()
side = fwd.cross(Vector((0, 0, 1)))
tgt = eyes + Vector((0, 0, -0.035))
shots = []
if shotset in ("turn", "outfits"):
    views = [("front", 0), ("34", 35), ("side", 90), ("back", 180)] if shotset == "turn" else [("front", 0), ("back", 180)]
    ofs = [outfit] if shotset == "turn" else outfits.names(rig)
    for of in ofs:
        for vn, turn in views:
            shots.append((f"{of}_{vn}", (hips.x, hips.y - 4.4, mid + 0.12), (hips.x, hips.y, mid), 40, "neutral", turn, of))
    if shotset == "turn":
        shots.append((f"{outfit}_above", (hips.x - 0.6, hips.y - 1.6, 3.3), (hips.x, hips.y, mid + 0.2), 35, "neutral", 0, outfit))
        shots.append((f"{outfit}_below", (hips.x - 0.4, hips.y - 2.6, 0.12), (hips.x, hips.y, mid + 0.25), 30, "neutral", 0, outfit))
elif shotset == "faces":
    for e in expressions.SHEET:
        cam = tgt + fwd * 0.5 + side * 0.10 + Vector((0, 0, 0.015))
        shots.append((f"face_{e}", tuple(cam), tuple(tgt), 55, e, 0, outfit))
    shots.append(("face_side", tuple(tgt + fwd * 0.55), tuple(tgt + Vector((0, 0, 0.01))), 55, "neutral", 90, outfit))
    shots.append(("face_back", tuple(tgt + fwd * 0.6 + Vector((0, 0, 0.06))), tuple(tgt + Vector((0, 0, 0.02))), 50, "neutral", 180, outfit))
for name, loc, t, lens, e, turn, of in shots:
    outfits.set_outfit(rig, of)
    piv = Vector((tgt.x, tgt.y, 0)) if name.startswith("face") else hips
    rig.matrix_world = Matrix.Translation(piv) @ Matrix.Rotation(math.radians(turn), 4, 'Z') @ Matrix.Translation(-piv) @ rig0
    expressions.set(rig, e, units)
    mhlook.camera(loc, t, lens)
    sc.render.filepath = os.path.join(outd, f"{name}.png")
    bpy.ops.render.render(write_still=True)
    print("DONE", name, flush=True)
