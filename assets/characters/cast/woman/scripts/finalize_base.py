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
import slim_clothes, trim_hair
for _sn in ("Woman.shoes05", "Woman.shoes04", "Woman.shoes03"):     # socks would poke through the trousers
    print("SOCKS cut", _sn, trim_hair.trim_above(bpy.data.objects[_sn], 0.12 + rig.location.z * 0))
pp = rig.data.pose_position; rig.data.pose_position = 'REST'; bpy.context.view_layer.update()
body = bpy.data.objects["Woman"]
print("SLIM work", slim_clothes.slim(body, bpy.data.objects["Woman.male_casualsuit01"], ease=0.008, keep=0.25))
print("SLIM jacket", slim_clothes.slim(body, bpy.data.objects["Woman.male_casualsuit05"], ease=0.016, keep=0.3))
rig.data.pose_position = pp; bpy.context.view_layer.update()
outfits.set_outfit(rig, "casual")
import json as _j
for _n, _objs in _j.loads(rig["outfits"])["objects"].items():      # obj["outfit"] tag on every outfit mesh
    for _o in _objs:
        if _o in bpy.data.objects:
            bpy.data.objects[_o]["outfit"] = _n
expressions.set(rig, "neutral")
bpy.context.scene.render.fps = 30
bpy.ops.wm.save_as_mainfile(filepath=a[1], compress=True)
print("FINAL", a[1], len(T), "limited bones")
