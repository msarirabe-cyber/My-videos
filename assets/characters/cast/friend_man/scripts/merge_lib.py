"""Collect the friend_man__<clip> actions (+ their test props: chairs / ladders) from the worker files into one
library .blend that also holds the character (so it opens ready to use).
    ~/bpyenv/bin/python merge_lib.py -- <base.blend> <out_library.blend> <results.json> lib_0.blend lib_1.blend ..."""
import bpy, sys, os, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
a = sys.argv[sys.argv.index("--") + 1:]
base, out, rjson, libs = a[0], a[1], a[2], a[3:]
import addon_utils
addon_utils.enable("bl_ext.user_default.mpfb", default_set=True)
bpy.ops.wm.open_mainfile(filepath=base)
import fm_tools, limits
rig = fm_tools.rig()
limits.add(rig)
# the actions key rotation_quaternion: every pose bone must be in QUATERNION mode or those keys do nothing
for pb in rig.pose.bones:
    pb.rotation_mode = 'QUATERNION'
props_col = bpy.data.collections.get("friend_man_clip_props") or bpy.data.collections.new("friend_man_clip_props")
if props_col.name not in bpy.context.scene.collection.children:
    bpy.context.scene.collection.children.link(props_col)
results = json.load(open(rjson)) if os.path.exists(rjson) else {}
n = 0
for lib in libs:
    with bpy.data.libraries.load(lib) as (src, dst):
        have_a = {a_.name for a_ in bpy.data.actions}
        have_o = {o_.name for o_ in bpy.data.objects}
        # earlier files win (pass the newest re-runs first)
        dst.actions = [x for x in src.actions if x.startswith("friend_man__") and x not in have_a]
        dst.objects = [x for x in src.objects if x.startswith("friend_man__") and x not in have_o]
    for act in dst.actions:
        if act is None:
            continue
        act.use_fake_user = True
        n += 1
    for o in dst.objects:
        if o is None:
            continue
        props_col.objects.link(o)
        o.hide_viewport = True; o.hide_render = True
for lib in list(bpy.data.libraries):
    bpy.data.libraries.remove(lib)
# drop leftover duplicates (".001") if any
for act in list(bpy.data.actions):
    if act.name.startswith("friend_man__") and "." in act.name:
        bpy.data.actions.remove(act)
rig.animation_data_create()
rig.animation_data.action = None
print("ACTIONS", len([x for x in bpy.data.actions if x.name.startswith("friend_man__")]))
bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
print("SAVED", out, os.path.getsize(out) / 1e6, "MB")
