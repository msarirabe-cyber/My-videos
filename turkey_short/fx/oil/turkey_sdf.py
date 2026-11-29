"""Signed-distance sculpt of a raw whole turkey (~6 kg) -> triangle mesh (marching cubes).

Local frame: neck end = +X, tail/cavity = -X, breast up (+Z), base on z=0.
Needs numpy + scikit-image; the result is cached in turkey_mesh.npz (committed) so the
scene scripts work even without scikit-image.
"""
import numpy as np, os

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, 'turkey_mesh.npz')


def ell(p, c, r):
    q = (p - np.array(c)) / np.array(r)
    k0 = np.linalg.norm(q, axis=-1)
    k1 = np.linalg.norm(q / np.array(r), axis=-1)
    return k0 * (k0 - 1.0) / np.maximum(k1, 1e-9)          # iq's ellipsoid bound


def round_cone(p, a, b, r1, r2):
    a, b = np.array(a), np.array(b)
    ba = b - a; l2 = ba @ ba; rr = r1 - r2; a2 = l2 - rr * rr; il2 = 1.0 / l2
    pa = p - a
    y = pa @ ba
    z = y - l2
    xv = pa * l2 - y[..., None] * ba
    x2 = np.sum(xv * xv, axis=-1)
    y2 = y * y * l2
    z2 = z * z * l2
    k = np.sign(rr) * rr * rr * x2
    out = (np.sqrt(x2 * a2 * il2) + y * rr) * il2 - r1
    m1 = np.sign(z) * a2 * z2 > k
    m2 = np.sign(y) * a2 * y2 < k
    out = np.where(m1, np.sqrt(x2 + z2) * il2 - r2, out)
    out = np.where(m2 & ~m1, np.sqrt(x2 + y2) * il2 - r1, out)
    return out


def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)


def smax(a, b, k):
    return -smin(-a, -b, k)


def turkey_sdf(p):
    d = ell(p, (0.0, 0.0, 0.088), (0.15, 0.112, 0.088))                       # carcass
    for s in (1, -1):
        d = smin(d, ell(p, (0.03, s * 0.042, 0.118), (0.125, 0.068, 0.075)), 0.03)   # breast lobes
        d = smin(d, ell(p, (0.115, s * 0.03, 0.095), (0.05, 0.05, 0.05)), 0.03)       # upper breast / crop
    # keel crease between the breast lobes (very soft)
    crease = ell(p, (0.03, 0.0, 0.205), (0.13, 0.006, 0.012))
    d = smax(d, -crease, 0.012)
    for s in (1, -1):
        d = smin(d, ell(p, (-0.045, s * 0.082, 0.07), (0.07, 0.05, 0.058)), 0.02)    # thigh
        drum = round_cone(p, (-0.07, s * 0.1, 0.085), (-0.19, s * 0.058, 0.13), 0.042, 0.016)
        drum = smin(drum, ell(p, (-0.1, s * 0.093, 0.1), (0.055, 0.04, 0.038)), 0.015)          # drum meat
        drum = smin(drum, ell(p, (-0.205, s * 0.052, 0.137), (0.022, 0.018, 0.017)), 0.006)   # knuckle
        d = smin(d, drum, 0.005)
        wing = ell(p, (0.065, s * 0.104, 0.07), (0.07, 0.03, 0.042))                  # upper wing
        wing = smin(wing, round_cone(p, (0.11, s * 0.112, 0.052), (0.035, s * 0.112, 0.022), 0.022, 0.014), 0.008)
        d = smin(d, wing, 0.006)
    d = smin(d, ell(p, (0.152, 0.0, 0.08), (0.042, 0.055, 0.042)), 0.02)            # neck skin flap
    d = smin(d, ell(p, (-0.138, 0.0, 0.04), (0.024, 0.024, 0.017)), 0.012)          # tail
    d = smax(d, -ell(p, (-0.172, 0.0, 0.09), (0.055, 0.04, 0.036)), 0.008)          # cavity
    d = smax(d, -(p[..., 2] - 0.004), 0.01)                                         # flat-ish base
    return d


def build(step=0.0016):
    from skimage.measure import marching_cubes
    lo = np.array([-0.25, -0.16, -0.01]); hi = np.array([0.22, 0.16, 0.24])
    n = np.ceil((hi - lo) / step).astype(int) + 1
    axes = [lo[i] + np.arange(n[i]) * step for i in range(3)]
    P = np.stack(np.meshgrid(*axes, indexing='ij'), axis=-1)
    D = turkey_sdf(P.reshape(-1, 3)).reshape(P.shape[:3])
    from scipy import ndimage
    lab, nl = ndimage.label(D < 0)
    if nl > 1:                               # keep only the bird (no loose bits)
        sizes = ndimage.sum(np.ones_like(D), lab, range(1, nl + 1))
        keep = 1 + int(np.argmax(sizes))
        D = np.where((lab > 0) & (lab != keep), np.abs(D) + step, D)
    v, f, nrm, _ = marching_cubes(D, 0.0, spacing=(step, step, step))
    v += lo
    v[:, 0] *= 0.9                     # 6 kg bird: ~38 cm long incl. drumsticks
    v[:, 2] -= v[:, 2].min()
    return v.astype(np.float32), f[:, ::-1].astype(np.int32)


def get_mesh(rebuild=False):
    if not rebuild and os.path.exists(CACHE):
        z = np.load(CACHE); return z['v'], z['f']
    v, f = build()
    np.savez_compressed(CACHE, v=v, f=f)
    return v, f


if __name__ == '__main__':
    v, f = get_mesh(rebuild=True)
    print(len(v), len(f), v.min(0), v.max(0))
