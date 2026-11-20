"""Overlay captions + pop-ups on rendered frames and mix the audio.
python3 compose.py <frames dir> <words.json> <sfx dir> <voice.mp3> <out.mp4> <seconds>
"""
import sys, os, json, subprocess, tempfile, math
from PIL import Image, ImageDraw, ImageFont

FR, WORDS, SFX, VOICE, OUT, DUR = sys.argv[1:7]
DUR = float(DUR); FPS = 30
BOLD = '/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf'
if not os.path.exists(BOLD):
    BOLD = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
words = json.load(open(WORDS))
GOLD = (255, 200, 40); WHITE = (255, 255, 255); YEL = (255, 225, 0)
KEY = {'rich', 'mansion', 'millions', 'cash', 'liquidity', 'money', 'worth', 'sell', 'months', 'paper', 'hand', 'pigeon'}

# captions: 2-3 words, break at punctuation
groups, cur = [], []
for w in words:
    cur.append(w)
    if len(cur) == 3 or w['w'][-1] in ',.?!' or (len(cur) == 2 and len(w['w']) > 7):
        groups.append(cur); cur = []
if cur:
    groups.append(cur)

# pop-ups: (start, end, text, color, arrow_to (x,y as fraction) or None)
POPS_OFF = [
    (0.32, 2.10, 'RICH DUDE', YEL, 'auto_rich'),
    (2.72, 3.80, '...NOT REALLY RICH?', WHITE, None),
    (5.94, 6.40, 'PIGEON - $10', YEL, None),
    (7.62, 8.32, 'MANSION? NO.', WHITE, None),
    (9.58, 10.50, 'WORTH MILLIONS', YEL, None),
    (12.34, 13.05, 'SELL IT', WHITE, None),
    (13.86, 14.60, 'MONTHS', YEL, None),
    (15.96, 16.70, 'LIQUIDITY', YEL, None),
    (17.12, 19.10, 'HOW FAST → CASH', YEL, None),
    (20.52, 21.55, 'WORTH MORE', YEL, None),
    (22.02, 23.05, 'MONEY ON PAPER', WHITE, None),
    (23.54, 26.20, 'MONEY IN YOUR HAND', YEL, None),
]
POPS = []           # owner: no text besides subtitles
DISCLAIMER = (0, 0, '')


def outline_text(d, xy, text, font, fill, stroke):
    d.text(xy, text, font=font, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0), anchor='mm')


def frame_overlay(im, t):
    W, H = im.size; d = ImageDraw.Draw(im)
    # caption
    for g in groups:
        if g[0]['s'] - 0.05 <= t < (g[-1]['e'] + 0.15):
            fs = max(9, int(W * 0.085)); font = ImageFont.truetype(BOLD, fs)
            parts = [(x['w'].upper(), GOLD if x['w'].strip(',.?!').lower() in KEY else WHITE) for x in g]
            total = sum(d.textlength(p + ' ', font=font) for p, _ in parts)
            while fs > 7 and total > W * 0.94:
                fs -= 1; font = ImageFont.truetype(BOLD, fs); total = sum(d.textlength(p + ' ', font=font) for p, _ in parts)
            x = W / 2 - total / 2; y = H * 0.72
            for p, c in parts:
                wlen = d.textlength(p, font=font)
                outline_text(d, (x + wlen / 2, y), p, font, c, max(1, fs // 7))
                x += d.textlength(p + ' ', font=font)
            break
    # pop-ups with a quick scale-in
    for s, e, txt, col, arrow in POPS:
        if s <= t < e:
            k = min(1.0, (t - s) / 0.15); sc = 0.6 + 0.4 * k + 0.08 * math.sin(min(1, k) * math.pi)
            fs = max(8, int(W * 0.10 * sc)); font = ImageFont.truetype(BOLD, fs)
            while fs > 7 and d.textlength(txt, font=font) > W * 0.92:
                fs -= 1; font = ImageFont.truetype(BOLD, fs)
            y = H * 0.16
            outline_text(d, (W / 2, y), txt, font, col, max(1, fs // 6))
            if arrow == 'auto_rich' and t > 1.3:     # arrow down toward the rich dude (center of frame)
                ax, ay0, ay1 = W * 0.5, y + fs * 0.8, H * 0.36
                d.line([(ax, ay0), (ax, ay1)], fill=YEL, width=max(2, W // 60))
                d.polygon([(ax - W * 0.04, ay1 - H * 0.02), (ax + W * 0.04, ay1 - H * 0.02), (ax, ay1 + H * 0.015)], fill=YEL)
    s, e, txt = DISCLAIMER
    if s <= t < e:
        font = ImageFont.truetype(BOLD, max(7, int(W * 0.032)))
        d.text((W * 0.97, H * 0.975), txt, font=font, fill=(255, 255, 255), stroke_width=max(1, W // 300),
               stroke_fill=(0, 0, 0), anchor='rd')
    return im


tmp = tempfile.mkdtemp()
n = int(round(DUR * FPS))
for i in range(n):
    # owner: video starts at SRC0 s and is slowed slightly so it ends with the voice (no re-render)
    SRC0 = float(os.environ.get('SRC0', 0)); SRC_LEN = float(os.environ.get('SRC_LEN', DUR))
    ts = SRC0 + (i / FPS) * (SRC_LEN - SRC0) / DUR
    src = os.path.join(FR, f'f{min(int(SRC_LEN * FPS), int(round(ts * FPS)) + 1):04d}.png')
    im = Image.open(src).convert('RGB')
    frame_overlay(im, i / FPS).save(os.path.join(tmp, f'o{i + 1:04d}.png'))

# audio: voice loudest, sfx under it, music bed low
SFX_AT = [('whoosh', 0.0, -4), ('record_scratch', 2.46, -6), ('door_bell', 4.8, -8), ('pigeon_coo', 5.9, -10),
          ('pigeon_coo', 8.0, -12), ('cha_ching', 8.85, -6), ('hammer', 10.9, -8), ('hammer', 11.3, -8), ('hammer', 11.7, -8),
          ('page_flip', 13.1, -10), ('page_flip', 13.35, -10), ('page_flip', 13.6, -10), ('page_flip', 13.85, -10),
          ('tick', 13.1, -14), ('tick', 13.6, -14), ('tick', 14.1, -14), ('splash', 15.9, -5), ('thunk', 19.9, -4),
          ('register_drawer', 23.3, -7), ('pigeon_coo', 24.0, -12)]
ins = ['-i', VOICE, '-i', os.path.join(SFX, 'music.wav')]
flt = ['[1:a]loudnorm=I=-12:TP=-1:LRA=7,volume=2.0[v]', '[2:a]volume=-27dB[m]']
labels = ['[v]', '[m]']
k = 3
for name, at, db in SFX_AT:
    if at >= DUR:
        continue
    ins += ['-i', os.path.join(SFX, name + '.wav')]
    flt.append(f'[{k}:a]volume={db - 12}dB,adelay={int(at * 1000)}|{int(at * 1000)}[s{k}]'); labels.append(f'[s{k}]'); k += 1
flt.append(''.join(labels) + f'amix=inputs={len(labels)}:normalize=0,atrim=0:{DUR},alimiter=limit=0.95[a]')
cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', os.path.join(tmp, 'o%04d.png')] + ins + \
      ['-filter_complex', ';'.join(flt), '-map', '0:v', '-map', '[a]', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '23',
       '-c:a', 'aac', '-b:a', '128k', '-t', str(DUR), OUT]
subprocess.run(cmd, check=True)
print('wrote', OUT)
