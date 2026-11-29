bad = {}
for fr in range(F0, F1 + 1, 3):
    scn.frame_set(fr)
    for i in range(len(EYES)):
        for pj, (a_, b_) in enumerate(chain_pieces(i, fr)):
            n = max(2, int(np.linalg.norm(b_ - a_) / 0.01)); CP = a_ + np.linspace(0, 1, n)[:, None] * (b_ - a_)
            for name, (arm_, r_) in CHARS.items():
                B = cu.body_pts(mocap.body_meshes(arm_))[::2]
                lo = CP.min(0) - 0.05; hi = CP.max(0) + 0.05; B = B[np.all((B > lo) & (B < hi), 1)]
                if not len(B): continue
                D = np.sqrt(((CP[:, None] - B[None]) ** 2).sum(-1)); k = np.unravel_index(D.argmin(), D.shape)
                if D[k] < 0.012:
                    bad.setdefault((name, i, pj), []).append((fr, round(float(D[k]), 3), np.round(CP[k[0]], 2).tolist()))
for k, v in bad.items():
    print('CHAINHIT', k, 'side', EYES[k[1]][0], 'eye', np.round(EYES[k[1]][1], 2).tolist(), len(v), v[:3])

# triangle-exact: BVHTree.overlap of every chain piece against every character's posed mesh, every frame
from mathutils.bvhtree import BVHTree as _BT
def _wt(o):
    dg = bpy.context.evaluated_depsgraph_get(); eo = o.evaluated_get(dg); me = eo.to_mesh(); mw = eo.matrix_world
    vs = [mw @ v.co for v in me.vertices]; ps = [tuple(p.vertices) for p in me.polygons]; eo.to_mesh_clear()
    return _BT.FromPolygons(vs, ps)
_ov = {}
for fr in range(F0, F1 + 1):
    scn.frame_set(fr); update_chains(fr); bpy.context.view_layer.update()
    cts = [(o.name, _wt(o)) for o in CH_OBJS]
    for name, (arm_, r_) in CHARS.items():
        for bo in mocap.body_meshes(arm_):
            bt = _wt(bo)
            for cn, ct in cts:
                ov = bt.overlap(ct)
                if ov:
                    mats = {bo.data.materials[bo.data.polygons[i].material_index].name for i, _ in ov} if bo.data.materials else {bo.name}
                    key = name + ('(glove grip)' if mats <= {'IdiotGloves'} else '')
                    _ov.setdefault(key, []).append((fr, cn, len(ov)))
for name in sorted(set(list(CHARS) + list(_ov))):
    v = _ov.get(name, [])
    print('OVERLAP chain-vs-' + name, 'frames:', sorted(set(f for f, _, _ in v)), 'tri pairs:', sum(n for _, _, n in v))

# bucket vs bodies, triangle-exact, every frame (hands resting on the rim must TOUCH, not cross)
_bo = {}
for fr in range(F0, F1 + 1):
    scn.frame_set(fr); bpy.context.view_layer.update()
    st_ = _wt(seat)
    for name, (arm_, r_) in CHARS.items():
        for bo in mocap.body_meshes(arm_):
            ov = _wt(bo).overlap(st_)
            if ov:
                mats = sorted({bo.data.materials[bo.data.polygons[i].material_index].name for i, _ in ov}) if bo.data.materials else [bo.name]
                _bo.setdefault(name, []).append((fr, len(ov), mats))
for name in CHARS:
    v = _bo.get(name, [])
    print('OVERLAP bucket-vs-' + name, 'frames:', [f for f, _, _ in v], 'tri pairs:', sum(n for _, n, _ in v), 'parts:', sorted({m for _, _, ms in v for m in ms}))

# confetti vs bodies (every piece, every frame): BVH overlap
_cf = {}
for fr in range(F0, F1 + 1):
    scn.frame_set(fr); bpy.context.view_layer.update()
    bts = [(name, _wt(bo)) for name, (arm_, r_) in CHARS.items() for bo in mocap.body_meshes(arm_)]
    for o in CONF:
        if o.hide_render:
            continue
        ct = _wt(o)
        for name, bt in bts:
            if bt.overlap(ct):
                _cf.setdefault(name, set()).add((fr, o.name))
for name in CHARS:
    v = _cf.get(name, set())
    print('OVERLAP confetti-vs-' + name, 'frames:', sorted({f for f, _ in v})[:20], 'pieces:', sorted({n for _, n in v}))
