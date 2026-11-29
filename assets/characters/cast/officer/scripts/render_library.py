"""Render frames of library actions for mocap_library.mp4 / mocap_test.mp4 (no on-screen text).
~/bpyenv/bin/python render_library.py <frames_dir> <clip,clip,...|ALL> [secs=1.5] [fps_step=2] [res=432] [spp=8]
Each clip: the most active `secs` window (largest summed joint motion), police outfit, fitted props shown,
camera 3/4 front, gently tracking the hips (always moving)."""
import sys, os, math, json, glob, bpy
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import common, outfit, pose_util, facectl
import numpy as np
from mathutils import Vector
a = sys.argv[1:]
outd, which = a[0], a[1]
secs = float(a[2]) if len(a) > 2 else 1.5
step = int(a[3]) if len(a) > 3 else 2
W = int(a[4]) if len(a) > 4 else 432
spp = int(a[5]) if len(a) > 5 else 8
os.makedirs(outd, exist_ok=True)
rig = common.open_officer()
outfit.set_outfit(rig, "police")
sc = bpy.context.scene
common.render_settings(W, int(W * 16 / 9) // 2 * 2, spp)
sc.cycles.use_denoising = True
# simple stage: big floor + soft key/rim, dim world
bpy.ops.mesh.primitive_plane_add(size=60)
fl = bpy.context.object
m = bpy.data.materials.new("floor"); m.use_nodes = True
b = m.node_tree.nodes["Principled BSDF"]; b.inputs['Base Color'].default_value = (0.32, 0.36, 0.38, 1); b.inputs['Roughness'].default_value = 0.8
fl.data.materials.append(m)
w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.35, 0.42, 0.48, 1)
w.node_tree.nodes["Background"].inputs[1].default_value = 0.8
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", 'SUN')); sc.collection.objects.link(sun)
sun.data.energy = 3.0; sun.rotation_euler = (math.radians(50), 0, math.radians(-35))
rim = bpy.data.objects.new("Rim", bpy.data.lights.new("Rim", 'SUN')); sc.collection.objects.link(rim)
rim.data.energy = 2.0; rim.rotation_euler = (math.radians(60), 0, math.radians(160))
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 32

libs = sorted(glob.glob(os.path.join(HERE, "..", "officer_mocap_library*.blend")))
names = []
for p in libs:
    with bpy.data.libraries.load(p, link=False) as (src, dst):
        names += [n for n in src.actions if n.startswith("officer__")]
if which != "ALL":
    names = ["officer__" + c for c in which.split(",")]
else:
    order = [r.split(",")[0] for r in open(os.path.join(HERE, "..", "..", "..", "..", "..", "mocap", "clips.csv")).read().split("\n")[1:] if r]
    names = ["officer__" + c for c in order] + ["officer__idle_stand", "officer__idle_sit"]
log = []
k = 0
for nm in names:
    act = pose_util.load_action(nm)
    clip = nm[len("officer__"):]
    rig.animation_data.action = act
    f0, f1 = [int(x) for x in act["frames"]]
    # props of this clip (chair / ladder)
    for o in bpy.data.objects:
        if o.name.startswith("prop__"):
            o.hide_render = True
    pnames = []
    for p in libs:
        with bpy.data.libraries.load(p, link=False) as (src, dst):
            dst.objects = [o for o in src.objects if o.startswith(f"prop__{clip}__")]
        for o in dst.objects:
            if o is not None:
                sc.collection.objects.link(o); pnames.append(o.name)
    for pn in pnames:
        o = bpy.data.objects[pn]; o.hide_render = False; o.hide_viewport = False
    # most active window
    n = int(secs * 30)
    pts = []
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        pts.append([tuple(rig.matrix_world @ rig.pose.bones[b].head) for b in ("Hips", "LeftHand", "RightHand", "LeftFoot", "RightFoot", "Head")])
    pts = np.array(pts)
    if len(pts) > n:
        mot = np.linalg.norm(np.diff(pts[:, 1:] - pts[:, :1], axis=0), axis=2).sum(1)
        cs = np.convolve(mot, np.ones(n), 'valid')
        s0 = int(np.argmax(cs))
    else:
        s0, n = 0, len(pts)
    hips = pts[s0:s0 + n, 0]
    centre = hips.mean(0)
    for i, f in enumerate(range(f0 + s0, f0 + s0 + n, step)):
        sc.frame_set(f)
        hp = Vector(pts[f - f0, 0])
        tgt = Vector((0.7 * hp.x + 0.3 * centre[0], 0.7 * hp.y + 0.3 * centre[1], 0.95))
        t = i / max(1, n // step)
        ang = math.radians(-30 + 12 * t)                 # slow orbit: always moving
        d = 4.2
        cam.location = tgt + Vector((math.sin(ang) * d * -1, -math.cos(ang) * d, 0.35))
        cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = os.path.join(outd, f"{k:05d}.png")
        bpy.ops.render.render(write_still=True)
        k += 1
    log.append((clip, s0, n))
    for pn in pnames:
        bpy.data.objects[pn].hide_render = True
json.dump(log, open(os.path.join(outd, "log.json"), "w"))
print("RENDERED", k)
