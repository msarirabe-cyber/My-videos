"""captions + IDIOT pop-up over rendered frames, SFX track, voice-only / SFX-only exports, final mux.
python3 compose.py <frames_dir> <f_start> <f_end> <out.mp4> [scale WxH]"""
import sys, os, json, math, subprocess, shutil
from PIL import Image, ImageDraw, ImageFont
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sfx
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
FPS = 30
FONT = '/usr/share/fonts/opentype/inter/InterDisplay-Black.otf'
words = json.load(open(REPO + '/vent_short/words.json'))
ev = json.load(open(REPO + '/vent_short/build/intro_events.json'))


def chunks():
    out = []; cur = []
    for w in words:
        cur.append(w)
        end_punct = w['w'][-1] in '.,!?'
        if len(cur) == 3 or end_punct or (len(cur) == 2 and len(cur[0]['w'] + cur[1]['w']) > 13):
            carry = []
            if not end_punct and len(cur) == 3 and cur[-1]['w'].lower() in ('in', 'to', 'on', 'of', 'the', 'my', 'get', 'go', 'from', 'about', 'and'):
                carry = [cur.pop()]
            out.append(cur); cur = carry
    if cur: out.append(cur)
    res = []
    for i, c in enumerate(out):
        s = c[0]['s']; e = out[i + 1][0]['s'] if i + 1 < len(out) else c[-1]['e'] + 0.4
        e = min(e, c[-1]['e'] + 0.6)
        res.append((s, e, ' '.join(w['w'].strip('.,!?') for w in c).upper()))
    return res


CAPS = chunks()


def outlined(draw, xy, text, font, fill, stroke, sw, anchor='mm'):
    draw.text(xy, text, font=font, fill=fill, stroke_width=sw, stroke_fill=stroke, anchor=anchor)


def overlay(img, t, f):
    W, H = img.size; d = ImageDraw.Draw(img)
    # captions: white bold, black outline, centred lower-middle
    for s, e, txt in CAPS:
        if s <= t < e:
            size = int(W * 0.085)
            fnt = ImageFont.truetype(FONT, size)
            while d.textlength(txt, font=fnt) > W * 0.86: size -= 2; fnt = ImageFont.truetype(FONT, size)
            k = min(1.0, (t - s) / 0.08)                    # quick pop-in
            if k < 1: fnt = ImageFont.truetype(FONT, max(8, int(size * (0.85 + 0.15 * k))))
            outlined(d, (W / 2, H * 0.70), txt, fnt, (255, 255, 255), (0, 0, 0), max(3, size // 9))
    # "IDIOT" pop-up with an arrow at him (allowed only at the very beginning of idiot videos)
    if f <= 42:
        hx, hy = ev['headA_screen'][min(f, 45) - 1]
        hx *= W; hy *= H
        k = min(1.0, (f - 1) / 4.0); k = 1 + 0.25 * math.sin(math.pi * k) if f <= 5 else 1.0
        if f > 36: k = max(0.0, 1 - (f - 36) / 6)
        if k > 0:
            size = int(W * 0.16 * k)
            fnt = ImageFont.truetype(FONT, max(6, size))
            tx, ty = W * 0.5, H * 0.13
            outlined(d, (tx, ty), 'IDIOT', fnt, (255, 255, 255), (0, 0, 0), max(2, size // 10))
            # arrow from under the word to just above his head
            ax0, ay0 = tx, ty + size * 0.62
            ax1, ay1 = hx, max(ay0 + 30, hy - H * 0.03)
            ang = math.atan2(ay1 - ay0, ax1 - ax0); L = math.hypot(ax1 - ax0, ay1 - ay0) * min(1, k)
            ex, ey = ax0 + L * math.cos(ang), ay0 + L * math.sin(ang)
            for col, wd in (((0, 0, 0), int(W * 0.022)), ((255, 255, 255), int(W * 0.012))):
                d.line([(ax0, ay0), (ex - 0.6 * wd * math.cos(ang), ey - 0.6 * wd * math.sin(ang))], fill=col, width=wd)
                hl = W * 0.045 + (wd - W * 0.012) * 0.8
                pts = [(ex, ey), (ex - hl * math.cos(ang - 0.45), ey - hl * math.sin(ang - 0.45)), (ex - hl * math.cos(ang + 0.45), ey - hl * math.sin(ang + 0.45))]
                d.polygon(pts, fill=col)
    return img


def build_sfx(dur):
    tr = sfx.Track(dur + 1)
    tr.add(sfx.night_ambience(min(dur, 17.0) + 0.5), 0.0, -24)
    tr.add(sfx.pop(), 0.03, -8); tr.add(sfx.whoosh(0.3), 0.0, -14)
    tr.add(sfx.rub(1.5), 0.2, -14)
    sw = ev['swap'][1]; cs = ev['climb_start']
    for s, fs in ev['contactsA'].items():
        for f in fs:
            if 50 < f + 1 < cs: tr.add(sfx.footstep(soft=True), f / FPS, -14)
            elif cs <= f + 1 < sw: tr.add(sfx.clank(480 + 60 * (f % 3)), f / FPS, -12)
    for s, fs in ev['contactsC'].items():
        for f in fs:
            if f + 1 >= sw: tr.add(sfx.clank(480 + 60 * (f % 3)), f / FPS, -12)
    return tr


if __name__ == '__main__':
    fdir, fa, fb, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    scale = sys.argv[5] if len(sys.argv) > 5 else None
    tmp = '/tmp/claude-0/comp'; shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
    alt = fdir + '_alt'; cut = ev.get('cut')
    for f in range(fa, fb + 1):
        im = Image.open(f'{fdir}/f{f:04d}.jpg').convert('RGB')
        if cut and cut - 3 <= f <= cut + 2 and os.path.exists(f'{alt}/f{f:04d}.jpg'):   # 6-frame soft dissolve
            w = (f - (cut - 3) + 0.5) / 6.0                 # weight of the after-cut image
            other = Image.open(f'{alt}/f{f:04d}.jpg').convert('RGB')
            before, after = (im, other) if f < cut else (other, im)
            im = Image.blend(before, after, w)
        overlay(im, (f - 1) / FPS, f).save(f'{tmp}/c{f:04d}.png')
    dur = (fb - fa + 1) / FPS
    tr = build_sfx(dur)
    base = os.path.splitext(out)[0]
    tr.save(base + '_sfx.wav', dur)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', REPO + '/vent_short/vent_voice.mp3', '-t', f'{dur:.3f}', '-ar', '48000', '-ac', '2', base + '_voice.wav'], check=True)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', base + '_voice.wav', '-i', base + '_sfx.wav',
                    '-filter_complex', '[0][1]amix=inputs=2:normalize=0,alimiter=limit=0.95[a]', '-map', '[a]', base + '_mix.wav'], check=True)
    vf = ['-vf', f'scale={scale}:flags=lanczos'] if scale else []
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-start_number', str(fa), '-i', f'{tmp}/c%04d.png', '-i', base + '_mix.wav',
                    *vf, '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18', '-c:a', 'aac', '-b:a', '192k', '-shortest', out], check=True)
    print('wrote', out)
