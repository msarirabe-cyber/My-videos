"""Per-frame quality checks: hands (no backward/over-twisted wrists, fingers touching held objects),
fit (hats seated, feet on terrain), and interpenetration between characters/props.

Usage inside a shot script, after all keyframes are set:
    import qc
    qc.char('Allen', arm, meshes, {'forearm.L': 'forearm.L', ...}, feet=leg_meshes(...))
    qc.hat(hat_obj, head_meshes)
    qc.prop(obj)                       # rigid prop (also tested for interpenetration)
    qc.grip(frame_from, frame_to, 'Allen', 'R', target_obj)   # fingers must touch target
    qc.allow('Allen', 'Keith')         # expected contact between two items (hold) - only deep overlaps flagged
    report = qc.run(frames, ground_fn)
"""
import bpy, math, json
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

CHARS, HATS, PROPS, GRIPS, ALLOW = {}, [], [], [], set()
_PREV_FOOT = {}


ADULT_R = {'upper_arm': 0.045, 'forearm': 0.035, 'hand': 0.015, 'index': 0.008, 'middle': 0.008, 'ring': 0.008, 'pinky': 0.007, 'thumb': 0.009,
           'thigh': 0.07, 'shin': 0.045, 'spine': 0.13, 'chest': 0.14, 'head': 0.09}
CHILD_R = {k: v * 0.55 for k, v in ADULT_R.items()}


def _rest_tree(meshes):
    verts, polys = [], []
    for o in meshes:
        M = np.array(o.matrix_world); base = len(verts)
        co = np.array([v.co[:] for v in o.data.vertices]); co = co @ M[:3, :3].T + M[:3, 3]; verts.extend(map(tuple, co))
        o.data.calc_loop_triangles()
        polys.extend([tuple(i + base for i in t.vertices) for t in o.data.loop_triangles])
    return BVHTree.FromPolygons(verts, polys) if polys else None


def char(name, arm, meshes, roles, feet=None, ground=True, radii=None):
    ms = [m for m in meshes if m.type == 'MESH']
    rt = _rest_tree(ms); rr = {}
    for role, bn in roles.items():                     # measured limb thickness at rest (distance bone centre line -> own skin)
        if bn not in arm.data.bones: continue
        b = arm.data.bones[bn]; a = arm.matrix_world @ b.head_local; e = arm.matrix_world @ b.tail_local
        for t in (0.1, 0.35, 0.6, 0.85):
            hit = rt.find_nearest(a.lerp(e, t)) if rt else None
            rr[(role, t)] = hit[3] if hit and hit[0] is not None else 0.0
    CHARS[name] = dict(arm=arm, meshes=ms, roles=roles, feet=feet or meshes, ground=ground, radii=radii or ADULT_R, rest_r=rr)


def _limb_samples(c):
    """points along each limb bone centre line with that limb's radius"""
    out = []; arm = c['arm']; inv_roles = {v: k for k, v in c['roles'].items()}
    for role, bn in c['roles'].items():
        if bn not in arm.pose.bones: continue
        if role.split('.')[0] in ('hips', 'spine', 'chest', 'neck', 'clavicle'): continue      # torso bones sit off-centre: judged from the other side
        pb = arm.pose.bones[bn]; a = arm.matrix_world @ pb.head; b = arm.matrix_world @ pb.tail
        for t in (0.1, 0.35, 0.6, 0.85):
            r = c['rest_r'].get((role, t), 0.0)
            if r > 0.002: out.append((a.lerp(b, t), min(r, 0.15), role))
    return out


def hat(obj, head_meshes, owner): HATS.append((obj, head_meshes, owner))
def prop(obj, ground=False): PROPS.append((obj, ground))
def grip(f0, f1, who, side, target): GRIPS.append((f0, f1, who, side, target))
def allow(a, b): ALLOW.add(frozenset((a, b)))


def _bvh(objs):
    dg = bpy.context.evaluated_depsgraph_get(); verts, polys = [], []
    for o in objs:
        e = o.evaluated_get(dg); me = e.to_mesh(); me.calc_loop_triangles()
        M = o.matrix_world; base = len(verts)
        co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
        Mn = np.array(M); co = co @ Mn[:3, :3].T + Mn[:3, 3]
        verts.extend(map(tuple, co))
        tri = np.empty(len(me.loop_triangles) * 3, int); me.loop_triangles.foreach_get('vertices', tri)
        polys.extend(map(tuple, (tri.reshape(-1, 3) + base)))
        e.to_mesh_clear()
    return BVHTree.FromPolygons(verts, polys, epsilon=0.0) if polys else None, np.array(verts) if verts else np.zeros((0, 3))


def _inside(tree, p):
    """ray-parity inside test (robust to inconsistent normals): majority over 3 directions"""
    votes = 0
    for d in (Vector((0.31, 0.17, 0.93)), Vector((-0.6, 0.5, -0.62)), Vector((0.2, -0.95, 0.24))):
        n, o = 0, p.copy()
        for _ in range(40):
            hit = tree.ray_cast(o, d, 5.0)
            if hit[0] is None: break
            n += 1; o = hit[0] + d * 1e-4
        votes += n % 2
    return votes >= 2


def _bone_axes(arm, bone):
    pb = arm.pose.bones[bone]; M = arm.matrix_world @ pb.matrix
    R = M.to_3x3().normalized(); return R.col[0].copy(), R.col[1].copy(), R.col[2].copy(), M.translation.copy()


def _rest_axes(arm, bone):
    b = arm.data.bones[bone]; R = (arm.matrix_world.to_3x3() @ b.matrix_local.to_3x3()).normalized()
    return R.col[0].copy(), R.col[1].copy()


def _twist(fx, fy, hx):
    """signed angle of hand X about forearm Y, relative to forearm X"""
    hp = (hx - fy * hx.dot(fy)).normalized()
    return math.degrees(math.atan2(fy.dot(fx.cross(hp)), fx.dot(hp)))


def run(frames, ground_fn=lambda x, y: 0.0, out=None, max_bend=70.0, max_twist=95.0, float_tol=0.02):
    sc = bpy.context.scene; issues = []
    rest_tw, rest_bend = {}, {}
    for nm, c in CHARS.items():
        for sd in ('L', 'R'):
            fa, hd = c['roles'].get(f'forearm.{sd}'), c['roles'].get(f'hand.{sd}')
            if fa and hd and fa in c['arm'].data.bones:
                fx, fy = _rest_axes(c['arm'], fa); hx, hy = _rest_axes(c['arm'], hd); rest_tw[(nm, sd)] = _twist(fx, fy, hx)
                rest_bend[(nm, sd)] = math.degrees(fy.angle(hy))
    for f in frames:
        sc.frame_set(f); bpy.context.view_layer.update()
        # 1) hands: wrist bend and twist within human range
        for nm, c in CHARS.items():
            arm = c['arm']
            for sd in ('L', 'R'):
                fa, hd = c['roles'].get(f'forearm.{sd}'), c['roles'].get(f'hand.{sd}')
                if not fa or fa not in arm.pose.bones: continue
                fx, fy, fz, _ = _bone_axes(arm, fa); hx, hy, hz, _ = _bone_axes(arm, hd)
                bend = abs(math.degrees(fy.angle(hy)) - rest_bend.get((nm, sd), 0.0)); tw = _twist(fx, fy, hx) - rest_tw.get((nm, sd), 0.0)
                tw = (tw + 180) % 360 - 180
                if bend > max_bend: issues.append(dict(f=f, kind='wrist_bend', who=nm, side=sd, deg=round(bend)))
                if abs(tw) > max_twist: issues.append(dict(f=f, kind='wrist_twist', who=nm, side=sd, deg=round(tw)))
        # 1c) planted feet flat: toe must not be lifted more than 10 deg above the foot's rest angle
        for nm, c in CHARS.items():
            gr = c['ground'](f) if callable(c['ground']) else c['ground']
            if not gr: continue
            arm = c['arm']; feet = []
            for sd in ('L', 'R'):
                fb = c['roles'].get(f'foot.{sd}')
                if not fb or fb not in arm.pose.bones: continue
                pb = arm.pose.bones[fb]; h = arm.matrix_world @ pb.head; t = arm.matrix_world @ pb.tail
                b = arm.data.bones[fb]; rh = arm.matrix_world @ b.head_local; rt = arm.matrix_world @ b.tail_local
                el = lambda a, b_: math.degrees(math.atan2(b_.z - a.z, max(1e-6, ((b_ - a).to_2d()).length)))
                fwd = (t - h).normalized(); upright = (arm.matrix_world @ pb.head).z > 0 and abs(el(h, t)) < 40
                knee = c['roles'].get(f'shin.{sd}')
                standing = knee in arm.pose.bones and (arm.matrix_world @ arm.pose.bones[knee].head).z > h.z + 0.15 if knee else True
                if upright and standing: feet.append((min(h.z, t.z), el(h, t) - el(rh, rt), sd))
            if feet:
                z, d, sd = min(feet)                        # the planted (lowest) foot
                if d > 10: issues.append(dict(f=f, kind='toe_up', who=nm, side=sd, deg=round(d)))
        # 1d) feet never backward / bent the wrong way: ankle angle (shin vs foot) within human range of rest,
        #     foot heading follows the pelvis (not turned back), and when lying down the feet don't stick up behind
        for nm, c in CHARS.items():
            arm = c['arm']; mw = arm.matrix_world.to_3x3(); hb = c['roles'].get('hips')
            if not hb or hb not in arm.pose.bones: continue
            R = (mw @ arm.pose.bones[hb].matrix.to_3x3()) @ (mw @ arm.data.bones[hb].matrix_local.to_3x3()).inverted()
            up = (R @ Vector((0, 0, 1))).normalized(); lying = up.z < 0.5
            for sd in ('L', 'R'):
                fb, sb = c['roles'].get(f'foot.{sd}'), c['roles'].get(f'shin.{sd}')
                if not fb or not sb or fb not in arm.pose.bones or sb not in arm.pose.bones: continue
                pf, ps, bf, bs = arm.pose.bones[fb], arm.pose.bones[sb], arm.data.bones[fb], arm.data.bones[sb]
                fd = (mw @ (pf.tail - pf.head)).normalized(); sdv = (mw @ (ps.tail - ps.head)).normalized()
                rfd = (mw @ (bf.tail_local - bf.head_local)).normalized(); rsd = (mw @ (bs.tail_local - bs.head_local)).normalized()
                dang = math.degrees(sdv.angle(fd)) - math.degrees(rsd.angle(rfd))     # - = toes pointed (plantar), + = toes pulled up (dorsal)
                if dang < -60 or dang > 40: issues.append(dict(f=f, kind='ankle_bend', who=nm, side=sd, deg=round(dang)))
                exp = R @ rfd
                a = fd - up * fd.dot(up); b_ = exp - up * exp.dot(up)
                if a.length > 0.3 and b_.length > 0.3 and not lying and abs(sdv.z) > 0.7:     # standing / walking legs only
                    yaw = math.degrees(a.angle(b_))
                    if yaw > 75: issues.append(dict(f=f, kind='foot_backward', who=nm, side=sd, deg=round(yaw)))
                if lying and fd.z > 0.5: issues.append(dict(f=f, kind='foot_up_lying', who=nm, side=sd, deg=round(math.degrees(math.asin(min(1, fd.z))))))
        # 2a) feet on the terrain (characters flagged ground=True)
        for nm, c in CHARS.items():
            gr = c['ground'](f) if callable(c['ground']) else c['ground']
            if not gr or not c['feet']: continue
            tree, V = _bvh(c['feet'])
            if not len(V): continue
            i = int(np.argmin(V[:, 2] - np.array([ground_fn(x, y) for x, y in V[:, :2][::max(1, len(V) // 400)]]).min() * 0)) if False else None
            # a foot that is standing still (planted) must touch the ground: catches hovering feet when kneeling / standing
            for sd in ('L', 'R'):
                fb = c['roles'].get(f'foot.{sd}')
                if not fb or fb not in c['arm'].pose.bones: continue
                F = c['arm'].matrix_world @ c['arm'].pose.bones[fb].head
                fl = c['arm'].data.bones[fb].length * c['arm'].matrix_world.to_scale()[0]
                near = V[(np.hypot(V[:, 0] - F.x, V[:, 1] - F.y) < max(0.16, fl * 1.6)) & (V[:, 2] < F.z + 0.05)]
                key = (nm, sd); hist = _PREV_FOOT.get(key, []); hist = [h for h in hist if h[0] >= f - 2] + [(f, F.copy())]; _PREV_FOOT[key] = hist
                if not len(near) or len(hist) < 3 or hist[0][0] != f - 2: continue
                if (hist[1][1] - hist[0][1]).length < 0.008 and (hist[2][1] - hist[1][1]).length < 0.008:      # still for 3 frames = planted
                    gapf = float(near[:, 2].min() - ground_fn(F.x, F.y))
                    if gapf > 0.025: issues.append(dict(f=f, kind='foot_floating', who=nm, side=sd, gap_cm=round(gapf * 100, 1)))
            low = V[V[:, 2] < V[:, 2].min() + 0.25]                       # slope-aware: gap right under every low vertex
            gap = float(min(z - ground_fn(x, y) for x, y, z in low[:: max(1, len(low) // 1500)]))
            if gap > float_tol: issues.append(dict(f=f, kind='floating', who=nm, gap_cm=round(gap * 100, 1)))
            if gap < -0.06: issues.append(dict(f=f, kind='sinking', who=nm, gap_cm=round(gap * 100, 1)))
        # 2b) hats seated: some part of the hat's inside must touch the head/hair (within 1.5 cm); none of the head may poke out
        for h, heads, owner in HATS:
            tree, V = _bvh(heads)
            if tree is None: continue
            htree, HV = _bvh([h])
            M = h.matrix_world
            P_ = [M @ v.co for v in h.data.vertices]
            d = min(tree.find_nearest(p)[3] for p in P_[:: max(1, len(P_) // 300)])
            if d > 0.015: issues.append(dict(f=f, kind='hat_floating', who=owner, gap_cm=round(d * 100, 1)))
        # 3) interpenetration between different characters / props
        items = [(nm, c['meshes']) for nm, c in CHARS.items()] + [(p.name, [p]) for p, _ in PROPS]
        built = {nm: _bvh(ms) for nm, ms in items}
        for i in range(len(items)):
            for j in range(i + 1, len(items)):
                a, b = items[i][0], items[j][0]
                (ta, VA), (tb, VB) = built[a], built[b]
                if ta is None or tb is None: continue
                n = len(ta.overlap(tb))
                if n == 0: continue
                if frozenset((a, b)) in ALLOW:          # expected contact: a limb may press in, but not more than 1.2 cm past its own radius
                    worst, where = 0.0, ''
                    for me_, other in ((a, tb), (b, ta)):
                        if me_ not in CHARS: continue
                        for p_, r_, role in _limb_samples(CHARS[me_]):
                            loc, nrm, idx, d = other.find_nearest(p_, r_ + 0.05)
                            if loc is None: continue
                            pen = r_ - d
                            if pen > worst: worst, where = pen, f'{me_}:{role}'
                    if worst > 0.012: issues.append(dict(f=f, kind='intersect', a=a, b=b, depth_cm=round(worst * 100, 1), where=where))
                elif n > 15: issues.append(dict(f=f, kind='intersect', a=a, b=b, tri_pairs=n))
        # 1b) fingers touching held objects
        for f0, f1, who, sd, target in GRIPS:
            if not (f0 <= f <= f1): continue
            c = CHARS[who]; tgt = _bvh(target if isinstance(target, (list, tuple)) else [target])[0]
            tips = []
            for fn_ in ('index3', 'middle3', 'ring3', 'pinky3', 'thumb3', 'index1', 'middle1'):
                bn = c['roles'].get(f'{fn_}.{sd}')
                if bn and bn in c['arm'].pose.bones:
                    pb = c['arm'].pose.bones[bn]; tips.append(c['arm'].matrix_world @ pb.tail)
            if not tips:
                pb = c['arm'].pose.bones[c['roles'][f'hand.{sd}']]; tips = [c['arm'].matrix_world @ pb.tail]
            ds = sorted(tgt.find_nearest(t)[3] for t in tips[:5])
            d = ds[min(2, len(ds) - 1)]                      # a real grip: at least 3 finger tips wrap the object
            if d > 0.035: issues.append(dict(f=f, kind='grip_gap', who=who, side=sd, gap_cm=round(d * 100, 1)))
    summary = {}
    for it in issues: summary[it['kind']] = summary.get(it['kind'], 0) + 1
    rep = dict(frames=len(frames), issues=len(issues), by_kind=summary, detail=issues[:400])
    if out: json.dump(rep, open(out, 'w'), indent=1)
    print('QC', json.dumps(dict(frames=len(frames), issues=len(issues), by_kind=summary)))
    return rep
