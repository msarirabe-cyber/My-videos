"""Phase B of the mocap library: every clip of mocap/clips.csv on the New Fool, cleaned, fixed and checked.
Per clip: lib_tools.apply_clean (smoothing, level head/spine, planted feet with stable knees) -> props fitted to the
motion (chair / ladder / steps) -> floor fix -> checks:
  mocap.check (floor, props, self-intersection, knees/elbows) | jitter scan (UPDATES 2026-11-29) |
  CLAUDE 10.2 anatomical joint scan on the evaluated pose (Limit Rotation constraints on) | feet sink/float/slide.
If a check fails, it is re-done with stronger smoothing (sigma 2.0 -> 2.6 -> 3.2) before it can be called BROKEN.
Saves action 'new_fool__<clip>' (+ prop objects in collection 'props__<clip>') to <out.blend>, report to <out.json>.
    ~/bpyenv/bin/python lib_build.py -- <new_fool.blend> <out.blend> <out.json> <i> <n> [clip,clip]"""
import bpy, sys, os, json, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
import lib_tools as L, mocap, clip_sections as CS, joint_limits

a = sys.argv[sys.argv.index("--") + 1:]
src, out_blend, out_json, wi, wn = a[0], a[1], a[2], int(a[3]), int(a[4])
only = a[5].split(",") if len(a) > 5 else None
bpy.ops.wm.open_mainfile(filepath=src)
rig = bpy.data.objects["NewFool.rig"]
scn = bpy.context.scene
L.check_mode(rig)
clips = [r["name"] for r in mocap.clip_index()]
# tested idles (CAST_TASK): built from real CMU clips + face blinks
SPECIAL = {"idle_stand": dict(clip="idle_still", start=0.5, end=11.0, speed=0.85, pingpong=False),
           "idle_sit": dict(clip="get_up_from_chair", start=0.0, end=1.5, speed=0.55, pingpong=True)}
clips += list(SPECIAL)
clips = ([c for c in clips if c in only] if only else clips)[wi::wn]

pm = bpy.data.materials.get("prop_wood") or bpy.data.materials.new("prop_wood")
pm.use_nodes = True
pm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.35, 0.22, 0.12, 1)


def fit_steps(res, name):
    """a step block under every raised floor contact of the feet (stairs clips)"""
    T = res.T
    P = mocap.target_fk(T, res.M, res.hips)
    rest_ank = T.head("LeftFoot")[2]
    flags = res.info["contacts"]
    parts = []
    for s in ("Left", "Right"):
        for a_, b_ in mocap._intervals(flags[s]):
            ank = P[a_:b_, T.map[s + "Foot"]].mean(0)
            ia = T.map[s + "Foot"]
            sole = L.sole_points(rig)[s]
            soles = [P[f, ia] + ((res.M[f, ia] @ T.R[ia].T) @ sole.T).T for f in range(a_, b_)]
            h = float(np.percentile([sp[:, 2].min() for sp in soles], 10))
            if h > 0.05:
                fwd = mocap._facing(T, P, (a_ + b_) // 2)
                yaw = np.arctan2(fwd[1], fwd[0]) - np.pi / 2
                top = h - 0.002
                allp = np.concatenate(soles)
                c = allp.mean(0); c[2] = top / 2
                parts.append(mocap._cube(f"{name}_step", c, (0.9, 0.30, top), yaw, pm))
    return parts


def props_for(clip, res):
    made = []
    try:
        if clip in CS.LADDER:
            made = list(mocap.fit_ladder(rig, res, pm))
        elif clip in CS.STAIRS:
            made = fit_steps(res, clip)
        else:
            P = mocap.target_fk(res.T, res.M, res.hips)
            H = np.linalg.norm(res.T.head("Head") - res.T.head("LeftFoot")) + 0.1
            if clip == "idle_sit":                      # seated the whole time: every frame is a seated frame
                _sf = mocap._seated_frames
                mocap._seated_frames = lambda T_, P_, H_: np.arange(len(P_))
                try:
                    made = list(mocap.fit_chair(rig, res, pm))
                finally:
                    mocap._seated_frames = _sf
            elif clip in CS.SEATED_HINT and len(mocap._seated_frames(res.T, P, H)):
                made = list(mocap.fit_chair(rig, res, pm))
            if clip in CS.STOOL:
                made += fit_steps(res, clip + "_rung")
    except Exception as ex:
        print("PROPFAIL", clip, ex)
    return made


report = {}
coll_all = []
for clip in clips:
    t0 = time.time()
    sp = SPECIAL.get(clip)
    b = mocap.load_clip(sp["clip"] if sp else clip)
    length = (len(b.local) - 1) * b.frame_time
    s, e = (sp["start"], sp["end"]) if sp else CS.section(clip, length)
    best = None
    for attempt, sigma in enumerate((2.0, 2.6, 3.2)):
        for o in list(bpy.data.objects):
            if o.name.startswith(f"props__{clip}") or o.get("prop_of") == clip:
                bpy.data.objects.remove(o)
        seq = mocap.Sequence(30)
        seq.add(sp["clip"] if sp else clip, start=s, end=e, speed=sp["speed"] if sp else 1.0)
        res = L.apply_clean(rig, seq, sigma=max(sigma, 3.0) if sp else sigma, level=clip not in CS.NO_LEVEL,
                            name=f"new_fool__{clip}", pingpong=bool(sp and sp["pingpong"]),
                            floor_only=clip not in (CS.LADDER | CS.STAIRS | CS.STOOL), plant=clip not in CS.LYING)
        props = props_for(clip, res)
        for p in props:
            p["prop_of"] = clip
        if clip in CS.STAIRS | CS.STOOL:
            L.lift_over(rig, res, [p for p in props if 'step' in p.name] if clip in CS.STOOL else props)
        L.fix_hands_exact(rig, res, props)
        if sp:
            L.key_blinks(rig, res)
        lift = L.fix_floor_keys(rig, res) if clip in CS.FLOOR else 0.0
        if lift > 0.003 and clip not in CS.LYING:
            # the hips were lifted (butt/knee/hands touching the floor): plant the feet again with that lift built in
            extra = res.lift.copy()
            for o in props:
                bpy.data.objects.remove(o)
            bpy.data.actions.remove(res.action)
            res = L.apply_clean(rig, seq, sigma=max(sigma, 3.0) if sp else sigma, level=clip not in CS.NO_LEVEL,
                                name=f"new_fool__{clip}", pingpong=bool(sp and sp["pingpong"]),
                                floor_only=clip not in (CS.LADDER | CS.STAIRS | CS.STOOL), plant=True, extra_lift=extra)
            props = props_for(clip, res)
            for p in props:
                p["prop_of"] = clip
            lift2 = L.fix_floor_keys(rig, res)
            lift = max(lift, lift2)
        rep = mocap.check(rig, res, obstacles=props, every=1, verbose=False)
        # capsule self-flags are only rough: confirm them on the real skinned mesh (> 1 cm inside = real)
        mesh_depth = L.mesh_self_depth(rig, res, {k: v[2] for k, v in rep["self"].items()}) if rep["self"] else {}
        rep["self"] = {k: v for k, v in rep["self"].items() if mesh_depth.get(k, 99) > 1.0}
        pos, rot, ang = L.sample(rig, *res.frames)
        jit = L.jitter(pos, rot)
        js = L.joint_scan(ang)
        ft = L.feet_scan(rig, res, every=2) if clip not in CS.LYING else {"float_frames": [], "sink_frames": [], "slide_cm": 0.0}
        fails = {"floor": len(rep["floor"]), "props": sum(len(v) for v in rep["props"].values()),
                 "self": sum(v[0] for v in rep["self"].values()), "joints": sum(len(v) for v in rep["joints"].values()),
                 "jitter": jit["spikes"], "joint10.2": js["violations"],
                 "feet": len(ft["float_frames"]) + len(ft["sink_frames"]) + (1 if ft["slide_cm"] > 1.0 else 0)}
        r = dict(section=[round(s, 2), round(e, 2)], frames=res.frames[1] - res.frames[0] + 1, sigma=sigma,
                 floor_lift_cm=round(lift * 100, 1), fails=fails, total=sum(fails.values()),
                 check={"floor": rep["floor"][:5], "props": {k: v[:3] for k, v in rep["props"].items()},
                        "self": {k: v[:2] for k, v in rep["self"].items()}, "joints": {k: v[:5] for k, v in rep["joints"].items()},
                        "slide_cm": rep["slide_cm"]},
                 jitter={k: jit[k] for k in ("acc_max_deg", "shake_max_mm", "shake_max_deg", "spikes")},
                 jitter_bad={k: v for k, v in jit["bones"].items() if v["bad"]},
                 joint_scan={"violations": js["violations"], "first": js["first"], "range": js["range"]},
                 feet={"float": ft["float_frames"][:5], "sink": ft["sink_frames"][:5], "slide_cm": round(ft["slide_cm"], 2)},
                 props=[p.name for p in props], seconds=round(time.time() - t0, 1), self_mesh_depth_cm=mesh_depth)
        if best is None or r["total"] < best[0]["total"]:
            if best is not None:
                old = best[1]
                if old and old.name in bpy.data.actions and old != res.action:
                    bpy.data.actions.remove(old)
            best = (r, res.action, [p.name for p in props])
        else:
            bpy.data.actions.remove(res.action)
        if r["total"] == 0:
            break
    r, act, pnames = best
    act.name = f"new_fool__{clip}"
    act.use_fake_user = True
    act["clip"] = clip; act["section_s"] = r["section"]; act["frames"] = r["frames"]
    act["props"] = ",".join(pnames)
    # keep only the props of the kept attempt
    keep = [bpy.data.objects[n] for n in pnames if n in bpy.data.objects]
    for o in list(bpy.data.objects):
        if o.get("prop_of") == clip and o not in keep:
            bpy.data.objects.remove(o)
    for i, o in enumerate(keep):
        o.name = f"props__{clip}__{i}"
    coll_all += keep
    r["status"] = "OK" if r["total"] == 0 else "CHECK"
    report[clip] = r
    print("CLIP", clip, r["status"], r["fails"], r["sigma"], r["seconds"], "s", flush=True)
    json.dump(report, open(out_json, "w"), indent=1)

acts = {bpy.data.actions[f"new_fool__{c}"] for c in report}
ids = set(acts) | set(coll_all) | {o.data for o in coll_all} | ({pm} if coll_all else set())
bpy.data.libraries.write(out_blend, ids, fake_user=True, compress=True)
print("WROTE", out_blend, len(acts))
