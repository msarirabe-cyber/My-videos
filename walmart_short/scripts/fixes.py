"""Per-character fixes applied after mocap.apply (wired in by scene.person()).

  clear_arms(res, deg=6)   swing the upper arms slightly out from the body on frames where the
                           forearm / hand capsule (OUTER skin radius) would touch the torso / thigh.
                           Only as much as needed (1 deg steps, at most `deg`), eased in and out.
  fix_feet(arm, res)       per frame: lowest foot vertex of the skinned mesh -> hips z offset so
                           the planted foot sits 0-3 mm above the floor (smoothed, never below).
Both rewrite res.M / res.hips and the action (mocap.write_action).
"""
import math
import numpy as np
import mocap


def _outer_radii(T, pct=85):
    """capsule radius per segment = pct-th percentile skin distance (outer surface, incl. clothes)"""
    import bpy
    pts = {}
    for o in bpy.data.objects:
        if o.type != 'MESH' or not any(m.type == 'ARMATURE' and m.object == T.arm for m in o.modifiers):
            continue
        mw = np.array(o.matrix_world)
        co = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', co)
        co = co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]
        gname = {g.index: mocap.canonical(g.name) for g in o.vertex_groups}
        for v in o.data.vertices:
            if v.groups:
                n = gname.get(max(v.groups, key=lambda g: g.weight).group)
                if n: pts.setdefault(n, []).append(co[v.index])
    rad = {}
    for seg, (a, b) in mocap.SEGMENTS.items():
        if T.j(a) is None or T.j(b) is None:
            continue
        bones = {'torso': ['Hips', 'Spine', 'Spine1', 'Spine2'], 'head': ['Head']}.get(seg, [a])
        if seg.endswith('_hand'):
            bones = [a] + [k for k in pts if k.startswith(a)]
        P = np.array(sum([pts.get(x, []) for x in bones], []))
        if len(P) < 10:
            rad[seg] = 0.05; continue
        pa, pb = mocap.seg_ends(T, seg)
        d = pb - pa
        t = np.clip(((P - pa) @ d) / (d @ d), 0, 1)
        rad[seg] = float(np.percentile(np.linalg.norm(P - (pa + t[:, None] * d), axis=1), pct))
    return rad


def clear_arms(res, deg=6, margin=0.003, step=1.0, mesh_check=True, max_deg=15):
    """capsule pass up to `deg`, then (mesh_check) a skinned-mesh pass adding 1 deg steps up to
    `max_deg` only on frames where the real forearm/hand is still inside the torso.
    Returns the max abduction used per side (degrees)."""
    T, hips = res.T, res.hips
    rad = getattr(res, 'outer_rad', None) or _outer_radii(T)
    res.outer_rad = rad
    M = res.M.copy()
    used = {}
    for side, seg in (('Left', 'l'), ('Right', 'r')):
        ia, ife = T.map[side + 'Arm'], T.map[side + 'ForeArm']
        P = mocap.target_fk(T, M, hips)
        top = T.map['Neck'] if 'Neck' in T.map else T.map['Head']
        out = P[:, ia] - (P[:, T.map['Hips']] + P[:, top]) / 2
        out[:, 2] = 0
        out /= np.linalg.norm(out, axis=-1, keepdims=True) + 1e-9
        pairs = [(f'{seg}_forearm', 'torso'), (f'{seg}_hand', 'torso'), (f'{seg}_hand', f'{seg}_thigh'), (f'{seg}_forearm', f'{seg}_thigh')]
        pairs = [p for p in pairs if p[0] in rad and p[1] in rad]
        ang = np.zeros(len(M))
        nsteps = int(round(deg / step))
        for k in range(nsteps + 1):
            P = mocap.target_fk(T, mocap._abduct(T, M, ia, ife, out, ang), hips)
            pen = np.zeros(len(M))
            for s1, s2 in pairs:
                d = mocap._seg_dist(*mocap.seg_ends(T, s1, P), *mocap.seg_ends(T, s2, P))
                pen = np.maximum(pen, rad[s1] + rad[s2] + margin - d)
            bad = pen > 0
            if not bad.any() or k == nsteps:
                break
            ang = ang + np.where(bad, math.radians(step), 0)
        if ang.any():
            w = 4   # hold the widest value around each bad frame, then ease (no pops)
            pad = np.concatenate([np.zeros(w), ang, np.zeros(w)])
            ang = mocap.smooth(np.max([pad[i:i + len(ang)] for i in range(2 * w + 1)], axis=0), 2.5)
            M = mocap._abduct(T, M, ia, ife, out, ang)
        res.__dict__.setdefault('_ang', {})[side] = (ang, ia, ife, out)
    res.M = M
    mocap.write_action(T, res.M, res.hips, res.frames[0], res.action.name)
    # mesh-verified pass: where the real skinned forearm/hand still goes into the torso, add more
    if mesh_check:
        base_M = M
        extra = {s: np.zeros(len(M)) for s in ('Left', 'Right')}
        for it in range(int(round((max_deg - deg) / step))):
            bad = _mesh_arm_hits(res)
            if not any(b.any() for b in bad.values()):
                break
            M = base_M
            for side in ('Left', 'Right'):
                ang0, ia, ife, out = res._ang[side]
                extra[side] = extra[side] + np.where(bad[side], math.radians(step), 0)
                w = 4
                pad = np.concatenate([np.zeros(w), extra[side], np.zeros(w)])
                e = mocap.smooth(np.max([pad[i:i + len(M)] for i in range(2 * w + 1)], axis=0), 2.5)
                M = mocap._abduct(T, M, ia, ife, out, np.maximum(e, extra[side]))
            res.M = M
            mocap.write_action(T, res.M, res.hips, res.frames[0], res.action.name)
        for side in ('Left', 'Right'):
            res._ang[side] = (res._ang[side][0] + extra[side],) + res._ang[side][1:]
    for side in ('Left', 'Right'):
        used[side] = round(float(np.degrees(res._ang[side][0].max())), 1)
    return used


def _mesh_arm_hits(res, tol=0.001):
    """per side, per frame: True where forearm/hand vertices are > tol inside the torso of the SAME mesh"""
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    arm = res.T.arm
    meshes = mocap.body_meshes(arm)
    labs = []
    for o in meshes:
        g = {x.index: mocap.canonical(x.name) for x in o.vertex_groups}
        labs.append(np.array([mocap._part_group(g.get(max(v.groups, key=lambda e: e.weight).group, '?')) if v.groups else '?'
                              for v in o.data.vertices], dtype=object))
    f0, f1 = res.frames
    out = {'Left': np.zeros(f1 - f0 + 1, bool), 'Right': np.zeros(f1 - f0 + 1, bool)}
    sidelab = []
    for o in meshes:
        g = {x.index: mocap.canonical(x.name) for x in o.vertex_groups}
        sidelab.append(np.array([('L' if g.get(max(v.groups, key=lambda e: e.weight).group, '').startswith('Left') else 'R') if v.groups else '?'
                                 for v in o.data.vertices], dtype=object))
    scn = bpy.context.scene
    for k, f in enumerate(range(f0, f1 + 1)):
        scn.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        for o, lab, sl in zip(meshes, labs, sidelab):
            tor = np.isin(lab, ['torso', 'hips'])
            armv = np.isin(lab, ['forearm', 'hand'])
            if not tor.any() or not armv.any():
                continue
            e = o.evaluated_get(dg); me = e.to_mesh()
            co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
            mw = np.array(e.matrix_world); co = co @ mw[:3, :3].T + mw[:3, 3]
            me.calc_loop_triangles()
            tri = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('vertices', tri); tri = tri.reshape(-1, 3)
            e.to_mesh_clear()
            tt = tri[tor[tri].all(1)]
            if not len(tt):
                continue
            bvh = BVHTree.FromPolygons(co.tolist(), tt.tolist(), all_triangles=True)
            lo, hi = co[tor].min(0) - 0.01, co[tor].max(0) + 0.01
            for side, sc in (('Left', 'L'), ('Right', 'R')):
                if out[side][k]:
                    continue
                idx = np.nonzero(armv & (sl == sc))[0]
                pts = co[idx]
                pts = pts[np.all((pts >= lo) & (pts <= hi), 1)]
                for v in pts[::2]:
                    loc, nrm, _, d = bvh.find_nearest(Vector(v), 0.05)
                    if loc is not None and d > tol and (Vector(v) - loc).dot(nrm) < 0:
                        out[side][k] = True; break
    return out


def fix_feet(arm, res, target=0.0015, flight=0.04, sigma=1.5):
    """hips z offset so the lowest foot vertex is at `target` (0-3 mm band) on frames where a foot is
    planted (lowest foot vertex < `flight` above the floor); airborne frames (running) are left alone
    except for an eased blend. Never pushes any body part below the floor. Returns max |offset|."""
    import bpy
    scn = bpy.context.scene
    meshes = mocap.body_meshes(arm)
    if not meshes:
        return 0.0
    parts = mocap.vertex_parts(meshes, step=1)
    foot = np.array([('Foot' in p) or ('Toe' in p) for p in parts])
    f0, f1 = res.frames
    n = f1 - f0 + 1
    fz = np.zeros(n); bz = np.zeros(n)
    for k, f in enumerate(range(f0, f1 + 1)):
        scn.frame_set(f)
        pts = mocap._eval_points(meshes, bpy.context.evaluated_depsgraph_get(), step=1)
        fz[k] = pts[foot, 2].min() if foot.any() else pts[:, 2].min()
        bz[k] = pts[:, 2].min()
    fl = res.floor_z
    planted = (fz - fl) < flight
    off = np.where(planted, fl + target - fz, 0.0)
    off = mocap.smooth(off, sigma)
    # never below the floor (any body part), never above the 3 mm band when planted
    off = np.maximum(off, fl - bz)
    off = np.where(planted, np.minimum(off, fl + 0.003 - fz), off)
    off = np.maximum(off, fl - bz)
    res.hips = res.hips + np.stack([0 * off, 0 * off, off], 1)
    mocap.write_action(res.T, res.M, res.hips, f0, res.action.name)
    return float(np.abs(off).max())
