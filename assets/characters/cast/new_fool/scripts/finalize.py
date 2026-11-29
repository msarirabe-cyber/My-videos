"""Finish the New Fool: materials, outfit 'fool' on, face controls (drivers), CLAUDE 10.2 joint limits.
    ~/bpyenv/bin/python finalize.py -- <in nf_base.blend> <out new_fool.blend> [observed ranges json from lib_stats.py]"""
import bpy, sys, os, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import look_fool, face_ctl, joint_limits
a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
rig = bpy.data.objects["NewFool.rig"]
look_fool.apply(rig)
look_fool.set_outfit(rig, "fool")
rig["looked"] = 1
face_ctl.install(rig)
obs = json.load(open(a[2])) if len(a) > 2 else None
log = joint_limits.install(rig, observed=obs)
print("LIMITS", json.dumps(log))
for pb in rig.pose.bones:
    pb.rotation_mode = 'QUATERNION'
face_ctl.pose(rig)
bpy.context.scene.frame_set(1)
bpy.ops.file.pack_all() if False else None
bpy.ops.wm.save_as_mainfile(filepath=a[1], compress=True, relative_remap=True)
print("SAVED", a[1])
