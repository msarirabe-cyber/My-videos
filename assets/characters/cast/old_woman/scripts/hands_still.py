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


def three_views(prefix, centre, n, lat, fdir):
    """grip close-ups from 3 angles (UPDATES 2026-11-29 #6): thumb side, palm/front side, from above"""
    views = {"a": (lat * 0.8 - n * 0.2 + Vector((0, 0, 0.25))), "b": (-n * 0.8 + fdir * 0.2 + Vector((0, 0, 0.2))),
             "c": (-lat * 0.7 - n * 0.4 + Vector((0, 0, 0.45)))}      # opposite side (fingertips), slightly from above
    for k, d in views.items():
        loc = centre + d.normalized() * 0.34
        mhlook.render_settings(480, 480, spp); mhlook.camera(tuple(loc), tuple(centre), 55)
        sc.render.filepath = os.path.join(outd, f"{prefix}_{k}.png"); bpy.ops.render.render(write_still=True)


def want(k):
    return only is None or k in only


if want("relaxed"):
    res, FR = clip_pose("idle_still", lambda r: (r.frames[0] + r.frames[1]) // 2)
    hands.pose(rig, "Right", "relaxed")
    c, n, fdir, lat = hands.palm_frame(rig, "Right")
    loc = c + Vector((-0.05, -0.42, 0.06))
    mhlook.render_settings(480, 480, spp); mhlook.camera(tuple(loc), tuple(c), 55)
    sc.render.filepath = os.path.join(outd, "h_relaxed.png"); bpy.ops.render.render(write_still=True)
    res, FR = clip_pose("pass_object", best_reach)
if want("point"):
    res, FR = clip_pose("point", best_reach)
    hands.pose(rig, "Right", "point")
    c, n, fdir, lat = hands.palm_frame(rig, "Right")
    side_dir = (lat - Vector((0, 0, lat.z))).normalized() if abs(lat.z) < 0.9 else n
    tgt = c + fdir * 0.05
    loc = tgt + (side_dir * 0.9 + Vector((0, 0, 0.25))).normalized() * 0.42
    mhlook.render_settings(480, 480, spp); mhlook.camera(tuple(loc), tuple(tgt), 50)
    sc.render.filepath = os.path.join(outd, "h_point.png"); bpy.ops.render.render(write_still=True)
    res, FR = clip_pose("pass_object", best_reach)
for nm in ("fist",):
    if want(nm):
        hands.pose(rig, "Right", nm)
        c, n, fdir, lat = hands.palm_frame(rig, "Right")
        th = rig.matrix_world @ rig.pose.bones["RightHandThumb2"].head
        side_dir = (th - c); side_dir = (side_dir - n * side_dir.dot(n)).normalized()
        loc = c + (side_dir * 0.8 - n * 0.35 + Vector((0, 0, 0.3))).normalized() * 0.30
        mhlook.render_settings(480, 480, spp); mhlook.camera(tuple(loc), tuple(c + fdir * 0.03), 55)
        sc.render.filepath = os.path.join(outd, f"h_{nm}.png"); bpy.ops.render.render(write_still=True)
hands.pose(rig, "Right", "relaxed")

if want("mug"):
    res, FR = clip_pose("handshake", best_reach)
    c, n, fdir, lat = hands.palm_frame(rig, "Right", grip=True)
    mug, handle = props.mug()
    r = 0.04
    # mug axis along the hand's thumb-side axis, body against the palm
    Z = lat if lat.z >= 0 else -lat; X = n; Y = Z.cross(X)   # mug upright (opening up)
    rot = Matrix((X, Y, Z)).transposed().to_4x4()
    for push in np.arange(-0.004, 0.06, 0.001):
        mug.matrix_world = Matrix.Translation(c - fdir * 0.012 + n * (r + push) - Z * 0.045) @ rot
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
    three_views("g_mug", (c + mc) / 2, n, lat, fdir)
    bpy.data.objects.remove(handle); bpy.data.objects.remove(mug)
    hands.pose(rig, "Right", "relaxed")

if want("cane"):          # "handle" tile: a vertical grab bar held like a bus pole (thumb-up hand)
    res, FR = clip_pose("handshake", best_reach)
    c, n, fdir, lat = hands.palm_frame(rig, "Right", grip=True)
    bar = props.grab_bar()
    r = 0.016
    Z = lat; X = n; Y = Z.cross(X)
    rot = Matrix((X, Y, Z)).transposed().to_4x4()
    for push in np.arange(-0.004, 0.06, 0.001):
        bar.matrix_world = Matrix.Translation(c - fdir * 0.012 + n * (r + push)) @ rot
        bpy.context.view_layer.update()
        if hands.hand_gap(rig, "Right", [bar]) > 0.5:
            break
    g = hands.autogrip(rig, "Right", [bar])
    report["handle"] = {"fingers": g, "hand_min_gap_mm": round(hands.hand_gap(rig, "Right", [bar]), 1)}
    hm = c + n * 0.02
    loc = hm + Vector((0.15, -0.36, 0.10))
    mhlook.render_settings(480, 480, spp); mhlook.camera(tuple(loc), tuple(hm), 55)
    sc.render.filepath = os.path.join(outd, "h_cane.png"); bpy.ops.render.render(write_still=True)
    three_views("g_bar", hm, n, lat, fdir)
    bpy.data.objects.remove(bar)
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
    f2 = FR                      # same frame as hers (both clips are the same CMU handshake, both start at frame 1)
    sc.frame_set(f2)
    # freeze his right hand + fingers at this frame (drop their keys so the fit below survives the render)
    keep = {b: orig.pose.bones[b].rotation_quaternion.copy() for b in
            ["RightHand"] + [f"RightHand{F_}{k}" for F_ in hands.FINGERS for k in (1, 2, 3)] if b in orig.pose.bones}
    hact = orig.animation_data.action
    for fc in list(hact.fcurves):
        if fc.data_path.startswith('pose.bones["') and fc.data_path.split('"')[1] in keep:
            hact.fcurves.remove(fc)
    for b, q in keep.items():
        orig.pose.bones[b].rotation_mode = 'QUATERNION'; orig.pose.bones[b].rotation_quaternion = q
    bpy.context.view_layer.update()
    for pb in orig.pose.bones:
        if "Hand" in pb.name and any(k in pb.name for k in ("Index", "Middle", "Ring", "Pinky", "Thumb")):
            pass
    # turn him (about the vertical) so his palm faces hers and his fingers point the other way, then palms meet
    c1, n1, f1, l1 = hands.palm_frame(rig, "Right")
    c2, n2, f2v, l2 = hands.palm_frame(orig, "Right")
    def yaw(v):
        return math.atan2(v.y, v.x)
    want_dir = -(n1 * 0.7 + f1 * 0.3); have = n2 * 0.7 + f2v * 0.3
    dz = yaw(want_dir) - yaw(have)
    orig.matrix_world = Matrix.Translation(c2) @ Matrix.Rotation(dz, 4, 'Z') @ Matrix.Translation(-c2) @ orig.matrix_world
    bpy.context.view_layer.update()
    c2, n2, f2v, l2 = hands.palm_frame(orig, "Right")
    # fit his wrist so his palm faces hers (palm normals opposite) with the fingers pointing the other way
    hb = orig.pose.bones["RightHand"]
    cur = Matrix((n2, f2v, n2.cross(f2v))).transposed()
    tgt_n = -n1; tgt_f = (-f1 - (-f1).dot(tgt_n) * tgt_n).normalized()
    want_m = Matrix((tgt_n, tgt_f, tgt_n.cross(tgt_f))).transposed()
    Rw = (want_m @ cur.inverted()).to_4x4()
    mw = orig.matrix_world @ hb.matrix
    new = Matrix.Translation(mw.translation) @ Rw @ Matrix.Translation(-mw.translation) @ mw
    hb.matrix = orig.matrix_world.inverted() @ new
    bpy.context.view_layer.update()
    c2, n2, f2v, l2 = hands.palm_frame(orig, "Right")
    want_c = c1 + n1 * 0.032 + f1 * float(os.environ.get("HS_OFF", "0.0")) + l1 * float(os.environ.get("HS_LAT", "0.03"))
    print("HS_DEBUG before move: her c", tuple(round(x, 3) for x in c1), "his c", tuple(round(x, 3) for x in c2))
    orig.matrix_world = Matrix.Translation(want_c - c2) @ orig.matrix_world
    bpy.context.view_layer.update()
    obody = bpy.data.objects["Officer"]
    hands.pose(rig, "Right", "flat"); hands.pose(orig, "Right", "flat")
    # (palm-to-palm distance fixed above: 3.4 cm between the two palm centres = two palm half-thicknesses)
    # auto-grip against a whole second body is unreliable (open / masked meshes): fixed handshake curl on both hands
    hands.pose(rig, "Right", "shake"); hands.pose(orig, "Right", "shake")
    g1 = {"pose": "shake"}; g2 = {"pose": "shake"}
    report["handshake"] = {"her_fingers": g1, "his_fingers": g2,
                           "her_min_gap_mm": round(hands.hand_gap(rig, "Right", [obody]), 1),
                           "his_min_gap_mm": round(hands.hand_gap(orig, "Right", [bpy.data.objects["OldWoman"]], body=obody), 1)}
    sc.frame_set(sc.frame_current)
    _a = hands.palm_frame(rig, "Right"); _b = hands.palm_frame(orig, "Right")
    print("HS_DEBUG frame", sc.frame_current, "FR", FR, "palm dist cm", round((_a[0] - _b[0]).length * 100, 1),
          "normals dot", round(_a[1].dot(_b[1]), 2), "fingers dot", round(_a[2].dot(_b[2]), 2), "her c", tuple(round(x, 3) for x in _a[0]), "his c", tuple(round(x, 3) for x in _b[0]))
    c, n, fdir, lat = hands.palm_frame(rig, "Right")
    loc = c + (lat * 0.9 + Vector((0, 0, 0.35)) + (Vector((1, 0, 0)))).normalized() * 0.42
    mhlook.render_settings(480, 480, spp); mhlook.camera(tuple(loc), tuple(c), 55)
    sc.render.filepath = os.path.join(outd, os.environ.get("HS_NAME", "h_handshake") + ".png"); bpy.ops.render.render(write_still=True)
    if not os.environ.get("HS_NAME"):
        three_views("g_handshake", c + n * 0.017, n, lat, fdir)
json.dump(report, open(os.path.join(outd, "hands_report.json"), "w"), indent=1)
print("REPORT", json.dumps(report))
