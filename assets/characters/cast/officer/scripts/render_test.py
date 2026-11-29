"""mocap_test.mp4 frames: walk -> wave (smile, blink) -> sit down on a chair. Action officer__test_seq from
<test.blend> (lib_worker.py test_seq). ~/bpyenv/bin/python render_test.py <test.blend> <frames_dir> [spp] [W]"""
import sys, os, math, bpy
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import common, outfit, facectl
from mathutils import Vector
src, outd = sys.argv[1], sys.argv[2]
spp = int(sys.argv[3]) if len(sys.argv) > 3 else 16
W = int(sys.argv[4]) if len(sys.argv) > 4 else 540
os.makedirs(outd, exist_ok=True)
rig = common.open_officer()
outfit.set_outfit(rig, "police")
with bpy.data.libraries.load(src, link=False) as (s, d):
    d.actions = [n for n in s.actions if n == "officer__test_seq"]
    d.objects = [n for n in s.objects if n.startswith("prop__test_seq")]
for o in d.objects:
    bpy.context.scene.collection.objects.link(o); o.hide_render = False; o.hide_viewport = False
    if o.data and len(o.data.materials) == 0:
        m = bpy.data.materials.new("chair_wood"); m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]; b.inputs['Base Color'].default_value = (0.25, 0.14, 0.07, 1)
        b.inputs['Roughness'].default_value = 0.55; o.data.materials.append(m)
act = bpy.data.actions["officer__test_seq"]
rig.animation_data_create(); rig.animation_data.action = act
f0, f1 = [int(x) for x in act["frames"]]
sc = bpy.context.scene
# face: neutral walk, smile while waving (eases in/out 0.3 s), blinks; calm face sitting down
facectl.reset(rig, f0)
wave0 = f0 + int(1.3 * 30)
facectl.set_face(rig, wave0, smile=0.0)
facectl.set_face(rig, wave0 + 9, smile=1.0)
facectl.set_face(rig, wave0 + 50, smile=1.0)
facectl.set_face(rig, wave0 + 62, smile=0.3)
for bf in (f0 + 25, wave0 + 30, f1 - 30):
    for df, v in ((-2, 0.0), (0, 1.0), (1, 1.0), (3, 0.0)):
        facectl.set_face(rig, bf + df, blink=v)
common.stage((0.06, 0.12, 0.14)); common.render_settings(W, int(W * 16 / 9) // 2 * 2, spp)
bk = bpy.data.objects["Backdrop"]
pts = []
for f in range(f0, f1 + 1):
    sc.frame_set(f); pts.append(rig.matrix_world @ rig.pose.bones["Hips"].head)
# backdrop behind the path end; the character walks toward the camera (-Y)
cam = sc.camera
for i, f in enumerate(range(f0, f1 + 1)):
    sc.frame_set(f)
    hp = pts[i]
    t = i / (f1 - f0)
    tgt = Vector((hp.x * 0.8, hp.y * 0.8 + pts[-1].y * 0.2, 1.0 - 0.15 * t))
    ang = math.radians(-28 + 20 * t)
    d = 4.0 - 0.6 * t
    common.camera(tuple(tgt + Vector((-math.sin(ang) * d, -math.cos(ang) * d, 0.3))), tuple(tgt), 38)
    sc.render.filepath = os.path.join(outd, f"{i:04d}.png")
    bpy.ops.render.render(write_still=True)
print("RENDERED", f1 - f0 + 1)
