"""Image scans on EVERY rendered frame (540x960 PS1 frames): black/empty frames, near-uniform (blank) frames,
random colour flashes (mean colour jump between consecutive frames of the same shot that springs back next frame),
plus the teeth check on the evil-grin texture (all changed texels inside the mouth/eye zones, none on lips/chin edges).
usage: python3 scan_frames.py X_DIR OUT_JSON"""
import sys, os, json, numpy as np
from PIL import Image
X, OUT = sys.argv[1], sys.argv[2]
SH = {1: (1, 78), 2: (79, 101), 3: (102, 159), 4: (160, 186), 5: (187, 227), 6: (228, 267)}
rep = {'black': [], 'blank': [], 'flash': [], 'missing': [], 'checked': 0}
for s, (a, b) in SH.items():
    prev = None; means = []
    for f in range(a, b + 1):
        p = '%s/shot%d/frames/%04d.png' % (X, s, f)
        if not os.path.exists(p): rep['missing'].append(f); means.append(None); continue
        im = np.asarray(Image.open(p).convert('RGB')).astype(np.float32); rep['checked'] += 1
        mu = im.mean((0, 1)); sd = im.std()
        if im.mean() < 12: rep['black'].append(f)
        if sd < 6: rep['blank'].append(f)
        means.append(mu)
    for i in range(1, len(means) - 1):
        m0, m1, m2 = means[i - 1], means[i], means[i + 1]
        if m0 is None or m1 is None or m2 is None: continue
        if np.abs(m1 - m0).max() > 40 and np.abs(m1 - m2).max() > 40 and np.abs(m2 - m0).max() < 20: rep['flash'].append(a + i)
# teeth: evil grin vs neutral texel differences must stay in the eye/brow and mouth zones of the face texture
P = '/home/user/My-videos/assets/characters/psx/psx_male_02/faces/'
n = np.asarray(Image.open(P + 'face_neutral.png').convert('RGB')).astype(int); g = np.asarray(Image.open(P + 'face_evil_grin.png').convert('RGB')).astype(int)
d = np.abs(g - n).sum(2) > 24; yy, xx = np.mgrid[0:d.shape[0], 0:d.shape[1]]
zone = ((((xx - 23) / 22.0) ** 2 + ((yy - 75) / 13.0) ** 2) <= 1) | ((((xx - 0) / 37.0) ** 2 + ((yy - 118) / 14.0) ** 2) <= 1)
teeth = (g.min(2) > 215) & d & (yy > 100)        # white tooth texels (below the eyes; pink skin highlights excluded)
# a tooth texel is "in the mouth" when the dark mouth interior (or the gum line) is within 6 texels of it;
# teeth drawn on the lips/chin/cheek would have skin all around them
inner = d & (g.mean(2) < 110) & (g[..., 0] > g[..., 2])
from scipy.ndimage import binary_dilation
mouth_core = binary_dilation(inner, iterations=6)
rep['teeth'] = {'changed_texels': int(d.sum()), 'outside_zones': int((d & ~zone).sum()), 'tooth_texels': int(teeth.sum()),
                'tooth_texels_outside_mouth': int((teeth & ~mouth_core).sum())}
json.dump(rep, open(OUT, 'w'), indent=1); print(json.dumps(rep))
