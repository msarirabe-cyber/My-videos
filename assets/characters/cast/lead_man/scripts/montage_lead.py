"""mocap_library.mp4 frames: every lead_man__<clip> action (from the per-clip library blends), ~1 s each,
full body, 3/4 front camera following the hips, fitted props shown. No on-screen text (order in README).
~/bpyenv/bin/python montage_lead.py -- <lead_man.blend> <libdir> <framesdir> <clips,csv> <start_index> [spp] [res_y]"""
import bpy, sys, os, math, json
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
a = sys.argv[sys.argv.index("--") + 1:]
src, lib, outd, clips, idx0 = a[0], a[1], a[2], a[3].split(","), int(a[4])
spp = int(a[5]) if len(a) > 5 else 4
ry = int(a[6]) if len(a) > 6 else 640
bpy.ops.wm.open_mainfile(filepath=src)
import lead, look_common
from mathutils import Vector
os.makedirs(outd, exist_ok=True)
R = lead.rig()
sc = bpy.context.scene
look_common.studio(sc, spp, ry * 9 // 16, ry)
sc.render.threads_mode = 'FIXED'; sc.render.threads = int(os.environ.get("THREADS", "2"))
if os.environ.get("ENGINE", "WB") == "WB":     # Workbench (software OpenGL): fast, clean shading for motion review
    sc.render.engine = 'BLENDER_WORKBENCH'
    sh = sc.display.shading
    sh.light = 'STUDIO'; sh.color_type = 'TEXTURE'; sh.show_shadows = True; sh.show_cavity = True
    sh.cavity_type = 'BOTH'
    sc.display.shadow_focus = 0.6
    sc.render.film_transparent = False
    sh.background_type = 'VIEWPORT' if hasattr(sh, 'background_type') else None
    sc.view_settings.view_transform = 'Standard'
    w = sc.world; w.color = (0.32, 0.42, 0.46)
for o in bpy.data.objects:          # library preview: lighter geometry
    for md in getattr(o, "modifiers", []):
        if md.type == 'SUBSURF':
            md.render_levels = 0
lead.set_outfit(R, "hoodie")
lead.relax_hands(R)
SEC = float(os.environ.get("SEC", "0.8"))
# where to look in each clip (s) - the moment that shows what the clip is (default: the middle)
AT = {"cheer": 3.9, "surprised": 4.5, "fall_on_face": 3.0, "fall_banana_slip": 2.6, "fall_rug_pull": 1.6,
      "jump_forward": 1.0, "jump_up": 1.2, "jump_vertical": 1.0, "wave": 1.5, "wave_hello": 1.0, "handshake": 0.8,
      "high_five": 0.6, "kneel": 1.6, "place_object": 3.0, "drag_heavy": 6.0, "sit_down_get_up": 1.6,
      "get_up_from_chair": 3.3, "pick_up_box": 2.5, "stretch_yawn": 1.2, "lay_down": 6.0, "sit_ground": 3.0,
      "get_up_from_floor": 6.0, "get_up_from_floor_2": 6.0, "climb_ladder": 1.8, "climb_stairs": 2.0,
      "shrug": 1.3, "shrug_2": 1.3, "sit_on_stool": 2.6, "sit_stool_stand_up": 3.0, "idle_sit": 2.0, "idle_stand": 3.0}
k = idx0
for clip in clips:
    path = os.path.join(lib, clip + ".blend")
    if not os.path.exists(path):
        print("MISSING", clip); continue
    with bpy.data.libraries.load(path) as (s_, d_):
        d_.actions = list(s_.actions); d_.collections = list(s_.collections)
    act = d_.actions[0]
    props = d_.collections[0] if d_.collections else None
    if props:
        sc.collection.children.link(props)
    R.animation_data_create(); R.animation_data.action = act
    for fc in act.fcurves:      # face controls (idles have blinks) are custom props -> already on the action
        pass
    f0, f1 = int(act.frame_range[0]), int(act.frame_range[1])
    n = int(SEC * 30)
    mid = int(AT.get(clip, (f1 - f0) / 60.0) * 30) + f0
    s0 = max(f0, min(mid - n // 2, f1 - n))
    # camera: 3/4 front of the average facing, distance from the motion's extent
    hips = []
    for f in range(s0, s0 + n, 5):
        sc.frame_set(f); hips.append(tuple(R.matrix_world @ R.pose.bones["Hips"].head))
    hc = Vector(np.mean(hips, axis=0))
    for f in range(s0, s0 + n):
        sc.frame_set(f)
        hp = R.matrix_world @ R.pose.bones["Hips"].head
        c = hc.lerp(hp, 0.6)
        tgt = Vector((c.x, c.y, 0.85 if hp.z > 0.6 else max(0.35, hp.z)))
        cam = tgt + Vector((-2.6, -3.6, 0.35))
        look_common.cam(sc, cam, tgt, 35)
        sc.render.filepath = os.path.join(outd, f"m{k:05d}.png")
        bpy.ops.render.render(write_still=True)
        k += 1
    json.dump({"clip": clip, "first": k - n, "last": k - 1, "clip_frames": [s0, s0 + n - 1]},
              open(os.path.join(outd, f"seg_{clip}.json"), "w"))
    if props:
        sc.collection.children.unlink(props)
    R.animation_data.action = None
print("MONTAGE DONE", k)
