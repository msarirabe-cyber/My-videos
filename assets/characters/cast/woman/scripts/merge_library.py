"""Merge the part files of the library run into woman_mocap_library.blend (actions only, fake users) and the
reports into library_report.json. ~/bpyenv/bin/python merge_library.py -- <out.blend> <out.json> part0.blend ..."""
import bpy, sys, json, os
a = sys.argv[sys.argv.index("--") + 1:]
out, outj, parts = a[0], a[1], a[2:]
bpy.ops.wm.read_factory_settings(use_empty=True)
rep = {}
for p in parts:
    with bpy.data.libraries.load(p) as (s, d):
        d.actions = [n for n in s.actions if n.startswith("woman__")]
    j = p.replace(".blend", ".json")
    if os.path.exists(j):
        rep.update(json.load(open(j)))
for act in bpy.data.actions:
    act.use_fake_user = True
for lb in list(bpy.data.libraries):
    bpy.data.libraries.remove(lb)
bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
json.dump(rep, open(outj, "w"), indent=1)
print("MERGED", len(bpy.data.actions), "actions ->", out, os.path.getsize(out) // 1024, "KB")
