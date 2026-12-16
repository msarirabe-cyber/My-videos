"""blue_eyes_short - build the whole scene (set, Jake + the row of 10, the crowd of 50 with the green-eyed woman,
the crowd of 100 with the blonde subscriber, the huge crowd in the plaza). Used by be_render.py. Times are voice time.
  CROWD=0  skips the instanced crowds (fast tests)   ROW=0  skips the row of 9 (clean turnaround stills)   PLAZA=0  skips only the huge crowd"""
import bpy, sys, os, math, time
sys.path[:0] = ['/home/user/My-videos/blue_eyes_short/scripts', '/home/user/My-videos/one_in_a_million_short/scripts']
import om_common as C, be_scene as S, be_set, om_crowd as CR


def pick_guy_spot():
    """the subscribe guy's spot: the sunlit plaza spot nearest (0, 60), the middle of the sunny part of the plaza (chest
    height sees the sun past the buildings), so the pull back ends centred on the crowd"""
    from mathutils import Vector
    sc = bpy.context.scene; bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); s = C.sun_dir()
    best = None
    for y in [42.0 + 2 * j for j in range(15)]:
        for x in [-20.0 + 2 * i for i in range(21)]:
            lit = all(not sc.ray_cast(dg, Vector((x + dx, y, z)), s)[0] for dx in (-0.6, 0.6) for z in (1.0, 1.7))
            if lit:
                d = math.hypot(x, y - 60.0)
                if best is None or d < best[0]: best = (d, x, y)
    if best: S.PG[0], S.PG[1] = best[1], best[2]
    print('GUY spot', S.PG, 'sunlit' if best else 'shade (no sunlit spot found)', flush=True)


def build(W=720, H=1280, SAMP=16):
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    cam = C.render_setup(W, H, SAMP); sc = bpy.context.scene; sc.frame_start, sc.frame_end = 1, S.LAST
    cam.data.clip_end = 3000
    st = be_set.build(S.JAKE)
    J = S.jake()
    be_set.sunbeam(J['ms'])
    row, row_tr = S.row(S.LAST, J['arm']) if os.environ.get('ROW', '1') != '0' else ([], [])
    G = S.green_woman()
    BJ = S.subscriber()
    pick_guy_spot()
    PGd = S.phone_guy()
    out = dict(sc=sc, cam=cam, jake=J, row=row, green=G, blonde=BJ, guy=PGd, set=st, c50=[], c100=[], plaza=[])
    print(f'BUILD people {time.time() - t0:.1f}s', flush=True)
    if os.environ.get('CROWD', '1') != '0':
        protos = CR.animated_prototypes(S.LAST)
        g_tr = CR.res_tracks(G['res'], S.LAST); b_tr = CR.res_tracks(BJ['res'], S.LAST)
        # the crowd of 50 behind/around the green-eyed woman (she is at its front edge, nobody between her and the camera)
        cx, cy = S.C50
        pts = CR.spots(90, cx - 3.6, cx + 3.6, cy - 3.0, cy + 3.6, spacing=0.8, keep_out=[(S.GREEN[0], S.GREEN[1], 0.85)] +
                       [(S.GREEN[0] + 0.3 * k, S.GREEN[1] - 0.6 * k, 0.9) for k in range(1, 5)], seed=17)
        _, out['c50'] = CR.lively_crowd(protos, pts, seed=51, fixed=[g_tr], n=49)
        cx, cy = S.C100
        pts = CR.spots(260, cx - 5.2, cx + 5.2, cy - 4.4, cy + 5.8, spacing=0.74, keep_out=[(S.BLONDE[0], S.BLONDE[1], 0.85)] +
                       [(S.BLONDE[0] - 0.3 * k, S.BLONDE[1] - 0.6 * k, 0.9) for k in range(1, 5)], seed=19)
        _, out['c100'] = CR.lively_crowd(protos, pts, seed=101, fixed=[b_tr], n=99)
        if os.environ.get('PLAZA', '1') != '0':
            x0, x1, y0, y1 = be_set.PLAZA
            # the huge crowd fills the plaza; seen only from high up (30-80 m), so its tracks are checked every 4th frame
            pp = [(prot[0], prot[1][::2]) for prot in protos]
            import random
            rnd = random.Random(5); pts = []
            sp = 0.95; nx = int((x1 - x0 - 2) / sp); ny = int((y1 - y0 - 2) / sp)
            for i in range(nx):
                for j in range(ny):
                    pts.append((x0 + 1 + (i + 0.5) * sp + rnd.uniform(-0.18, 0.18), y0 + 1 + (j + 0.5) * sp + rnd.uniform(-0.18, 0.18)))
            gx, gy = S.PG          # keep clear: round the subscribe guy, and the strip behind his right shoulder the camera uses
            pts = [(x, y) for x, y in pts if math.hypot(x - gx, y - gy) > 1.0 and not (gx - 0.7 < x < gx + 1.6 and gy - 3.4 < y < gy + 0.2)]
            gtr = CR.res_tracks(PGd['res'], S.LAST, step=4)
            _, out['plaza'] = CR.lively_crowd(pp, pts, seed=7, face=(0.0, -1.0), spread=60.0, fixed=[gtr], n=len(pts))
    print(f'BUILD {time.time() - t0:.1f}s  c50 {len(out["c50"])} c100 {len(out["c100"])} plaza {len(out["plaza"])}', flush=True)
    return out
