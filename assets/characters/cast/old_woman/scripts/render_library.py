"""mocap_library.mp4 frames: a 1.2 s bit of EVERY library action (no on-screen text; the order is listed in the
README). Props the clip needs (seat / chair / ladder from the action's 'props') are rebuilt as simple shapes so the
body has something to sit on / climb (QA montage only, not a video asset).
~/bpyenv/bin/python render_library.py -- old_woman.blend library.blend outdir clip1,clip2,... [w h spp]"""
import bpy, sys, os, json, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "..", "..", "mocap"))
a = sys.argv[sys.argv.index("--") + 1:]
src, lib, outd, clips = a[0], a[1], a[2], a[3].split(",")
W, H, SPP = (int(a[4]), int(a[5]), int(a[6])) if len(a) > 6 else (270, 480, 5)
os.makedirs(outd, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=src)
import numpy as np
import mhlook, face_ow as F
import look_old_woman as L
from mathutils import Vector, Matrix
mhlook.TEX = L.mhlook.TEX
with bpy.data.libraries.load(lib) as (s_, d_):
    d_.actions = [n for n in s_.actions if n.replace("old_woman__", "") in clips]
rig = bpy.data.objects["OldWoman.rig"]
if rig.animation_data is None:
    rig.animation_data_create()
sc = bpy.context.scene
mhlook.stage()
mhlook.render_settings(W, H, SPP)
sc.cycles.max_bounces = 3
sc.render.use_simplify = True; sc.render.simplify_subdivision_render = 1
sc.render.fps = 30
F.set_face(rig, **F.EXPRESSIONS["neutral"])
propmat = bpy.data.materials.new("propwood"); propmat.use_nodes = True
propmat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.25, 0.14, 0.07, 1)
WIN = 40
STEP = 3          # every 3rd frame -> 10 fps montage, 1.3 s per clip
for clip in clips:
    act = bpy.data.actions.get("old_woman__" + clip)
    if act is None:
        print("MISSING", clip); continue
    rig.animation_data.action = act
    f0, f1 = [int(x) for x in act["frames"]]
    props = json.loads(act.get("props", "[]"))
    made = []
    for p in props:
        me = bpy.data.meshes.new("p"); o = bpy.data.objects.new(p["name"], me)
        import bmesh
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bm.to_mesh(me); bm.free()
        o.location = p["location"]; o.rotation_euler.z = p["rotation_z"]; o.scale = p["dimensions"]
        me.materials.append(propmat)
        sc.collection.objects.link(o); made.append(o)
    # window: around the lowest pelvis for seated / falls, else the middle of the clip
    hz = []
    for f in range(f0, f1 + 1, 3):
        sc.frame_set(f); hz.append(((rig.matrix_world @ rig.pose.bones["Hips"].head).z, f))
    zs = np.array([z for z, _ in hz])
    if clip in ("fall_on_face", "fall_banana_slip", "fall_rug_pull") or zs.max() - zs.min() > 0.3:
        fc = min(hz)[1] - WIN // 3 if "fall" in clip else min(hz)[1]
    else:
        fc = (f0 + f1) // 2
    w0 = max(f0, min(f1 - WIN + 1, fc - WIN // 2))
    pts = []
    for f in range(w0, w0 + WIN, 6):
        sc.frame_set(f); pts.append(np.array(rig.matrix_world @ rig.pose.bones["Hips"].head))
    c = np.mean(pts, 0)
    span = np.ptp(np.array(pts)[:, :2], axis=0).max() if len(pts) > 1 else 0.0
    dist = 3.4 + span * 1.2
    cam_t = Vector((c[0], c[1], 0.75))
    loc = cam_t + Vector((0.55, -1.0, 0.18)).normalized() * dist
    mhlook.camera(tuple(loc), tuple(cam_t), 40)
    for i, f in enumerate(range(w0, w0 + WIN, STEP)):
        sc.frame_set(f)
        sc.render.filepath = os.path.join(outd, f"{clip}_{i:03d}.png")
        if not os.path.exists(sc.render.filepath):
            bpy.ops.render.render(write_still=True)
    for o in made:
        bpy.data.objects.remove(o)
    print("DONE", clip, w0, flush=True)
