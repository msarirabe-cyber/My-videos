"""Outfit variants for iq30 scene 5 (hospital), 2026-12-02. Same method as extras_variants.py: recolour ONLY
clothes on all 10 approved face textures, so expressions keep working. Run: python3 scene5_variants.py"""
import os, numpy as np
from PIL import Image
from extras_variants import recolor_box, D

SCRUB_G = (62, 122, 100); SCRUB_GD = (50, 100, 82); CEIL = (112, 158, 196); CEIL_D = (92, 136, 176)
WHITE = (228, 228, 222); TROUSER = (58, 60, 68)
VARIANTS = {
    ('psx_high_school', 'scrubs'): [('box', (0, 0, 170, 250), SCRUB_G), ('box', (170, 0, 255, 250), SCRUB_G), ('box', (385, 0, 512, 250), SCRUB_GD), ('box', (255, 255, 385, 512), SCRUB_G)],
    ('psx_male_02', 'nurse'):  [('box', (300, 185, 512, 512), CEIL), ('box', (175, 275, 265, 505), CEIL), ('box', (0, 180, 175, 505), CEIL_D)],
    ('psx_male_02', 'gown'):   [('box', (300, 185, 512, 512), (170, 196, 206)), ('box', (175, 275, 265, 505), (170, 196, 206)), ('box', (0, 180, 175, 505), (150, 176, 188))],
    ('psx_high_school', 'doctor'): [('box', (0, 0, 170, 250), WHITE), ('box', (170, 0, 255, 250), WHITE), ('box', (385, 0, 512, 250), TROUSER)],
}
# psx_man (1024 atlas, dark clothes, messy layout): hospital gown = every clothes pixel (neutral dark or blue)
# outside the head/hand pieces -> pale gown blue, with the contrast squeezed so black folds become soft shading.
HEAD_BOXES = [(0, 170, 140, 420), (300, 240, 430, 380), (410, 180, 520, 320), (560, 170, 760, 330), (760, 200, 830, 320),
              (0, 170, 80, 260)]
SKIN_KEEP = True
def gown(rgb, target=(170, 196, 206)):
    a = rgb.astype(np.float32) / 255; mx, mn = a.max(2), a.min(2); sat = (mx - mn) / np.maximum(mx, 1e-4)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]; d = np.maximum(mx - mn, 1e-4)
    h = np.where(mx == r, (g - b) / d % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
    skin = (h > 5) & (h < 45) & (sat > 0.25) & (mx > 0.35)
    bg = (mx < 0.03)
    clothes = ~skin & ~bg
    from PIL import ImageFilter
    mk = Image.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'psx_man_headhand_uvmask.png')).filter(ImageFilter.MaxFilter(5))
    keep = np.array(mk) > 127
    hl_skin = (h < 60) & (sat < 0.45) & (mx > 0.4) & ~(sat < 0.08)
    m = clothes & ~keep
    lum = a.mean(2); ref = lum[m].mean()
    shade = np.clip(0.78 + 0.45 * (lum - ref) / max(lum[m].std(), 1e-3) * 0.25, 0.6, 1.05)
    new = np.clip(shade[..., None] * np.array(target, np.float32), 0, 255)
    out = rgb.copy(); out[m] = new[m].astype(np.uint8); return out

def make(char, var):
    src = D + char + '/faces/'; dst = D + char + '/faces_' + var + '/'; os.makedirs(dst, exist_ok=True)
    for f in sorted(os.listdir(src)):
        if not f.startswith('face_'): continue
        im = Image.open(src + f); mode = im.mode
        a = np.array(im.convert('RGBA')); rgb = a[..., :3].copy()
        if var == 'gown' and char == 'psx_man': rgb = gown(rgb)
        else:
            for kind, p, t in VARIANTS[(char, var)]: recolor_box(rgb, p, t)
        a[..., :3] = rgb
        Image.fromarray(a if mode == 'RGBA' else a[..., :3]).save(dst + f)

if __name__ == '__main__':
    for c, v in list(VARIANTS) + [('psx_man', 'gown')]: make(c, v); print('ok', c, v)
