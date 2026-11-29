# idiot forearm+hand faces vs torso (Spine*) faces: triangle-exact, pairs sharing a vertex ignored
from mathutils.bvhtree import BVHTree as _BT
def _faces_by_bone(o):
    names = {g.index: g.name for g in o.vertex_groups}
    dom = []
    for v in o.data.vertices:
        g = max(v.groups, key=lambda g: g.weight) if v.groups else None
        dom.append(names.get(g.group, '') if g else '')
    lab = []
    for p in o.data.polygons:
        cnt = {}
        for vi in p.vertices:
            cnt[dom[vi]] = cnt.get(dom[vi], 0) + 1
        lab.append(max(cnt, key=cnt.get))
    return lab
_res = {}
for bo in mocap.body_meshes(a_arm):
    lab = _faces_by_bone(bo)
    arm_f = [i for i, n in enumerate(lab) if any(k in n for k in ('ForeArm', 'Hand'))]
    tor_f = [i for i, n in enumerate(lab) if 'Spine' in n]
    if not arm_f or not tor_f:
        continue
    for fr in range(F0, F1 + 1):
        scn.frame_set(fr)
        dg = bpy.context.evaluated_depsgraph_get(); eo = bo.evaluated_get(dg); me = eo.to_mesh(); mw = eo.matrix_world
        vs = [mw @ v.co for v in me.vertices]
        A_ = [tuple(me.polygons[i].vertices) for i in arm_f]; B_ = [tuple(me.polygons[i].vertices) for i in tor_f]
        eo.to_mesh_clear()
        ta = _BT.FromPolygons(vs, A_); tb = _BT.FromPolygons(vs, B_)
        n = sum(1 for i, j in ta.overlap(tb) if not (set(A_[i]) & set(B_[j])))
        if n:
            _res.setdefault(bo.name, []).append((fr, n))
for k, v in _res.items():
    print('SELF forearm/hand-vs-torso', k, 'frames', [f for f, _ in v], 'pairs', sum(n for _, n in v))
print('SELF check done; meshes with overlaps:', len(_res))
