"""make every image of a .blend point to ../textures (copy MPFB images there if needed), relative paths.
    ~/bpyenv/bin/python fix_paths.py -- <file.blend>"""
import bpy, sys, os, shutil
f = sys.argv[sys.argv.index("--") + 1]
bpy.ops.wm.open_mainfile(filepath=f)
tex = os.path.join(os.path.dirname(os.path.abspath(f)), "textures")
for im in bpy.data.images:
    if not im.filepath or im.packed_file:
        continue
    p = bpy.path.abspath(im.filepath)
    name = os.path.basename(p)
    dst = os.path.join(tex, name)
    if not os.path.exists(dst) and os.path.exists(p):
        shutil.copy(p, dst)
    if im.users == 0:
        continue
    im.filepath = "//textures/" + name
    print("IMG", im.name, im.users, im.filepath, os.path.exists(dst))
bpy.ops.wm.save_as_mainfile(filepath=f, compress=True)
