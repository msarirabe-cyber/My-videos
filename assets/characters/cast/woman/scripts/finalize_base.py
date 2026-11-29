"""built blend -> woman.blend: materials (look_woman), Limit Rotation joint limits (limits.py), outfit 'casual',
neutral face. ~/bpyenv/bin/python finalize_base.py -- <built.blend> <woman.blend>"""
import bpy, sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
import common, look_woman, limits, outfits, expressions
rig = common.rig()
look_woman.apply()
for pb in rig.pose.bones:
    pb.rotation_mode = "QUATERNION"   # library actions key quaternions
T = limits.add_constraints(rig)
outfits.set_outfit(rig, "casual")
expressions.set(rig, "neutral")
bpy.context.scene.render.fps = 30
bpy.ops.wm.save_as_mainfile(filepath=a[1], compress=True)
print("FINAL", a[1], len(T), "limited bones")
