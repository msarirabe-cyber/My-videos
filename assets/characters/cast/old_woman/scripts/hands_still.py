"""hands.png tiles: relaxed, fist, pointing, mug grip (auto-grip), cane-handle grip (auto-grip), handshake with the
MakeHuman officer (assets/characters/mh_cast/officer.blend, stand-in for cast/officer).
~/bpyenv/bin/python hands_still.py -- old_woman.blend outdir [spp] [only,csv]"""
import bpy, sys, os, math, json
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", ".."))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(REPO, "mocap"))
a = sys.argv[sys.argv.index("--") + 1:]
src, outd = a[0], a[1]
spp = int(a[2]) if len(a) > 2 else 32
only = a[3].split(",") if len(a) > 3 else None
os.makedirs(outd, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=src)
import numpy as np
import mocap, mhlook, posefix, hands, props, face_ow as F
import look_old_woman as L
from mathutils import Vector, Matrix, Quaternion
mhlook.TEX = L.mhlook.TEX
rig = bpy.data.objects["OldWoman.rig"]
sc = bpy.context.scene
mhlook.stage()
report = {}


def best_reach(res, side="Right"):
    P = mocap.target_fk(res.T, res.M, res.hips)
    h = P[:, res.T.map[side + "Hand"]]; s = P[:, res.T.map[side + "Arm"]]
    return int(np.argmax(-(h[:, 1] - s[:, 1]) + 0.5 * h[:, 2])) + res.frames[0]


FINGERB = [f"{s_}Hand{F_}{k}" for s_ in ("Left", "Right") for F_ in hands.FINGERS for k in (1, 2, 3)]


def strip_fingers():
    act = rig.animation_data.action
    for fc in list(act.fcurves):
        if fc.data_path.startswith('pose.bones["') and fc.data_path.split('"')[1] in FINGERB:
            act.fcurves.remove(fc)


def clip_pose(clip, pick):
    seq = mocap.Sequence(fps=30); seq.add(clip)
    res = posefix.apply_clean(rig, seq, name="hp_" + clip)
    strip_fingers()
    fr = pick(res)
    sc.frame_set(fr)
    return res, fr


def thumb_up(res, side="Right"):
    best = None
    for f in range(res.frames[0], res.frames[1] + 1, 2):
        sc.frame_set(f)
        c, n, fdir, lat = hands.palm_frame(rig, side)
        sh = rig.matrix_world @ rig.pose.bones[side + "Arm"].head
        score = lat.z + 0.5 * max(0, -(c.y - sh.y)) - abs(fdir.z) * 0.5
        if best is None or score > best[0]:
            best = (score, f)
    return best[1]


res, FR = clip_pose("pass_object", best_reach)
F.set_face(rig, **F.EXPRESSIONS["neutral"])


def cam_on_hand(side, path, back=0.30, side_off=0.10, up=0.05, view="back"):
    c, n, fdir, lat = hands.palm_frame(rig, side)
    # look at the hand from the thumb side / slightly from the back of the hand
    d = (-n * 0.35 + lat * 0.9 + Vector((0, 0, 0.15))).normalized() if view == "back" else (n * 0.5 + lat * 0.9 + Vector((0, 0, 0.2))).normalized()
    loc = c + d * back
    mhlook.render_settings(480, 480, spp)
    mhlook.camera(tuple(loc), tuple(c + fdir * 0.03), 60)
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("DONE", path, flush=True)


def want(k):
    return only is None or k in only


for nm in ("relaxed", "fist", "point"):
    if want(nm):
        hands.pose(rig, "Right", nm)
        cam_on_hand("Right", os.path.join(outd, f"h_{nm}.png"))
hands.pose(rig, "Right", "relaxed")

if want("mug"):
    res, FR = clip_pose("handshake", best_reach)
    c, n, fdir, lat = hands.palm_frame(rig, "Right")
    mug, handle = props.mug()
    r = 0.04
    # mug axis along the hand's thumb-side axis, body against the palm
    Z = lat; X = n; Y = Z.cross(X)
    rot = Matrix((X, Y, Z)).transposed().to_4x4()
    for push in np.arange(0.010, 0.06, 0.002):
        mug.matrix_world = Matrix.Translation(c + n * (r + push) - Z * 0.045) @ rot
        bpy.context.view_layer.update()
        if hands.hand_gap(rig, "Right", [mug]) > 0.5:
            break
    g = hands.autogrip(rig, "Right", [mug, handle])
    report["mug"] = {"fingers": g, "hand_min_gap_mm": round(hands.hand_gap(rig, "Right", [mug, handle]), 1)}
    mc = mug.matrix_world @ Vector((0, 0, 0.045))
    hm = (c + mc) / 2
    loc = hm + Vector((0.15, -0.38, 0.12))
    mhlook.render_settings(480, 480, spp); mhlook.camera(tuple(loc), tuple(hm), 55)
    sc.render.filepath = os.path.join(outd, "h_mug.png"); bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(handle); bpy.data.objects.remove(mug)
    hands.pose(rig, "Right", "relaxed")

if want("cane"):
    res, FR = clip_pose("pass_object", best_reach)
    c, n, fdir, lat = hands.palm_frame(rig, "Right")
    cn = props.cane()
    tip = [o for o in bpy.data.objects if o.name.startswith("Cane_tip")][0]
    Xa = lat; Za = -n; Ya = Za.cross(Xa).normalized(); Za = Xa.cross(Ya)   # shaft hangs away from the palm
    rot = Matrix((Xa, Ya, Za)).transposed().to_4x4()
    for push in np.arange(0.006, 0.05, 0.002):
        cn.matrix_world = Matrix.Translation(c + n * (0.013 + push)) @ rot
        bpy.context.view_layer.update()
        if hands.hand_gap(rig, "Right", [cn]) > 0.5:
            break
    g = hands.autogrip(rig, "Right", [cn])
    report["cane"] = {"fingers": g, "hand_min_gap_mm": round(hands.hand_gap(rig, "Right", [cn]), 1)}
    loc = c + Vector((0.15, -0.40, 0.05))
    mhlook.render_settings(480, 480, spp); mhlook.camera(tuple(loc), tuple(c + n * 0.05), 55)
    sc.render.filepath = os.path.join(outd, "h_cane.png"); bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(tip); bpy.data.objects.remove(cn)
    hands.pose(rig, "Right", "relaxed")

if want("handshake"):
    # her: handshake clip at the moment the hand is furthest out
    seq = mocap.Sequence(fps=30); seq.add("handshake")
    res = posefix.apply_clean(rig, seq, name="hs_pose")
    strip_fingers()
    FR = best_reach(res)
    sc.frame_set(FR)
    # him: the copcar MakeHuman officer (append)
    ob = os.path.join(REPO, "assets", "characters", "mh_cast", "officer.blend")
    with bpy.data.libraries.load(ob) as (src_, dst_):
        dst_.objects = [n for n in src_.objects if n.startswith("Officer")]
    for o in dst_.objects:
        if o is not None:
            sc.collection.objects.link(o)
    orig = bpy.data.objects["Officer.rig"]
    sys.path.append(os.path.join(REPO, "assets", "characters", "mh_cast", "scripts"))
    import look_cast
    look_cast.apply("officer")
    mhlook.TEX = L.mhlook.TEX
    orig.matrix_world = Matrix.Translation((0, -1.0, 0)) @ Matrix.Rotation(math.pi, 4, 'Z')
    bpy.context.view_layer.update()
    seq2 = mocap.Sequence(fps=30); seq2.add("handshake")
    res2 = mocap.apply(orig, seq2, start_frame=1)
    P2 = mocap.target_fk(res2.T, res2.M, res2.hips)
    h2 = P2[:, res2.T.map["RightHand"]]
    f2 = int(np.argmax(-(h2[:, 1] - P2[:, res2.T.map["RightArm"], 1]) * -1 + 0.5 * h2[:, 2])) + 1
    sc.frame_set(f2)
    for pb in orig.pose.bones:
        if "Hand" in pb.name and any(k in pb.name for k in ("Index", "Middle", "Ring", "Pinky", "Thumb")):
            pass
    # move him so the two palms meet: his palm centre 3.2 cm in front of hers along her palm normal
    c1, n1, f1, l1 = hands.palm_frame(rig, "Right")
    c2, n2, f2v, l2 = hands.palm_frame(orig, "Right")
    want_c = c1 + n1 * 0.034
    orig.matrix_world = Matrix.Translation(want_c - c2) @ orig.matrix_world
    bpy.context.view_layer.update()
    obody = bpy.data.objects["Officer"]
    for push in np.arange(0.0, 0.04, 0.002):
        if hands.hand_gap(rig, "Right", [obody]) > 0.5:
            break
        orig.matrix_world = Matrix.Translation(n1 * 0.002) @ orig.matrix_world
        bpy.context.view_layer.update()
    g1 = hands.autogrip(rig, "Right", [obody])
    report["handshake"] = {"her_fingers": g1, "her_min_gap_mm": round(hands.hand_gap(rig, "Right", [obody]), 1)}
    c, n, fdir, lat = hands.palm_frame(rig, "Right")
    loc = c + (lat * 0.9 + Vector((0, 0, 0.35)) + (Vector((1, 0, 0)))).normalized() * 0.42
    mhlook.render_settings(480, 480, spp); mhlook.camera(tuple(loc), tuple(c), 55)
    sc.render.filepath = os.path.join(outd, "h_handshake.png"); bpy.ops.render.render(write_still=True)
json.dump(report, open(os.path.join(outd, "hands_report.json"), "w"), indent=1)
print("REPORT", json.dumps(report))
