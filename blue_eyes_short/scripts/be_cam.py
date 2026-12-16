"""blue_eyes_short - monotone cubic camera interpolation (copied from om_render.py)"""
from mathutils import Vector as V


def _slopes(ts, ys):
    """monotone (no overshoot) slopes for a cubic through (ts, ys): 0 at the ends and at turning points"""
    n = len(ts); m = [0.0] * n
    for i in range(1, n - 1):
        d0 = (ys[i] - ys[i - 1]) / (ts[i] - ts[i - 1]); d1 = (ys[i + 1] - ys[i]) / (ts[i + 1] - ts[i])
        m[i] = 0.0 if d0 * d1 <= 0 else 2 * d0 * d1 / (d0 + d1)
    return m


def interp(keys, t):
    ts = [k[0] for k in keys]
    t = min(max(t, ts[0]), ts[-1])
    i = max(j for j in range(len(ts) - 1) if ts[j] <= t)
    h = ts[i + 1] - ts[i]; u = (t - ts[i]) / h
    h00, h10, h01, h11 = 2*u**3 - 3*u**2 + 1, u**3 - 2*u**2 + u, -2*u**3 + 3*u**2, u**3 - u**2
    out = []
    for idx in (1, 2):
        v = V((0, 0, 0))
        for c in range(3):
            ys = [k[idx][c] for k in keys]; m = _slopes(ts, ys)
            v[c] = h00 * ys[i] + h10 * h * m[i] + h01 * ys[i + 1] + h11 * h * m[i + 1]
        out.append(v)
    ls = [k[3] for k in keys]; m = _slopes(ts, ls)
    lens = h00 * ls[i] + h10 * h * m[i] + h01 * ls[i + 1] + h11 * h * m[i + 1]
    return out[0], out[1], lens
