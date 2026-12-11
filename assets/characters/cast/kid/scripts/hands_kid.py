"""hands.png renders: relaxed, fist, pointing, cup grip, handle grip, handshake with an adult stand-in (mh_cast Officer).
Grips use the auto-grip method (grip.py from copcar_short): each finger joint curls step by step and stops when its
phalanx touches the object (UPDATES 2026-11-29 HOW TO MAKE HANDS ACTUALLY HOLD THINGS). Finger radii scaled to a child.
~/bpyenv/bin/python hands_kid.py -- <kid.blend> <outdir> [samples]"""
import bpy, sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.join(HERE, "..", "..", "..", "..", "..")
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(REPO, "mocap"))
import numpy as np
from mathutils import Vector, Matrix, Quaternion
import mocap, mocap_patch, kidmotion, look_kid, mhlook, face_kid, grip, json

mocap_patch.install(mocap); kidmotion.install(mocap)
a = sys.argv[sys.argv.index("--") + 1:]
src, outd = a[0], a[1]
spp = int(a[2]) if len(a) > 2 else 32
only = a[3].split(",") if len(a) > 3 else None
os.makedirs(outd, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=src)
rig = bpy.data.objects["Kid.rig"]
for _pb in rig.pose.bones:
    _pb.rotation_mode = 'QUATERNION'
look_kid.apply("hoodie_jeans")
grip.RAD = {k: v * 0.9 for k, v in grip.RAD.items()}       # child fingers (skin radius around the bone)
sc = bpy.context.scene
FING = ("Index", "Middle", "Ring", "Pinky")


def pose_from_clip(r, clip, side="Right", at=(0, 0), heading=0):
    """retarget a clip and freeze the frame where `side` hand reaches farthest forward"""
    seq = mocap.Sequence(fps=30); seq.add(clip)
    res = mocap.apply(r, seq, start_frame=1, at=at, heading=heading)
    res.M = kidmotion.upright(mocap, res.T, res.M, res.hips)
    P = mocap.target_fk(res.T, res.M, res.hips)
    fw = np.array([math.sin(math.radians(-(heading or 0))), -math.cos(math.radians(heading or 0)), 0]) if heading is not None else np.array([0, -1.0, 0])
    f = int(np.argmax((P[:, res.T.j(side + "Hand")] - P[:, res.T.j("Hips")]) @ fw))
    mocap.write_action(res.T, res.M[f:f + 1], res.hips[f:f + 1], 1, "pose_" + clip)
    act = r.animation_data.action
    for fc in list(act.fcurves):          # free fingers + face for hand-made finger poses / expressions
        n = fc.data_path.split('"')[1] if '"' in fc.data_path else ""
        if "Hand" in n and n not in ("LeftHand", "RightHand") or n in face_kid.face_bones():
            act.fcurves.remove(fc)
    sc.frame_set(1)
    return f


def set_fingers(r, side, curls, thumb):
    for F, angs in curls.items():
        for k, ang in zip((1, 2, 3), angs):
            pb = r.pose.bones[f"{side}Hand{F}{k}"]
            pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = Quaternion((1, 0, 0), math.radians(ang))
    for k, (ax, ang) in zip((1, 2, 3), thumb):
        pb = r.pose.bones[f"{side}HandThumb{k}"]
        pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = Quaternion(ax, math.radians(ang))
    bpy.context.view_layer.update()


def palm(r, side):
    """world palm centre (on the skin) and palm normal (MakeHuman: palm = -X right hand / +X left hand)"""
    h = r.pose.bones[side + "Hand"]; m = r.pose.bones[side + "HandMiddle1"]
    mw = r.matrix_world
    X = (mw.to_3x3() @ h.matrix.to_3x3() @ Vector((1, 0, 0))).normalized()
    n = -X if side == "Right" else X
    c = mw @ (h.head.lerp(m.head, 0.6))
    fwd = (mw @ m.head - mw @ h.head).normalized()
    return c, n, fwd


def cam_on_hand(r, side, dist=0.28, view=(0.6, -1.0, 0.35), center=None):
    c, n, fwd = palm(r, side)
    tgt = center or c
    d = Vector(view).normalized()
    mhlook.camera(tuple(tgt + d * dist), tuple(tgt), 60)


def render(name):
    if only and name not in only:
        return
    sc.render.filepath = os.path.join(outd, f"hand_{name}.png")
    bpy.ops.render.render(write_still=True)
    print("DONE", name, flush=True)


def cylinder(name, r_, h_, center, axis, mat_rgb):
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=r_, depth=h_, location=center)
    o = bpy.context.object; o.name = name
    o.rotation_euler = Vector(axis).to_track_quat('Z', 'Y').to_euler()
    bpy.ops.object.shade_smooth()
    bev = o.modifiers.new("b", 'BEVEL'); bev.width = 0.002; bev.segments = 3
    m = bpy.data.materials.new(name + "_m"); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]; b.inputs['Base Color'].default_value = (*mat_rgb, 1)
    b.inputs['Roughness'].default_value = 0.35
    o.data.materials.append(m)
    bpy.context.view_layer.update()
    return o


mhlook.stage(); mhlook.render_settings(720, 720, spp)
face_kid.set_controls(rig, {})
report = {}
f_hs = pose_from_clip(rig, "handshake")
# 1 relaxed, 2 fist, 3 pointing (arm reaching forward from the real handshake mocap frame)
set_fingers(rig, "Right", {"Index": (20, 30, 18), "Middle": (25, 36, 20), "Ring": (30, 40, 24), "Pinky": (36, 46, 28)},
            [((1, 0, 0), 5), ((1, 0, 0), 12), ((1, 0, 0), 15)])
cam_on_hand(rig, "Right"); render("1_relaxed")
set_fingers(rig, "Right", {"Index": (80, 95, 55), "Middle": (82, 95, 55), "Ring": (84, 95, 55), "Pinky": (86, 95, 55)}, [((1, 0, 0), 35), ((1, 0, 0), 45), ((1, 0, 0), 30)])
cam_on_hand(rig, "Right"); render("2_fist")
set_fingers(rig, "Right", {"Index": (0, 3, 2), "Middle": (85, 100, 70), "Ring": (88, 100, 70), "Pinky": (90, 100, 70)},
            [((1, 0, 0), 20), ((1, 0, 0), 35), ((1, 0, 0), 30)])
c_, n_, f_ = palm(rig, "Right")
mhlook.camera(tuple(c_ - n_ * 0.3 + Vector((0, 0, 0.08))), tuple(c_ + f_ * 0.04), 60); render("3_pointing")
# 4 cup: cylinder r 3.6 cm along the hand's thumb-pinky axis, touching the palm
set_fingers(rig, "Right", {F: (0, 0, 0) for F in FING}, [((1, 0, 0), 0)] * 3)
c, n, fwd = palm(rig, "Right")
side_ax = n.cross(fwd).normalized()
R = 0.036
cup = cylinder("Cup", R, 0.095, c + n * (R + 0.013) + fwd * 0.012, side_ax, (0.85, 0.85, 0.82))
report["cup"] = grip.autogrip(rig, "Right", [cup], step=2.0)
report["cup_contact_m"] = grip.contact_report(rig, "Right", [cup])
cam_on_hand(rig, "Right", 0.32, (0.9, -0.8, 0.45), c + n * 0.03); render("4_cup")
bpy.data.objects.remove(cup)
# 5 handle: bar r 1.3 cm across the palm
set_fingers(rig, "Right", {F: (0, 0, 0) for F in FING}, [((1, 0, 0), 0)] * 3)
c, n, fwd = palm(rig, "Right")
side_ax = n.cross(fwd).normalized()
bar = cylinder("Handle", 0.013, 0.16, c + n * 0.027 + fwd * 0.025, side_ax, (0.12, 0.12, 0.13))
report["handle"] = grip.autogrip(rig, "Right", [bar], step=2.0)
report["handle_contact_m"] = grip.contact_report(rig, "Right", [bar])
cam_on_hand(rig, "Right", 0.3, (0.7, -0.9, 0.4), c + n * 0.02); render("5_handle")
bpy.data.objects.remove(bar)
# 6 handshake with an adult stand-in (mh_cast Officer, same MakeHuman rig) - his right hand meets the kid's
set_fingers(rig, "Right", {F: (0, 0, 0) for F in FING}, [((1, 0, 0), 0)] * 3)
lib = os.path.join(REPO, "assets", "characters", "mh_cast", "officer.blend")
with bpy.data.libraries.load(lib) as (src_, dst):
    dst.objects = [o for o in src_.objects]
off = [o for o in dst.objects if o]
for o in off:
    sc.collection.objects.link(o)
orig = bpy.data.objects["Officer.rig"]
sys.path.insert(0, os.path.join(REPO, "assets", "characters", "mh_cast", "scripts"))
import look_cast
look_cast.mhlook.TEX = os.path.join(REPO, "assets", "characters", "mh_cast", "textures")
try:
    look_cast.apply("officer")
except Exception as e:
    print("officer look:", e)
look_kid.mhlook.TEX = os.path.join(HERE, "..", "textures")
orig.location.x += 0.6; orig.location.y -= 0.65
orig.rotation_euler.z = math.pi            # face the kid
bpy.context.view_layer.update()
pose_from_clip(orig, "handshake", at=None, heading=180)
set_fingers(orig, "Right", {F: (0, 0, 0) for F in FING}, [((1, 0, 0), 0)] * 3)
# move the officer so his palm sits 1 cm in front of the kid's palm, palms facing
ck, nk, fk = palm(rig, "Right")
co, no, fo = palm(orig, "Right")
# rotate about Z so the palm normals oppose (horizontal parts)
a1 = math.atan2(no.y, no.x); a2 = math.atan2(-nk.y, -nk.x)
orig.rotation_euler.z += (a2 - a1)
bpy.context.view_layer.update()
co, no, fo = palm(orig, "Right")
orig.location += (ck + nk * 0.028) - co
bpy.context.view_layer.update()
body_k = [bpy.data.objects["Kid"]]
body_o = [o for o in bpy.data.objects if o.name == "Officer"]
report["hs_kid"] = grip.autogrip(rig, "Right", body_o, step=2.0)
report["hs_officer"] = grip.autogrip(orig, "Right", body_k, step=2.0)
report["hs_contact_kid"] = grip.contact_report(rig, "Right", body_o)
ck, nk, fk = palm(rig, "Right")
cam_on_hand(rig, "Right", 0.55, (-0.5, -1.0, 0.45), ck + nk * 0.014); render("6_handshake")
cam_on_hand(rig, "Right", 0.45, (1.0, 0.1, 0.5), ck + nk * 0.014); render("7_handshake_side")
json.dump({k: {kk: (list(vv) if isinstance(vv, tuple) else vv) for kk, vv in v.items()} for k, v in report.items()},
          open(os.path.join(outd, "hands_report.json"), "w"), indent=1, default=str)
print("HANDS OK")
