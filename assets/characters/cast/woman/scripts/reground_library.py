"""Post-pass on the saved library (review round 2: feet floated 1-3 cm above the floor). Per action:
standing/walking clips -> ground() (whole body down so the planted shoe rests on the floor) + plant_floor()
(per-foot leg IK); seated/ladder clips -> plant_floor() only (hips stay on the seat); lying/falling clips untouched.
~/bpyenv/bin/python reground_library.py -- <woman.blend> <library.blend> <out part.blend> <out.json> names..."""
import bpy, sys, os, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import common, mocap, pipeline, libtools
a = sys.argv[sys.argv.index("--") + 1:]
src, lib, out, outj, names = a[0], a[1], a[2], a[3], a[4:]
LYING = {"fall_on_face", "fall_banana_slip", "fall_rug_pull", "get_up_from_floor", "get_up_from_floor_2", "lay_down",
         "sit_ground", "kneel", "surprised", "walk_stumble"}
bpy.ops.wm.open_mainfile(filepath=src)
import fnmatch
for x in [x for x in bpy.data.actions if x.name.startswith("woman__")]:
    bpy.data.actions.remove(x)
with bpy.data.libraries.load(lib) as (s, d):
    d.actions = [n for n in s.actions if n in names]
rig = common.rig(); pipeline.install()
fb = common.face_bones()
rep = {}
for an in names:
    act = bpy.data.actions[an]
    clip = an.replace("woman__", "")
    rig.animation_data_create(); rig.animation_data.action = act
    f0, f1 = int(act.frame_range[0]), int(act.frame_range[1])
    r = {}
    SEATED = {"typing_laptop", "tv_channel_surf", "drive"}
    if True:
        props = bool(act.get("prop_boxes")) or clip in SEATED
        if clip in LYING:
            r["ground_cm"] = libtools.ground(rig, act, f0, f1, upright_only=True)
        elif not props:
            r["ground_cm"] = libtools.ground(rig, act, f0, f1)
        res = mocap.Result(); res.T = mocap.Target(rig); res.frames = (f0, f1); res.rad = None; res.info = {}
        res.floor_z = 0.0
        keep = {k: act[k] for k in act.keys()}
        r["plant_cm"] = libtools.plant_floor(rig, res, an, strip=fb, reach=0.05 if props else 0.012)
        act = rig.animation_data.action
        for k, v in keep.items():
            act[k] = v
        libtools.compress(act)
    act.use_fake_user = True
    r["float_frames"] = len(libtools.float_frames2(rig, f0, f1))
    rep[an] = r
    print("REGROUND", an, r, flush=True)
    json.dump(rep, open(outj, "w"), indent=1)
rig.animation_data.action = None
bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
print("SAVED")
