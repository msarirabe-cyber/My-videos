"""mocap.check's self-intersection test uses capsules (limb radius estimates). For every frame it flags, this checks
the REAL skinned skin mesh: do triangles of the two body parts actually intersect (BVH overlap)?
Writes "self_mesh" into <libdir>/<clip>.json.
~/bpyenv/bin/python verify_self.py -- <lead_man_base.blend> <libdir> [clip ...]"""
import bpy, sys, os, json, glob
import numpy as np
from mathutils.bvhtree import BVHTree
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
a = sys.argv[sys.argv.index("--") + 1:]
base, lib = a[0], a[1]
clips = a[2:] or [os.path.basename(p)[:-5] for p in glob.glob(os.path.join(lib, "*.json"))]
bpy.ops.wm.open_mainfile(filepath=base)
import pose_util, lead, mocap
R = lead.rig(); B = lead.body()
for o in bpy.data.objects:
    for md in getattr(o, "modifiers", []):
        if md.type == 'SUBSURF':
            md.show_viewport = False
for md in B.modifiers:        # whole skin (outfit masks off) so vertex indices match the labels
    if md.type == 'MASK':
        md.show_viewport = False
# part label per body vertex (dominant bone -> mocap part group)
gi = {g.index: mocap._part_group(mocap.canonical(g.name)) + ("_L" if g.name.startswith("Left") or g.name.endswith(".L") else
                                                            "_R" if g.name.startswith("Right") or g.name.endswith(".R") else "")
      for g in B.vertex_groups}
lab = np.array([gi.get(max(v.groups, key=lambda e: e.weight).group, "?") if v.groups else "?" for v in B.data.vertices])
NAME = {"l_shin": {"shin_L"}, "r_shin": {"shin_R"}, "l_thigh": {"thigh_L"}, "r_thigh": {"thigh_R"},
        "l_forearm": {"forearm_L"}, "r_forearm": {"forearm_R"}, "l_upperarm": {"upper arm_L"},
        "r_upperarm": {"upper arm_R"}, "torso": {"torso", "hips"}, "head": {"head", "neck"},
        "l_hand": {"hand_L"}, "r_hand": {"hand_R"}, "l_foot": {"foot_L"}, "r_foot": {"foot_R"}}


def part_of(cap):
    return NAME.get(cap, {cap})


for clip in clips:
    jp = os.path.join(lib, clip + ".json")
    j = json.load(open(jp))
    flagged = j["check"]["self"]
    if not flagged:
        continue
    with bpy.data.libraries.load(os.path.join(lib, clip + ".blend")) as (s_, d_):
        d_.actions = list(s_.actions)
    R.animation_data_create(); R.animation_data.action = d_.actions[0]
    lead.strip_bones(R, lead.FACE_BONES | lead.FINGER_BONES)
    out = {}
    frames = j.get("self_frames", {})
    for key in flagged:
        pa, pb_ = [part_of(x.strip()) for x in key.split(" x ")]
        fr = range(int(d_.actions[0].frame_range[0]), int(d_.actions[0].frame_range[1]) + 1)
        hits = 0
        for f in fr:
            bpy.context.scene.frame_set(f)
            dg = bpy.context.evaluated_depsgraph_get()
            e = B.evaluated_get(dg); me = e.to_mesh()
            n = len(me.vertices)
            if n != len(lab):
                e.to_mesh_clear(); continue
            co = np.empty(n * 3); me.vertices.foreach_get("co", co); co = co.reshape(n, 3)
            polys = [tuple(p.vertices) for p in me.polygons]
            e.to_mesh_clear()
            def tree(part):
                ps = [p for p in polys if all(lab[i] in part for i in p)]
                return BVHTree.FromPolygons([tuple(v) for v in co], ps) if ps else None
            ta, tb = tree(pa), tree(pb_)
            if ta and tb and ta.overlap(tb):
                hits += 1
        out[key] = {"mesh_frames": hits, "parts": [sorted(pa), sorted(pb_)]}
    j["self_mesh"] = out
    json.dump(j, open(jp, "w"), indent=1)
    print("SELF", clip, out)
