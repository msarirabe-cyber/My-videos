"""Composite rendered frames + word-timed captions + opening "IDIOT" pop-up, then mux voice+sfx.
python3 comp.py <frames_dir> <out.mp4> <first> <last> [scale_w scale_h]"""
import sys, os, json, subprocess, math
from PIL import Image, ImageDraw, ImageFont
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = os.path.join(R, 'build')
FR, OUT, F0, F1 = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
FPS = 30
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
words = json.load(open(os.path.join(R, 'words.json')))

# ---- captions: 2-3 words at a time, word-timed (Whisper)
groups, cur = [], []
for i, w in enumerate(words):
    cur.append(w)
    nxt = words[i + 1] if i + 1 < len(words) else None
    brk = (len(cur) == 3 or w['w'][-1] in '.,!?' or nxt is None or nxt['s'] - w['e'] > 0.3
           or (len(cur) == 2 and nxt and nxt['w'][-1] in '.,!?' and False))
    if brk: groups.append(cur); cur = []
caps = []
for k, g in enumerate(groups):
    t0 = g[0]['s']; t1 = groups[k + 1][0]['s'] if k + 1 < len(groups) else g[-1]['e'] + 0.4
    t1 = min(t1, g[-1]['e'] + 0.45)
    caps.append((t0, t1, ' '.join(x['w'].strip('.,!?') for x in g).upper()))
json.dump(caps, open(os.path.join(B, 'captions.json'), 'w'), indent=0)

head = {f: (x, y) for f, x, y in json.load(open(os.path.join(B, 'room_head_screen.json')))}


def text(draw, xy, s, size, anchor='mm'):
    f = ImageFont.truetype(FONT, size)
    draw.text(xy, s, font=f, fill='white', anchor=anchor, stroke_width=max(3, size // 9), stroke_fill='black')


def arrow(draw, p0, p1, w):
    ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0]); hl = w * 3.2
    base = (p1[0] - hl * math.cos(ang), p1[1] - hl * math.sin(ang))
    tri = [p1, (base[0] + hl * 0.6 * math.sin(ang), base[1] - hl * 0.6 * math.cos(ang)),
           (base[0] - hl * 0.6 * math.sin(ang), base[1] + hl * 0.6 * math.cos(ang))]
    for col, ww, grow in (('black', w + 8, 4), ('white', w, 0)):
        draw.line([p0, base], fill=col, width=ww)
        if grow:
            cx, cy = sum(p[0] for p in tri) / 3, sum(p[1] for p in tri) / 3
            draw.polygon([(cx + (x - cx) * 1.25, cy + (y - cy) * 1.25) for x, y in tri], fill=col)
        else:
            draw.polygon(tri, fill=col)


tmp = os.path.join(B, 'comp_' + os.path.basename(OUT).split('.')[0]); os.makedirs(tmp, exist_ok=True)
for f in range(F0, F1 + 1):
    im = Image.open(os.path.join(FR, f'{f:04d}.png')).convert('RGB'); W, H = im.size
    d = ImageDraw.Draw(im); t = (f - 1) / FPS
    for t0, t1, s in caps:
        if t0 <= t < t1:
            size = int(W * 0.085)
            while ImageFont.truetype(FONT, size).getlength(s) > W * 0.86: size -= 2
            text(d, (W / 2, H * 0.70), s, size)
    # opening pop-up (idiot videos only): "IDIOT" + arrow at him, 0.1 - 1.2 s
    if 0.1 <= t < 1.2 and f in head:
        hx, hy = head[f][0] * W, (1 - head[f][1]) * H
        pop = min(1.0, (t - 0.1) / 0.12); pop = 1 + 0.25 * math.sin(pop * math.pi) if pop < 1 else 1.0
        size = int(W * 0.17 * pop * min(1, (t - 0.1) / 0.06 + 0.3))
        tx, ty = W * 0.5, H * 0.12
        text(d, (tx, ty), 'IDIOT', size)
        tip = (hx, max(hy - H * 0.06, ty + size * 0.9))
        arrow(d, (tx, ty + size * 0.62), tip, max(6, int(W * 0.018)))
    if len(sys.argv) > 6: im = im.resize((int(sys.argv[5]), int(sys.argv[6])), Image.LANCZOS)
    im.save(os.path.join(tmp, f'{f:04d}.png'))
dur = (F1 - F0 + 1) / FPS
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-start_number', str(F0), '-i', os.path.join(tmp, '%04d.png'),
                '-ss', str((F0 - 1) / FPS), '-i', os.path.join(B, 'voice.wav'), '-ss', str((F0 - 1) / FPS), '-i', os.path.join(B, 'sfx.wav'),
                '-filter_complex', '[1:a][2:a]amix=inputs=2:normalize=0[a]', '-map', '0:v', '-map', '[a]', '-t', str(dur),
                '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18', '-c:a', 'aac', '-b:a', '192k', OUT], check=True)
print('wrote', OUT)
