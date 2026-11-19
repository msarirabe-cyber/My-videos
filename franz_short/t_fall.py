import bpy, sys
sys.path.insert(0,"/home/user/franz_work")
import lib_char as C, lib_people as P
bpy.ops.wm.open_mainfile(filepath="/home/user/franz_work/preview_test/preview.blend")
sc=bpy.context.scene; arm=bpy.data.objects["FranzSuit_rig"]; root=bpy.data.objects["FranzSuit_root"]
for f in (60,74,76,80,84,92,100,109):
    sc.frame_set(f)
    print(f, "root", tuple(round(x,2) for x in root.matrix_world.translation), "spine2", tuple(round(x,2) for x in P.wpos(arm,C.pb(arm,"Spine2"))), "tgt", tuple(round(x,2) for x in bpy.data.objects["CamTarget"].matrix_world.translation))
print(root.animation_data.action, [ (fc.data_path, len(fc.keyframe_points)) for fc in root.animation_data.action.layers[0].strips[0].channelbags[0].fcurves][:6] if hasattr(root.animation_data.action,'layers') else None)
