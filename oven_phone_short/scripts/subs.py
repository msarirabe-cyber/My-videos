"""Burn word-timed captions (CLAUDE 7: white bold, black outline, 2-3 words, lower-middle) onto the final frames.
   python3 subs.py <frames_dir> <out_dir>   (1080x1920 output)"""
import sys, os, json
from PIL import Image, ImageDraw, ImageFont
VID = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
W = json.load(open(VID + '/whisper_words.json'))
# catch-up voice (owner): voice starts at 0.8333 s, its first 6.36 s play 1.1508x faster, then original timing
CUT, D0 = 6.36, 0.83333
def vt(t):
    return D0 + t * (CUT - D0) / CUT if t < CUT else t
W = [dict(w=w['w'], s=vt(w['s']), e=vt(w['e'])) for w in W]
groups, cur = [], []
for w in W:
    cur.append(w)
    if len(cur) == 3 or w['w'][-1] in '.,' or (len(cur) == 2 and len(cur[0]['w'] + cur[1]['w']) > 12):
        groups.append(cur); cur = []
if cur: groups.append(cur)
segs = []
for i, g in enumerate(groups):
    t0 = g[0]['s']; t1 = groups[i + 1][0]['s'] if i + 1 < len(groups) else g[-1]['e'] + 0.4
    segs.append((t0, min(t1, g[-1]['e'] + 0.6), ' '.join(x['w'].strip('.,') for x in g).upper()))
json.dump(segs, open(VID + '/build/captions.json', 'w'), indent=0)
F = ImageFont.truetype('/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf', 92)
n = len(os.listdir(src))
for f in range(1, n + 1):
    im = Image.open(f'{src}/f{f:04d}.png').convert('RGB').resize((1080, 1920), Image.LANCZOS)
    t = (f - 1) / 30
    txt = next((s for a, b, s in segs if a <= t < b), None)
    if txt:
        d = ImageDraw.Draw(im); tw = d.textlength(txt, font=F)
        if tw > 980:
            F2 = ImageFont.truetype('/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf', int(92 * 980 / tw)); tw = d.textlength(txt, font=F2)
        else:
            F2 = F
        d.text(((1080 - tw) / 2, 1250), txt, font=F2, fill=(255, 255, 255), stroke_width=9, stroke_fill=(0, 0, 0))
    im.save(f'{out}/f{f:04d}.png')
print('captions', len(segs))
