import math, sys, os, time, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from eng3d import *
OW, OH, FPS, DUR = 720, 1280, 30, 10.0
FB = "/usr/share/fonts/opentype/inter/InterDisplay-Black.otf"
def ease(x): x = max(0, min(1, x)); return x * x * (3 - 2 * x)
def eout(x): x = max(0, min(1, x)); return 1 - (1 - x) ** 3
def lerp(a, b, k): return a + (b - a) * k
def lerpv(a, b, k): return [lerp(x, y, k) for x, y in zip(a, b)]
SKIN = (250, 196, 160); INKC = (30, 26, 28)
SAMC = dict(top=(40, 175, 95), hair=(40, 30, 28), pants=(40, 70, 160), shoe=(250, 250, 252))
MAXC = dict(top=(255, 120, 30), hair=(130, 72, 34), pants=(60, 60, 80), shoe=(230, 50, 60))
# ---------- 3D character with a simple skeleton ----------
DET = 1.0
def character(sc, C, root, yaw=0, pitch=0, roll=0, lean=0, la=(0, 0), ra=(0, 0), le=0, re=0, ll=0, rl=0, lk=0, rk=0, mouth="smile", curly=False, look=0.0):
    """root = feet position; local forward = -z. Smooth, rounded build with a real neck."""
    M = T(*root) @ Ry(yaw) @ Rx(pitch) @ Rz(roll)
    hip = M @ T(0, 0.95, 0) @ Rx(lean)
    sc.add(sphere(1.0, int(32 * DET), int(22 * DET)), hip @ T(0, 0.34, 0) @ Sc(0.29, 0.37, 0.19), C["top"])            # rounded hoodie torso
    sc.add(sphere(1.0, 16, 10), hip @ T(0, 0.62, 0.05) @ Sc(0.2, 0.08, 0.13), tuple(int(c * 0.85) for c in C["top"]))   # hood bunched at the neck
    sc.add(sphere(1.0, 16, 10), hip @ T(0, 0.02, 0) @ Sc(0.25, 0.12, 0.17), C["pants"])            # hips
    sc.add(cyl(0.085, 0.24, 14), hip @ T(0, 0.82, 0), SKIN)                                         # neck: head stays attached
    head = hip @ T(0, 0.9, 0) @ Ry(look)
    sc.add(sphere(0.25, int(40 * DET), int(28 * DET)), head, SKIN)
    if curly:
        for k in range(11):
            an = math.pi * (0.05 + 0.9 * k / 10); sc.add(sphere(0.1, 18, 12), head @ T(0.245 * math.cos(an), 0.08 + 0.17 * math.sin(an), 0.05), C["hair"])
        sc.add(sphere(0.26, int(36 * DET), int(26 * DET), top_only=True), head @ T(0, 0.04, 0.02) @ Sc(1.03, 1.0, 1.03), C["hair"])
    else:
        sc.add(sphere(0.262, int(40 * DET), int(28 * DET), top_only=True), head @ T(0, 0.03, 0.02) @ Sc(1.02, 1.0, 1.02), C["hair"])
    for sx in (-1, 1):
        sc.add(sphere(0.042, int(10 * DET), int(7 * DET)), head @ T(sx * 0.09, 0.02, -0.232), INKC)
        sc.add(sphere(0.012, 6, 4), head @ T(sx * 0.09 + 0.012, 0.035, -0.268), (255, 255, 255))   # eye shine
        sc.add(sphere(0.055, 10, 7), head @ T(sx * 0.25, -0.01, 0) @ Sc(0.6, 1, 1), SKIN)
    sc.add(sphere(0.045, int(12 * DET), int(9 * DET)), head @ T(0, -0.04, -0.25), (226, 170, 132))
    if mouth == "open": sc.add(sphere(0.06, int(14 * DET), int(10 * DET)), head @ T(0, -0.13, -0.212) @ Sc(1, 1.3, 0.5), (110, 36, 40))
    else: sc.add(sphere(0.06, 12, 6), head @ T(0, -0.12, -0.232) @ Sc(1.0, 0.18, 0.3), INKC)
    for sx, (fw, side), el in ((-1, la, le), (1, ra, re)):                                      # arms: elbows bend FORWARD
        sh = hip @ T(sx * 0.3, 0.58, 0) @ Rz(sx * side) @ Rx(fw)
        sc.add(sphere(0.085, 12, 8), sh, C["top"]); sc.add(cyl(0.075, 0.32, 20), sh, C["top"])
        elb = sh @ T(0, -0.32, 0) @ Rx(el)
        sc.add(sphere(0.074, 12, 8), elb, C["top"]); sc.add(cyl(0.068, 0.3, 20, r2=0.062), elb, C["top"])
        sc.add(sphere(0.078, 12, 8), elb @ T(0, -0.35, 0) @ Sc(0.9, 1.05, 0.8), SKIN)
    for sx, hp, kn in ((-1, ll, lk), (1, rl, rk)):                                              # legs
        th = hip @ T(sx * 0.12, -0.02, 0) @ Rx(hp)
        sc.add(sphere(0.1, 12, 8), th, C["pants"]); sc.add(cyl(0.097, 0.45, 20, r2=0.088), th, C["pants"])
        kj = th @ T(0, -0.45, 0) @ Rx(-kn)
        sc.add(sphere(0.088, 12, 8), kj, C["pants"]); sc.add(cyl(0.086, 0.42, 20, r2=0.08), kj, C["pants"])
        sc.add(sphere(1.0, 14, 9), kj @ T(0, -0.46, -0.06) @ Sc(0.09, 0.065, 0.16), C["shoe"])
def run_pose(t, speed=3.2, amp=0.8):
    p = math.sin(t * speed * 2 * math.pi)
    return dict(la=(-amp * p, 0.15), ra=(amp * p, 0.15), le=1.3, re=1.3, ll=amp * p, rl=-amp * p, lk=max(0, -p) * 1.3, rk=max(0, p) * 1.3, lean=-0.15)
# ---------- static world ----------
def world(sc):
    for i in range(-6, 22):                                         # smooth glossy plastic ground (one colour)
        for j in range(-8, 6):
            x0, z0 = i * 2.0, j * 2.0
            sc.add((np.array([[x0, 0, z0], [x0 + 2, 0, z0], [x0 + 2, 0, z0 + 2], [x0, 0, z0 + 2]], float), np.array([[0, 1, 2], [0, 2, 3]])), np.eye(4), (110, 200, 90), spec=0.15)
    for x, z, s_ in ((-3, 6, 1.0), (4, 7, 1.3), (10, 6.5, 1.1), (16, 7.5, 1.2), (20, 5, 1.0), (2, -9, 1.1), (13, -10, 1.3)):
        sc.add(cyl(0.2 * s_, 1.5 * s_, 14), T(x, 1.5 * s_, z), (150, 96, 56), spec=0.4)          # toy trees: trunk + round canopy
        sc.add(sphere(1.0, 26, 16), T(x, 2.3 * s_, z) @ Sc(1.0 * s_, 1.1 * s_, 1.0 * s_), (60, 185, 80), spec=0.5)
        sc.add(sphere(1.0, 16, 10), T(x + 0.45 * s_, 2.9 * s_, z - 0.2) @ Sc(0.6 * s_, 0.6 * s_, 0.6 * s_), (80, 200, 95), spec=0.5)
    for x, z, h, w_, c in ((-10, 30, 7, 14, (150, 200, 240)), (6, 34, 9, 16, (130, 185, 235)), (24, 30, 8, 15, (160, 205, 245))):
        sc.add(sphere(1.0, 36, 20, top_only=True), T(x, 0, z) @ Sc(w_, h, w_ * 0.6), c, spec=0.2)          # rounded toy hills
    sc.add(box(1.8, 0.1, 0.5), T(6.0, 0.5, 0), (240, 80, 70), spec=0.6)                                    # glossy red bench
    for dx in (-0.75, 0.75): sc.add(box(0.1, 0.5, 0.45), T(6.0 + dx, 0.25, 0), (250, 250, 252), spec=0.6)
    sc.add(box(1.6, 0.1, 1.0), T(12.0, 1.0, 0), (255, 210, 60), spec=0.6)                                 # glossy yellow table
    for dx in (-0.65, 0.65):
        for dz in (-0.38, 0.38): sc.add(cyl(0.06, 1.0, 12), T(12.0 + dx, 1.0, dz), (250, 250, 252), spec=0.6)
    for x, y, z in ((-2, 9, 20), (8, 11, 24), (18, 10, 22)):
        for k in range(3): sc.add(sphere(1.2, 16, 10), T(x + k * 1.5, y, z) @ Sc(1.2, 0.6, 0.8), (255, 255, 255), spec=0.2)
    sc.add(sphere(2.0, 18, 12), T(16, 16, 40), (255, 222, 100), spec=0.0)
def donut(sc, pos, spin=0.0, tilt=0.0):
    M = T(*pos) @ Rx(tilt) @ Ry(spin)
    sc.add(torus(0.16, 0.075, 22, 10), M, (215, 150, 75)); sc.add(torus(0.16, 0.062, 22, 10), M @ T(0, 0.035, 0), (255, 140, 190))
    for k in range(6):
        a = k * 1.05; sc.add(box(0.05, 0.015, 0.015), M @ T(0.16 * math.cos(a), 0.09, 0.16 * math.sin(a)) @ Ry(a), [(90, 160, 240), (250, 220, 60), (255, 255, 255)][k % 3])
def bird(sc, pos, flap, heading=math.pi):
    M = T(*pos) @ Ry(heading)
    sc.add(sphere(0.18, 8, 5), M @ Sc(1.5, 1, 1), (80, 80, 100)); sc.add(sphere(0.12, 8, 5), M @ T(0.26, 0.1, 0), (80, 80, 100))
    sc.add(cone(0.05, 0.14, 6), M @ T(0.37, 0.09, 0) @ Rz(-math.pi / 2), (250, 180, 40))
    for sx in (-1, 1): sc.add(box(0.3, 0.03, 0.42), M @ T(-0.02, 0.06, sx * 0.25) @ Rx(sx * 0.7 * math.sin(flap)), (64, 64, 84))
SKY = Image.new("RGB", (OW * 2, OH * 2)); _a = np.zeros((OH * 2, OW * 2, 3), np.float32); _t = np.linspace(0, 1, OH * 2)[:, None]
_a[:] = (np.array([120, 190, 255]) * (1 - _t) + np.array([255, 236, 214]) * _t)[:, None, :]; SKY = Image.fromarray(_a.astype(np.uint8))
DONUT = (12.0, 1.13, 0.0)
# ---------- story ----------
def shot(t):
    global DET
    DET = 2.4 if 1.5 <= t < 3.3 else 1.0
    sc = Scene(); world(sc)
    dn = list(DONUT); dspin = t * 0.8; dtilt = 0.0; show_donut = True; overlay = None
    def sam(**k): character(sc, SAMC, **k)
    def mx(**k): character(sc, MAXC, curly=True, **k)
    if t < 1.5:                                                   # 1 crane/dolly over their heads to the donut
        k = ease(t / 1.5)
        sam(root=(0, 0, 0), yaw=-math.pi / 2 + 0.3, la=(0, 0.1), ra=(0, 0.1)); mx(root=(1.2, 0, 0.6), yaw=-math.pi / 2 + 0.2, mouth="smile")
        cam = look(lerpv((-3, 5, -6), (10.6, 1.6, -1.8), k), lerpv((4, 1, 0), DONUT, k), lerp(0, -0.06, k)); fov = lerp(60, 40, k); overlay = "title"
    elif t < 2.4:                                                 # 2 whip to Sam's shocked face
        lt = t - 1.5; up = eout(lt / 0.3)
        sam(root=(0, 0, 0), yaw=-math.pi / 2 + 0.12, mouth="open", la=(0.3 * up, 1.6 * up), ra=(0.3 * up, 1.6 * up), le=1.6 * up, re=1.6 * up)
        mx(root=(1.2, 0, 0.6), yaw=-math.pi / 2 + 0.2)
        cam = look((1.6, 1.75, -0.2), (0, 1.65, 0), 0.05 * math.sin(lt * 20) * (lt < 0.4)); fov = lerp(45, 30, eout((lt - 0.12) / 0.25))
    elif t < 3.3:                                                 # 3 whip to Max
        lt = t - 2.4; up = eout(lt / 0.3)
        sam(root=(0, 0, 0), yaw=-math.pi / 2, mouth="open", la=(0.3, 1.6), ra=(0.3, 1.6), le=1.6, re=1.6)
        mx(root=(1.2, 0, 0.6), yaw=-math.pi / 2 + 0.64 * up, mouth="open", look=0.3 * up, la=(0.5 * up, 0.6 * up), le=1.6 * up)
        cam = look((2.8, 1.75, -0.6), (1.2, 1.65, 0.6), -0.05 * math.sin(lt * 20) * (lt < 0.4)); fov = lerp(45, 30, eout((lt - 0.12) / 0.25))
    elif t < 6.0:                                                 # 4 the race: tracking + orbit around the jump
        lt = t - 3.3; k = lt / 2.7; pr = ease(k) * 0.5 + k * 0.5
        sx_ = lerp(0, 10.6, pr); mx_ = lerp(1.2, 10.2, pr)
        jump = math.sin(math.pi * (sx_ - 5.2) / 1.6) if 5.2 < sx_ < 6.8 else 0
        slide = 5.1 < mx_ < 6.9
        sam(root=(sx_, 1.1 * jump + 0.05 * abs(math.sin(lt * 20)), 0), yaw=-math.pi / 2, **(dict(la=(-2.6, 0.3), ra=(-2.6, 0.3), ll=0.9, rl=-0.3, lk=1.0, rk=0.4, lean=-0.3) if jump > 0 else run_pose(lt)), mouth="open" if jump else "smile")
        if slide: mx(root=(mx_, 0.25, 0.6), yaw=-math.pi / 2, pitch=-1.35, la=(-2.8, 0.2), ra=(-2.8, 0.2), mouth="open")
        else: mx(root=(mx_, 0.05 * abs(math.sin(lt * 20 + 1)), 0.6), yaw=-math.pi / 2, **run_pose(lt + 0.1))
        cx = (sx_ + mx_) / 2; orbit = 0.9 * ease((lt - 1.1) / 0.8) * (1 - ease((lt - 2.1) / 0.6))
        sh_ = 0.04 * math.sin(lt * 37)
        cam = look((cx + 2.5 * math.sin(orbit) + sh_, 1.4 + 0.6 * max(0, jump), -4.2 * math.cos(orbit) - 0.5), (cx + 0.8, 1.0 + 0.5 * max(0, jump), 0.3), 0.04 * math.sin(lt * 3)); fov = 50
    elif t < 7.5:                                                 # 5 slow-motion dive: low angle, camera orbits + rolls
        lt = t - 6.0; k = ease(lt / 1.5)
        sx_ = lerp(10.6, 11.2, k); mx_ = lerp(10.2, 10.9, k)
        sam(root=(sx_, 0.9 + 0.2 * math.sin(math.pi * k), 0), yaw=-math.pi / 2, pitch=-1.35, la=(-2.9, 0.15), ra=(-2.9, 0.15), le=0, re=0, ll=0.2, rl=-0.3, mouth="open")
        mx(root=(mx_, 0.75 + 0.2 * math.sin(math.pi * k), 0.6), yaw=-math.pi / 2, pitch=-1.3, la=(-2.9, 0.15), ra=(-2.9, 0.15), ll=-0.2, rl=0.3, mouth="open")
        a = lerp(-0.6, 0.9, k)
        cam = look((11.0 + 3.0 * math.sin(a), 0.5, -3.0 * math.cos(a)), (11.2, 1.0, 0.3), lerp(0, 0.16, k)); fov = 46
    elif t < 8.5:                                                 # 6 crash, donut flips up, camera tilts, bird snatches it
        lt = t - 7.5
        sam(root=(11.0, 0.2, -0.5), yaw=-math.pi / 2, pitch=-1.55, la=(-2.9, 0.2), ra=(-2.9, 0.2), mouth="open")
        mx(root=(10.7, 0.2, 0.9), yaw=-math.pi / 2, pitch=-1.55, la=(-2.9, 0.2), ra=(-2.9, 0.2), mouth="open")
        up = math.sin(math.pi * min(1, lt / 0.9)); dn = [12.0 + 0.4 * lt, 1.13 + 2.6 * up, 0.0]; dtilt = lt * 9
        if lt > 0.55:
            if lt < 0.75: b = lerpv((17, dn[1] + 1.5, 0), (dn[0] + 0.1, dn[1] + 0.3, 0), eout((lt - 0.55) / 0.2))
            else: b = [dn[0] + 0.1 - (lt - 0.75) * 7, dn[1] + 0.3 + (lt - 0.75) * 4, 0]; show_donut = False
            bird(sc, b, lt * 30)
            if lt > 0.75: donut(sc, (b[0], b[1] - 0.3, b[2]), dspin, 0.4)
        tgt_y = lerp(1.2, max(1.2, dn[1]), ease(lt / 0.35))
        cam = look((12.0, 0.8, -5.0), (12.0, tgt_y, 0), lerp(0.16, 0, ease(lt / 0.5))); fov = 48
    else:                                                         # 7 crane up and away: top-down reveal
        lt = t - 8.5; k = ease(lt / 1.5)
        sam(root=(11.0, 0.2, -0.5), yaw=-math.pi / 2, pitch=-1.55, la=(-2.9, 0.2), ra=(-2.9, 0.2), mouth="open", look=-0.3)
        mx(root=(10.7, 0.2, 0.9), yaw=-math.pi / 2, pitch=-1.55, la=(-2.9, 0.2), ra=(-2.9, 0.2), mouth="open", look=0.3)
        b = [12.1 - 1.75 * 7 * 0 - (0.75 + lt) * 2.5, 3.0 + lt * 2.2, 0]; bird(sc, b, lt * 30 + 20); donut(sc, (b[0], b[1] - 0.3, b[2]), dspin, 0.4)
        show_donut = False
        cam = look(lerpv((12.5, 2.2, -4.5), (11.0, 9.0, -3.0), k), lerpv((11.2, 0.8, 0.2), (11.0, 0.0, 0.2), k), lerp(0, -0.1, k)); fov = lerp(48, 56, k); overlay = "end"
    if show_donut: donut(sc, dn, dspin, dtilt)
    img = render(sc, cam, (OW, OH), fov, SKY, amb=0.5, shin=45, rim=0.3)
    out = img.resize((OW, OH), Image.LANCZOS); d = ImageDraw.Draw(out)
    if overlay == "title" and t < 1.3:
        f = ImageFont.truetype(FB, 64); w = d.textlength("THE LAST DONUT", font=f); d.text(((OW - w) / 2, 140), "THE LAST DONUT", font=f, fill=(255, 255, 255), stroke_width=6, stroke_fill=(30, 26, 28))
    if overlay == "end" and t > 9.0:
        f = ImageFont.truetype(FB, 72); w = d.textlength("NOOO!", font=f); d.text(((OW - w) / 2, 1020), "NOOO!", font=f, fill=(255, 200, 40), stroke_width=6, stroke_fill=(30, 26, 28))
    return out
WHIPS = [(1.5, 0.16), (2.4, 0.16)]
def frame(t):
    for c, w in WHIPS:
        if c - w / 2 <= t < c + w / 2:
            subs = [shot(min(DUR - 0.01, max(0, t + (k - 2) / 150))) for k in range(5)]
            a = sum(np.asarray(s_, np.float32) for s_ in subs) / 5; a = sum(np.roll(a, int(18 * j), axis=1) for j in range(5)) / 5
            return Image.fromarray(a.astype(np.uint8))
    return shot(t)
if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "check":
        ts = [float(a) for a in sys.argv[2:]]; t0 = time.time(); ims = [frame(x).resize((180, 320)) for x in ts]
        sh = Image.new("RGB", (180 * len(ims), 320))
        for i, im_ in enumerate(ims): sh.paste(im_, (180 * i, 0))
        sh.save("d3chk.png"); print("sec/frame", round((time.time() - t0) / len(ts), 2)); sys.exit()
    os.makedirs("framesD3", exist_ok=True); t0 = time.time(); done = 0
    for i in range(int(DUR * FPS)):
        fn = f"framesD3/{i:04d}.jpg"
        if os.path.exists(fn): continue
        if time.time() - t0 > 235: break
        frame(i / FPS).save(fn, quality=92); done += 1
    print("rendered", done, "total", len(os.listdir("framesD3")), "of", int(DUR * FPS))
