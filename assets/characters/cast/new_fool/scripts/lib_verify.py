"""Authoritative QA of the FINAL files: new_fool.blend (rig + Limit Rotation constraints) + new_fool_mocap_library.blend.
Every library action is played on the final rig and scanned on the EVALUATED pose (what a video will render):
  mocap.check   - floor (skinned mesh), props (fitted seat/rung/steps), self-intersection capsules (re-checked on the
                  real mesh: > 1 cm inside = fail), knees backwards / elbows over-folded
  jitter        - UPDATES 2026-11-29 scan 1 (lib_tools.jitter)
  joint scan    - CLAUDE 10.2 anatomical angles (elbow, knee, wrist flex/deviation)
  feet          - planted feet: sole on the floor (+-1 cm), no slide (< 1 cm); contacts re-detected from the played motion
    ~/bpyenv/bin/python lib_verify.py -- <new_fool.blend> <library.blend> <out.json> <i> <n> [clip,clip]"""
import bpy, sys, os, json, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
import lib_tools as L, mocap, clip_sections as CS

a = sys.argv[sys.argv.index("--") + 1:]
src, lib, out, wi, wn = a[0], a[1], a[2], int(a[3]), int(a[4])
only = a[5].split(",") if len(a) > 5 else None
bpy.ops.wm.open_mainfile(filepath=src)
rig = bpy.data.objects["NewFool.rig"]
sc = bpy.context.scene
L.check_mode(rig)
with bpy.data.libraries.load(lib, link=False) as (s_, d_):
    names = sorted(n for n in s_.actions if n.startswith("new_fool__"))
    if only:
        names = [n for n in names if n[len("new_fool__"):] in only]
    names = names[wi::wn]
    d_.actions = names
    d_.collections = [f"props__{n[len('new_fool__'):]}" for n in names if f"props__{n[len('new_fool__'):]}" in s_.collections]
for c in d_.collections:
    if c is not None:
        sc.collection.children.link(c); c.hide_viewport = False
rig.animation_data_create()
T = mocap.Target(rig)
H = np.linalg.norm(T.head("Head") - T.head("LeftFoot")) + 0.1
report = {}
for act in d_.actions:
    clip = act.name[len("new_fool__"):]
    t0 = time.time()
    rig.animation_data.action = act
    f0, f1 = [int(x) for x in act.frame_range]
    # evaluated pose -> Result-like object for mocap.check
    Ms, hips = [], []
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        R3 = np.array(rig.matrix_world.to_3x3())
        Ms.append([R3 @ np.array(pb.matrix.to_3x3()) for pb in [rig.pose.bones[n] for n in T.bnames]])
        hips.append(np.array(rig.matrix_world @ rig.pose.bones["Hips"].head))
    res = mocap.Result()
    res.T, res.M, res.hips = T, np.array(Ms), np.array(hips)
    res.frames, res.floor_z, res.rad, res.action = (f0, f1), 0.0, None, act
    P = mocap.target_fk(T, res.M, res.hips)
    thr = 0.12 * H
    flags = {s: mocap.contacts(P[:, T.map[s + "Foot"]], 30, thr) for s in ("Left", "Right")}
    res.info = {"contacts": flags}
    col = bpy.data.collections.get(f"props__{clip}")
    props = list(col.objects) if col else []
    rep = mocap.check(rig, res, obstacles=props, every=1, verbose=False)
    md = L.mesh_self_depth(rig, res, {k: v[2] for k, v in rep["self"].items()}) if rep["self"] else {}
    selfs = {k: v[:2] for k, v in rep["self"].items() if md.get(k, 99) > 1.0}
    pos, rot, ang = L.sample(rig, f0, f1)
    jit = L.jitter(pos, rot)
    js = L.joint_scan(ang)
    lying = clip in CS.LYING
    ft = L.feet_scan(rig, res, every=1) if not lying else {"float_frames": [], "sink_frames": [], "slide_cm": 0.0}
    fails = {"floor": len(rep["floor"]), "props": sum(len(v) for v in rep["props"].values()),
             "self": sum(v[0] for v in selfs.values()), "joints": sum(len(v) for v in rep["joints"].values()),
             "jitter": jit["spikes"], "joint10.2": js["violations"],
             "feet": len(ft["float_frames"]) + len(ft["sink_frames"]) + (1 if ft["slide_cm"] > 1.0 else 0)}
    report[clip] = dict(frames=f1 - f0 + 1, fails=fails, total=sum(fails.values()),
                        floor=rep["floor"][:5], props={k: v[:3] for k, v in rep["props"].items()}, self=selfs,
                        self_mesh_depth_cm=md, knees_elbows=rep["joints"], jitter={k: jit[k] for k in ("acc_max_deg", "shake_max_mm", "shake_max_deg", "spikes")},
                        jitter_bad={k: v for k, v in jit["bones"].items() if v["bad"]},
                        joint_scan={"violations": js["violations"], "first": js["first"]},
                        feet={"float": ft["float_frames"][:5], "sink": ft["sink_frames"][:5], "slide_cm": round(ft["slide_cm"], 2)},
                        props_used=[o.name for o in props], seconds=round(time.time() - t0, 1))
    print("VERIFY", clip, "OK" if report[clip]["total"] == 0 else "FAIL", fails, flush=True)
    json.dump(report, open(out, "w"), indent=1)
print("VERIFY DONE", len(report))
