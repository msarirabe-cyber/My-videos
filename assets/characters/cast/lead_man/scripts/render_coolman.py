"""Render the original Cool Man (assets/characters/cool_man, CC BY) front / 3-4 / side for compare.png.
~/bpyenv/bin/python render_coolman.py <outdir> [samples]"""
import bpy, sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "mocap", "examples")); sys.path.insert(0, os.path.join(REPO, "mocap"))
import scene_utils, mocap
from mathutils import Vector
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
outd = args[0]; spp = int(args[1]) if len(args) > 1 else 32
os.makedirs(outd, exist_ok=True)
scene_utils.clear()
root, arm, meshes = scene_utils.import_character(os.path.join(REPO, "assets/characters/cool_man/scene.gltf"), height=1.75)
seq = mocap.Sequence(fps=30); seq.add("idle_standing", start=0.0, end=2.0)
mocap.apply(arm, seq, start_frame=1, at=(0, 0), heading=0)
sc = bpy.context.scene; sc.frame_set(20)
import look_common
look_common.studio(sc, spp, 720, 1280)
sc.render.threads_mode = "FIXED"; sc.render.threads = 1
for name, yaw in (("front", 0), ("34", -35), ("side", -90)):
    root.rotation_mode = "XYZ"; root.rotation_euler.z = math.radians(yaw)   # turn the character, not the camera
    bpy.context.view_layer.update()
    for tag in ("full", "head"):
        if tag == "full":
            look_common.cam(sc, (0, -4.6, 1.02), (0, 0, 0.9), 40)
        else:
            # same framing rule as lead_man's head shots: camera placed by the eye position
            hb = [b for b in arm.pose.bones if "Head" in b.name and "Top" not in b.name][0]
            e = arm.matrix_world @ hb.head + Vector((0, 0, 0.075))
            look_common.cam(sc, e + Vector((0, -0.95, 0.02)), e - Vector((0, 0, 0.035)), 85)
        sc.render.filepath = os.path.join(outd, f"coolman_{tag}_{name}.png")
        bpy.ops.render.render(write_still=True)
