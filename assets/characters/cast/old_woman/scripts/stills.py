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
seq = mocap.Sequence(fps=30); seq.add("idle_still", start=0.0, end=8.0)
res = posefix.apply_clean(rig, seq, name="still_pose")
FR = posefix.best_front_frame(rig, res)
sc.frame_set(FR)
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
    outfits.set_outfit("cardigan_skirt")
    F.set_face(rig)
    for nm, d in (("front", 0), ("34", 35), ("side", 90), ("back", 180)):
        full(os.path.join(outd, f"ta_{nm}.png"), d)
if "outfits" in what:
    for o in outfits.OUTFITS:
        outfits.set_outfit(o)
        F.set_face(rig)
        full(os.path.join(outd, f"of_{o}_front.png"), 0)
        full(os.path.join(outd, f"of_{o}_back.png"), 180)
    outfits.set_outfit("cardigan_skirt")
if "expressions" in what or "facetest" in what:
    turn(0)
    outfits.set_outfit("cardigan_skirt")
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
