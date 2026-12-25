"""impossible_long - build the whole scene (set + cast).  ONLY=host,palm,... builds a subset (tests)."""
import bpy, sys, os, time
REPO = '/home/user/My-videos/'
sys.path[:0] = [REPO + 'impossible_long/scripts', REPO + 'one_in_a_million_short/scripts', REPO + 'ring_finger_short/scripts',
                REPO + 'hazel_eyes_short/scripts']
import om_common as C, il_scene as S, il_set, hz_quality


def build(W=1280, H=720, SAMP=32):
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    cam = C.render_setup(W, H, SAMP); sc = bpy.context.scene; sc.frame_start, sc.frame_end = 1, S.LAST
    cam.data.clip_end = 400
    X = il_set.build()
    hz_quality.raise_quality(sc)
    sc.view_settings.exposure = -0.6           # the bright room read washed out (stills check, Dec 25)
    sc.cycles.samples = SAMP
    only = os.environ.get('ONLY')
    out = dict(sc=sc, cam=cam, set=X)
    for k, fn in S.CAST.items():
        if only and k not in only.split(','): continue
        t1 = time.time()
        try:
            out[k] = fn(); print(f'BUILD {k} {time.time() - t1:.1f}s', flush=True)
        except Exception:
            import traceback; traceback.print_exc(); print('BUILD FAILED', k, flush=True)
            if os.environ.get('STRICT', '1') == '1': raise
    print(f'BUILD all {time.time() - t0:.1f}s', flush=True)
    return out
