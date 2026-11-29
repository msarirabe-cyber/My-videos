"""Final character file: base build + materials + glasses + 10.2 Limit Rotation constraints + default outfit +
relaxed hands + neutral face.  ~/bpyenv/bin/python make_character.py -- base.blend old_woman.blend"""
import bpy, sys, os, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "..", "..", "mocap"))
a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
import look_old_woman as L, outfits, limits, posefix, face
rig = bpy.data.objects["OldWoman.rig"]
L.apply()
for o in outfits.OUTFITS:
    outfits.set_outfit(o)          # creates every outfit's mask group once
outfits.set_outfit("cardigan_skirt")
rep = limits.add(rig)
json.dump(rep, open(os.path.join(HERE, "..", "joint_limits.json"), "w"), indent=1)
for pb in rig.pose.bones:
    pb.rotation_mode = 'QUATERNION'      # the library actions key rotation_quaternion (Euler mode would ignore them)
posefix.relax_hands(rig)
face.set_expression(rig, "neutral")
TEXD = os.path.abspath(os.path.join(HERE, "..", "textures"))
bpy.ops.outliner.orphans_purge(do_recursive=True)
for im in list(bpy.data.images):
    if im.source == 'FILE' and im.filepath:
        base = os.path.basename(im.filepath)
        if os.path.exists(os.path.join(TEXD, base)):
            im.filepath = "//" + os.path.relpath(os.path.join(TEXD, base), os.path.dirname(os.path.abspath(a[1])))
        elif im.users == 0:
            bpy.data.images.remove(im)
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a[1]), compress=True, relative_remap=False)
for im in bpy.data.images:
    print('IMG', im.name, im.filepath, os.path.exists(bpy.path.abspath(im.filepath)))
print("SAVED", a[1])
