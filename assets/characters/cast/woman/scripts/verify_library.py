"""Independent re-check of the SAVED library: loads woman.blend + woman_mocap_library.blend fresh, plays every
woman__* action and runs all final scans again (jitter, joint limits, foot slide, mocap.check: floor / props / self /
knees+elbows). Props are rebuilt from action["prop_boxes"].
~/bpyenv/bin/python verify_library.py -- <woman.blend> <library.blend|-> <out.json> [action names...]"""
import bpy, sys, os, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
import common, mocap, pipeline, libtools, limits

a = sys.argv[sys.argv.index("--") + 1:]
src, lib, outj, names = a[0], a[1], a[2], a[3:]
bpy.ops.wm.open_mainfile(filepath=src)
if lib != "-":
    with bpy.data.libraries.load(lib) as (s, d):
        d.actions = [n for n in s.actions if (not names or n in names)]
rig = common.rig()
pipeline.install()
T = limits.table(rig)
acts = [x for x in bpy.data.actions if x.name.startswith("woman__") and (not names or x.name in names)]
out = {}
for act in sorted(acts, key=lambda x: x.name):
    rig.animation_data_create(); rig.animation_data.action = act
    f0, f1 = int(act.frame_range[0]), int(act.frame_range[1])
    res = mocap.Result()
    res.T = mocap.Target(rig); res.frames = (f0, f1); res.rad = None; res.info = {}; res.floor_z = 0.0
    res.action = act
    libtools.sync_result(rig, res)
    obst = []
    if "prop_boxes" in act and act["prop_boxes"]:
        boxes = json.loads(act["prop_boxes"])
        yaw = 0.0
        if any(k.startswith("Chair") for k in boxes):
            # chair parts are turned to face the way she sits (same maths as mocap.fit_chair)
            Tt = res.T; P = mocap.target_fk(Tt, res.M, res.hips)
            H = np.linalg.norm(Tt.head('Head') - Tt.head('LeftFoot')) + 0.1
            sf = mocap._seated_frames(Tt, P, H)
            if not len(sf):
                sf = np.nonzero(P[:, Tt.map['Hips'], 2] < 0.8 * Tt.head('Hips')[2])[0]
            fl = sf[np.argmin(P[sf, Tt.map['Hips'], 2])]
            fwd = mocap._facing(Tt, P, fl)
            kn = (P[fl, Tt.map['LeftLeg']] + P[fl, Tt.map['RightLeg']]) / 2
            kf = kn - P[fl, Tt.map['Hips']]; kf[2] = 0
            if np.linalg.norm(kf) > 0.05:
                fwd = kf / np.linalg.norm(kf)
            import math
            yaw = math.atan2(fwd[1], fwd[0]) - math.pi / 2
        for nm, v in boxes.items():
            if nm.startswith("Ladder"):
                continue          # rung orientation is not stored: ladder clips were checked live in the pipeline
            bpy.ops.mesh.primitive_cube_add(size=1, location=v[:3])
            o = bpy.context.object; o.name = nm; o.rotation_euler.z = yaw; o.scale = v[3:6]
            bpy.context.view_layer.update(); obst.append(o)
    sm = libtools.scan_motion(rig, f0, f1, T)
    sl = libtools.foot_slide(rig, f0, f1)
    fl = libtools.float_frames2(rig, f0, f1)
    chk = mocap.check(rig, res, obstacles=obst, floor_tol=0.01, verbose=False)
    r = dict(frames=[f0, f1], jitter_bad=len(sm["jitter_bad"]), joints={k: len(v) for k, v in sm["joints"].items()},
             slide_cm=sl, floor=len(chk["floor"]), props={k: len(v) for k, v in chk["props"].items()},
             self={k: v[0] for k, v in chk["self"].items()}, kneeelbow={k: len(v) for k, v in chk["joints"].items()},
             jitter_max={b: v[:2] for b, v in sm["jitter"].items()}, float=len(fl))
    r["fails"] = (r["jitter_bad"] + sum(r["joints"].values()) + r["floor"] + sum(r["props"].values())
                  + sum(r["self"].values()) + sum(r["kneeelbow"].values()) + sum(1 for v in sl.values() if v > 1.0) + r["float"])
    out[act.name] = r
    print("VERIFY", act.name, r["fails"], flush=True)
    for o in obst:
        bpy.data.objects.remove(o)
    json.dump(out, open(outj, "w"), indent=1)
