"""re-apply lead.add_limits + quaternion rotation mode on every bone; save"""
import bpy, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
import lead
R = lead.rig()
for pb in R.pose.bones:
    pb.rotation_mode = 'QUATERNION'
print("limits", lead.add_limits(R))
bpy.ops.wm.save_as_mainfile(filepath=a[1], compress=True)
