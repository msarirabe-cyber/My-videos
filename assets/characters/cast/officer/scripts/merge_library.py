"""merge worker outputs (later dirs override earlier ones) -> officer_mocap_library.blend (+ _2 if > 90 MB)
~/bpyenv/bin/python merge_library.py <out_dir> <dir1> [dir2 ...]"""
import sys, os, glob, bpy
out, dirs = sys.argv[1], sys.argv[2:]
bpy.ops.wm.read_factory_settings(use_empty=True)
take = {}
for d in dirs:
    for p in sorted(glob.glob(os.path.join(d, "part*.blend"))):
        with bpy.data.libraries.load(p) as (src, dst):
            for n in src.actions:
                take[n] = p
            for n in src.objects:
                take["OBJ:" + n] = p
# objects of a clip come from the same file as its action
final = {}
for k, p in take.items():
    final.setdefault(p, []).append(k)
for p, keys in final.items():
    acts = [k for k in keys if not k.startswith("OBJ:")]
    clips = {a[len("officer__"):] for a in acts}
    objs = [k[4:] for k in keys if k.startswith("OBJ:") and k[4:].split("__")[1] in clips]
    with bpy.data.libraries.load(p, link=False) as (src, dst):
        dst.actions = acts
        dst.objects = objs
acts = sorted(bpy.data.actions, key=lambda a: a.name)
objs = list(bpy.data.objects)
print("actions", len(acts), "props", len(objs))
path = os.path.join(out, "officer_mocap_library.blend")
bpy.data.libraries.write(path, set(acts) | set(objs), compress=True, fake_user=True)
sz = os.path.getsize(path) / 1e6
print("size MB", round(sz, 1))
if sz > 90:
    half = len(acts) // 2
    for i, part in enumerate((acts[:half], acts[half:])):
        cl = {a.name[len("officer__"):] for a in part}
        ob = {o for o in objs if o.name.split("__")[1] in cl}
        bpy.data.libraries.write(os.path.join(out, f"officer_mocap_library{'' if i == 0 else '_2'}.blend"), set(part) | ob,
                                 compress=True, fake_user=True)
