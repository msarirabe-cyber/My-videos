"""camera audit: for every frame, how close the camera is to any leg and how many leg sections cross the line of sight to the
LOOK point (the shot's focus).  usage: cam_audit.py -- [F0 F1 step]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'shots_h.py')).read().split("if __name__ == '__main__':")[0]
exec(compile(src, 'shots_h', 'exec'))
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
ctx = build(); cam = cameras(ctx); sc = ctx['sc']
F0, F1, ST = (int(a[0]), int(a[1]), int(a[2])) if a else (1, END, 3)
def segs():
    out = []
    for H in (ctx['M'], ctx['F']):
        for L in H.legs.values():
            for k in ('first', 'mid', 'bot'):
                o = L[k]; p0 = o.matrix_world.translation.copy(); p1 = o.matrix_world @ Vector((0, 1, 0)); out.append((H.tag + L['side'] + str(L['i']) + k, p0, p1))
    return out
def segdist(p, q, a_, b_):
    """closest distance between segments pq and ab"""
    import numpy as np
    best = 9
    for t in np.linspace(0, 1, 25):
        x = p.lerp(q, t); ab = b_ - a_; u = max(0, min(1, (x - a_).dot(ab) / max(1e-9, ab.length_squared))); best = min(best, (a_ + ab * u - x).length)
    return best
look = bpy.data.objects['LOOK']
for f in range(F0, F1 + 1, ST):
    sc.frame_set(f); c = cam.matrix_world.translation.copy(); l = look.matrix_world.translation.copy()
    S = segs(); near = min((segdist(c, c, s[1], s[2]), s[0]) for s in S)
    block = [s[0] for s in S if segdist(c, c.lerp(l, 0.8), s[1], s[2]) < 0.02]
    print(f'AUD {f:4d} cam {tuple(round(x, 2) for x in c)} near {near[0]:.3f} {near[1]:10s} blocks {len(block)} {block[:4]}', flush=True)
os._exit(0)
