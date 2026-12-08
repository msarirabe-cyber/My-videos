"""PS1-style subtitles, owner pick B (12-08): yellow Unifont pixel text with a hard 1px black drop shadow, no box.
Drawn on a 270x480 grid without antialiasing, then nearest x2 onto the 540x960 frames (same pixel grid as the PS1 render).
Times = Whisper word times (brick_words.json) on the 24 fps source frames; SPEED in assemble.sh then speeds subs and picture together.
usage: python3 burn_subs_ps1.py SRC_DIR DST_DIR"""
import json, os, sys
from PIL import Image, ImageDraw, ImageFont
H = os.path.dirname(os.path.abspath(__file__)); V = os.path.join(H, '..')
SRC, DST = sys.argv[1], sys.argv[2]; os.makedirs(DST, exist_ok=True)
font = ImageFont.truetype('/usr/share/fonts/opentype/unifont/unifont.otf', 16)
words = []
for w in json.load(open(os.path.join(V, 'brick_words.json'))):
    t = w['w'].strip()
    if t.startswith('-') and words: words[-1]['w'] += t; words[-1]['e'] = w['e']; continue
    words.append(dict(w=t, s=w['s'], e=w['e']))
groups, cur = [], []
for w in words:
    cur.append(w)
    if w['w'][-1] in '.,!?' or len(cur) == 3: groups.append(cur); cur = []
if cur: groups.append(cur)
subs = []
for i, g in enumerate(groups):
    st = g[0]['s']; en = g[-1]['e'] + 0.25
    if i + 1 < len(groups): en = min(en, groups[i + 1][0]['s'] - 0.02)
    en = max(en, st + 0.35)
    subs.append((st, en, ' '.join(w['w'] for w in g).rstrip(',').replace('1.', '1').replace('2.', '2')))
cache = {}
def layer(t):
    if t not in cache:
        L = Image.new('RGBA', (270, 480), (0, 0, 0, 0)); d = ImageDraw.Draw(L); d.fontmode = '1'
        x = (270 - font.getlength(t)) // 2; y = 370
        d.text((x + 1, y + 1), t, font=font, fill=(0, 0, 0, 255)); d.text((x, y), t, font=font, fill=(255, 230, 60, 255))
        cache[t] = L.resize((540, 960), Image.NEAREST)
    return cache[t]
n = 0
for fn in sorted(os.listdir(SRC)):
    if not fn.endswith('.png'): continue
    f = int(fn[2:6]); t = (f - 1) / 24
    im = Image.open(os.path.join(SRC, fn)).convert('RGBA')
    for st, en, txt in subs:
        if st <= t < en: im = Image.alpha_composite(im, layer(txt)); n += 1
    im.convert('RGB').save(os.path.join(DST, fn))
print('frames with subs:', n)
