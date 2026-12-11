"""mocap_test.mp4 (CAST_TASK): 6 s test reel from the checked library actions - walk (2 s), wave with a smile and a
blink (2 s), sit down on the fitted chair (2 s, blink). Three shots, hard cuts (test reel, not a video).
~/bpyenv/bin/python mocap_test.py -- <lead_man.blend> <libdir> <outdir> [spp] [res_y]"""
import bpy, sys, os, math, json
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
a = sys.argv[sys.argv.index("--") + 1:]
src, lib, outd = a[0], a[1], a[2]
spp = int(a[3]) if len(a) > 3 else 10
ry = int(a[4]) if len(a) > 4 else 960
bpy.ops.wm.open_mainfile(filepath=src)
import lead, look_common
from mathutils import Vector
os.makedirs(outd, exist_ok=True)
R = lead.rig()
sc = bpy.context.scene
lead.set_outfit(R, "hoodie")
lead.relax_hands(R)
look_common.studio(sc, spp, ry * 9 // 16, ry)
sc.render.threads_mode = 'FIXED'; sc.render.threads = int(os.environ.get("THREADS", "2"))
fd = os.path.join(outd, "_mt"); os.makedirs(fd, exist_ok=True)
SHOTS = [  # clip, start s, frames, face keys (frame offset, controls), blinks (offsets), camera offset
    ("walk", 1.0, 60, [(0, {})], [24], Vector((-2.4, -3.4, 0.3))),
    ("wave", 0.9, 60, [(0, {}), (10, {"smile_L": 0.55, "smile_R": 0.55, "cheeks_up": 0.25, "brow_up_L": 0.1,
                                      "brow_up_R": 0.1}), (59, {"smile_L": 0.55, "smile_R": 0.55, "cheeks_up": 0.25})],
     [30], Vector((-1.6, -2.6, 0.25))),
    ("sit_down_get_up", 0.4, 60, [(0, {"smile_L": 0.3, "smile_R": 0.3}), (59, {"smile_L": 0.3, "smile_R": 0.3})],
     [40], Vector((-2.0, -2.8, 0.2))),
]
k = 0
report = {}
for clip, t0, n, face, blinks, off in SHOTS:
    with bpy.data.libraries.load(os.path.join(lib, clip + ".blend")) as (s_, d_):
        d_.actions = list(s_.actions); d_.collections = list(s_.collections)
    act = d_.actions[0].copy()
    if d_.collections:
        sc.collection.children.link(d_.collections[0])
    R.animation_data_create(); R.animation_data.action = act
    f0 = int(act.frame_range[0] + t0 * 30)
    for df, v in face:
        lead.key_controls(R, v, f0 + df)
    for df in blinks:
        base = {}
        lead.key_blink(R, f0 + df)
    for fc in act.fcurves:
        if fc.data_path.startswith('["'):
            for kp in fc.keyframe_points:
                kp.interpolation = 'BEZIER'
    hp = []
    for f in range(f0, f0 + n):
        sc.frame_set(f); hp.append(tuple(R.matrix_world @ R.pose.bones["Hips"].head))
    from scipy.ndimage import gaussian_filter1d
    hp = gaussian_filter1d(np.array(hp), 10, axis=0, mode='nearest')
    for i, f in enumerate(range(f0, f0 + n)):
        sc.frame_set(f)
        c = Vector(hp[i]); u = i / (n - 1)
        tgt = Vector((c.x, c.y, 0.95 if clip != "sit_down_get_up" else 0.95 - 0.25 * u))
        look_common.cam(sc, tgt + off * (1.0 - 0.12 * u), tgt, 40)          # slow push-in, never still
        sc.render.filepath = os.path.join(fd, f"f{k:04d}.png")
        bpy.ops.render.render(write_still=True)
        k += 1
    report[clip] = {"frames": [f0, f0 + n - 1]}
    if d_.collections:
        sc.collection.children.unlink(d_.collections[0])
os.system(f"ffmpeg -y -loglevel error -framerate 30 -i {fd}/f%04d.png -c:v libx264 -pix_fmt yuv420p -crf 20 "
          f"{os.path.join(outd, 'mocap_test.mp4')}")
json.dump(report, open(os.path.join(outd, "mocap_test.json"), "w"), indent=1)
print("MOCAP TEST DONE", k)
