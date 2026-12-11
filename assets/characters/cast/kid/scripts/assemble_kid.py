"""Assemble the deliverable files:
  kid.blend                 : body + rig (Limit Rotation joint limits) + 3 outfits + materials + face units, outfit
                              'tee_jeans' active, + the idles kid__idle_stand / kid__idle_sit
  kid_mocap_library_1/2.blend: every kid__<clip> action (fake user), split in two files (< 95 MB each)
~/bpyenv/bin/python assemble_kid.py -- <kid0.blend> <shard1.blend,...> <outdir>"""
import bpy, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import look_kid, rig_kid

a = sys.argv[sys.argv.index("--") + 1:]
src, shards, outd = a[0], a[1].split(","), a[2]
names = []
for sh in shards:
    with bpy.data.libraries.load(sh) as (s_, d_):
        names += [(sh, n) for n in s_.actions if n.startswith("kid__")]
names.sort(key=lambda x: x[1])
print("actions", len(names))


def load(subset):
    for sh in shards:
        want = [n for (f, n) in subset if f == sh]
        if want:
            with bpy.data.libraries.load(sh, link=False) as (s_, d_):
                d_.actions = want
    import kidmotion
    for act in bpy.data.actions:
        act.use_fake_user = True
        kidmotion.rekey_relaxed_fingers(act)


# --- kid.blend
bpy.ops.wm.open_mainfile(filepath=src)
rig = bpy.data.objects["Kid.rig"]
look_kid.apply()
rig_kid.add_constraints(rig)
# eyeballs 7 % smaller and 1.2 mm deeper about their centres: the cornea poked through the closed lid at the inner corner on a blink
from mathutils import Vector
eye = bpy.data.objects["Kid.high-poly"]
if not eye.get("shrunk"):
    mwi = eye.matrix_world.inverted()
    cen = {s_: mwi @ (rig.matrix_world @ rig.data.bones["eye." + s_].head_local) for s_ in "LR"}
    me = eye.data
    blocks = list(me.shape_keys.key_blocks) if me.shape_keys else [None]
    for kb in blocks:
        dat = kb.data if kb is not None else me.vertices
        for v in dat:
            c = cen["L"] if (v.co - cen["L"]).length < (v.co - cen["R"]).length else cen["R"]
            v.co = c + (v.co - c) * 0.93 + Vector((0, 0.0012, 0))
    me.update()
    eye["shrunk"] = 0.93
for pb in rig.pose.bones:            # the actions key rotation_quaternion: bones must be in quaternion mode
    pb.rotation_mode = 'QUATERNION'
    pb.rotation_quaternion = (1, 0, 0, 0)
load([x for x in names if x[1] in ("kid__idle_stand", "kid__idle_sit")])
rig.animation_data_create()
rig.animation_data.action = bpy.data.actions.get("kid__idle_stand")
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(outd, "kid.blend"), compress=True, relative_remap=True)
print("SAVED kid.blend")
# --- library files: actions only (+ the rig they were made for, so they can be previewed)
half = (len(names) + 1) // 2
for k, part in enumerate((names[:half], names[half:]), 1):
    bpy.ops.wm.read_homefile(use_empty=True)
    load(part)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(outd, f"kid_mocap_library_{k}.blend"), compress=True)
    print("SAVED library", k, len(part), part[0][1], "..", part[-1][1])
