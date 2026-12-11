"""rebuild the face drivers (lead.setup_face) after a CONTROLS change; save. -- <in.blend> <out.blend>"""
import bpy, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
import lead
R = lead.rig()
lead.setup_face(R)
lead.relax_hands(R)
bpy.ops.wm.save_as_mainfile(filepath=a[1], compress=True)
print("REFACED")
