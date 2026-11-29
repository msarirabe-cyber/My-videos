"""Merge the worker results into new_fool_mocap_library.blend (+ LIBRARY.json): per clip the attempt with the fewest
check failures wins (a later fix pass overrides the first pass when it is better). Props fitted to a clip are kept in a
collection 'props__<clip>' (hidden; append them with the action when a video needs the seat/rung/steps).
    ~/bpyenv/bin/python lib_merge.py -- <rig.blend> <out_library.blend> <out.json> <worker.blend:worker.json> ..."""
import bpy, sys, os, json
a = sys.argv[sys.argv.index("--") + 1:]
rig_blend, out_blend, out_json = a[0], a[1], a[2]
pairs = [p.split(":") for p in a[3:]]
best = {}
for bl, js in pairs:
    for clip, r in json.load(open(js)).items():
        if clip not in best or r["total"] <= best[clip][0]["total"]:
            best[clip] = (r, bl)
bpy.ops.wm.read_factory_settings(use_empty=True)
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
keep = []
for clip, (r, bl) in sorted(best.items()):
    with bpy.data.libraries.load(bl, link=False) as (src, dst):
        dst.actions = [n for n in src.actions if n == f"new_fool__{clip}"]
        dst.objects = [n for n in src.objects if n.startswith(f"props__{clip}__")]
    # a later append of the same name gets '.001': keep the one from the chosen file
    act = [x for x in dst.actions if x is not None][0]
    for x in list(bpy.data.actions):
        if x.name.startswith(f"new_fool__{clip}") and x is not act and x.name.split(".")[0] == f"new_fool__{clip}":
            bpy.data.actions.remove(x)
    act.name = f"new_fool__{clip}"; act.use_fake_user = True
    objs = [o for o in dst.objects if o is not None]
    if objs:
        col = bpy.data.collections.new(f"props__{clip}")
        bpy.context.scene.collection.children.link(col)
        for o in objs:
            col.objects.link(o)
        col.hide_render = True; col.hide_viewport = True
    keep.append(clip)
json.dump({c: best[c][0] for c in keep}, open(out_json, "w"), indent=1)
bpy.ops.wm.save_as_mainfile(filepath=out_blend, compress=True)
print("MERGED", len(keep), out_blend)
