"""Outfit variants of the PSX characters for extras (iq30 scenes 3-4, 2026-12-02).
Each variant recolours ONLY clothes (box regions or a hue mask) on all 10 approved face textures, so the
face expressions keep working: <char>/faces_<variant>/face_*.png. Faces/skin/hair are untouched.
Run: python3 extras_variants.py"""
import os, numpy as np, colorsys
from PIL import Image
D = os.path.dirname(os.path.abspath(__file__)) + '/../'

def recolor_box(a, box, target):
    x0, y0, x1, y1 = box; r = a[y0:y1, x0:x1].astype(np.float32)
    lum = r.mean(2, keepdims=True); bg = (r.min(2) > 235)[..., None]     # keep the white atlas background
    ref = lum[~bg[..., 0]].mean() if (~bg).any() else 128
    new = np.clip(lum / max(1, ref) * np.array(target, np.float32), 0, 255)
    a[y0:y1, x0:x1] = np.where(bg, r, new).astype(np.uint8)

def recolor_hue(a, hue_rng, target, sat_min=0.15, box=None):
    """recolour pixels whose hue (deg) is in hue_rng (e.g. the blue jeans), luminance kept."""
    x0, y0, x1, y1 = box or (0, 0, a.shape[1], a.shape[0]); r = a[y0:y1, x0:x1].astype(np.float32) / 255
    mx, mn = r.max(2), r.min(2); sat = (mx - mn) / np.maximum(mx, 1e-4)
    rr, gg, bb = r[..., 0], r[..., 1], r[..., 2]; d = np.maximum(mx - mn, 1e-4)
    h = np.where(mx == rr, (gg - bb) / d % 6, np.where(mx == gg, (bb - rr) / d + 2, (rr - gg) / d + 4)) * 60
    m = (h >= hue_rng[0]) & (h <= hue_rng[1]) & (sat > sat_min)
    lum = r.mean(2); ref = lum[m].mean() if m.any() else 0.5
    new = np.clip(lum[..., None] / max(ref, 1e-3) * np.array(target, np.float32) / 255, 0, 1)
    r[m] = new[m]; a[y0:y1, x0:x1] = (r * 255).astype(np.uint8)

NAVY = (34, 40, 58); CHAR = (48, 48, 54); GREY = (98, 98, 104); MEDIC = (28, 62, 120); MEDIC_P = (26, 40, 78)
VARIANTS = {
    # psx_high_school (512 atlas): jacket body (0,0,170,250), sleeves (170,0,240,250), stripe (240,0,255,250),
    #                              jeans (385,0,512,250), white tee (255,255,385,512)
    ('psx_high_school', 'suit'):   [('box', (0, 0, 170, 250), NAVY), ('box', (170, 0, 255, 250), NAVY), ('box', (385, 0, 512, 250), CHAR)],
    ('psx_high_school', 'walker'): [('box', (0, 0, 170, 250), (215, 175, 40)), ('box', (240, 0, 255, 250), (215, 175, 40)), ('box', (385, 0, 512, 250), (165, 145, 100))],
    ('psx_high_school', 'medic'):  [('box', (0, 0, 170, 250), MEDIC), ('box', (170, 0, 255, 250), MEDIC), ('box', (385, 0, 512, 250), MEDIC_P)],
    ('psx_high_school', 'driver'): [('box', (0, 0, 170, 250), (60, 110, 120)), ('box', (240, 0, 255, 250), (60, 110, 120)), ('box', (385, 0, 512, 250), (40, 40, 44))],
    ('psx_high_school', 'thief'):  [('box', (0, 0, 170, 250), (38, 38, 40)), ('box', (170, 0, 240, 250), (95, 95, 98)), ('box', (240, 0, 255, 250), (38, 38, 40)), ('box', (385, 0, 512, 250), (32, 32, 34))],
    # psx_male_02 (512 atlas): jacket (300,185,512,512), tee (175,275,265,505), jeans (0,180,175,505)
    ('psx_male_02', 'suit'):     [('box', (300, 185, 512, 512), GREY), ('box', (0, 180, 175, 505), (80, 80, 86))],
    ('psx_male_02', 'walker'):   [('box', (300, 185, 512, 512), (45, 112, 62)), ('box', (175, 275, 265, 505), (210, 205, 190))],
    ('psx_male_02', 'medic'):    [('box', (300, 185, 512, 512), MEDIC), ('box', (0, 180, 175, 505), MEDIC_P)],
    ('psx_male_02', 'attacker'): [('box', (300, 185, 512, 512), (112, 40, 36)), ('box', (175, 275, 265, 505), (150, 150, 152)), ('box', (0, 180, 175, 505), (64, 58, 48))],
    ('psx_male_02', 'driver'):   [('box', (300, 185, 512, 512), (52, 78, 130)), ('box', (175, 275, 265, 505), (200, 60, 50))],
    # psx_man / Misha (1024 atlas, black background): blue jeans by hue
    # iq30 scenes 10-11: store cashier uniform (brick-red jacket, black trousers), casual extras
    ('psx_high_school', 'cashier'): [('box', (0, 0, 170, 250), (175, 52, 38)), ('box', (170, 0, 255, 250), (175, 52, 38)), ('box', (385, 0, 512, 250), (30, 30, 32))],
    ('psx_male_02', 'cashier'):     [('box', (300, 185, 512, 512), (175, 52, 38)), ('box', (0, 180, 175, 505), (30, 30, 32))],
    ('psx_high_school', 'purple'):  [('box', (0, 0, 170, 250), (98, 60, 130)), ('box', (240, 0, 255, 250), (98, 60, 130)), ('box', (385, 0, 512, 250), (120, 112, 100))],
    ('psx_male_02', 'mustard'):     [('box', (300, 185, 512, 512), (190, 150, 50)), ('box', (175, 275, 265, 505), (60, 70, 90)), ('box', (0, 180, 175, 505), (52, 46, 40))],
    ('psx_man', 'suit'):  [('hue', (190, 260), CHAR)],
    ('psx_man', 'driver'): [('hue', (190, 260), (72, 60, 46))],
}

def make(char, var):
    src = D + char + '/faces/'; dst = D + char + '/faces_' + var + '/'; os.makedirs(dst, exist_ok=True)
    for f in sorted(os.listdir(src)):
        if not f.startswith('face_'): continue
        im = Image.open(src + f); mode = im.mode
        a = np.array(im.convert('RGBA')); rgb = a[..., :3].copy()
        for kind, p, t in VARIANTS[(char, var)]:
            if kind == 'box': recolor_box(rgb, p, t)
            else: recolor_hue(rgb, p, t)
        a[..., :3] = rgb
        Image.fromarray(a if mode == 'RGBA' else a[..., :3]).save(dst + f)

if __name__ == '__main__':
    import sys
    only = sys.argv[1:]
    for c, v in VARIANTS:
        if only and v not in only: continue
        make(c, v); print('ok', c, v)
