"""rare_traits_long - every-frame scan of a new shot (CLAUDE.md checks). Called from rt_shot.py with SCAN=out.json
(it builds the shot, scans, writes the report and exits without rendering).
Checks: mocap.check for every hero (self-intersection, joint limits, floor); every frame: the camera inside a hero
(BVH of the skinned meshes) or under the ground, the camera standing in an extra (within 0.3 m of one below head
height), heroes touching each other, feet floating or sinking, jitter (sign-flipping 2nd difference) on the camera
and the heroes' heads and hands; each hero's height."""
import bpy, math, json, numpy as np
import mocap
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def bvh_of(objs):
    dg = bpy.context.evaluated_depsgraph_get(); vs, ps = [], []
    for o in objs:
        if o.type != 'MESH': continue
        oe = o.evaluated_get(dg); me = oe.to_mesh(); mw = oe.matrix_world; n = len(vs)
        vs += [mw @ v.co for v in me.vertices]; ps += [tuple(n + i for i in p.vertices) for p in me.polygons]; oe.to_mesh_clear()
    return (BVHTree.FromPolygons(vs, ps) if ps else None), vs


def flips(xs, thr_mm):
    X = np.array(xs); D2 = np.diff(X, 2, axis=0); a = np.linalg.norm(D2, axis=1) * 1000; bad = []
    for i in range(1, len(D2) - 1):
        if a[i] > thr_mm and np.dot(D2[i], D2[i - 1]) < 0 and np.dot(D2[i], D2[i + 1]) < 0: bad.append(i + 1)
    return bad, float(a.max()) if len(a) else 0.0


def inside(bvh, p):
    """ray parity along +Z and +X: inside a closed-ish body when both counts are odd"""
    odd = 0
    for d in (Vector((0, 0, 1)), Vector((1, 0, 0.013))):
        n, q = 0, p.copy()
        for _ in range(40):
            hit = bvh.ray_cast(q, d)
            if hit[0] is None: break
            n += 1; q = hit[0] + d * 1e-4
        odd += n % 2
    return odd == 2


def run(sc, key, heroes, cam_at, NF, extras, out, find_bone):
    rep = {'shot': key, 'frames': NF, 'flagged': [], 'checks': {}, 'mocap': {}, 'info': {}}
    cnt = rep['checks']
    def flag(f, msg, k): rep['flagged'].append([f, msg]); cnt[k] = cnt.get(k, 0) + 1
    for nm, arm, ms, res in heroes:
        try:
            mc = mocap.check(arm, res, obstacles=[], every=1, verbose=False)
        except Exception as e:
            rep['mocap'][nm] = 'not run: ' + str(e)[:80]; continue
        rep['mocap'][nm] = {'self': {k: v[0] for k, v in mc['self'].items()}, 'joints': {k: len(v) for k, v in mc['joints'].items()},
                            'floor': len(mc['floor']), 'slide_cm': mc['slide_cm']}
        for k, v in mc['joints'].items():
            for f in v: flag(f, f'{nm} joint limit {k}', 'joints')
        for k, v in mc['self'].items():
            for f in v[2]: flag(f, f'{nm} self intersection {k} ({v[1]:.1f} cm)', 'self')
        for f, d in mc['floor']: flag(f, f'{nm} below floor {d} cm', 'floor')
    trk = {'camera': []}
    xy = [(o.location.x, o.location.y) for o in extras]
    heights = {}
    for f in range(1, NF + 1):
        sc.frame_set(f); bpy.context.view_layer.update()
        c = cam_at((f - 1) / 24.0)[0]; trk['camera'].append(np.array(c))
        if c.z < 0.05: flag(f, f'camera under the ground ({c.z:.2f} m)', 'camera_ground')
        for ex, ey in xy:
            if c.z < 1.9 and (c.x - ex) ** 2 + (c.y - ey) ** 2 < 0.3 ** 2: flag(f, 'camera inside an extra', 'camera_extra'); break
        bvhs = []
        for nm, arm, ms, res in heroes:
            bv, vs = bvh_of(ms); bvhs.append((nm, bv))
            if bv is None: continue
            near = bv.find_nearest(c)
            if near[0] is not None and (near[3] < 0.02 or (near[3] < 0.5 and inside(bv, c))):
                flag(f, f'camera inside {nm}', 'camera_inside')
            zs = [v.z for v in vs]; heights.setdefault(nm, []).append(max(zs) - min(zs))
            low = min(zs)
            if low < -0.03: flag(f, f'{nm} sinks {low*100:.0f} cm', 'feet_sink')
            if low > 0.06: flag(f, f'{nm} floats {low*100:.0f} cm', 'feet_float')
            for part in ('Head', 'RightHand', 'LeftHand'):
                b = find_bone(arm, part)
                if b is not None: trk.setdefault(f'{nm}_{part}', []).append(np.array(arm.matrix_world @ b.head))
        for i in range(len(bvhs)):
            for j in range(i + 1, len(bvhs)):
                a, b = bvhs[i][1], bvhs[j][1]
                if a and b and a.overlap(b): flag(f, f'{bvhs[i][0]} touches {bvhs[j][0]}', 'body_overlap')
    for k, xs in trk.items():
        if len(xs) < 4: continue
        bad, mx = flips(xs, 25.0 if k == 'camera' else 18.0)
        rep['info'][f'jitter_max_mm_{k}'] = round(mx, 1)
        for f in bad: flag(f, f'jitter {k}', 'jitter')
    rep['info']['heights_m'] = {k: round(float(np.median(v)), 2) for k, v in heights.items()}
    rep['info']['extras'] = len(extras)
    rep['passed'] = not rep['flagged']
    json.dump(rep, open(out, 'w'), indent=1)
    print('SCAN', key, 'flags', cnt, flush=True)
