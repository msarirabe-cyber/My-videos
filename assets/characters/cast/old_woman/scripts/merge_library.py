"""Merge the worker blends into the shipped library files (actions only, fake users kept), split in two parts so each
file stays < 95 MB.  ~/bpyenv/bin/python merge_library.py -- outdir part_size w0.blend w1.blend ..."""
import bpy, sys, os
a = sys.argv[sys.argv.index("--") + 1:]
outd, nper, srcs = a[0], int(a[1]), a[2:]
src_of = {}
for s in srcs:                      # later sources override earlier ones (re-built clips)
    with bpy.data.libraries.load(s) as (f, t):
        for n in f.actions:
            if n.startswith("old_woman__"):
                src_of[n] = s
names = sorted(((s, n) for n, s in src_of.items()), key=lambda x: x[1])
parts = [names[i:i + nper] for i in range(0, len(names), nper)]
for k, part in enumerate(parts):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for s in srcs:
        want = [n for ss, n in part if ss == s]
        if not want:
            continue
        with bpy.data.libraries.load(s, link=False) as (f, t):
            t.actions = want
    for act in bpy.data.actions:
        act.use_fake_user = True
    p = os.path.join(outd, f"old_woman_mocap_library_{k + 1}.blend")
    bpy.ops.wm.save_as_mainfile(filepath=p, compress=True)
    print("SAVED", p, len(bpy.data.actions), os.path.getsize(p) // 1e6, "MB")
