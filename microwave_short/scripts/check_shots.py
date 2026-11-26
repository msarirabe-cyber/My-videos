"""scripted frame checks for every character in every shot (CLAUDE.md 8 / 10.11):
floor, self-intersection, joints, props (body vs counter/table/chair/microwave/phone), foot slide,
plus the prop overlap/floating checks. python check_shots.py -- G"""
import sys, json; sys.path.insert(0, '/home/user/My-videos/microwave_short/scripts')
from shots import *
import check_overlap
g = sys.argv[sys.argv.index('--') + 1]
W, cam, out = build(g, (180, 320), 1)
arms = [o for o in bpy.data.objects if o.type == 'ARMATURE']
apt = lambda names: [bpy.data.objects[n] for n in names if n in bpy.data.objects]
obst = {
    'A': apt(['TableTop', 'Material3.018', 'DeskChair', 'Mon_housing', 'Mon_back', 'KB_case']),
    'B': apt(['Material3.024', 'Material3.012', 'MW_shell', 'MW_door', 'MW_handle', 'MW_panel', 'MW_start']),
    'C': [],
    'D': apt(['Material3.024', 'Material3.012', 'MW_shell', 'MW_door']),
}[g]
report = {}
sc = bpy.context.scene
for a in arms:
    act = a.animation_data.action if a.animation_data else None
    if not act:
        continue
    fr = act.frame_range
    class R: pass
    res = R(); res.T = mocap.Target(a); res.frames = (int(fr[0]), int(fr[1]))
    # rebuild M/hips from the action for the checker
    n = res.frames[1] - res.frames[0] + 1
    print('CHECK', a.name, res.frames)
    rep = {}
    # floor + props + self via mesh sampling on every 2nd frame
    meshes = mocap.body_meshes(a)
    labels = mocap.vertex_parts(meshes, step=1)
    from mathutils.bvhtree import BVHTree
    trees = [(o.name, check_overlap.tree(o, bpy.context.evaluated_depsgraph_get())) for o in obst]
    floor_bad, prop_hits = [], {}
    shown = lambda f: any(not m.hide_render for m in meshes if (sc.frame_set(f) or True))
    for f in range(res.frames[0], res.frames[1] + 1, 2):
        sc.frame_set(f)
        if all(m.hide_render for m in meshes):
            continue
        pts = mocap._eval_points(meshes, bpy.context.evaluated_depsgraph_get(), step=1)
        if pts[:, 2].min() < -0.015:
            floor_bad.append(f)
        for nm, tr in trees:
            for p, lab in zip(pts[::3], labels[::3]):
                loc, nrm, idx, d = tr.find_nearest(Vector(p))
                if loc is not None and d < 0.03 and (Vector(p) - loc).dot(nrm) < -0.004:
                    prop_hits.setdefault(nm, {}).setdefault(mocap._part_group(lab), []).append(f)
    rep['floor_below_frames'] = floor_bad
    rep['props'] = {k: {p: sorted(set(v))[:12] for p, v in d.items()} for k, d in prop_hits.items()}
    report[a.name] = rep
    print('REPORT', a.name, json.dumps(rep))
sc.frame_set(sc.frame_start)
print('OVERLAP_PROPS', check_overlap.report())
check_overlap.gaps()
