"""assemble frames -> video: dissolves between scenes, word-timed captions, the opening IDIOT pop-up,
voice + SFX mix (no music), voice-only and SFX-only WAV exports, 1080x1920 upscale.
usage: post.py <quality dir> <out.mp4> [first_frame last_frame] [--scale WxH]"""
import sys, os, json, math, subprocess, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
FR = ROOT + '/work/frames/' + sys.argv[1]; OUT = sys.argv[2]
F0, F1 = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (1, 801)
size = None
if '--scale' in sys.argv: size = tuple(int(v) for v in sys.argv[sys.argv.index('--scale') + 1].split('x'))
FPS = 30
# scene ranges and 5-frame dissolves
SCENES = [('A', 1, 143), ('B', 139, 379), ('C', 375, 480), ('D', 476, 801)]
def src(f):
    lst = [(n, a, b) for n, a, b in SCENES if a <= f <= b]
    if len(lst) == 1: return [(lst[0][0], 1.0)]
    (n1, a1, b1), (n2, a2, b2) = lst
    k = (f - a2 + 1) / (b1 - a2 + 2)
    return [(n1, 1 - k), (n2, k)]
# ---- captions: 2-3 words, break after punctuation
words = json.load(open(ROOT + '/words.json'))
groups = []; cur = []
for w in words:
    cur.append(w)
    if len(cur) == 3 or w['w'][-1] in ',.!?…' or (len(cur) == 2 and len(w['w']) > 7):
        groups.append(cur); cur = []
if cur: groups.append(cur)
caps = []
for i, g in enumerate(groups):
    t0 = g[0]['s']; t1 = groups[i + 1][0]['s'] if i + 1 < len(groups) else g[-1]['e'] + 0.4
    t1 = min(t1, g[-1]['e'] + 0.6)
    txt = ' '.join(x['w'] for x in g).replace('$100', 'a hundred dollars').upper().strip(',.…')
    caps.append((t0, t1, txt))
FONT = '/usr/share/fonts/opentype/inter/InterDisplay-Black.otf'
def draw_caption(im, txt, age):
    W, H = im.size; s = W / 720
    fs = int(62 * s); font = ImageFont.truetype(FONT, fs)
    d = ImageDraw.Draw(im)
    lines = [txt]
    if d.textlength(txt, font=font) > W * 0.86:
        ws = txt.split(); h = len(ws) // 2 + len(ws) % 2; lines = [' '.join(ws[:h]), ' '.join(ws[h:])]
    pop = 1.0 if age > 3 else 0.85 + 0.05 * age
    font = ImageFont.truetype(FONT, int(fs * pop))
    y = H * 0.68 - (len(lines) - 1) * fs * 0.55
    for ln in lines:
        tw = d.textlength(ln, font=font)
        d.text(((W - tw) / 2, y), ln, font=font, fill=(255, 255, 255), stroke_width=int(7 * s), stroke_fill=(0, 0, 0))
        y += fs * 1.1
def draw_idiot(im, f):
    if f > 26: return
    W, H = im.size; s = W / 720
    k = min(1, f / 5); pop = 0.6 + 0.55 * k - 0.15 * max(0, k - 0.8) / 0.2 if f <= 5 else 1.0
    alpha = 1.0 if f <= 20 else 1 - (f - 20) / 6
    layer = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    font = ImageFont.truetype(FONT, int(120 * s * pop))
    txt = 'IDIOT'; tw = d.textlength(txt, font=font)
    x, y = (W - tw) / 2 - 60 * s, H * 0.10
    d.text((x, y), txt, font=font, fill=(255, 225, 40, 255), stroke_width=int(9 * s), stroke_fill=(0, 0, 0, 255))
    # arrow from the word down to his face (frame centre in shot 1)
    ax0, ay0 = x + tw + 20 * s, y + 90 * s * pop; ax1, ay1 = W * 0.58, H * 0.40
    ang = math.atan2(ay1 - ay0, ax1 - ax0)
    def P(px, py): return (ax1 + px * math.cos(ang) - py * math.sin(ang), ay1 + px * math.sin(ang) + py * math.cos(ang))
    L = math.hypot(ax1 - ax0, ay1 - ay0) * min(1, f / 6)
    body = [P(-L, -9 * s), P(-38 * s, -9 * s), P(-38 * s, -26 * s), P(0, 0), P(-38 * s, 26 * s), P(-38 * s, 9 * s), P(-L, 9 * s)]
    d.polygon(body, fill=(255, 40, 40, 255), outline=(0, 0, 0, 255), width=int(5 * s))
    a = layer.split()[3].point(lambda v: int(v * alpha)); layer.putalpha(a)
    im.alpha_composite(layer)
tmp = OUT + '_frames'; os.makedirs(tmp, exist_ok=True)
for f in range(F0, F1 + 1):
    im = None
    for n, wgt in src(f):
        p = f'{FR}/{n}_{f:04d}.png'
        fr = Image.open(p).convert('RGB')
        im = fr if im is None else Image.blend(im, fr, wgt)
    if size: im = im.resize(size, Image.LANCZOS)
    im = im.convert('RGBA')
    t = (f - 1) / FPS
    draw_idiot(im, f)
    for t0, t1, txt in caps:
        if t0 <= t < t1: draw_caption(im, txt, (t - t0) * FPS); break
    im.convert('RGB').save(f'{tmp}/{f - F0:05d}.png')
# ---- audio
dur = (F1 - F0 + 1) / FPS; ss = (F0 - 1) / FPS
voice = ROOT + '/posted_voice.mp3'; sfx = ROOT + '/work/sfx.wav'
base = os.path.splitext(OUT)[0]
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', voice, '-af', f'apad=whole_dur=26.7', '-t', '26.7', '-ar', '48000', '-ac', '2', base + '_voice.wav'], check=True)
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', sfx, '-t', '26.7', '-ar', '48000', '-ac', '2', base + '_sfx.wav'], check=True)
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', base + '_voice.wav', '-i', base + '_sfx.wav', '-filter_complex',
                '[0:a]volume=1.0[v];[1:a]volume=0.55[s];[v][s]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.95[a]', '-map', '[a]', base + '_mix.wav'], check=True)
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', f'{tmp}/%05d.png', '-ss', f'{ss:.3f}', '-t', f'{dur:.3f}', '-i', base + '_mix.wav',
                '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest', OUT], check=True)
print('wrote', OUT)
