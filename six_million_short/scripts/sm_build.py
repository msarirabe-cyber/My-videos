"""one_in_six_million_short - build the whole scene: the town (square + plaza + town blocks + skyline), the woman with her
crowd of ~450, the big man in the plaza crowd (~9,000), Jake at his table with 8 people round him, the 3D numbers.
  CROWD=0  skips the instanced crowds (fast tests)   PLAZA=0  skips only the plaza crowd   NEAR=0  skips Jake's 8"""
import bpy, sys, os, math, time, random
sys.path[:0] = ['/home/user/My-videos/six_million_short/scripts', '/home/user/My-videos/blue_eyes_short/scripts',
                '/home/user/My-videos/one_in_a_million_short/scripts']
import om_common as C, sm_scene as S, be_set, om_set, om_crowd as CR
from mathutils import Vector

# a head taller than everyone: the crowd is a little shorter than in the earlier Shorts (men 1.70, women 1.60)
_lt, _lg, _lb = CR.load_teen, CR.load_girl, CR.load_blonde
CR.load_teen = lambda height=1.70: _lt(height)
CR.load_girl = lambda height=1.60, v=0: _lg(height, v)
CR.load_blonde = lambda height=1.61: _lb(height)
CR.LOADERS.update(teen=CR.load_teen, girl=CR.load_girl, blonde=CR.load_blonde)


def sunlit(x, y):
    sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get(); s = C.sun_dir()
    return all(not sc.ray_cast(dg, Vector((x + dx, y, z)), s)[0] for dx in (-0.6, 0.6) for z in (1.0, 1.9))


def pick_man_spot(near=(0.0, 70.0)):
    bpy.context.view_layer.update(); best = None
    for y in [48.0 + 2 * j for j in range(20)]:
        for x in [-16.0 + 2 * i for i in range(17)]:
            if sunlit(x, y):
                d = math.hypot(x - near[0], y - near[1])
                if best is None or d < best[0]: best = (d, x, y)
    if best: S.MAN[0], S.MAN[1] = best[1], best[2]
    print('MAN spot', S.MAN, 'sunlit' if best else 'shade', '| woman sunlit', sunlit(*S.GREEN), '| Jake sunlit', sunlit(*S.JAKE), flush=True)


def fast_lively_crowd(protos, pts, seed=11, face=(0.0, -1.0), spread=40.0, fixed=(), gap=0.20, n=600):
    """om_crowd.lively_crowd, the same rules, but each spot only tests the fixed people that come within 4 m of it
    (the original tests every fixed person at every spot, which takes most of an hour for the ~8,500 in the plaza)"""
    import numpy as np
    from collections import defaultdict
    rnd = random.Random(seed); base = math.atan2(face[0], -face[1])
    ri = [CR.BODY.index(nm) for nm in CR.REACH]
    grid = defaultdict(list)
    fixed = [np.asarray(f) for f in fixed]
    fxy = [f[:, :, :2].reshape(-1, 2) for f in fixed]
    def near(x, y):
        gx_, gy_ = int(math.floor(x / 2.0)), int(math.floor(y / 2.0))
        for i in (-1, 0, 1):
            for j in (-1, 0, 1): yield from grid[(gx_ + i, gy_ + j)]
    def clear(Wt, x, y, fx):
        for P in list(near(x, y)) + fx:
            A = Wt[:, ri][:, :, None, :] - P[:, None, :, :]
            B = P[:, ri][:, :, None, :] - Wt[:, None, :, :]
            if np.sqrt((A ** 2).sum(-1)).min() < gap or np.sqrt((B ** 2).sum(-1)).min() < gap: return False
            C_ = Wt[:, :, None, :2] - P[:, None, :, :2]
            if np.sqrt((C_[:, :3, :3] ** 2).sum(-1)).min() < 0.40: return False
        return True
    root = C.link(bpy.data.objects.new('crowd_fast', None)); obs = []; skipped = 0
    for i, (x, y) in enumerate(pts):
        if len(obs) >= n: break
        fx = [f for f, q in zip(fixed, fxy) if (np.hypot(q[:, 0] - x, q[:, 1] - y)).min() < 4.0]
        order = list(range(len(protos))); rnd.shuffle(order); ok = None
        yaw0 = base + math.radians(rnd.uniform(-spread, spread)); s = rnd.uniform(0.95, 1.05)
        for pi in order:
            for dy in (0, 35, -35, 70, -70):
                yaw = yaw0 + math.radians(dy)
                Wt = CR._world(protos[pi][1], x, y, yaw, s)
                if clear(Wt, x, y, fx): ok = (pi, yaw, Wt); break
            if ok: break
        if ok is None: skipped += 1; continue
        pi, yaw, Wt = ok
        o = bpy.data.objects.new(f'crowdF_{i:05d}', None)
        o.instance_type = 'COLLECTION'; o.instance_collection = protos[pi][0]
        o.location = (x, y, 0); o.rotation_euler = (0, 0, yaw); o.scale = (s, s, s)
        o.parent = root; bpy.context.scene.collection.objects.link(o); obs.append(o)
        grid[(int(math.floor(x / 2.0)), int(math.floor(y / 2.0)))].append(Wt)
        if len(obs) % 1000 == 0: print('CROWD fast', len(obs), flush=True)
    print(f'CROWD placed {len(obs)} skipped {skipped}', flush=True)
    return root, obs


def build(W=540, H=960, SAMP=16):
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    cam = C.render_setup(W, H, SAMP); sc = bpy.context.scene; sc.frame_start, sc.frame_end = 1, S.LAST
    cam.data.clip_end = 3000
    C.sunny_world()
    om_set.paving(size=700.0)
    roots = om_set.buildings(); om_set.use_clean_shops(); om_set.south_row(roots)
    be_set.town(roots); be_set.plaza_ring(roots); om_set.street()
    if os.environ.get('SKYLINE', '0') != '0': om_set.skyline()   # off: its backdrop shows upside-down in the sky
    pick_man_spot()
    G = S.green_woman()
    BM = S.big_man()
    J = S.jake(); tab = S.table()
    print(f'BUILD people {time.time() - t0:.1f}s', flush=True)
    out = dict(sc=sc, cam=cam, green=G, man=BM, jake=J, table=tab, near=[], c450=[], plaza=[], numbers={})
    j_tr = CR.res_tracks(J['res'], S.LAST)
    near_tr = []
    if os.environ.get('NEAR', '1') != '0':
        out['near'], placed = S.near_people([j_tr]); near_tr = placed[1:]
    # the 3D numbers (they turn to the camera)
    gx, gy = S.GREEN; mx, my = S.MAN
    out['numbers'] = dict(
        n450=S.number('1 in 450', (gx + 3.4, gy + 1.5), 1.5, 0.6, 3.4, S.AN['one1'][0] - 0.05, S.AN['fifty'][1] + 0.12, cam, 'num_450'),
        n9000=S.number('1 in 9,000', (mx, my + 4.0), 3.2, 3.0, 8.5, S.AN['one2'][0] - 0.05, S.AN['but'][0] + 0.05, cam, 'num_9000'),
        n6m=S.number('1 in 6,000,000', (mx, my + 34.0), 4.2, 12.0, 20.0, S.AN['one3'][0] - 0.05, S.AN['million'][1] + 0.3, cam, 'num_6m'))
    if os.environ.get('CROWD_FROM'):
        # the two crowds (instancers + their moving prototypes) as placed by an earlier full build: same spots, no rebuild
        with bpy.data.libraries.load(os.environ['CROWD_FROM'], link=False) as (src, dst):
            dst.objects = [n for n in src.objects if n.startswith(('crowdF_', 'crowd_fast'))]
        for o in dst.objects:
            if o is not None: sc.collection.objects.link(o)
        roots = sorted([o for o in dst.objects if o and o.name.startswith('crowd_fast')], key=lambda o: o.name)
        if roots:
            kids = lambda r: [o for o in dst.objects if o and o.parent == r]
            out['c450'] = kids(roots[0]); out['plaza'] = kids(roots[1]) if len(roots) > 1 else []
        print('CROWD_FROM', len(out['c450']), len(out['plaza']), flush=True)
    elif os.environ.get('CROWD', '1') != '0':
        protos = CR.animated_prototypes(S.LAST)
        g_tr = CR.res_tracks(G['res'], S.LAST)
        # the crowd of ~450 behind and round the woman (nobody between her and the camera)
        pts = CR.spots(1300, gx - 12.0, gx + 12.0, gy - 2.2, gy + 18.5, spacing=0.74,
                       keep_out=[(gx, gy, 0.9)] + [(gx + 0.25 * k, gy - 0.55 * k, 1.0) for k in range(1, 6)] +
                                [(gx + 3.4, gy + 1.5, 1.6)], seed=17)
        pts += [(x, y) for x, y in CR.spots(120, gx - 10.5, gx + 10.5, gy - 3.6, gy - 2.2, spacing=0.74,
                                            keep_out=[(gx, gy, 2.2)], seed=18) if abs(x - gx) > 2.6]
        _, out['c450'] = fast_lively_crowd(protos, pts, seed=45, fixed=[g_tr], n=449)
        if os.environ.get('PLAZA', '1') != '0':
            x0, x1, y0, y1 = be_set.PLAZA
            pp = [(prot[0], prot[1][::2]) for prot in protos]
            rnd = random.Random(5); pts = []
            sp = 0.95; nx = int((x1 - x0 - 2) / sp); ny = int((y1 - y0 - 2) / sp)
            for i in range(nx):
                for j in range(ny):
                    pts.append((x0 + 1 + (i + 0.5) * sp + rnd.uniform(-0.18, 0.18), y0 + 1 + (j + 0.5) * sp + rnd.uniform(-0.18, 0.18)))
            jx, jy = S.JAKE
            near_xy = [(jx + dx, jy + dy) for _, (dx, dy), _ in S.NEAR]
            def keep(x, y):
                if math.hypot(x - mx, y - my) < 1.05: return False
                if mx - 1.8 < x < mx + 1.8 and my - 0.2 < y < my + 3.8: return False      # camera lane down behind his shoulders
                if math.hypot(x - jx, y - jy) < 1.5: return False
                if math.hypot(x - S.TABLE[0], y - S.TABLE[1]) < 0.9: return False
                if jx - 1.6 < x < jx + 1.6 and jy - 7.0 < y < jy - 0.2: return False      # the camera's way in to his hand
                if any(math.hypot(x - a, y - b) < 0.85 for a, b in near_xy): return False
                return True
            pts = [(x, y) for x, y in pts if keep(x, y)]
            fixed = [CR.res_tracks(BM['res'], S.LAST, step=4), j_tr[::2]] + [t[::2] for t in near_tr]
            _, out['plaza'] = fast_lively_crowd(pp, pts, seed=7, face=(0.0, -1.0), spread=60.0, fixed=fixed, n=len(pts))
    print(f'BUILD {time.time() - t0:.1f}s  c450 {len(out["c450"])} plaza {len(out["plaza"])} near {len(out["near"])}', flush=True)
    return out
