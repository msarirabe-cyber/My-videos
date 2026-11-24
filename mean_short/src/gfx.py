"""2D drawing helpers on top of skia-python (anti-aliased paths, gradients, blur)."""
import math
import numpy as np
import skia

W, H = 1080, 1920
FPS = 30
OUTLINE = (34, 28, 36)


def col(c, a=255):
    if isinstance(c, str):
        c = c.lstrip('#')
        c = tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))
    if len(c) == 4:
        a = c[3]
    return skia.Color(int(c[0]), int(c[1]), int(c[2]), int(a))


def rgb(c):
    if isinstance(c, str):
        c = c.lstrip('#')
        return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))
    return tuple(c[:3])


def mix(a, b, t):
    a, b = rgb(a), rgb(b)
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def dark(c, k=0.25):
    return mix(c, (20, 16, 30), k)


def light(c, k=0.25):
    return mix(c, (255, 250, 240), k)


# ---------------------------------------------------------------- easing / math
def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def lerp(a, b, t):
    return a + (b - a) * t


def ease(t):
    t = clamp(t)
    return t * t * (3 - 2 * t)


def ease_out(t):
    t = clamp(t)
    return 1 - (1 - t) ** 3


def ease_in(t):
    t = clamp(t)
    return t ** 3


def seg(t, a, b, f=ease):
    """progress of t through [a,b] with easing"""
    if b <= a:
        return 1.0 if t >= b else 0.0
    return f(clamp((t - a) / (b - a)))


def keys(t, kf, f=ease):
    """kf: list of (time, value) with value float or tuple; eased between keys"""
    if t <= kf[0][0]:
        return kf[0][1]
    for (t0, v0), (t1, v1) in zip(kf, kf[1:]):
        if t <= t1:
            u = f((t - t0) / (t1 - t0)) if t1 > t0 else 1
            if isinstance(v0, (tuple, list)):
                return tuple(a + (b - a) * u for a, b in zip(v0, v1))
            return v0 + (v1 - v0) * u
    return kf[-1][1]


def rot(v, deg):
    r = math.radians(deg)
    c, s = math.cos(r), math.sin(r)
    return (v[0] * c - v[1] * s, v[0] * s + v[1] * c)


def down(a, l):
    """vector of length l at angle a (deg); 0 = straight down, +a = toward +x"""
    r = math.radians(a)
    return (math.sin(r) * l, math.cos(r) * l)


def add(p, v):
    return (p[0] + v[0], p[1] + v[1])


def dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def ang_of(v):
    """inverse of down(): angle of a vector"""
    return math.degrees(math.atan2(v[0], v[1]))


# ---------------------------------------------------------------- paths
def path_poly(pts, close=True):
    p = skia.Path()
    p.moveTo(*pts[0])
    for q in pts[1:]:
        p.lineTo(*q)
    if close:
        p.close()
    return p


def path_smooth(pts, close=True, tension=0.5):
    """Catmull-Rom spline through pts -> cubic path"""
    n = len(pts)
    p = skia.Path()
    if n < 3:
        return path_poly(pts, close)
    p.moveTo(*pts[0])
    rng = range(n) if close else range(n - 1)
    for i in rng:
        p0 = pts[(i - 1) % n] if (close or i > 0) else pts[i]
        p1 = pts[i]
        p2 = pts[(i + 1) % n]
        p3 = pts[(i + 2) % n] if (close or i + 2 < n) else pts[(i + 1) % n]
        k = tension / 3 * 2
        c1 = (p1[0] + (p2[0] - p0[0]) * k / 2, p1[1] + (p2[1] - p0[1]) * k / 2)
        c2 = (p2[0] - (p3[0] - p1[0]) * k / 2, p2[1] - (p3[1] - p1[1]) * k / 2)
        p.cubicTo(*c1, *c2, *p2)
    if close:
        p.close()
    return p


def path_mixed(spec, close=True):
    """spec: list of points; a point given as ('c', x, y) is a sharp corner,
    others are smooth. Simple approach: quadratic through midpoints."""
    pts = [(q[1], q[2], True) if q[0] == 'c' else (q[0], q[1], False) for q in spec]
    n = len(pts)
    p = skia.Path()
    mids = [((pts[i][0] + pts[(i + 1) % n][0]) / 2, (pts[i][1] + pts[(i + 1) % n][1]) / 2) for i in range(n)]
    # start at first corner if any
    start = next((i for i in range(n) if pts[i][2]), None)
    if start is None:
        p.moveTo(*mids[-1])
        for i in range(n):
            p.quadTo(pts[i][0], pts[i][1], *mids[i])
        p.close()
        return p
    order = [(start + i) % n for i in range(n)]
    p.moveTo(pts[start][0], pts[start][1])
    for j, i in enumerate(order[1:] + [start]):
        x, y, corner = pts[i]
        prev = order[j]
        if corner:
            if not pts[prev][2]:
                p.quadTo(pts[prev][0], pts[prev][1], x, y) if False else p.lineTo(x, y)
            else:
                p.lineTo(x, y)
        else:
            nx = pts[(i + 1) % n]
            if nx[2]:
                p.quadTo(x, y, nx[0], nx[1]) if False else None
            p.quadTo(x, y, *mids[i]) if not nx[2] else p.quadTo(x, y, (x + nx[0]) / 2, (y + nx[1]) / 2)
    p.close()
    return p


def capsule(a, b, ra, rb):
    """tapered limb outline from point a (radius ra) to b (radius rb)"""
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1e-6
    nx, ny = -dy / L, dx / L
    ang = math.degrees(math.atan2(dy, dx))
    p = skia.Path()
    p.moveTo(a[0] + nx * ra, a[1] + ny * ra)
    p.lineTo(b[0] + nx * rb, b[1] + ny * rb)
    p.arcTo(skia.Rect(b[0] - rb, b[1] - rb, b[0] + rb, b[1] + rb), ang + 90, -180, False)
    p.lineTo(a[0] - nx * ra, a[1] - ny * ra)
    p.arcTo(skia.Rect(a[0] - ra, a[1] - ra, a[0] + ra, a[1] + ra), ang - 90, -180, False)
    p.close()
    return p


def oval(cx, cy, rx, ry):
    p = skia.Path()
    p.addOval(skia.Rect(cx - rx, cy - ry, cx + rx, cy + ry))
    return p


def rect(x0, y0, x1, y1, r=0):
    p = skia.Path()
    if r:
        p.addRRect(skia.RRect.MakeRectXY(skia.Rect(x0, y0, x1, y1), r, r))
    else:
        p.addRect(skia.Rect(x0, y0, x1, y1))
    return p


# ---------------------------------------------------------------- paints
def paint(color, a=255, aa=True):
    return skia.Paint(Color=col(color, a), AntiAlias=aa)


def stroke_paint(color, w, a=255, cap=skia.Paint.kRound_Cap):
    p = skia.Paint(Color=col(color, a), AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=w)
    p.setStrokeCap(cap)
    p.setStrokeJoin(skia.Paint.kRound_Join)
    return p


def lin(p0, p1, colors, pos=None):
    return skia.GradientShader.MakeLinear([skia.Point(*p0), skia.Point(*p1)],
                                          [col(c) if not isinstance(c, int) else c for c in colors], pos)


def rad(c, r, colors, pos=None):
    return skia.GradientShader.MakeRadial(skia.Point(*c), r, [col(c_) if not isinstance(c_, int) else c_ for c_ in colors], pos)


def shader_paint(shader, a=255):
    p = skia.Paint(AntiAlias=True)
    p.setShader(shader)
    p.setAlpha(a)
    return p


def colA(c, a):
    c = rgb(c)
    return skia.Color(c[0], c[1], c[2], int(a))


def blur_paint(color, sigma, a=255):
    p = paint(color, a)
    p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, sigma))
    return p


# ---------------------------------------------------------------- drawing
def fill(c, path, color, outline=OUTLINE, ow=2.5, a=255, shade=None):
    """fill path; shade = list of (path, color, alpha) drawn clipped inside"""
    if isinstance(color, skia.Paint):
        c.drawPath(path, color)
    else:
        c.drawPath(path, paint(color, a))
    if shade:
        c.save()
        c.clipPath(path, skia.ClipOp.kIntersect, True)
        for sp in shade:
            if isinstance(sp, tuple):
                spath, scol, sa = sp
                if isinstance(scol, skia.Paint):
                    c.drawPath(spath, scol)
                else:
                    c.drawPath(spath, paint(scol, sa))
            else:
                sp(c)
        c.restore()
    if outline is not None and ow > 0:
        c.drawPath(path, stroke_paint(outline, ow, a))


def line(c, pts, color=OUTLINE, w=2.0, a=255, smooth=False):
    p = path_smooth(pts, close=False) if smooth and len(pts) > 2 else path_poly(pts, close=False)
    c.drawPath(p, stroke_paint(color, w, a))


def soft_shadow(c, cx, cy, rx, ry, a=90, color=(30, 25, 40), sigma=None):
    p = blur_paint(color, sigma or max(2, ry * 0.6), a)
    c.drawOval(skia.Rect(cx - rx, cy - ry, cx + rx, cy + ry), p)


def glow(c, cx, cy, r, color, a=120):
    c.drawCircle(cx, cy, r, shader_paint(rad((cx, cy), r, [colA(color, a), colA(color, 0)])))


# ---------------------------------------------------------------- text
_TF = None


def title(c, text, cy=300, size=92):
    global _TF
    if _TF is None:
        _TF = skia.Typeface('Inter Display', skia.FontStyle(900, 5, skia.FontStyle.kUpright_Slant))
    font = skia.Font(_TF, size, 0.86, 0)  # condensed like the original's Anton-style title
    font.setEdging(skia.Font.Edging.kAntiAlias)
    wdt = font.measureText(text)
    x = (W - wdt) / 2
    blob = skia.TextBlob.MakeFromString(text, font)
    sh = paint((0, 0, 0), 150)
    sh.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 6))
    c.drawTextBlob(blob, x + 3, cy + 5, sh)
    st = stroke_paint((10, 10, 14), 7, 230)
    c.drawTextBlob(blob, x, cy, st)
    c.drawTextBlob(blob, x, cy, paint((255, 255, 255)))


# ---------------------------------------------------------------- surface
class Frame:
    def __init__(self, w=W, h=H):
        self.surf = skia.Surface(w, h)
        self.c = self.surf.getCanvas()
        self.w, self.h = w, h

    def array(self):
        img = self.surf.makeImageSnapshot()
        a = img.toarray(colorType=skia.kRGBA_8888_ColorType)
        return a[:, :, :3].copy()


_GRAIN = None


def finish(arr, seed=0, grain=5.0, vignette=0.18):
    """painterly finish: soft paper grain (static, no flicker) + vignette"""
    global _GRAIN
    h, w = arr.shape[:2]
    if _GRAIN is None or _GRAIN[0].shape[:2] != (h, w):
        rng = np.random.default_rng(7)
        g = rng.normal(0, 1, (h // 4 + 2, w // 4 + 2)).astype(np.float32)
        from PIL import Image
        gi = Image.fromarray(((g - g.min()) / (g.max() - g.min()) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
        g = (np.asarray(gi).astype(np.float32) / 255 - 0.5) * 2
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        r = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2) / 1.414
        vig = 1 - vignette * np.clip(r - 0.35, 0, 1) ** 1.5 * 1.8
        _GRAIN = (g, vig)
    g, vig = _GRAIN
    out = arr.astype(np.float32) * vig[:, :, None] + g[:, :, None] * grain
    return np.clip(out, 0, 255).astype(np.uint8)
