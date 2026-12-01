"""PS1-style face expressions by editing the face TEXTURE.

How it works: a front render stores the texture (u,v) seen at every screen pixel
(uv_<char>.npy, 1536x1536). Every face edit (move brows, close eyes, open mouth)
is defined in SCREEN space on the front view, then written back into the texture:
each texel looks up where it appears on screen, and takes the colour of the texel
that the edit moves there. Only texels inside the edit regions change; the rest
of the texture is bit-identical to the original. Sampling is nearest-texel
(no smoothing) so the pixel look is kept.

Coordinates: 'design' space = 512x512 version of the front render.
"""
import numpy as np
from PIL import Image
from scipy import ndimage

R = 3.0   # render px per design px (1536 / 512)

class Face:
    def __init__(self, tex_path, uv_npy, mirrored=False, cx=256.0):
        self.img = Image.open(tex_path)
        self.mode = self.img.mode
        self.orig = np.array(self.img.convert('RGB')).astype(np.float32)
        self.H, self.W = self.orig.shape[:2]
        uv = np.load(uv_npy)                      # (1536,1536,2) row 0 = top
        self.valid = (uv[..., 0] > 1e-6) | (uv[..., 1] > 1e-6)
        u = np.mod(uv[..., 0], 1.0); v = np.mod(uv[..., 1], 1.0)
        self.tx = np.clip((u * self.W).astype(int), 0, self.W - 1)
        self.ty = np.clip(((1 - v) * self.H).astype(int), 0, self.H - 1)
        # texel -> screen position (design coords). For a mirrored half-face texture
        # keep one side only (the right half overwrites the left).
        sx = np.full((self.H, self.W), np.nan, np.float32); sy = sx.copy()
        ys, xs = np.nonzero(self.valid)
        order = np.argsort(xs >= cx * R, kind='stable') if mirrored else np.arange(len(xs))
        ys, xs = ys[order], xs[order]
        sx[self.ty[ys, xs], self.tx[ys, xs]] = xs / R
        sy[self.ty[ys, xs], self.tx[ys, xs]] = ys / R
        hit = ~np.isnan(sx)
        d, (iy, ix) = ndimage.distance_transform_edt(~hit, return_indices=True)
        ok = d <= 2.5
        self.sx = np.where(ok, sx[iy, ix], np.nan); self.sy = np.where(ok, sy[iy, ix], np.nan)
        self.cur = self.orig.copy()

    def reset(self):
        self.cur = self.orig.copy()

    # ---- lookup ---------------------------------------------------------
    def sample(self, qx, qy, src=None):
        """colour of the texel visible at design point(s) q (nearest)."""
        src = self.cur if src is None else src
        X = np.clip(np.round(qx * R).astype(int), 0, self.valid.shape[1] - 1)
        Y = np.clip(np.round(qy * R).astype(int), 0, self.valid.shape[0] - 1)
        ok = self.valid[Y, X]
        return src[self.ty[Y, X], self.tx[Y, X]], ok

    def color_at(self, x, y, r=2.0, mode='mean'):
        xs, ys = np.meshgrid(np.arange(x - r, x + r + 0.01, 0.5), np.arange(y - r, y + r + 0.01, 0.5))
        c, ok = self.sample(xs.ravel(), ys.ravel(), self.orig)
        c = c[ok]
        if mode == 'dark':
            L = c.sum(1); return c[L <= np.percentile(L, 10)].mean(0)
        return c.mean(0)

    def _region(self, x0, y0, x1, y1):
        m = (self.sx >= x0) & (self.sx <= x1) & (self.sy >= y0) & (self.sy <= y1)
        return np.nonzero(m)

    # ---- warps ----------------------------------------------------------
    def warp(self, kernels, box, fade=None):
        """kernels: list of (x, y, rx, ry, dx, dy[, sx, sy]) gaussian moves; (sx,sy)
        = scale about (x,y) (1 = none). New colour at p = old colour at p - D(p)."""
        ty, tx = self._region(*box)
        px, py = self.sx[ty, tx], self.sy[ty, tx]
        Dx = np.zeros_like(px); Dy = np.zeros_like(py)
        for k in kernels:
            x, y, rx, ry, dx, dy = k[:6]; s1, s2 = (k[6], k[7]) if len(k) > 6 else (1, 1)
            w = np.exp(-(((px - x) / rx) ** 2 + ((py - y) / ry) ** 2))
            if fade is not None:   # (y0, y1): moves fade out from y0 down to y1
                w = w * np.clip((fade[1] - py) / (fade[1] - fade[0]), 0, 1)
            Dx += w * (dx + (px - x) * (1 - 1 / s1)); Dy += w * (dy + (py - y) * (1 - 1 / s2))
        c, ok = self.sample(px - Dx, py - Dy)
        src = self.cur.copy()
        src[ty[ok], tx[ok]] = c[ok]
        self.cur = src

    # ---- paint ----------------------------------------------------------
    def paint(self, inside, color_fn, box):
        """inside(px,py)->bool mask; color_fn(px,py,old)->rgb"""
        ty, tx = self._region(*box)
        px, py = self.sx[ty, tx], self.sy[ty, tx]
        m = inside(px, py)
        if not m.any(): return
        old = self.cur[ty[m], tx[m]]
        self.cur[ty[m], tx[m]] = color_fn(px[m], py[m], old)

    def save(self, path):
        out = Image.fromarray(np.clip(self.cur + 0.5, 0, 255).astype(np.uint8), 'RGB')
        if self.mode == 'RGBA':
            a = self.img.getchannel('A'); out = out.convert('RGBA'); out.putalpha(a)
        elif self.mode == 'P':
            out = out.quantize(palette=self.img.convert('RGB').quantize(colors=256), dither=Image.Dither.NONE) if False else out
        out.save(path)


# =========================================================================
#  Expressions built from a landmark dict L (design coords):
#   cx: face centre x; eye: (y, dx, ew, eh)  eye centres at cx±dx
#   brow: (y, inner, outer, bh) brow from x=cx±inner to cx±outer, half-thickness bh
#   mouth: (y, mw, mh)  mouth centre y, half-width, lip half-height
# =========================================================================
def _sides(L):
    return (-1, 1)

def brows(F, L, up=0.0, inner=0.0, outer=0.0, squeeze=0.0):
    """move brows: up = whole brow (+ = up), inner/outer = extra at the ends, squeeze = inner ends toward centre"""
    by, bi, bo, bh = L['brow']; cx = L['cx']
    ks = []
    span = (bo - bi)
    for s in _sides(L):
        xi, xo = cx + s * bi, cx + s * bo; xm = (xi + xo) / 2
        ry = max(bh * 3.2, abs(up) * 2.2, abs(inner) * 2.2)
        ks.append((xm, by, span * 0.55, ry, 0, -up))
        if inner or squeeze: ks.append((xi, by, span * 0.33, ry, -s * squeeze, -inner))
        if outer: ks.append((xo, by, span * 0.33, ry, 0, -outer))
    m = span * 0.4 + 6; ey = L['eye'][0]
    eh = L['eye'][3]
    F.warp(ks, (cx - bo - m, by - bh * 8 - abs(up) - abs(inner) - 6, cx + bo + m, ey - eh * 0.9),
           fade=(by + bh * 1.2, ey - eh * 1.15))

def eyes_scale(F, L, sy=1.0, sx=1.0, shift=0.0):
    ey, dx, ew, eh = L['eye']; cx = L['cx']
    ks = [(cx + s * dx, ey, ew * 1.25, eh * 2.0, 0, shift, sx, sy) for s in _sides(L)]
    F.warp(ks, (cx - dx - ew * 2.2, ey - eh * 4, cx + dx + ew * 2.2, ey + eh * 4))

def _lid_map(F, L, closure, lower=True, lash=0.55):
    """Slide the eyelids. closure(t) -> y (design) where the upper lid edge ends up,
    t = -1..1 across the eye. Upper-lid skin + its lash line are stretched down to
    that line (nearest sampling = the texture's own pixels). lower=True: the lower lid
    skin is pulled up to meet it (eye fully shut)."""
    ey, dx, ew, eh = L['eye']; cx = L['cx']
    for s in _sides(L):
        ex = cx + s * dx
        def inside(px, py, ex=ex):
            t = (px - ex) / (ew * 1.15)
            return (np.abs(t) < 1) & (py > ey - eh * 3.0) & (py < ey + eh * 2.2)
        def col(px, py, old, ex=ex):
            t = np.clip((px - ex) / (ew * 1.15), -1, 1)
            a = np.sqrt(np.clip(1 - t * t, 0, 1))              # 1 in the middle, 0 at the corners
            top = ey - eh * 1.1 * a                           # upper lash line (eye top)
            bot = ey + eh * 1.1 * a
            yc = closure(t)
            yc = np.where(a > 0.05, yc, top)
            y0 = top - eh * 1.3                                # start of lid skin above the lash
            src = py.copy()
            m1 = (py >= y0) & (py <= yc)
            f = (py - y0) / np.maximum(yc - y0, 1e-3)
            src = np.where(m1, y0 + f * (top + eh * 0.12 * a - y0), src)
            if lower:
                y1 = bot + eh * 0.9
                m2 = (py > yc) & (py <= y1)
                g = (py - yc) / np.maximum(y1 - yc, 1e-3)
                src = np.where(m2, bot + eh * 0.15 + g * (y1 - bot - eh * 0.15), src)
            c, ok = F.sample(px, src, F.orig)
            return np.where(ok[:, None], c, old)
        F.paint(inside, col, (ex - ew * 1.3, ey - eh * 3.2, ex + ew * 1.3, ey + eh * 2.4))
        if lash:
            lc = F.color_at(ex, ey - eh * 0.95, r=max(eh * 0.5, 1.5), mode='dark')
            th = max(0.75, eh * 0.22)
            def line(px, py, ex=ex):
                t = (px - ex) / (ew * 1.05)
                return (np.abs(t) < 0.97) & (py >= closure(np.clip(t, -1, 1)) - th) & (py <= closure(np.clip(t, -1, 1)) + 0.2)
            F.paint(line, lambda px, py, old: old * (1 - lash) + lc * lash, (ex - ew * 1.3, ey - eh * 3, ex + ew * 1.3, ey + eh * 2.4))

def close_eyes(F, L, curve=0.1):
    """eyes shut. curve = how much the closed lash line sags in the middle (relaxed = more)."""
    ey, dx, ew, eh = L['eye']
    _lid_map(F, L, lambda t: ey + eh * (0.25 + curve * 2 * (1 - t * t)), lower=True)

def lid_lower(F, L, amount, outer_bias=0.0):
    """upper lid comes down by amount (0..1 of the eye height). outer_bias>0 = more at the outer corner (sad),
    <0 = more at the inner corner (angry)."""
    ey, dx, ew, eh = L['eye']; cx = L['cx']
    for s in _sides(L):
        L1 = dict(L); L1['_s'] = s
        def clo(t, s=s):
            a = np.sqrt(np.clip(1 - t * t, 0, 1))
            k = np.clip(amount * (1 + outer_bias * s * t * (1 if True else 0)), 0, 1.5)
            return ey - eh * 1.02 * a + k * 2 * eh * a
        _one_side(F, L, s, clo)

def _one_side(F, L, s, clo):
    ey, dx, ew, eh = L['eye']
    L2 = dict(L); L2['eye'] = (ey, dx, ew, eh)
    old = _sides
    globals()['_sides'] = lambda L: (s,)
    try:
        _lid_map(F, L2, clo, lower=False, lash=0.35)
    finally:
        globals()['_sides'] = old

def mouth_warp(F, L, corners_up=0.0, widen=0.0, squash=1.0, pucker=0.0):
    my, mw, mh = L['mouth']; cx = L['cx']
    ks = []
    for s in _sides(L):
        ks.append((cx + s * mw, my, mw * 0.7, mh * 2.6, s * widen - s * pucker, -corners_up))
    if squash != 1.0 or pucker:
        ks.append((cx, my, mw * 0.9, mh * 2.2, 0, 0, 1 - pucker * 0.02 if pucker else 1, squash))
    F.warp(ks, (cx - mw * 1.9, my - mh * 4.5, cx + mw * 1.9, my + mh * 4.5))

def open_mouth(F, L, w, up, down, teeth_top=0.0, teeth_bot=0.0, flat_top=False, tongue=False):
    """Open the mouth the PS1 way, keeping the character's OWN lips: the upper lip strip
    slides up by up*prof(X), the lower lip slides down by down*prof(X) (skin beyond is
    squeezed), and the gap between them is filled with a dark mouth (+ teeth/tongue).
    w = half-width of the opening (design px)."""
    my, mw, mh = L['mouth']; cx = L['cx']
    R1 = mh * 1.15            # lip thickness that moves as a block
    def prof(X, flat=False):
        X = np.clip(np.abs(X), 0, 1)
        return np.sqrt(1 - X ** 4) if flat else np.sqrt(1 - X ** 2)
    lipd = F.color_at(cx, my, r=max(mh * 0.4, 1.0), mode='dark')
    skin = F.color_at(cx, my - mh * 3.0, r=mh)
    tooth = np.array([236, 230, 216], np.float32) * 0.65 + np.maximum(skin, 150) * 0.35
    inner = lipd * 0.30 + np.array([10, 2, 2])
    lip = F.color_at(cx, my + mh * 0.6, r=mh * 0.5)
    box = (cx - w * 1.1 - 2, my - up - R1 - mh * 2.6 - up - 2, cx + w * 1.1 + 2, my + down + R1 + mh * 2.6 + down + 2)
    def inside(px, py):
        return (np.abs(px - cx) <= w * 1.02) & (py >= box[1]) & (py <= box[3])
    def col(px, py, old):
        X = (px - cx) / w
        U = up * prof(X, flat_top); D = down * prof(X)
        R2u = mh * 2.6 + up; R2d = mh * 2.6 + down
        src = py.copy()
        # upper lip: translate; skin above: compress
        a1 = (py >= my - U - R1) & (py < my - U)
        src = np.where(a1, py + U, src)
        a2 = (py >= my - R1 - R2u) & (py < my - U - R1)
        f = (py - (my - R1 - R2u)) / np.maximum(R2u - U, 1e-3)
        src = np.where(a2, my - R1 - R2u + f * R2u, src)
        b1 = (py > my + D) & (py <= my + D + R1)
        src = np.where(b1, py - D, src)
        b2 = (py > my + D + R1) & (py <= my + R1 + R2d)
        g = (py - (my + D + R1)) / np.maximum(R2d - D, 1e-3)
        src = np.where(b2, my + R1 + g * R2d, src)
        c, ok = F.sample(px, src, F.orig)
        out = np.where(ok[:, None], c, old)
        # the opening
        hole = (py >= my - U) & (py <= my + D) & (U + D > 0.6)
        gg = (old.mean(1, keepdims=True) / max(old.mean(), 1))
        hc = np.repeat(inner[None], len(px), 0) * (0.85 + 0.15 * gg)
        hgt = np.maximum(U + D, 1e-3)
        rel = (py - (my - U)) / hgt                    # 0 at the upper lip, 1 at the lower lip
        if tongue:
            hc = np.where((rel > 0.72)[:, None], lip * 0.55 * (0.9 + 0.1 * gg), hc)
        if teeth_top:
            hc = np.where((rel < teeth_top)[:, None], tooth * (0.93 + 0.07 * gg), hc)
        if teeth_bot:
            hc = np.where((rel > 1 - teeth_bot)[:, None], tooth * 0.85 * (0.93 + 0.07 * gg), hc)
        return np.where(hole[:, None], hc, out)
    F.paint(inside, col, box)

EXPRESSIONS = ['neutral', 'blink', 'smile', 'grin', 'scared', 'scream', 'shocked', 'sad', 'angry', 'closed']

def make(F, L, name, k=1.0):
    """build one expression into F.cur (F is reset first). k = global strength."""
    F.reset()
    ey, dx, ew, eh = L['eye']; my, mw, mh = L['mouth']; bh = L['brow'][3]
    if name == 'neutral':
        return
    if name == 'blink':
        close_eyes(F, L, curve=0.08)
    elif name == 'closed':
        brows(F, L, up=-bh * 0.4 * k)
        close_eyes(F, L, curve=0.3)
        mouth_warp(F, L, corners_up=mh * 0.35 * k)
    elif name == 'smile':
        mouth_warp(F, L, corners_up=mh * 1.3 * k, widen=mw * 0.12 * k)
        eyes_scale(F, L, sy=1 - 0.12 * k, shift=-eh * 0.1)
        brows(F, L, up=bh * 0.4 * k)
    elif name == 'grin':
        mouth_warp(F, L, corners_up=mh * 1.5 * k, widen=mw * 0.18 * k)
        eyes_scale(F, L, sy=1 - 0.2 * k, shift=-eh * 0.15)
        brows(F, L, up=bh * 0.6 * k)
        open_mouth(F, L, w=mw * 1.0, up=mh * 0.25 * k, down=mh * 1.5 * k, teeth_top=0.55, flat_top=True)
    elif name == 'scared':
        brows(F, L, up=bh * 2.2 * k, inner=bh * 1.4 * k, squeeze=bh * 0.6 * k)
        eyes_scale(F, L, sy=1 + 0.35 * k, sx=1.04)
        mouth_warp(F, L, corners_up=-mh * 0.6 * k, widen=mw * 0.1 * k)
        open_mouth(F, L, w=mw * 0.75, up=mh * 0.35 * k, down=mh * 0.9 * k, teeth_top=0.3, flat_top=True)
    elif name == 'scream':
        brows(F, L, up=bh * 2.6 * k, inner=bh * 1.6 * k, squeeze=bh * 0.7 * k)
        eyes_scale(F, L, sy=1 + 0.42 * k, sx=1.05)
        mouth_warp(F, L, corners_up=-mh * 0.5 * k)
        open_mouth(F, L, w=mw * 0.85, up=mh * 1.1 * k, down=mh * 3.6 * k, teeth_top=0.12, tongue=True)
    elif name == 'shocked':
        brows(F, L, up=bh * 2.4 * k)
        eyes_scale(F, L, sy=1 + 0.3 * k, sx=1.03)
        mouth_warp(F, L, pucker=mw * 0.25 * k)
        open_mouth(F, L, w=mw * 0.42, up=mh * 0.6 * k, down=mh * 1.3 * k)
    elif name == 'sad':
        brows(F, L, inner=bh * 1.9 * k, outer=-bh * 0.7 * k, squeeze=bh * 0.4 * k)
        lid_lower(F, L, 0.22 * k, outer_bias=0.9)
        mouth_warp(F, L, corners_up=-mh * 1.2 * k, squash=0.9)
    elif name == 'angry':
        brows(F, L, up=-bh * 0.6 * k, inner=-bh * 1.9 * k, outer=bh * 0.6 * k, squeeze=bh * 1.0 * k)
        lid_lower(F, L, 0.3 * k, outer_bias=-0.7)
        mouth_warp(F, L, corners_up=-mh * 0.7 * k, squash=0.75)
