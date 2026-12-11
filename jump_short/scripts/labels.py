#!/usr/bin/env python3
"""weight labels on the seesaw ends (owner request: "write weight on scale" - the one allowed text besides subtitles).
Anchored to the projected plank ends (outputs/label_anchors.json, made by shots_j.py with ANCHORS=...), so they follow the
plank as it tilts and the camera as it moves. Bold white, black outline (subtitle font). Pop in with a small overshoot.
usage: labels.py IN_DIR OUT_DIR LAST   (files f_0001.png ...; frames without a label are linked through)"""
import os, sys, json
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); FPS = 24
SANS = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
A = {int(k): v for k, v in json.load(open(os.path.join(HERE, '..', 'outputs', 'label_anchors.json'))).items()}
def fr(t): return int(round(t * FPS)) + 1
WORDS = json.load(open(os.path.join(HERE, '..', 'jump_words.json')))
def tw(word): return [w for w in WORDS if w[2].strip('.,?!').lower() == word][0][0]
LAB = {'people': (fr(tw('500')), ['500 BILLION KG']),
       'earth': (fr(tw('weighs')) + 2, ['6 TRILLION', 'TRILLION KG'])}
def pop(n):            # 0 -> 1.15 -> 1 over 6 frames
    if n < 0: return 0.0
    return [0.35, 0.75, 1.08, 1.15, 1.06, 1.0][n] if n < 6 else 1.0
def draw(img, f):
    a = A.get(f)
    if not a: return img
    W, H = img.size; k = W / 540
    lo = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lo)
    for key, (f0, lines) in LAB.items():
        s = pop(f - f0); x, y, z = a[key]
        if s <= 0 or z <= 0: continue
        vis = max(0.0, min(1.0, 1 - max(-x, x - 1, 0) / 0.08))          # anchor off screen (other end in a close-up) -> hidden
        if vis <= 0: continue
        F = ImageFont.truetype(SANS, max(8, int(30 * k * s))); lh = int(34 * k * s)
        wmax = max(d.textlength(t, font=F) for t in lines); hh = lh * len(lines)
        cx = min(max(x * W, wmax / 2 + 10 * k), W - wmax / 2 - 10 * k)
        top = min(max(y * H - hh - 6 * k, 40 * k), 680 * k - hh)          # above the anchor, never over the subtitles
        for i, t in enumerate(lines):
            w = d.textlength(t, font=F)
            d.text((cx - w / 2, top + i * lh), t, font=F, fill=(255, 255, 255, int(255 * vis)), stroke_width=max(2, int(3 * k * s)), stroke_fill=(0, 0, 0, int(255 * vis)))
    if a['w'] < 1:
        al = lo.getchannel('A').point(lambda v: int(v * a['w'])); lo.putalpha(al)
    return Image.alpha_composite(img.convert('RGBA'), lo).convert('RGB')
if __name__ == '__main__':
    IN, OUT, LAST = sys.argv[1], sys.argv[2], int(sys.argv[3]); os.makedirs(OUT, exist_ok=True)
    for f in range(1, LAST + 1):
        src = f'{IN}/f_{f:04d}.png'; dst = f'{OUT}/f_{f:04d}.png'
        if os.path.lexists(dst): os.remove(dst)
        if f in A: draw(Image.open(src), f).save(dst)
        else: os.symlink(os.path.realpath(src), dst)
