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
posefix.relax_hands(rig)
face.set_expression(rig, "neutral")
for im in bpy.data.images:
    if im.source == 'FILE' and not im.packed_file and im.filepath:
        p = bpy.path.abspath(im.filepath)
        if os.path.exists(p):
            im.filepath = bpy.path.relpath(p, start=os.path.dirname(os.path.abspath(a[1])))
bpy.ops.wm.save_as_mainfile(filepath=a[1], compress=True, relative_remap=True)
print("SAVED", a[1])
