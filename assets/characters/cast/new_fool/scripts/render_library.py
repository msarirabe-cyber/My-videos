"""mocap_library.mp4: ~1 s of every library clip (the busiest second of each), back to back, 360x640, camera following
the character from the front 3/4. No on-screen text - the clip order + timecodes are in LIBRARY_ORDER.txt / README.
    ~/bpyenv/bin/python render_library.py -- <new_fool.blend> <library.blend> <LIBRARY.json> <out.mp4> [spp] [secs]"""
import bpy, sys, os, json, subprocess, shutil, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
import studio, face_ctl, lib_tools  # lib_tools puts mocap/ on sys.path
from mathutils import Vector

a = sys.argv[sys.argv.index("--") + 1:]
src, lib, js, out = a[0], a[1], a[2], a[3]
spp = int(a[4]) if len(a) > 4 else 8
secs = float(a[5]) if len(a) > 5 else 1.0
bpy.ops.wm.open_mainfile(filepath=src)
rig = bpy.data.objects["NewFool.rig"]
sc = bpy.context.scene
report = json.load(open(js))
import mocap
order = [r["name"] for r in mocap.clip_index()] + ["idle_stand", "idle_sit"]
order = [c for c in order if c in report]
with bpy.data.libraries.load(lib, link=False) as (s_, d_):
    d_.actions = [n for n in s_.actions if n.startswith("new_fool__")]
    d_.collections = [n for n in s_.collections if n.startswith("props__")]
for c in d_.collections:
    if c is not None:
        sc.collection.children.link(c); c.hide_render = True; c.hide_viewport = True
studio.render_settings(288, 512, spp); studio.stage()
FPS = 30; sc.render.fps = FPS
n = int(secs * FPS)
tmpd = out + "_frames"; os.makedirs(tmpd, exist_ok=True)
cam = studio.camera((0, 0, 1), 4.5, 0, 1.2, 40)
idx = 0
lines = []
for clip in order:
    act = bpy.data.actions.get(f"new_fool__{clip}")
    if act is None:
        continue
    rig.animation_data.action = act
    f0, f1 = [int(x) for x in act.frame_range]
    # busiest window: biggest summed hand + foot travel
    pts = []
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        pts.append([tuple(rig.matrix_world @ rig.pose.bones[b].head) for b in ("LeftHand", "RightHand", "LeftFoot", "RightFoot", "Hips")])
    pts = np.array(pts)
    sp = np.linalg.norm(np.diff(pts[:, :4], axis=0), axis=2).sum(1)
    if len(sp) > n:
        cs = np.convolve(sp, np.ones(n), "valid"); s0 = f0 + int(np.argmax(cs))
    else:
        s0 = f0
    s1 = min(f1, s0 + n - 1)
    col = bpy.data.collections.get(f"props__{clip}")
    if col:
        col.hide_render = False
    hp = pts[s0 - f0:s1 - f0 + 1, 4]
    c = hp.mean(0)
    zmid = 0.9 if hp[:, 2].mean() > 0.7 else 0.5
    tgt = Vector((c[0], c[1], zmid))
    cam.location = tgt + Vector((-2.2, -3.6, 0.5)) * (1.0 if zmid > 0.7 else 0.8)
    cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
    face_ctl.pose(rig)
    if clip.startswith("idle"):
        pass                                    # idles carry their own blink keys
    sc.frame_start, sc.frame_end = s0, s1
    sc.render.filepath = f"{tmpd}/c{idx:03d}_"
    bpy.ops.render.render(animation=True)
    if col:
        col.hide_render = True
    t = idx * secs
    lines.append(f"{int(t // 60):d}:{t % 60:05.2f}  {clip}  (frames {s0}-{s1} of {f0}-{f1})")
    print("RENDERED", clip, flush=True)
    idx += 1
# concat
lst = sorted(f for f in os.listdir(tmpd) if f.endswith(".png"))
for i, f in enumerate(lst):
    os.rename(f"{tmpd}/{f}", f"{tmpd}/s{i:05d}.png")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", f"{tmpd}/s%05d.png", "-c:v", "libx264",
                "-pix_fmt", "yuv420p", "-crf", "24", out], check=True)
shutil.rmtree(tmpd)
open(os.path.join(os.path.dirname(out), "LIBRARY_ORDER.txt"), "w").write("\n".join(lines) + "\n")
print("LIBRARY VIDEO DONE", out, idx)
