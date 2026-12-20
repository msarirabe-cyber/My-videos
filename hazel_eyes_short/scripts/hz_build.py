"""hazel_eyes_short - build the whole scene: the town (square + town blocks + plaza ring, as six_million_short), the
woman at the front of the row of 20, the teen boy next to her (nose clip), the other 18 of the row, the crowd that makes
the square 1,400 people, the 3D numbers.
  CROWD=0  skips the instanced crowd (fast tests)   ROW=0  skips the 18 row people"""
import bpy, sys, os, math, time, random
REPO = '/home/user/My-videos/'
sys.path[:0] = [REPO + 'hazel_eyes_short/scripts', REPO + 'six_million_short/scripts', REPO + 'blue_eyes_short/scripts',
                REPO + 'one_in_a_million_short/scripts']
import om_common as C, hz_scene as S, be_set, om_set, om_crowd as CR, hz_quality
# Solo (blue_eyes, Dec 16): crowd heads thrown back laughing looked wrong -> no laugh clips in the crowd here
# and a calmer mix (fewer wide arm moves) so 1,380 people fit the square without touching
CR.LIVELY = ['look_around', 'look_at_device', 'phone_answer', 'shrug_2', 'idle_standing', 'look_at_device', 'point',
             'look_around']
_lively = CR.lively                  # its pool default was bound when om_crowd loaded: route the default to the list above
CR.lively = lambda arm, seed, frames, at=(0, 0), heading=0.0, pool=None, fps=24: _lively(arm, seed, frames, at, heading, pool or CR.LIVELY, fps)
from mathutils import Vector

CROWD_N = 980                        # + the row of 20 = 1,000 people in the square ("one in a thousand")
CROWD_BOX = (-20.0, 20.0, 2.5, 21.0)     # inside the lamps and trees round the square


def build(W=1080, H=1920, SAMP=64):
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    cam = C.render_setup(W, H, SAMP); sc = bpy.context.scene; sc.frame_start, sc.frame_end = 1, S.LAST
    cam.data.clip_end = 4000
    C.sunny_world()
    om_set.paving(size=700.0)
    roots = om_set.buildings(); om_set.use_clean_shops(); om_set.south_row(roots)
    be_set.town(roots); be_set.plaza_ring(roots); om_set.street()
    hz_quality.raise_quality(sc)
    Wm = S.man(); ph = S.man_phone(Wm)
    Tn = S.teen()
    print(f'BUILD heroes {time.time() - t0:.1f}s', flush=True)
    out = dict(sc=sc, cam=cam, woman=Wm, phone=ph, teen=Tn, row=[], crowd=[], numbers={})
    w_tr = CR.res_tracks(Wm['res'], S.LAST); t_tr = CR.cc_tracks(Tn['arm'], S.LAST) if False else CR.res_tracks(Tn['res'], S.LAST)
    placed = [w_tr, t_tr]
    if os.environ.get('ROW', '1') != '0':
        out['row'], placed = S.row_people([w_tr, t_tr])
    hx, hy = S.HAZEL
    mid = S.ROW[10]
    A = S.AN
    out['numbers'] = dict(
        n20=S.number('1 in 20', (S.ROW[6][0] - 0.8, S.ROW[6][1] - 1.0), 1.0, 1.0, 2.9, A['one1'][0] - 0.05, A['if2'][0] + 0.15, cam, 'num_20'),
        n1000=S.number('1 in 1,000', (hx + 1.5, hy + 7.0), 2.4, 2.5, 6.2, A['one2'][0] - 0.05, A['if3'][0] + 0.10, cam, 'num_1000'),
        n70k=S.number('1 in 70,000', (hx + 1.0, hy + 14.0), 4.2, 6.0, 14.0, A['one3'][0] - 0.05, A['if4'][0] + 0.10, cam, 'num_70k'),
        n6m=S.number('1 in 6,000,000', (hx, hy + 40.0), 5.0, 14.0, 26.0, A['one4'][0] - 0.05, A['million'][1] + 0.25, cam, 'num_6m'))
    if os.environ.get('CROWD', '1') != '0':
        import sm_build
        protos = CR.animated_prototypes(S.LAST)
        x0, x1, y0, y1 = CROWD_BOX
        pts = CR.spots(6000, x0, x1, y0, y1, spacing=0.56, keep_out=[], seed=23)
        # more along the far end of the row (east), so the square reads full from above
        pts += CR.spots(400, 16.0, 20.0, -7.0, 2.5, spacing=0.62, keep_out=[(r[0], r[1], 0.9) for r in S.ROW], seed=24)
        random.Random(3).shuffle(pts)                 # fill evenly (not row by row) if the count is reached early
        print('CROWD spots', len(pts), flush=True)
        _, out['crowd'] = sm_build.fast_lively_crowd(protos, pts, seed=31, fixed=placed, n=CROWD_N, gap=0.10)
    print(f'BUILD {time.time() - t0:.1f}s  row {len(out["row"])} crowd {len(out["crowd"])}', flush=True)
    return out
