"""Overlay the opening "IDIOT" pop-up + arrow (the only text allowed besides captions) and encode the video.
Captions: white bold, black outline, 2-3 words at a time, word-timed from ../words.json (Whisper).
usage: python post.py <frames_dir> <out.mp4> [voice.mp3] [sfx.wav]"""
import sys, os, json, glob, math, subprocess
from PIL import Image, ImageDraw, ImageFont
d, out = sys.argv[1], sys.argv[2]; voice = sys.argv[3] if len(sys.argv) > 3 else None; sfx = sys.argv[4] if len(sys.argv) > 4 else None
FPS = 30; IDIOT = (12, 46)                     # pop-up frames: the word "idiot" is spoken 0.42-0.92 s (Whisper)
head = {}
for f in glob.glob(d + '/head_*.json'): head.update({int(k): v for k, v in json.load(open(f)).items()})
FONT = [p for p in ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf') if os.path.exists(p)][0]
os.makedirs(d + '/post', exist_ok=True)
def captions():
    W = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'words.json'))); ws = []
    for w in W:                                   # "16" ",000" -> "16,000"
        if ws and w['w'][0] in ',.' and len(w['w']) > 1: ws[-1] = dict(w=ws[-1]['w'] + w['w'], s=ws[-1]['s'], e=w['e'])
        else: ws.append(dict(w))
    groups, cur = [], []
    for i, w in enumerate(ws):
        cur.append(w); nxt = ws[i + 1] if i + 1 < len(ws) else None
        if (nxt is None or len(cur) == 3 or w['w'][-1] in '.,!?' or nxt['s'] - w['e'] > .35
                or (len(cur) == 2 and sum(len(x['w']) for x in cur) + len(nxt['w']) > 16)):
            groups.append(cur); cur = []
    out = []
    for i, g in enumerate(groups):
        end = min(groups[i + 1][0]['s'], g[-1]['e'] + .4) if i + 1 < len(groups) else g[-1]['e'] + .4
        out.append((g[0]['s'], end, ' '.join(x['w'] for x in g).strip(',.').upper()))
    return out
CAPS = captions()
def ease_out_back(t): c = 1.9; t = min(max(t, 0), 1); return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2
DISSOLVE = (1294, 1504)                    # time jumps: 4-frame dissolve across these scene joins (first frame of the new scene)
UP = tuple(int(v) for v in os.environ['UPSCALE'].split('x')) if os.environ.get('UPSCALE') else None   # e.g. 1080x1920: upscale before text so captions stay crisp
def src(f):
    im = Image.open(f'{d}/f{f:04d}.png').convert('RGB')
    return im.resize(UP, Image.LANCZOS) if UP and im.size != UP else im
for p in sorted(glob.glob(d + '/f*.png')):
    f = int(os.path.basename(p)[1:5]); im = src(f); W, H = im.size
    for b in DISSOLVE:
        if b - 2 <= f <= b + 1 and os.path.exists(f'{d}/f{b - 1:04d}.png') and os.path.exists(f'{d}/f{b:04d}.png'):
            im = Image.blend(src(min(f, b - 1)), src(max(f, b)), (f - (b - 2) + 1) / 5)
    if IDIOT[0] <= f <= IDIOT[1] and f in head:
        k = ease_out_back((f - IDIOT[0]) / 5) * min(1, (IDIOT[1] - f + 1) / 3)
        hx, hy = head[f][0] * W, head[f][1] * H; dr = ImageDraw.Draw(im)
        fs = int(W * .17 * k)
        if fs > 6:
            font = ImageFont.truetype(FONT, fs); tw = dr.textlength('IDIOT', font=font)
            tx = min(max(W * .5 - tw / 2, W * .04), W * .96 - tw); ty = H * .10
            dr.text((tx, ty), 'IDIOT', font=font, fill=(255, 225, 0), stroke_width=max(2, fs // 9), stroke_fill=(0, 0, 0))
            # arrow from under the word down to just above his head
            ax, ay = tx + tw / 2, ty + fs * 1.25; bx, by = hx, max(ay + 10, hy - H * .03)
            if by - ay > 14:
                ang = math.atan2(by - ay, bx - ax); w = max(4, W // 60) * k; hl = W * .06 * k
                for col, extra in (((0, 0, 0), W // 110), ((255, 225, 0), 0)):
                    ex, ey = bx - math.cos(ang) * hl * .8, by - math.sin(ang) * hl * .8
                    dr.line([(ax, ay), (ex, ey)], fill=col, width=int(w + extra * 2))
                    nx, ny = -math.sin(ang), math.cos(ang); hw = hl * .55 + extra
                    tip = (bx + math.cos(ang) * extra, by + math.sin(ang) * extra); bxk, byk = bx - math.cos(ang) * (hl + extra), by - math.sin(ang) * (hl + extra)
                    dr.polygon([tip, (bxk + nx * hw, byk + ny * hw), (bxk - nx * hw, byk - ny * hw)], fill=col)
    t = (f - .5) / FPS; cap = [c for c in CAPS if c[0] <= t < c[1]]
    if cap:
        dr = ImageDraw.Draw(im); fs = int(W * .088); font = ImageFont.truetype(FONT, fs); txt = cap[0][2]; tw = dr.textlength(txt, font=font)
        while tw > W * .92: fs -= 2; font = ImageFont.truetype(FONT, fs); tw = dr.textlength(txt, font=font)
        dr.text(((W - tw) / 2, H * .66), txt, font=font, fill=(255, 255, 255), stroke_width=max(3, fs // 8), stroke_fill=(0, 0, 0))
    im.save(f'{d}/post/f{f:04d}.png')
first = int(os.path.basename(sorted(glob.glob(d + '/post/f*.png'))[0])[1:5])
cmd = ['ffmpeg', '-loglevel', 'error', '-y', '-framerate', str(FPS), '-start_number', str(first), '-i', d + '/post/f%04d.png']
n = len(glob.glob(d + '/post/f*.png')); t0, dur = (first - 1) / FPS, n / FPS
if voice and sfx: cmd += ['-ss', str(t0), '-i', voice, '-ss', str(t0), '-i', sfx, '-filter_complex', '[1:a]volume=1.0[v];[2:a]volume=0.5[s];[v][s]amix=inputs=2:normalize=0:duration=longest[a]', '-map', '0:v', '-map', '[a]', '-c:a', 'aac', '-b:a', '192k', '-t', str(dur)]
elif voice: cmd += ['-ss', str(t0), '-i', voice, '-c:a', 'aac', '-b:a', '192k', '-t', str(dur)]
cmd += ['-c:v', 'libx264', '-crf', '17', '-pix_fmt', 'yuv420p', out]; subprocess.check_call(cmd); print('wrote', out)
