"""Subscribe button for scene 1 (owner request): pops in, a hand taps it, it turns grey
'SUBSCRIBED' with a bell, then pops out. Generic look - no platform logo."""
import math
import skia
from gfx import *

T_IN, T_TAP, T_OUT = 0.45, 1.6, 3.55
CX, CY = 540, 1640


def _font(size):
    tf = skia.Typeface('Inter Display', skia.FontStyle(800, 5, skia.FontStyle.kUpright_Slant))
    f = skia.Font(tf, size)
    f.setEdging(skia.Font.Edging.kAntiAlias)
    return f


def bell(c, x, y, s, color):
    p = path_smooth([(x - s * 0.5, y + s * 0.35), (x - s * 0.38, y - s * 0.1), (x, y - s * 0.5), (x + s * 0.38, y - s * 0.1), (x + s * 0.5, y + s * 0.35)], close=True, tension=0.4)
    c.drawPath(p, paint(color))
    c.drawCircle(x, y + s * 0.46, s * 0.12, paint(color))


def draw(c, t):
    if t < T_IN or t > T_OUT + 0.3:
        return
    pop = ease_out(seg(t, T_IN, T_IN + 0.25, lambda v: v))
    pop = pop * (1 + 0.12 * math.sin(math.pi * seg(t, T_IN + 0.15, T_IN + 0.35, lambda v: v)))
    out = 1 - ease(seg(t, T_OUT, T_OUT + 0.3, lambda v: v))
    tap = math.sin(math.pi * seg(t, T_TAP - 0.06, T_TAP + 0.1, lambda v: v))
    s = pop * out * (1 - 0.08 * tap)
    if s <= 0.01:
        return
    done = t >= T_TAP
    c.save(); c.translate(CX, CY); c.scale(s, s)
    w, h = 520 if done else 470, 120
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-w / 2 + 6, -h / 2 + 10, w / 2 + 6, h / 2 + 10), h / 2, h / 2), blur_paint((0, 0, 0), 8, 110))
    colr = (90, 90, 96) if done else (226, 30, 36)
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-w / 2, -h / 2, w / 2, h / 2), h / 2, h / 2), paint(colr))
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-w / 2, -h / 2, w / 2, h / 2), h / 2, h / 2), stroke_paint((255, 255, 255), 5))
    txt = 'SUBSCRIBED' if done else 'SUBSCRIBE'
    f = _font(58)
    tw = f.measureText(txt)
    off = -28 if done else 0
    c.drawString(txt, -tw / 2 + off, 21, f, paint((255, 255, 255)))
    if done:
        ring = math.sin((t - T_TAP) * 26) * 18 * math.exp(-(t - T_TAP) * 3)
        c.save(); c.translate(w / 2 - 62, -4); c.rotate(ring)
        bell(c, 0, 0, 52, (255, 255, 255))
        c.restore()
    c.restore()
    # pointing hand taps the button
    if T_IN + 0.4 < t < T_TAP + 0.55:
        u = ease(seg(t, T_IN + 0.4, T_TAP - 0.05, lambda v: v))
        back = ease(seg(t, T_TAP + 0.15, T_TAP + 0.55, lambda v: v))
        hx = lerp(CX + 420, CX + 120, u) + back * 260
        hy = lerp(CY + 330, CY + 40, u) + back * 240 + tap * 10
        skin = (244, 212, 190)
        c.save(); c.translate(hx, hy); c.rotate(-25)
        cel_hand = path_smooth([(-38, 20), (38, 20), (46, 90), (30, 140), (-30, 140), (-46, 80)], tension=0.35)
        fill(c, cel_hand, skin, outline=(120, 80, 60), ow=4)
        fill(c, capsule((-12, 25), (-14, -60), 14, 12), skin, outline=(120, 80, 60), ow=4)
        for k in (8, 26):
            fill(c, capsule((k, 30), (k + 2, 10), 11, 10), skin, outline=(120, 80, 60), ow=3)
        c.drawRect(skia.Rect(-44, 135, 44, 175), paint((24, 24, 30)))
        c.restore()
