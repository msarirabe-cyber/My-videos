import numpy as np
from PIL import Image, ImageFilter
R = '/home/user/My-videos/bokito_video/textures/'
src = np.asarray(Image.open('/home/user/My-videos/assets/characters/teen_boy/textures/AvatarHeadMale_Color_1K.jpg').convert('RGB')).astype(float)
lum = src @ np.array([0.299, 0.587, 0.114])
H, W = lum.shape
yy, xx = np.mgrid[0:H, 0:W]
region = (yy > 245) & (yy < 315) & (xx > 355) & (xx < 675)
skin = np.median(lum[region])
m = np.clip((skin - lum) / 70.0, 0, 1) * region
# keep only the brow itself: per column, the dark run around the darkest point high up (y 250-302); the eyelid
# crease shading below it (a second dark band) is cut off, else it slides down over the lids when he blinks
sm = np.asarray(Image.fromarray(lum.astype(np.uint8)).filter(ImageFilter.GaussianBlur(2.0))).astype(float)
keep = np.zeros_like(m)
ys = {}
for x in range(356, 675):
    col = sm[:, x]; core = 250 + int(np.argmin(col[250:303]))
    if col[core] > skin - 25: continue
    thr = skin - 0.35 * (skin - col[core])
    y0 = core
    while y0 > 246 and col[y0 - 1] < thr: y0 -= 1
    y1 = core
    while y1 < min(314, core + 9) and col[y1 + 1] < thr and col[y1 + 1] <= col[y1] + 6: y1 += 1
    ys[x] = (y0, y1)
xs = sorted(ys)
for x in xs:                                   # smooth edges along the brow: no lumps or drips
    nb = [ys[k] for k in range(x - 9, x + 10) if k in ys]
    y0 = int(np.median([v[0] for v in nb])); y1 = int(np.median([v[1] for v in nb]))
    keep[max(246, y0 - 3):min(315, y1 + 2), x] = 1
keep = np.asarray(Image.fromarray((keep * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.5))).astype(float) / 255
m = m * keep
m = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.0)))
Image.fromarray(m).save(R + 'teen_brow_mask.png')
print('skin', skin, 'mask mean in region', m[region].mean())
Image.fromarray(m).crop((300, 220, 730, 420)).resize((860, 400)).save('/tmp/bk/browprev.jpg')
