"""Videos for the kid (Cycles, low samples + denoise, no motion blur, no text):
  library : mocap_library.mp4 - ~1.2 s of every kid__<clip> action (the busiest part of each clip), props rebuilt
            from the action's stored prop list, 3/4 front camera following the hips. Order = clips.csv (README).
  test    : mocap_test.mp4 - walk -> sit down on a fitted chair -> stand -> wave, with a smile and blinks.
~/bpyenv/bin/python video_kid.py -- <kid.blend> <library.blend|-> <framesdir> <mode> [W] [samples] [clips]"""
import bpy, sys, os, math, json
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.join(HERE, "..", "..", "..", "..", "..")
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(REPO, "mocap"))
import numpy as np
from mathutils import Vector, Matrix
import mocap, mocap_patch, kidmotion, look_kid, mhlook, face_kid, rig_kid

mocap_patch.install(mocap); kidmotion.install(mocap)
a = sys.argv[sys.argv.index("--") + 1:]
src, libf, outd, mode = a[0], a[1], a[2], a[3]
W = int(a[4]) if len(a) > 4 else 540
spp = int(a[5]) if len(a) > 5 else 6
os.makedirs(outd, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=src)
rig = bpy.data.objects["Kid.rig"]
for _pb in rig.pose.bones:
    _pb.rotation_mode = 'QUATERNION'
look_kid.apply()
sc = bpy.context.scene
mhlook.stage()
mhlook.render_settings(W, int(W * 16 / 9), spp)
sc.cycles.use_denoising = True
sc.render.use_motion_blur = False
for o in bpy.data.objects:
    for md in getattr(o, "modifiers", []):
        if md.type == 'SUBSURF':
            md.render_levels = 1
back = bpy.data.objects.get("Backdrop")
if back:                                      # bigger studio floor so walks/runs stay on it
    back.scale = (4, 4, 1.0)
grey = bpy.data.materials.new("Prop"); grey.use_nodes = True
grey.node_tree.nodes["Principled BSDF"].inputs['Base Color'].default_value = (0.42, 0.3, 0.2, 1)
grey.node_tree.nodes["Principled BSDF"].inputs['Roughness'].default_value = 0.5
cam_state = {"p": None}


def follow_cam(f, view=(-0.55, -1.0, 0.18), dist=3.6, smooth=0.0):
    h = rig.matrix_world @ rig.pose.bones["Hips"].head
    tgt = Vector((h.x, h.y, 0.62))
    d = Vector(view).normalized()
    p = tgt + d * dist
    mhlook.camera(tuple(p), tuple(tgt), 40)


def build_props(plist):
    objs = []
    for name, loc, dims, rz in plist:
        bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
        o = bpy.context.object; o.name = "P_" + name
        o.scale = dims; o.rotation_euler.z = rz
        bev = o.modifiers.new("b", 'BEVEL'); bev.width = 0.006; bev.segments = 2
        o.data.materials.append(grey)
        objs.append(o)
    return objs


frame_no = [0]


def out(f):
    sc.frame_set(f)
    sc.render.filepath = os.path.join(outd, f"{frame_no[0]:05d}.png")
    bpy.ops.render.render(write_still=True)
    frame_no[0] += 1


if mode == "library":
    acts = {}
    for lf in libf.split(","):
        with bpy.data.libraries.load(lf) as (s_, d_):
            d_.actions = [n for n in s_.actions if n.startswith("kid__")]
        acts.update({x.name: x for x in d_.actions if x})
    clips = a[6].split(",") if len(a) > 6 else [r.split(",")[0] for r in open(os.path.join(REPO, "mocap", "clips.csv")).read().splitlines()[1:]]
    clips = clips + ["idle_stand", "idle_sit"]
    seg_len = 36            # 1.2 s at 30 fps, rendered every 2nd frame -> 15 fps video
    timeline = []
    rig.animation_data_create()
    for clip in clips:
        act = acts.get("kid__" + clip)
        if act is None:
            print("MISSING", clip); continue
        rig.animation_data.action = act
        f0, f1 = [int(x) for x in act.frame_range]
        # busiest window: biggest summed joint speed (hands + feet + head)
        pts = []
        for f in range(f0, f1 + 1):
            sc.frame_set(f)
            pts.append([tuple(rig.pose.bones[b].head) for b in ("LeftHand", "RightHand", "LeftFoot", "RightFoot", "Head", "Hips")])
        pts = np.array(pts)
        sp = np.linalg.norm(np.diff(pts, axis=0), axis=-1).sum(-1)
        if len(sp) > seg_len:
            cs = np.convolve(sp, np.ones(seg_len), 'valid')
            s0 = f0 + int(np.argmax(cs))
        else:
            s0 = f0
        s1 = min(f1, s0 + seg_len)
        props = build_props(json.loads(act.get("props", "[]")))
        face_kid.set_controls(rig, {})
        timeline.append((clip, frame_no[0], s0, s1))
        for f in range(s0, s1 + 1, 2):
            sc.frame_set(f); follow_cam(f); out(f)
        for o in props:
            bpy.data.objects.remove(o)
        print("SEG", clip, s0, s1, flush=True)
    json.dump(timeline, open(os.path.join(outd, "timeline.json"), "w"))
elif mode == "test":
    seq = mocap.Sequence(fps=30)
    seq.add("walk", start=0.3, end=2.2)
    seq.add("sit_down_get_up", start=0.3, end=5.6, blend=0.5)
    seq.add("wave_hello", start=0.0, end=2.3, blend=0.5, turn=0)
    res = mocap.apply(rig, seq, start_frame=1, at=(0, 0.9), heading=0, name="kid__test")
    res.M = kidmotion.upright(mocap, res.T, res.M, res.hips)
    res.M = kidmotion.smooth_upper(mocap, res.T, res.M, 1.6)
    res.M, res.hips = kidmotion.smooth_hips(mocap, res.T, res.M, res.hips, 1.5)
    mocap.write_action(res.T, res.M, res.hips, 1, "kid__test")
    res.action = rig.animation_data.action
    chair = mocap.fit_chair(rig, res, grey)
    mocap.fix_hands(rig, res, chair)
    act = rig.animation_data.action
    kidmotion.strip_bones(rig, face_kid.face_bones())
    kidmotion.relax_fingers(rig, 1)
    kidmotion.smooth_action(rig, act, 1.5)
    rig_kid.clamp_action(rig, act)
    rep = mocap.check(rig, res, obstacles=chair, verbose=True)
    import scan_kid
    S = scan_kid.scan(rig, res.frames[0], res.frames[1], res.info.get("contacts"), 0.0)
    json.dump({"check": {k: (v if k != "props" else {kk: len(vv) for kk, vv in v.items()}) for k, v in rep.items() if k != "slide_cm"},
               "scan": S}, open(os.path.join(outd, "test_report.json"), "w"), default=str, indent=1)
    F = res.frames[1]
    # face: neutral, blinks every ~2.5 s, smile while waving (the last clip), eased
    nwave = int(2.3 * 30)
    fw = F - nwave
    face_kid.key_controls(rig, 1, {})
    for b in range(40, F - 10, 75):
        face_kid.key_blink(rig, b, {"smile": 1.0} if b > fw else {})
    face_kid.key_controls(rig, fw - 6, {})
    face_kid.key_controls(rig, fw + 8, {"smile": 1.0})
    face_kid.key_controls(rig, F, {"smile": 1.0})
    face_kid.ease_all(rig)
    # camera: one continuous eased move, 3/4 front, framing the kid and the chair
    ch = chair[0].matrix_world.translation
    for f in range(1, F + 1):
        sc.frame_set(f)
        h = rig.matrix_world @ rig.pose.bones["Hips"].head
        t = (f - 1) / (F - 1)
        tgt = Vector((h.x * 0.6 + ch.x * 0.4, h.y * 0.6 + ch.y * 0.4, 0.6 + 0.08 * math.sin(t * math.pi)))
        ang = math.radians(-35 + 30 * (3 * t * t - 2 * t * t * t))
        p = tgt + Vector((math.sin(ang), -math.cos(ang), 0.06)) * (3.3 - 0.5 * t)
        mhlook.camera(tuple(p), tuple(tgt), 40)
        sc.render.filepath = os.path.join(outd, f"{f - 1:05d}.png")
        bpy.ops.render.render(write_still=True)
    print("TEST frames", F)
