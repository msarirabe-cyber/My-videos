"""mocap_library.mp4 frames (spp <= 4 = fast low-sample review render): ~1 s of every woman__<clip> action (the most active stretch), one after another,
3/4 front camera that follows the hips smoothly (no on-screen text; the clip order is listed in the README).
Props the clip was checked against (chair seat / ladder boxes) are shown as simple wooden pieces.
~/bpyenv/bin/python library_video.py -- <woman.blend> <library.blend> <outdir> <spp> <res_w> [clip,clip,...]"""
import bpy, sys, os, math, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
from mathutils import Vector, Matrix
from scipy.ndimage import gaussian_filter1d
import common, mhlook, pose_cast, outfits

a = sys.argv[sys.argv.index("--") + 1:]
src, lib, outd, spp, W = a[0], a[1], a[2], int(a[3]), int(a[4])
only = a[5].split(",") if len(a) > 5 else None
os.makedirs(outd, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=src)
with bpy.data.libraries.load(lib) as (s, d):
    d.actions = [n for n in s.actions if n.startswith("woman__")]
rig = common.rig()
for o in bpy.data.objects:
    for m in getattr(o, "modifiers", []):
        if m.type == 'SUBSURF':
            m.render_levels = 1
mhlook.stage(); mhlook.render_settings(W, int(W * 16 / 9), max(spp, 1))
if spp <= 4:
    # fast review render (~2500 frames, CPU only - Workbench/EEVEE need a GPU): few samples + denoiser, short paths
    sc_ = bpy.context.scene
    sc_.cycles.max_bounces = 3; sc_.cycles.diffuse_bounces = 1; sc_.cycles.glossy_bounces = 1
    sc_.cycles.transparent_max_bounces = 6; sc_.cycles.caustics_reflective = False; sc_.cycles.caustics_refractive = False
    sc_.render.use_persistent_data = True
sc = bpy.context.scene
sc.render.image_settings.file_format = 'JPEG'
bd = bpy.data.objects["Backdrop"]
lights = [o for o in bpy.data.objects if o.type == 'LIGHT']
L0 = {o.name: o.location.copy() for o in lights}
bpy.context.view_layer.update()
L0M = {o.name: o.matrix_world.copy() for o in lights}
order = [l.split(",")[0] for l in open(os.path.join(common.ROOT, "mocap", "clips.csv")).read().split("\n")[1:] if l]
clips = only or order
wood = bpy.data.materials.new("wood"); wood.use_nodes = True
wood.node_tree.nodes["Principled BSDF"].inputs['Base Color'].default_value = (0.24, 0.13, 0.06, 1)
idx = 0
log = []
N = 30                       # frames per clip (1.0 s)
for clip in clips:
    act = bpy.data.actions.get("woman__" + clip)
    if act is None:
        log.append((clip, "missing")); continue
    rig.animation_data_create(); rig.animation_data.action = act
    f0, f1 = int(act.frame_range[0]), int(act.frame_range[1])
    # hips + hands path, pick the most active 1.2 s window
    H, E = [], []
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        mw = rig.matrix_world
        H.append(list(mw @ rig.pose.bones["Hips"].head))
        E.append([*(mw @ rig.pose.bones["LeftHand"].head), *(mw @ rig.pose.bones["RightHand"].head),
                  *(mw @ rig.pose.bones["LeftFoot"].head), *(mw @ rig.pose.bones["RightFoot"].head)])
    H, E = np.array(H), np.array(E)
    sp = np.r_[0, np.linalg.norm(np.diff(E, axis=0), axis=1)]
    n = min(N, len(H))
    best = max(range(0, len(H) - n + 1), key=lambda s: sp[s:s + n].sum())
    Hs = gaussian_filter1d(H, 8, axis=0, mode='nearest')
    # props from the checks
    made = []
    if "prop_boxes" in act:
        for nm, v in json.loads(act["prop_boxes"]).items():
            bpy.ops.mesh.primitive_cube_add(size=1, location=v[:3])
            o = bpy.context.object; o.dimensions = v[3:6]
            bv = o.modifiers.new("b", 'BEVEL'); bv.width = 0.006; bv.segments = 2
            o.data.materials.append(wood); made.append(o)
    c = Hs[best:best + n].mean(0)
    # she is filmed from her front-left (3/4), whichever way she faces in this stretch
    sc.frame_set(f0 + best + n // 2)
    mw = rig.matrix_world
    lr = (mw @ rig.pose.bones["LeftUpLeg"].head) - (mw @ rig.pose.bones["RightUpLeg"].head)
    face = Vector((0, 0, 1)).cross(lr) * -1
    face.z = 0
    face = face.normalized() if face.length > 1e-6 else Vector((0, -1, 0))
    side = Vector((0, 0, 1)).cross(face).normalized()          # her left
    # backdrop wall + lights turned so the wall is always behind her as seen from the camera
    rz = math.atan2(face.x, -face.y)
    Rm = Matrix.Rotation(rz, 4, 'Z')
    bd.location = (c[0], c[1], 0); bd.rotation_euler.z = rz
    for o in lights:
        o.matrix_world = Matrix.Translation(Vector((c[0], c[1], 0))) @ Rm @ L0M[o.name]
    for k in range(n):
        f = f0 + best + k
        sc.frame_set(f)
        h = Hs[best + k]
        lying = H[best:best + n, 2].mean() < 0.55
        tgt = Vector((h[0], h[1], 0.45 if lying else 0.9))
        t = k / max(n - 1, 1)
        dist = 3.6 if not lying else 3.2
        cam = tgt + (face * 0.83 + side * 0.55 + Vector((0, 0, 0.18))).normalized() * dist * (1.0 - 0.06 * t)
        mhlook.camera(tuple(cam), tuple(tgt), 35)
        sc.render.filepath = os.path.join(outd, f"lib_{idx:05d}.jpg")
        bpy.ops.render.render(write_still=True)
        idx += 1
    for o in made:
        bpy.data.objects.remove(o)
    log.append((clip, f0 + best, f0 + best + n - 1))
    print("CLIPDONE", clip, flush=True)
json.dump(log, open(os.path.join(outd, "library_video_index.json"), "w"), indent=0)
