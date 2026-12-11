"""Collect the per-clip results into the deliverables:
  lead_man.blend                 = character (textures packed) + idle actions (lead_man__idle_stand / idle_sit)
  lead_man_mocap_library.blend   = every lead_man__<clip> action (fake user) + fitted props collections
~/bpyenv/bin/python merge_lib.py -- <lead_man_base.blend> <libdir> <outdir>"""
import bpy, sys, os, glob, json
a = sys.argv[sys.argv.index("--") + 1:]
base, lib, outd = a[0], a[1], a[2]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def load_all(clips):
    acts, cols = [], []
    for c in clips:
        p = os.path.join(lib, c + ".blend")
        if not os.path.exists(p):
            print("MISSING", c); continue
        with bpy.data.libraries.load(p) as (s_, d_):
            d_.actions = list(s_.actions); d_.collections = list(s_.collections)
        for x in d_.actions:
            x.use_fake_user = True; acts.append(x)
        cols += list(d_.collections)
    return acts, cols


clips = sorted(os.path.basename(p)[:-5] for p in glob.glob(os.path.join(lib, "*.json")))
# library file
bpy.ops.wm.read_factory_settings(use_empty=True)
acts, cols = load_all([c for c in clips])
holder = bpy.data.collections.new("lead_man__props")
for c in cols:
    holder.children.link(c)
holder.use_fake_user = True
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(outd, "lead_man_mocap_library.blend"), compress=True)
print("LIBRARY", len(acts), "actions")
# character file with the idles
bpy.ops.wm.open_mainfile(filepath=base)
import lead
acts, cols = load_all(["idle_stand", "idle_sit"])
R = lead.rig()
R.animation_data_create()
R.animation_data.action = None
lead.set_outfit(R, "hoodie")
lead.set_controls(R, {})
lead.relax_hands(R)
try:
    bpy.ops.file.pack_all()
except Exception as ex:
    print("pack failed", ex)
bpy.context.scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(outd, "lead_man.blend"), compress=True)
print("CHARACTER saved with", [x.name for x in acts])
