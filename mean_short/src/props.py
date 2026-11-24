"""Hand props and small set props, drawn in code (curved shapes, outlines, shading)."""
import math
from gfx import *
from person import cel

UMB = (22, 22, 28)


def grip_point(p, wr, a):
    return add(wr, down(a, p.L('hand') * 0.55))


def umbrella_geom(h, grip, ang, frac, lscale=1.0):
    L = 0.5 * h * lscale
    d = down(ang, 1)
    top = (grip[0] - d[0] * L * frac, grip[1] - d[1] * L * frac)
    tip = (top[0] + d[0] * L, top[1] + d[1] * L)
    # hook: J curving to the "front" (perpendicular +)
    n = (d[1], -d[0])
    return top, tip, d, n, L


def hook_point(h, grip, ang, frac, side=1):
    top, tip, d, n, L = umbrella_geom(h, grip, ang, frac)
    r = 0.028 * h
    # bottom of the J hook (where it catches things)
    return (top[0] - d[0] * r * 1.0 + n[0] * side * r * 2.0 + d[0] * r * 0.9,
            top[1] - d[1] * r * 1.0 + n[1] * side * r * 2.0 + d[1] * r * 0.9)


def umbrella(c, h, grip, ang, frac=0.04, side=1, ow=None, lscale=1.0):
    """closed black umbrella. ang: direction from handle to tip (down() angle).
    lscale < 1 foreshortens it when it points into the depth of the scene."""
    ow = ow or max(1.6, h * 0.004)
    top, tip, d, n, L = umbrella_geom(h, grip, ang, frac, lscale)
    n = (n[0] * side, n[1] * side)
    def at(f, off=0.0):
        return (top[0] + d[0] * L * f + n[0] * off, top[1] + d[1] * L * f + n[1] * off)
    # J hook handle (wood-dark)
    r = 0.028 * h
    hk = [at(0.0)]
    for i in range(0, 181, 15):
        th = math.radians(i)
        # semicircle going back up then curling toward n
        cx, cy = at(0.0, r)
        hk.append((cx - n[0] * r * math.cos(th) - d[0] * r * math.sin(th),
                   cy - n[1] * r * math.cos(th) - d[1] * r * math.sin(th)))
    hk.append(add(hk[-1], (d[0] * r * 0.5, d[1] * r * 0.5)))
    c.drawPath(path_poly(hk, close=False), stroke_paint(OUTLINE, h * 0.013 + ow * 1.5))
    c.drawPath(path_poly(hk, close=False), stroke_paint((52, 36, 30), h * 0.013))
    c.drawPath(path_poly(hk[2:9], close=False), stroke_paint((95, 70, 58), h * 0.004))
    # shaft
    line(c, [at(0.0), at(0.2)], OUTLINE, w=h * 0.008 + ow)
    line(c, [at(0.0), at(0.2)], (70, 70, 78), w=h * 0.008)
    # furled canopy
    wmax = 0.034 * h
    prof = [(0.17, 0.25), (0.24, 0.85), (0.34, 1.0), (0.5, 0.82), (0.7, 0.5), (0.88, 0.22), (0.93, 0.12)]
    left = [at(f, -wmax * w) for f, w in prof]
    right = [at(f, wmax * w * 0.9) for f, w in prof]
    pth = path_smooth(left + right[::-1], tension=0.4)
    cel(c, pth, UMB, ow=ow, off=h * 0.008, k=0.5)
    # folds
    for k in (-0.35, 0.3):
        line(c, [at(0.25, wmax * k), at(0.55, wmax * k * 0.6), at(0.85, wmax * k * 0.2)], (60, 60, 72), w=ow * 0.7, smooth=True)
    # strap band
    s0, s1 = at(0.42, -wmax * 0.98), at(0.42, wmax * 0.92)
    line(c, [s0, s1], (55, 55, 66), w=h * 0.01)
    fill(c, oval(*at(0.42, wmax * 0.5), h * 0.004, h * 0.004), (160, 160, 170), outline=None)
    # tip ferrule
    line(c, [at(0.92), at(1.0)], OUTLINE, w=h * 0.007 + ow)
    line(c, [at(0.92), at(1.0)], (170, 170, 178), w=h * 0.007)
    return tip


def cup(c, h, base, ang=0.0, ow=None, sleeve=(150, 105, 70)):
    """to-go coffee cup. base = point where the hand holds it (cup centre), ang = tilt."""
    ow = ow or max(1.4, h * 0.0038)
    ch, tw, bw = 0.075 * h, 0.026 * h, 0.019 * h
    c.save()
    c.translate(*base)
    c.rotate(ang)
    body = path_poly([(-tw, -ch * 0.5), (tw, -ch * 0.5), (bw, ch * 0.5), (-bw, ch * 0.5)])
    cel(c, body, (250, 248, 242), ow=ow, off=h * 0.006)
    sl = path_poly([(-tw * 0.94, -ch * 0.15), (tw * 0.94, -ch * 0.15), (bw * 1.04, ch * 0.28), (-bw * 1.04, ch * 0.28)])
    cel(c, sl, sleeve, ow=ow * 0.8, off=h * 0.005)
    lid = path_smooth([(-tw * 1.12, -ch * 0.5), (-tw * 1.05, -ch * 0.62), (-tw * 0.7, -ch * 0.7), (tw * 0.7, -ch * 0.7),
                       (tw * 1.05, -ch * 0.62), (tw * 1.12, -ch * 0.5)], tension=0.3)
    cel(c, lid, (245, 242, 236), ow=ow, off=h * 0.004)
    c.restore()


def cup_prop(angle=0.0, side_off=0.55):
    """prop callback: cup held in the hand (fingers wrap the cup's side)"""
    def f(c, wr, a, p, far):
        g = add(wr, down(a, p.L('hand') * side_off))
        cup(c, p.h, (g[0] + p.L('hand') * 0.15, g[1]), angle)
    return f


def umb_prop(uang, frac=0.04, side=1, store=None, tip_to=None, lscale=1.0):
    """umbrella in the hand. tip_to=(x,y): aim the tip exactly at a screen point
    (foreshortening the umbrella to reach it)."""
    def f(c, wr, a, p, far):
        g = grip_point(p, wr, a)
        ua, ls = uang, lscale
        if tip_to is not None:
            tt = (-tip_to[0], tip_to[1]) if getattr(p, '_mirror', False) else tip_to
            ua = ang_of((tt[0] - g[0], tt[1] - g[1]))
            ls = dist(g, tt) / (0.5 * p.h * (1 - frac))
        tip = umbrella(c, p.h, g, ua, frac, side, ow=p.ow, lscale=ls)
        if store is not None:
            m = -1 if getattr(p, '_mirror', False) else 1
            store['grip'] = (g[0] * m, g[1])
            store['tip'] = (tip[0] * m, tip[1])
            hk = hook_point(p.h, g, ua, frac, side)
            store['hook'] = (hk[0] * m, hk[1])
    return f
