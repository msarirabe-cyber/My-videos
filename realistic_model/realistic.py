import numpy as np, time, sys
from PIL import Image, ImageDraw, ImageFilter
W, H = int(sys.argv[1]) if len(sys.argv) > 1 else 540, int(sys.argv[2]) if len(sys.argv) > 2 else 960
def nrm(v): return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)
def sph(p, c, r): return np.linalg.norm(p - c, axis=-1) - r
def ell(p, c, r):
    q = (p - c) / r; k0 = np.linalg.norm(q, axis=-1); k1 = np.linalg.norm(q / r, axis=-1); return k0 * (k0 - 1) / (k1 + 1e-9)
def cap(p, a, b, r, r2=None):
    pa, ba = p - a, b - a; h = np.clip((pa * ba).sum(-1) / (ba * ba).sum(), 0, 1)
    rr = r if r2 is None else r + (r2 - r) * h; return np.linalg.norm(pa - ba * h[:, None], axis=-1) - rr
def rbox(p, c, b, r):
    q = np.abs(p - c) - b + r; return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - r
def smin(a, b, k): h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h)
A = np.array
INF = 1e9
# materials: 0 skin 1 hair 2 hoodie 3 jeans 4 shoe 5 sole 6 eyewhite 7 iris 8 lips 9 string
def scene(p, want_mat=False):
    n = len(p); y, z = p[:, 1], p[:, 2]; x = p[:, 0]; ax = np.abs(x)
    D = np.full((10, n), INF)
    m = y > 1.40                                                     # ---- head + neck ----
    if m.any():
        q = p[m]
        skull = ell(q, A([0, 1.645, 0.005]), A([0.077, 0.106, 0.097]))
        jaw = ell(q, A([0, 1.57, -0.01]), A([0.058, 0.056, 0.07]))
        face = smin(skull, jaw, 0.02)
        face = smin(face, sph(q, A([0, 1.537, -0.066]), 0.024), 0.015)                         # chin
        for sx in (-1, 1):
            face = smin(face, sph(q, A([sx * 0.044, 1.618, -0.05]), 0.02), 0.012)             # subtle cheekbones
            face = smin(face, ell(q, A([sx * 0.034, 1.67, -0.08]), A([0.028, 0.007, 0.01])), 0.008)   # brow ridge
            face = np.maximum(face, -sph(q, A([sx * 0.033, 1.646, -0.088]), 0.0175))           # eye sockets
            face = smin(face, ell(q, A([sx * 0.079, 1.627, 0.006]), A([0.011, 0.03, 0.02])), 0.006)    # ears
        nose = smin(cap(q, A([0, 1.646, -0.086]), A([0, 1.606, -0.104]), 0.0075, 0.0105), sph(q, A([0, 1.601, -0.1]), 0.0118), 0.008)
        for sx in (-1, 1): nose = smin(nose, sph(q, A([sx * 0.0115, 1.599, -0.093]), 0.0078), 0.006)
        face = smin(face, nose, 0.006)
        for sx in (-1, 1):                                                                    # eyelids: relaxed, natural eyes
            face = smin(face, ell(q, A([sx * 0.033, 1.6585, -0.0742]), A([0.0165, 0.0072, 0.0136])), 0.003)
            face = smin(face, ell(q, A([sx * 0.033, 1.6335, -0.0736]), A([0.0155, 0.0038, 0.0126])), 0.003)
        neck = cap(q, A([0, 1.43, 0.008]), A([0, 1.57, 0.004]), 0.051)
        skin = smin(face, neck, 0.025)
        lips = np.minimum(ell(q, A([0, 1.5755, -0.0885]), A([0.019, 0.0045, 0.008])), ell(q, A([0, 1.5665, -0.0875]), A([0.017, 0.0055, 0.0085])))
        eyes = np.minimum(sph(q, A([-0.033, 1.646, -0.0715]), 0.0128), sph(q, A([0.033, 1.646, -0.0715]), 0.0128))
        shell = ell(q, A([0, 1.658, 0.01]), A([0.082, 0.116, 0.104]))
        shell = shell + 0.0025 * np.sin(q[:, 0] * 260) * np.sin(q[:, 2] * 220 + q[:, 1] * 90)              # strands
        top = ell(q, A([0.01, 1.735, -0.03]), A([0.06, 0.03, 0.06])) + 0.003 * np.sin(q[:, 0] * 300)
        shell = smin(shell, top, 0.02)
        cut = 1.61 + 0.078 * np.clip((-q[:, 2] + 0.02) / 0.1, 0, 1) - 0.012 * np.cos(q[:, 0] * 40) * (q[:, 2] < -0.04)
        hair = np.maximum(shell, cut - q[:, 1])
        brows = np.minimum(ell(q, A([-0.034, 1.676, -0.0855]), A([0.02, 0.0032, 0.005])), ell(q, A([0.034, 1.676, -0.0855]), A([0.02, 0.0032, 0.005])))
        D[0, m] = skin; D[1, m] = np.minimum(hair, brows); D[8, m] = lips; D[6, m] = eyes
    m = (y > 0.8) & (y < 1.53)                                       # ---- hoodie + arms ----
    if m.any():
        q = p[m]
        t = smin(ell(q, A([0, 1.27, 0.005]), A([0.198, 0.2, 0.125])), ell(q, A([0, 1.07, 0.0]), A([0.176, 0.17, 0.112])), 0.05)
        t = smin(t, cap(q, A([-0.185, 1.395, 0.0]), A([0.185, 1.395, 0.0]), 0.062), 0.05)
        t = smin(t, ell(q, A([0, 1.452, 0.05]), A([0.125, 0.05, 0.08])), 0.03)                 # hood bunched behind the neck
        t = smin(t, ell(q, A([0, 0.93, 0]), A([0.178, 0.035, 0.116])), 0.02)                    # waistband
        t = smin(t, rbox(q, A([0, 1.0, -0.113]), A([0.11, 0.06, 0.007]), 0.006), 0.01)           # pocket
        t = t + 0.0011 * np.sin(q[:, 1] * 41 + q[:, 0] * 23) * np.sin(q[:, 0] * 31 - q[:, 1] * 17)   # soft, irregular fabric folds
        for sx in (-1, 1):
            arm = smin(cap(q, A([sx * 0.215, 1.385, 0.0]), A([sx * 0.255, 1.13, 0.0]), 0.052, 0.047),
                       cap(q, A([sx * 0.255, 1.13, 0.0]), A([sx * 0.272, 0.905, -0.015]), 0.046, 0.04), 0.02)
            arm = arm + 0.0012 * np.sin(q[:, 1] * 53 + q[:, 2] * 40) * np.sin(q[:, 1] * 23)
            t = smin(t, arm, 0.03)
        hand = INF * np.ones(len(q))
        for sx in (-1, 1):
            hnd = smin(ell(q, A([sx * 0.276, 0.835, -0.02]), A([0.022, 0.048, 0.034])), cap(q, A([sx * 0.262, 0.862, -0.045]), A([sx * 0.258, 0.832, -0.055]), 0.009), 0.01)
            hand = np.minimum(hand, smin(hnd, cap(q, A([sx * 0.272, 0.9, -0.015]), A([sx * 0.275, 0.86, -0.02]), 0.024), 0.01))
        strings = np.minimum(cap(q, A([-0.04, 1.44, -0.115]), A([-0.043, 1.29, -0.128]), 0.0042), cap(q, A([0.04, 1.44, -0.115]), A([0.043, 1.29, -0.128]), 0.0042))
        D[2, m] = t; D[0, m] = np.minimum(D[0, m], hand); D[9, m] = strings
    m = y < 1.0                                                      # ---- jeans + shoes ----
    if m.any():
        q = p[m]
        j = ell(q, A([0, 0.9, 0.0]), A([0.172, 0.1, 0.116]))
        for sx in (-1, 1):
            j = smin(j, cap(q, A([sx * 0.09, 0.87, 0.0]), A([sx * 0.1, 0.5, -0.006]), 0.074, 0.058), 0.03)
            j = smin(j, cap(q, A([sx * 0.1, 0.5, -0.006]), A([sx * 0.104, 0.115, 0.0]), 0.057, 0.05), 0.02)
        j = j + 0.0012 * np.sin(q[:, 1] * 70 + q[:, 0] * 30) * (q[:, 1] < 0.3)
        sh = INF * np.ones(len(q)); so = INF * np.ones(len(q))
        for sx in (-1, 1):
            sh = np.minimum(sh, rbox(q, A([sx * 0.105, 0.06, -0.035]), A([0.05, 0.042, 0.125]), 0.035))
            so = np.minimum(so, rbox(q, A([sx * 0.105, 0.013, -0.035]), A([0.053, 0.013, 0.13]), 0.01))
        D[3, m] = j; D[4, m] = sh; D[5, m] = so
    d = D.min(0)
    return (d, D.argmin(0)) if want_mat else d
# ---------------- camera ----------------
cam = A([0, 0.98, -4.4]); tgt = A([0, 0.93, 0]); fov = np.radians(26)
fw = nrm(tgt - cam); rt = nrm(np.cross(fw, [0, 1, 0])); up = np.cross(rt, fw)
ys, xs = np.mgrid[0:H, 0:W]; f = 1 / np.tan(fov / 2)
u = (xs - W / 2) / (H / 2); v = (H / 2 - ys) / (H / 2)
rd_all = nrm(fw * f + rt * u[..., None] + up * v[..., None]).reshape(-1, 3)
t_plane = 4.4; px = u.ravel() / f * t_plane; py = 0.98 + v.ravel() / f * t_plane
inside = (np.abs(px) < 0.42) & (py > -0.03) & (py < 1.82)
idx = np.where(inside)[0]; rd = rd_all[idx]; ro = np.repeat(cam[None], len(idx), 0)
t0 = time.time()
t = np.full(len(idx), 3.8); hit = np.zeros(len(idx), bool); act = np.arange(len(idx))
for it in range(140):
    pp = ro[act] + rd[act] * t[act, None]; dd = scene(pp)
    h_ = dd < 0.0004; hit[act[h_]] = True; t[act] += np.maximum(dd * 0.9, 0.0004) * (~h_)
    act = act[(~h_) & (t[act] < 5.2)]
    if len(act) == 0: break
hid = np.where(hit)[0]; P = ro[hid] + rd[hid] * t[hid, None]
_, mat = scene(P, True)
e = 0.0004; N = nrm(np.stack([scene(P + A(dv)) - scene(P - A(dv)) for dv in ((e, 0, 0), (0, e, 0), (0, 0, e))], -1))
# iris / pupil: points on the eyeball facing forward
for sx in (-1, 1):
    c = A([sx * 0.033, 1.646, -0.0715]); off = P - c
    ring = np.sqrt(off[:, 0] ** 2 + (off[:, 1] - 0.0) ** 2)
    sel = (mat == 6) & (off[:, 2] < -0.009)
    mat = np.where(sel & (ring < 0.0068), 7, mat)
ao = np.ones(len(hid))
for i, hs in enumerate((0.006, 0.015, 0.03, 0.06)): ao -= (hs - scene(P + N * hs)).clip(0) * (1.4 / (i + 1)) / 1.0 * (0.06 / hs) ** 0.3 * 0.9
ao = ao.clip(0.3, 1)
Lk = nrm(A([-0.55, 0.62, -0.58])); Lf = nrm(A([0.7, 0.25, -0.55])); Lr = nrm(A([0.3, 0.5, 0.85]))
sh = np.ones(len(hid)); ts = np.full(len(hid), 0.01)
for _ in range(24):                                                  # soft shadows from the key light
    dd = scene(P + N * 0.002 + Lk * ts[:, None]); sh = np.minimum(sh, (10 * dd / ts).clip(0, 1)); ts += np.clip(dd, 0.004, 0.08)
pal = A([(205, 150, 120), (38, 30, 26), (58, 62, 70), (56, 82, 128), (232, 232, 236), (150, 150, 158), (236, 232, 228), (60, 40, 30), (176, 104, 96), (236, 236, 240)], float)
base = pal[mat]
# fabric/skin micro-variation
nz = np.sin(P[:, 0] * 900) * np.sin(P[:, 1] * 1100) * np.sin(P[:, 2] * 800)
base = base * (1 + 0.04 * nz[:, None] * np.isin(mat, [2, 3])[:, None])
dk = (N @ Lk); wrap = np.where(mat == 0, 0.35, 0.15)
dif = ((dk + wrap) / (1 + wrap)).clip(0, 1) * sh
fill = (N @ Lf).clip(0, 1) * 0.35; rim = (1 - np.abs((N * -rd[hid]).sum(1))).clip(0, 1) ** 3 * (N @ Lr).clip(0, 1) * 1.2
col = base * (0.18 + 0.85 * dif + fill)[:, None] * ao[:, None] * np.array([1.0, 0.97, 0.93])
col += np.where((mat == 0)[:, None], np.array([60, 18, 10]) * ((1 - dk.clip(0, 1)) * dk.clip(-0.3, 1) + 0.3).clip(0, 1)[:, None] * 0.35, 0)   # warm subsurface-ish skin
hv = nrm(Lk - rd[hid]); spw = np.select([mat == 0, mat == 6, mat == 7, mat == 8, mat == 4], [0.18, 0.9, 0.9, 0.3, 0.25], 0.04)
shn = np.select([mat == 0, mat == 6, mat == 7, mat == 8], [24, 120, 120, 40], 16)
col += 255 * (spw * (N * hv).sum(1).clip(0, 1) ** shn * sh)[:, None]
col += np.array([200, 215, 240]) * rim[:, None] * 0.45
# ---------------- studio backdrop ----------------
gy = np.linspace(0, 1, H)[:, None, None]
bg = (np.array([62, 66, 74]) * (1 - gy) + np.array([128, 130, 136]) * gy) * np.ones((H, W, 3))
gx = np.linspace(-1, 1, W)[None, :, None]; bg *= (1 - 0.25 * gx ** 2)
img = bg.reshape(-1, 3).copy(); img[idx[hid]] = col
img = img.reshape(H, W, 3)
shadow = Image.new("L", (W, H), 0); dsh = ImageDraw.Draw(shadow)
fy = H / 2 - (0.0 - 0.98) * (H / 2) * f / 4.4; dsh.ellipse([W / 2 - W * 0.22, fy - H * 0.012, W / 2 + W * 0.22, fy + H * 0.012], fill=150)
sm = np.asarray(shadow.filter(ImageFilter.GaussianBlur(W * 0.02)), np.float32)[..., None] / 255
fig = np.zeros((H * W), bool); fig[idx[hid]] = True; fig = fig.reshape(H, W)[..., None]
img = np.where(fig, img, img * (1 - 0.6 * sm))
out = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
out.save(sys.argv[3] if len(sys.argv) > 3 else "real_test.png"); print("ok", len(hid), round(time.time() - t0, 1), "s")
