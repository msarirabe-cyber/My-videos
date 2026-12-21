"""rare_eyes_short - build the whole scene: the town square (as hazel/six_million: square, town blocks, plaza ring), the
six people in a line across the front of the square, the crowd behind them, the 3D numbers.
  CROWD=0  skips the instanced crowd (fast tests)   TOWN=0  skips the town (cast tests)   ONLY=amb,gry,...  heroes subset"""
import bpy, sys, os, math, time, random
REPO = '/home/user/My-videos/'
sys.path[:0] = [REPO + 'rare_eyes_short/scripts', REPO + 'hazel_eyes_short/scripts', REPO + 'six_million_short/scripts',
                REPO + 'blue_eyes_short/scripts', REPO + 'one_in_a_million_short/scripts']
import om_common as C, re_scene as S, hz_quality
import om_crowd as CR
CR.LIVELY = ['look_around', 'look_at_device', 'phone_answer', 'shrug_2', 'idle_standing', 'look_at_device', 'point',
             'look_around']
_lively = CR.lively
CR.lively = lambda arm, seed, frames, at=(0, 0), heading=0.0, pool=None, fps=24: _lively(arm, seed, frames, at, heading, pool or CR.LIVELY, fps)
CROWD_N = int(os.environ.get('CROWD_N', '700'))
CROWD_BOX = (-18.0, 18.0, 2.5, 21.0)


def build(W=1080, H=1920, SAMP=64):
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    cam = C.render_setup(W, H, SAMP); sc = bpy.context.scene; sc.frame_start, sc.frame_end = 1, S.LAST
    cam.data.clip_end = 4000
    C.sunny_world()
    if os.environ.get('TOWN', '1') != '0':
        import be_set, om_set
        om_set.paving(size=700.0)
        roots = om_set.buildings(); om_set.use_clean_shops(); om_set.south_row(roots)
        be_set.town(roots); be_set.plaza_ring(roots); om_set.street()
    else:
        bpy.ops.mesh.primitive_plane_add(size=80)
    hz_quality.raise_quality(sc)
    only = os.environ.get('ONLY')
    want = lambda k: (not only) or k in only.split(',')
    out = dict(sc=sc, cam=cam, crowd=[], numbers={})
    for k, fn in (('amb', S.amber), ('gry', S.grey), ('het', S.hetero), ('six', S.six), ('sub', S.subscriber), ('rea', S.reacher)):
        if want(k):
            t1 = time.time(); out[k] = fn(); print(f'BUILD {k} {time.time() - t1:.1f}s', flush=True)
    A = S.AN; Y = S.Y0
    if os.environ.get('NUMBERS', '1') != '0':
        out['numbers'] = dict(
            n20=S.number('1 in 20', (S.AMB[0] - 0.55, Y + 0.9), 0.42, 1.2, 2.25, A['one1'][0] - 0.05, A['if2'][0] + 0.10, cam, 'num_20'),
            n30=S.number('1 in 30', (S.GRY[0] - 0.55, Y + 1.4), 0.42, 1.2, 2.20, A['one2'][0] - 0.05, A['if3'][0] + 0.10, cam, 'num_30'),
            n200=S.number('1 in 200', (S.HET[0] - 0.60, Y + 0.9), 0.42, 1.2, 2.25, A['one3'][0] - 0.05, A['if4'][0] + 0.10, cam, 'num_200'),
            n1000=S.number('1 in 1,000', (S.SIX[0] - 0.75, Y + 1.4), 0.40, 1.2, 2.30, A['one4'][0] - 0.05, A['if5'][0] + 0.10, cam, 'num_1000'),
            n4m=S.number('1 in 4,000,000', (S.SUB[0], Y + 30.0), 4.2, 10.0, 22.0, A['one5'][0] - 0.05, A['and_'][0] + 0.20, cam, 'num_4m'))
    if os.environ.get('CROWD', '1') != '0' and os.environ.get('TOWN', '1') != '0':
        import sm_build
        placed = []
        for k in ('amb', 'gry', 'het', 'six', 'sub', 'rea'):
            if k in out and 'res' in out[k]:
                try: placed.append(CR.res_tracks(out[k]['res'], S.LAST))
                except Exception as e: print('TRACK skip', k, e, flush=True)
        protos = CR.animated_prototypes(S.LAST)
        x0, x1, y0, y1 = CROWD_BOX
        pts = CR.spots(6000, x0, x1, y0, y1, spacing=0.58, keep_out=[], seed=23)
        random.Random(3).shuffle(pts)
        _, out['crowd'] = sm_build.fast_lively_crowd(protos, pts, seed=31, fixed=placed, n=CROWD_N, gap=0.10)
    print(f'BUILD {time.time() - t0:.1f}s crowd {len(out["crowd"])}', flush=True)
    return out
