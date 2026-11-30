"""Final character file: base build + materials + glasses + 10.2 Limit Rotation constraints + default outfit +
relaxed hands + neutral face.  ~/bpyenv/bin/python make_character.py -- base.blend awinita.blend"""
import bpy, sys, os, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "..", "..", "mocap"))
a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
import look_awinita as L, outfits, limits, posefix, face
rig = bpy.data.objects["Awinita.rig"]
L.apply()
for o in outfits.OUTFITS:
    outfits.set_outfit(o)          # creates every outfit's mask group once
outfits.set_outfit("buckskin")
# body skin that is completely covered by the dress is hidden (like MPFB's own delete groups), so the posed
# thighs/hips can never poke through the dress: torso/hip/thigh-weighted verts between the hem (+7 cm) and the neckline
import numpy as np
body = bpy.data.objects["Awinita"]; dress = [o for o in bpy.data.objects if "tunic" in o.name][0]
dz = np.array([(dress.matrix_world @ v.co).z for v in dress.data.vertices]); hem = dz.min()
kb = body.data.shape_keys
names = {g.index: g.name for g in body.vertex_groups}
TORSO = ("Hips", "Spine", "pelvis", "UpLeg", "upperleg", "spine")
NOT = ("Arm", "Hand", "Shoulder", "clavicle", "Neck", "neck", "Head", "head", "shoulder", "lowerarm", "upperarm", "wrist", "finger", "Thumb", "Index", "Middle", "Ring", "Pinky")
saved = [(m, m.show_viewport) for m in body.modifiers if m.type in ('MASK', 'SUBSURF')]
for m, _ in saved:
    m.show_viewport = False
rig.data.pose_position = 'REST'; bpy.context.view_layer.update()
_e = body.evaluated_get(bpy.context.evaluated_depsgraph_get()); _me = _e.to_mesh()
assert len(_me.vertices) == len(body.data.vertices)
co = [_e.matrix_world @ v.co for v in _me.vertices]; _e.to_mesh_clear()
rig.data.pose_position = 'POSE'
for m, sv in saved:
    m.show_viewport = sv
sel = []
for v in body.data.vertices:
    gs = sorted(((g.weight, names[g.group]) for g in v.groups if names[g.group] in rig.data.bones or "Leg" in names[g.group]), reverse=True)
    if not gs:
        continue
    top = gs[0][1]
    z = co[v.index].z
    if any(t in top for t in TORSO) and not any(n in top for n in NOT) and hem + 0.04 < z < 1.22:
        sel.append(v.index)
vg = body.vertex_groups["Hide.buckskin"]; vg.add(sel, 1.0, 'REPLACE')
print("DRESS_HIDE", len(sel), "hem", round(hem, 3))
rep = limits.add(rig)
json.dump(rep, open(os.path.join(HERE, "..", "joint_limits.json"), "w"), indent=1)
posefix.relax_hands(rig)
# clearance so the posed body never pokes through the dress / braids (UPDATES scan 5): push them out along normals
for o in bpy.data.objects:
    if o.type == 'MESH' and o.parent == rig and ("tunic" in o.name or "braid" in o.name):
        d = o.modifiers.new("clearance", 'DISPLACE'); d.strength = 0.014 if "tunic" in o.name else 0.016; d.mid_level = 0.0
        i = [m.name for m in o.modifiers].index("clearance")
        arm = [m.name for m in o.modifiers].index("Armature") if "Armature" in o.modifiers else -1
        o.modifiers.move(i, arm + 1)
face.set_expression(rig, "neutral")
TEXD = os.path.join(HERE, '..', 'textures')
for im in bpy.data.images:
    if im.source == 'FILE' and im.filepath and os.path.isfile(os.path.join(TEXD, os.path.basename(bpy.path.abspath(im.filepath)))):
        im.filepath = os.path.abspath(os.path.join(TEXD, os.path.basename(bpy.path.abspath(im.filepath))))
for im in bpy.data.images:
    if im.source == 'FILE' and not im.packed_file and im.filepath:
        p = bpy.path.abspath(im.filepath)
        if os.path.exists(p):
            im.filepath = os.path.abspath(p)          # absolute here; the save below makes them relative to the new file
bpy.ops.wm.save_as_mainfile(filepath=a[1], compress=True, relative_remap=True)
print("SAVED", a[1])
