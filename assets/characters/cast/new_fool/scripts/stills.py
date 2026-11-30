"""Stills for the New Fool (CAST_TASK deliverables), in the shared studio (studio.py).
    ~/bpyenv/bin/python stills.py -- <new_fool.blend> <outdir> <what> [spp]
what: turnaround | outfits | compare | faces
  turnaround -> body_<view>.png (front/34/side/back, neutral idle from the CMU idle clip, never a T-pose)
  outfits    -> outfit_<name>_<front|back>.png
  compare    -> nf_head_<view>.png / nf_body_<view>.png with the same cameras as ref_render.py (The Fool)
  faces      -> face_<preset>.png at 1080x1920 (UPDATES 2026-11-28 face test)"""
import bpy, sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import studio, face_ctl, look_fool, lib_tools as L, mocap
from mathutils import Vector, Matrix

a = sys.argv[sys.argv.index("--") + 1:]
src, out, what = a[0], a[1], a[2]
spp = int(a[3]) if len(a) > 3 else 32
os.makedirs(out, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=src)
rig = bpy.data.objects["NewFool.rig"]
sc = bpy.context.scene
seq = mocap.Sequence(30); seq.add("idle_still", start=0.5, end=11.0)
res = L.apply_clean(rig, seq, sigma=3.0)
def head_yaw(f):
    sc.frame_set(f)
    hm = (rig.matrix_world.to_3x3() @ rig.pose.bones["Head"].matrix.to_3x3())
    pm = (rig.matrix_world.to_3x3() @ rig.pose.bones["Hips"].matrix.to_3x3())
    fh = hm.col[2]                     # Head local Z = face forward on this rig
    a = math.degrees(math.atan2(fh.x, -fh.y))
    lh = rig.matrix_world @ rig.pose.bones["LeftUpLeg"].head; rh = rig.matrix_world @ rig.pose.bones["RightUpLeg"].head
    fp = (lh - rh).cross(Vector((0, 0, 1)))
    return abs(a - math.degrees(math.atan2(fp.x, -fp.y))) + abs(math.degrees(math.atan2(fp.x, -fp.y)))
F = min(range(res.frames[0] + 5, res.frames[1] - 5), key=head_yaw)
print("FRAME", F, head_yaw(F))
sc.frame_set(F)


def level_head():
    """small head turn (allowed on top of mocap): face straight ahead over the pelvis, chin level"""
    from mathutils import Quaternion
    pb = rig.pose.bones["Head"]
    lh = rig.matrix_world @ rig.pose.bones["LeftUpLeg"].head; rh = rig.matrix_world @ rig.pose.bones["RightUpLeg"].head
    fwd = (lh - rh).cross(Vector((0, 0, 1))).normalized()
    hm = rig.matrix_world.to_3x3() @ pb.matrix.to_3x3()
    cur = hm.col[2].normalized(); up = hm.col[1].normalized()
    q = cur.rotation_difference(fwd)
    q2 = (q @ up).rotation_difference(Vector((0, 0, 1)))
    qw = q2 @ q
    # world delta -> bone local
    bm = (rig.matrix_world.to_3x3() @ pb.matrix.to_3x3()).to_quaternion()
    pb.rotation_quaternion = pb.rotation_quaternion @ (bm.inverted() @ qw @ bm)
    pb.keyframe_insert("rotation_quaternion", frame=F)


level_head()
sc.frame_set(F)
face_ctl.pose(rig)
studio.render_settings(720, 1280, spp); studio.stage()
rig0 = rig.matrix_world.copy()
hips = rig.matrix_world @ rig.pose.bones["Hips"].head


def turn(deg):
    rig.matrix_world = Matrix.Translation(Vector((hips.x, hips.y, 0))) @ Matrix.Rotation(math.radians(deg), 4, 'Z') @ \
        Matrix.Translation(-Vector((hips.x, hips.y, 0))) @ rig0
    bpy.context.view_layer.update()


def shot(path):
    sc.render.filepath = path; bpy.ops.render.render(write_still=True); print("DONE", path, flush=True)


def eyes_mid():
    sc.frame_set(F)
    eL = rig.matrix_world @ rig.pose.bones["eye.L"].head; eR = rig.matrix_world @ rig.pose.bones["eye.R"].head
    return (eL + eR) / 2


VIEWS = {"front": 0, "34": 35, "side": 90, "back": 180}
if what == "turnaround":
    # the character is turned (not the camera): the studio key/rim light stays the same for every view
    for v, deg in VIEWS.items():
        turn(-deg)
        studio.camera((hips.x, hips.y, 0.92), 5.2, 0, 1.0, 50)
        shot(f"{out}/body_{v}.png")
    turn(0)
elif what == "outfits":
    for o in look_fool.OUTFITS:
        look_fool.set_outfit(rig, o)
        for v, deg in (("front", 0), ("back", 180)):
            turn(-deg)
            studio.camera((hips.x, hips.y, 0.92), 5.2, 0, 1.0, 50)
            shot(f"{out}/outfit_{o}_{v}.png")
    turn(0); look_fool.set_outfit(rig, "fool")
elif what == "compare":
    hc = eyes_mid() + Vector((0, 0.03, 0.0))
    for v in ("front", "34", "side"):
        studio.body_cam(v); shot(f"{out}/nf_body_{v}.png")
        studio.head_cam(v, hc); shot(f"{out}/nf_head_{v}.png")
elif what == "faces":
    studio.render_settings(1080, 1920, spp)
    em = eyes_mid()
    yaw = float(os.environ.get("FACE_YAW", "0"))
    studio.camera(em + Vector((0, 0.0, -0.045)), 0.55, yaw, em.z - 0.01, 55)
    presets = a[4].split(",") if len(a) > 4 else ["neutral", "smile", "big_smile", "grin", "shock", "sad", "angry",
                                                  "disgusted", "blink", "talk_open", "talk_O", "look_left", "look_right"]
    for p in presets:
        look = float(os.environ.get("FACE_LOOK", "0"))       # 3/4 close-ups: eyes on the camera
        v = face_ctl.values(p)
        if look and "look_x" not in v:
            v["look_x"] = look
        face_ctl.pose(rig, v); sc.frame_set(F)
        shot(f"{out}/face_{p}{os.environ.get('FACE_SUFFIX', '')}.png")
print("STILLS DONE", what)
