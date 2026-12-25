"""impossible_long: the red lines and arrows (no words), drawn on the finished frames after the render.
  python il_overlay.py PTS.json IN_DIR OUT_DIR [scale]
IN_DIR holds the frames as 0001.png.. (any size; points are scaled from the 1280x720 render). Frames with nothing to
draw are linked, not copied. Each mark draws itself on over 6 frames, holds, and fades out over 5."""
import json, os, sys, math
from PIL import Image, ImageDraw
P = json.load(open(sys.argv[1])); IN, OUT = sys.argv[2], sys.argv[3]
os.makedirs(OUT, exist_ok=True)
RED, DARK = (235, 28, 28), (60, 0, 0)
SS = 2    # supersample for smooth edges


def lerp(a, b, u): return (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u)


def ease(u): u = min(1.0, max(0.0, u)); return u * u * (3 - 2 * u)


def seg(d, a, b, w):
    for col, ww in ((DARK, w + 5 * SS), (RED, w)):
        d.line([a, b], fill=col + (255,), width=int(ww))
        for p in (a, b): r = ww / 2; d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=col + (255,))


def arrow(d, tip, frm, w, u=1.0):
    """shaft from `frm` toward `tip`, head at the tip; u = how much is drawn (grows from the tail)"""
    L = math.dist(tip, frm); 
    if L < 1: return
    ux, uy = (tip[0] - frm[0]) / L, (tip[1] - frm[1]) / L
    end = lerp(frm, tip, u)
    hl = w * 3.2; base = (end[0] - ux * hl, end[1] - uy * hl)
    for col, ww in ((DARK, w + 5 * SS), (RED, w)):
        d.line([frm, base], fill=col + (255,), width=int(ww))
        g = 0 if col == RED else 3 * SS
        px_, py_ = -uy, ux
        tri = [(end[0] + ux * g, end[1] + uy * g), (base[0] + px_ * (hl * 0.62 + g), base[1] + py_ * (hl * 0.62 + g)),
               (base[0] - px_ * (hl * 0.62 + g), base[1] - py_ * (hl * 0.62 + g))]
        d.polygon(tri, fill=col + (255,))


def gap(d, a, b, w, u):
    """a line across a gap with a short tick at each end (drawn from the middle outward)"""
    m = lerp(a, b, 0.5); a2, b2 = lerp(m, a, u), lerp(m, b, u)
    seg(d, a2, b2, w)
    L = math.dist(a, b) or 1; nx, ny = -(b[1] - a[1]) / L, (b[0] - a[0]) / L; t = w * 2.6
    for p in ((a2, b2) if u > 0.98 else ()):
        seg(d, (p[0] + nx * t, p[1] + ny * t), (p[0] - nx * t, p[1] - ny * t), w * 0.8)


def draw(name, pts, u, sx, sy, d, w, f):
    S = lambda k: (pts[k][0] * sx * SS, pts[k][1] * sy * SS)
    off = 95 * sx * SS
    if name in ('palm', 'elbows', 'kiss'):
        gap(d, S('a'), S('b'), w, u)
    elif name in ('pinch', 'sub', 'throat'):
        tip = S('a'); dirs = dict(pinch=(0.75, -0.66), sub=(0.70, -0.72), throat=(0.85, 0.30))[name]
        g = 16 * sx * SS
        arrow(d, (tip[0] + dirs[0] * g, tip[1] + dirs[1] * g), (tip[0] + dirs[0] * (off + g), tip[1] + dirs[1] * (off + g)), w, u)
    elif name == 'eyes':
        for k in ('a', 'b'):
            t = S(k); g = 14 * sx * SS; arrow(d, (t[0], t[1] - g), (t[0], t[1] - g - off * 0.8), w * 0.8, u)
    elif name == 'ring':
        a, b, c, e = S('c'), S('a'), S('b'), S('d')
        seg(d, a, lerp(a, b, min(1, u * 3)), w * 0.8)
        if u > 0.34: seg(d, b, lerp(b, c, min(1, (u - 0.34) * 3)), w * 0.8)
        if u > 0.67: seg(d, c, lerp(c, e, min(1, (u - 0.67) * 3)), w * 0.8)
    elif name == 'back':
        seg(d, S('a'), lerp(S('a'), S('b'), u), w)
    elif name == 'balance':
        arrow(d, S('b'), S('a'), w, u)
    elif name == 'mirror':
        a, b = S('a'), S('b'); m = lerp(a, b, 0.5); L = math.dist(a, b) or 1; ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        if ux < 0: ux, uy = -ux, -uy
        y = m[1] - 52 * sy * SS; ln = 80 * sx * SS
        side = MIRSIDE.get(f)
        if side == 'L': arrow(d, (m[0] - ln, y), (m[0] + ln * 0.25, y), w * 0.8, u)
        elif side == 'R': arrow(d, (m[0] + ln, y), (m[0] - ln * 0.25, y), w * 0.8, u)


MIRSIDE = {}
MS = P.get('mirror_sides', [])   # [(frame0, frame1, 'L'|'R'), ...]
for f0, f1, sd in MS:
    for f in range(f0, f1 + 1): MIRSIDE[f] = sd
ins = sorted(x for x in os.listdir(IN) if x.endswith('.png'))
for fn in ins:
    f = int(fn[:4]); src = os.path.join(IN, fn); dst = os.path.join(OUT, fn)
    act = []
    for name, wv in P['win'].items():
        fr = wv['frames'].get(str(f))
        if fr is None: continue
        if any(p[2] <= 0 for p in fr.values()): continue          # behind the camera
        if name == 'mirror' and f not in MIRSIDE: continue
        u_in = ease((f - wv['f0']) / 6.0); u_out = ease((wv['f1'] - f) / 5.0)
        if name == 'mirror':
            seg_ = next(s for s in MS if s[0] <= f <= s[1]); u_in = ease((f - seg_[0]) / 4.0); u_out = ease((seg_[1] - f) / 4.0)
        act.append((name, fr, u_in, u_out))
    if os.path.lexists(dst): os.remove(dst)
    if not act: os.symlink(os.path.abspath(src), dst); continue
    im = Image.open(src).convert('RGB'); Wd, Hd = im.size
    sx, sy = Wd / P['W'], Hd / P['H']; w = 7 * sx / 1.5 * SS
    for name, fr, ui, uo in act:
        lay = Image.new('RGBA', (Wd * SS, Hd * SS), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        draw(name, fr, ui, sx, sy, d, w, f)
        lay = lay.resize((Wd, Hd), Image.LANCZOS)
        if uo < 1: lay.putalpha(lay.getchannel('A').point(lambda v: int(v * uo)))
        im.paste(lay, (0, 0), lay)
    im.save(dst)
print('overlay done', len(ins))
