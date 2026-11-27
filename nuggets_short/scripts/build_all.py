"""build the complete animated scene: blender python build_all.py out.blend"""
import os as _os; REPO = _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
import bpy, sys
sys.path.insert(0, REPO + '/nuggets_short/scripts')
import scene, anim, stage
o = scene.build()
a = anim.animate(o)
st = stage.stage(o, a)
cam = stage.make_camera(o, a)
bpy.context.scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=sys.argv[-1])
