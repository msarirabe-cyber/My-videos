"""raw MPFB build -> grounded, face units baked, materials + curly hair, outfit 'casual'
~/bpyenv/bin/python prep_friend.py -- <in.blend> <out.blend>"""
import sys, os, json, bpy, addon_utils
addon_utils.enable("bl_ext.user_default.mpfb", default_set=True)
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
import look_friend, face
rig = look_friend.rig_obj()
look_friend.set_outfit("casual")
rig.location.z = 0.0
bpy.context.view_layer.update()
lifts = look_friend.shoe_lifts()
rig["shoe_lifts"] = json.dumps(lifts)
rig.location.z = lifts["casual"]
rig["outfit"] = "casual"
print("LIFTS", lifts)
face.bake_units(rig)
face.set_expression(rig, "neutral")
print('CAP', look_friend.cap_shrink())
look_friend.apply()
print('MASKS', look_friend.extend_masks())
look_friend.set_outfit('casual')
bpy.context.scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=a[1], compress=True)
print("PREPPED", a[1])
