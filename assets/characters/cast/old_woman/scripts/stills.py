"""Stills for the old woman: turnaround / outfits / expressions (+ face test frames).
~/bpyenv/bin/python stills.py -- old_woman.blend outdir what[,what] [spp]
what: turnaround | outfits | expressions | facetest"""
import bpy, sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "..", "..", "mocap"))
a = sys.argv[sys.argv.index("--") + 1:]
src, outd, what = a[0], a[1], a[2].split(",")
spp = int(a[3]) if len(a) > 3 else 32
os.makedirs(outd, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=src)
import mocap, mhlook, posefix, outfits, face_ow as F
import look_old_woman as L
from mathutils import Vector, Matrix
mhlook.TEX = L.mhlook.TEX
rig = bpy.data.objects["OldWoman.rig"]
sc = bpy.context.scene
import math as _m


def pose_score(rig):
    """lower = better still pose: knees nearly straight, head facing the way the pelvis faces, head level"""
    W = lambda b: rig.matrix_world @ rig.pose.bones[b].head
    k = 0.0
    for sd in ("Left", "Right"):
        u = W(sd + "Leg") - W(sd + "UpLeg"); v = W(sd + "Foot") - W(sd + "Leg")
        k += _m.degrees(u.angle(v))
    eL, eR = W("eye.L"), W("eye.R")
    lat = (eL - eR); lat.z = 0; lat.normalize()
    hfw = Vector((0, 0, 1)).cross(lat)               # head forward (horizontal)
    pl = W("LeftUpLeg") - W("RightUpLeg"); pl.z = 0; pl.normalize()
    pfw = Vector((0, 0, 1)).cross(pl)
    yaw = _m.degrees(hfw.angle(pfw))
    up = (rig.matrix_world @ rig.pose.bones["Head"].tail) - W("Head")
    tilt = _m.degrees(up.angle(Vector((0, 0, 1))))
    fz = abs(W("LeftFoot").z - W("RightFoot").z) * 1000 + (max(W("LeftFoot").z, W("RightFoot").z) - 0.06) * 800
    hp = W("Hips").z
    hands_up = sum(max(0.0, W(sd + "Hand").z - (hp - 0.05)) for sd in ("Left", "Right")) * 600
    lean = abs((W("Head") - W("Hips")).y) * 100       # forward pitch of the whole body (cm head ahead of hips)
    return lean * 1.5 + k / 2 + 1.5 * yaw + 0.6 * abs(tilt - 8) + max(0, fz) + hands_up, (k / 2, yaw, tilt, fz, hands_up)


best = None
for clip in ("idle_standing", "idle_still"):
    seq = mocap.Sequence(fps=30); seq.add(clip, start=0.0, end=10.0)
    res = posefix.apply_clean(rig, seq, name="still_" + clip)
    for f in range(res.frames[0], res.frames[1] + 1, 3):
        sc.frame_set(f)
        sco, parts = pose_score(rig)
        if best is None or sco < best[0]:
            best = (sco, clip, f, parts)
print("STILLPOSE", best)
seq = mocap.Sequence(fps=30); seq.add(best[1], start=0.0, end=10.0)
res = posefix.apply_clean(rig, seq, name="still_pose", cloth_clear=0.035)     # clears the flared suit jacket too
FR = best[2]
sc.frame_set(FR)
W_ = lambda b: rig.matrix_world @ rig.pose.bones[b].head
import qa_scan as _q
print("SOLES_CM", round(min(float(_q.eval_pts(_q.shoe_points(rig), bpy.context.evaluated_depsgraph_get(), 3)[:, 2].min()) for _ in [0]) * 100, 2))
mhlook.stage()
rig0 = rig.matrix_world.copy()
hips = rig.matrix_world @ rig.pose.bones["Hips"].head
hips.z = 0


def turn(deg):
    rig.matrix_world = Matrix.Translation(hips) @ Matrix.Rotation(math.radians(deg), 4, 'Z') @ Matrix.Translation(-hips) @ rig0
    sc.frame_set(FR)


def shot(path, loc, tgt, lens, w, h, s=spp):
    mhlook.render_settings(w, h, s)
    mhlook.camera(loc, tgt, lens)
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("DONE", path, flush=True)


def full(path, deg, w=540, h=960):
    turn(deg)
    mid = 0.80
    shot(path, (hips.x, hips.y - 4.3, mid + 0.1), (hips.x, hips.y, mid), 40, w, h)


if "turnaround" in what:
    outfits.set_outfit("sweater_skirt")
    F.set_face(rig)
    for nm, d in (("front", 0), ("34", 35), ("side", 90), ("back", 180)):
        full(os.path.join(outd, f"ta_{nm}.png"), d)
if "outfits" in what:
    for o in outfits.OUTFITS:
        outfits.set_outfit(o)
        F.set_face(rig)
        full(os.path.join(outd, f"of_{o}_front.png"), 0)
        full(os.path.join(outd, f"of_{o}_back.png"), 180)
    outfits.set_outfit("sweater_skirt")
if "expressions" in what or "facetest" in what:
    turn(0)
    outfits.set_outfit("sweater_skirt")
    hb = rig.pose.bones["Head"]
    m = rig.matrix_world @ hb.matrix
    eyes = (rig.matrix_world @ rig.pose.bones["eye.L"].head + rig.matrix_world @ rig.pose.bones["eye.R"].head) / 2
    fwd = (m.to_3x3() @ hb.bone.matrix_local.to_3x3().inverted() @ Vector((0, -1, 0)))
    fwd.z = 0; fwd.normalize()
    tgt = eyes + Vector((0, 0, -0.035))
    cam = tgt + fwd * 0.62 + Vector((0, 0, 0.015))
    if "expressions" in what:
        for e in (os.environ.get("EXPR").split(",") if os.environ.get("EXPR") else F.EXPRESSIONS):
            F.set_face(rig, **F.EXPRESSIONS[e])
            shot(os.path.join(outd, f"ex_{e}.png"), tuple(cam), tuple(tgt), 85, 480, 600)
        F.set_face(rig)
    if "facetest" in what:
        # 1080x1920 face test (UPDATES 2026-11-28): neutral, talk, blink, smile, shock, sad
        for e in ("neutral", "talk", "blink", "smile", "shock", "sad"):
            F.set_face(rig, **F.EXPRESSIONS[e])
            shot(os.path.join(outd, f"ft_{e}.png"), tuple(cam + fwd * 0.12), tuple(tgt), 50, 1080, 1920)
        F.set_face(rig)
