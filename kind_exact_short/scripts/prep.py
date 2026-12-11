"""Make one cached, ready-to-append blend per (character, outfit): the outfit is switched with the
character's own module, hidden outfit pieces + chair props are deleted. Run:
  ~/bpyenv/bin/python scripts/prep.py <kind> <outfit>
Output: kind_exact_short/cache/<kind>_<outfit>.blend (not committed; rebuild with this script)."""
import bpy, sys, os
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
CAST = os.path.join(REPO, "assets/characters/cast")
kind, outfit = sys.argv[-2], sys.argv[-1]
SRC = dict(lead="lead_man/lead_man.blend", woman="woman/woman.blend", kid="kid/kid.blend",
           friend="friend_man/friend_man.blend", oldw="old_woman/old_woman.blend", officer="officer/officer.blend")
DIR = dict(lead="lead_man", woman="woman", kid="kid", friend="friend_man", oldw="old_woman", officer="officer")
bpy.ops.wm.open_mainfile(filepath=os.path.join(CAST, SRC[kind]))
sys.path.insert(0, os.path.join(CAST, DIR[kind], "scripts"))
rig = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
if outfit != "default":
    if kind == "lead":
        import lead; lead.set_outfit(rig, outfit)
    elif kind == "woman":
        import outfits; outfits.set_outfit(rig, outfit)
    elif kind == "kid":
        import look_kid; look_kid.set_outfit(outfit, rig)
    elif kind == "friend":
        import look_friend; look_friend.set_outfit_grounded(outfit)
    elif kind == "oldw":
        import outfits; outfits.set_outfit(outfit, rig)
    elif kind == "officer":
        import outfit as ofit; ofit.set_outfit(rig, outfit, helmet=False)
bpy.context.view_layer.update()
keep = {rig}
for o in bpy.data.objects:
    p = o
    while p.parent: p = p.parent
    if p == rig and o != rig and not o.hide_render:
        keep.add(o)
for o in list(bpy.data.objects):
    if o not in keep:
        bpy.data.objects.remove(o, do_unlink=True)
rig.animation_data_clear() if rig.animation_data and not rig.animation_data.drivers else None
if rig.animation_data: rig.animation_data.action = None
for a in list(bpy.data.actions):
    if a.users == 0: bpy.data.actions.remove(a)
for b in rig.pose.bones:
    b.location = (0, 0, 0); b.rotation_quaternion = (1, 0, 0, 0)
rig["kx_kind"] = kind; rig["kx_outfit"] = outfit; rig["kx_ground_z"] = rig.location.z
rig.location.x = rig.location.y = 0
bpy.ops.outliner.orphans_purge(do_recursive=True)
os.makedirs(os.path.join(REPO, "kind_exact_short/cache"), exist_ok=True)
out = os.path.join(REPO, f"kind_exact_short/cache/{kind}_{outfit}.blend")
bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
print("SAVED", out, len(keep), "objects", rig.name, "z", rig.location.z)
