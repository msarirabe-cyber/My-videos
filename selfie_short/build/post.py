"""post: captions + IDIOT pop-up on rendered frames, SFX track, mux.
python3 post.py <frames_dir> <out_mp4> <first_frame> <last_frame> [--upscale]"""
import json, math, os, sys, subprocess, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont

B = '/home/user/My-videos/selfie_short/build/'
VOICE = '/home/user/My-videos/selfie_short/selfie_voice.mp3'
FONT = '/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf'
FPS = 30
SR = 48000
N = 870


# ------------------------------------------------------------------ captions
FUNC = {'a', 'an', 'the', 'of', 'and', 'to', 'his', 'my', 'in', 'if', 'it', 'on', 'he', 'who', 'so', 'but', 'not', 'was', 'i\'ll', 'you', 'only', 'because'}


def chunks():
    W = json.load(open(B + 'words.json'))
    out, cur = [], []
    for i, w in enumerate(W):
        cur.append(w)
        end_punct = w['w'][-1] in '.,!?…'
        nxt = W[i + 1] if i + 1 < len(W) else None
        if end_punct or nxt is None:
            out.append(cur); cur = []; continue
        if len(cur) >= 3 or (len(cur) == 2 and nxt['w'][-1] in '.,!?' and False):
            # don't end a caption on a little word: move it to the next caption
            if cur[-1]['w'].lower().strip(',.!?') in FUNC and len(cur) > 1:
                last = cur.pop(); out.append(cur); cur = [last]
            else:
                out.append(cur); cur = []
    if cur: out.append(cur)
    res = []
    for k, c in enumerate(out):
        s = c[0]['s']; e = out[k + 1][0]['s'] if k + 1 < len(out) else c[-1]['e'] + 0.4
        e = min(e, c[-1]['e'] + 0.5)
        txt = ' '.join(x['w'] for x in c).upper().replace('…', '').strip(' ,.')
        txt = txt.rstrip(',.!?') + ('!' if c[-1]['w'].endswith('!') else '')
        res.append((s, e, txt))
    return res


def draw_caption(im, txt, scale):
    d = ImageDraw.Draw(im)
    W, H = im.size
    size = int(68 * scale)
    f = ImageFont.truetype(FONT, size)
    while d.textlength(txt, font=f) > W * 0.88 and size > 20:
        size -= 2; f = ImageFont.truetype(FONT, size)
    tw = d.textlength(txt, font=f)
    x = (W - tw) / 2; y = H * 0.70
    d.text((x, y), txt, font=f, fill=(255, 255, 255), stroke_width=max(3, int(7 * scale)), stroke_fill=(0, 0, 0))


def draw_idiot(im, t, face_px, scale):
    """IDIOT pops in at 0.42 s (word 'idiot') with an arrow to his face; off at the cut (0.77 s)"""
    t0 = 0.42
    if t < t0 or t >= 0.77: return
    u = min(1.0, (t - t0) / 0.12)
    s = 0.6 + 0.4 * (1 - (1 - u) ** 3) + 0.08 * math.sin(min(1, u) * math.pi)
    W, H = im.size
    d = ImageDraw.Draw(im)
    size = int(120 * scale * s)
    f = ImageFont.truetype(FONT, size)
    txt = 'IDIOT'
    tw = d.textlength(txt, font=f)
    cx, cy = W * 0.5, H * 0.17
    d.text((cx - tw / 2, cy - size / 2), txt, font=f, fill=(255, 40, 30), stroke_width=int(8 * scale), stroke_fill=(0, 0, 0))
    # arrow from under the word to the face
    fx, fy = face_px
    sx, sy = cx, cy + size * 0.6
    ang = math.atan2(fy - sy, fx - sx); L = math.hypot(fx - sx, fy - sy) - 40 * scale
    ex, ey = sx + L * math.cos(ang), sy + L * math.sin(ang)
    w = int(14 * scale)
    d.line((sx, sy, ex, ey), fill=(0, 0, 0), width=w + int(8 * scale))
    d.line((sx, sy, ex, ey), fill=(255, 40, 30), width=w)
    hl = 46 * scale
    p1 = (ex + hl * math.cos(ang), ey + hl * math.sin(ang))
    p2 = (ex + hl * 0.6 * math.cos(ang + 2.3), ey + hl * 0.6 * math.sin(ang + 2.3))
    p3 = (ex + hl * 0.6 * math.cos(ang - 2.3), ey + hl * 0.6 * math.sin(ang - 2.3))
    d.polygon([p1, p2, p3], fill=(255, 40, 30), outline=(0, 0, 0))


def flash(im, f):
    """white camera flash for the webcam shutter (3 frames)"""
    if 491 <= f <= 493:
        a = {491: 0.85, 492: 0.55, 493: 0.25}[f]
        return Image.blend(im, Image.new('RGB', im.size, (255, 255, 255)), a)
    return im


def overlay(src, dst, f0, f1):
    os.makedirs(dst, exist_ok=True)
    caps = chunks()
    face = json.load(open(B + 'face_px.json')) if os.path.exists(B + 'face_px.json') else {}
    for f in range(f0, f1 + 1):
        im = Image.open(f'{src}/{f:04d}.png').convert('RGB')
        scale = im.size[0] / 720
        t = (f - 1) / FPS
        im = flash(im, f)
        fp = face.get(str(f), [0.5, 0.45])
        draw_idiot(im, t, (fp[0] * im.size[0], fp[1] * im.size[1]), scale)
        for s, e, txt in caps:
            if s <= t < e:
                draw_caption(im, txt, scale); break
        im.save(f'{dst}/{f:04d}.png')


# ------------------------------------------------------------------ SFX
def env(n, a=0.002, r=0.05):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / r)


def noise(n, seed=0):
    return np.random.default_rng(seed).standard_normal(n)


def bandpass(x, lo, hi):
    X = np.fft.rfft(x); fr = np.fft.rfftfreq(len(x), 1 / SR)
    X[(fr < lo) | (fr > hi)] = 0
    return np.fft.irfft(X, len(x))


def click(seed=1, bright=4000):
    n = int(0.03 * SR); x = bandpass(noise(n, seed), 1500, bright + 4000) * env(n, 0.0005, 0.006)
    return x / np.abs(x).max() * 0.5


def keytap(seed):
    n = int(0.05 * SR); x = bandpass(noise(n, seed), 800, 5000) * env(n, 0.001, 0.01)
    return x / np.abs(x).max() * 0.25


def whoosh(dur=0.45):
    n = int(dur * SR); t = np.arange(n) / SR
    x = noise(n, 5)
    # moving band
    out = np.zeros(n); seg = 1024
    for i in range(0, n, seg):
        c = 500 + 3500 * (i / n)
        out[i:i + seg] = bandpass(x[i:i + seg], c * 0.6, c * 1.4) if len(x[i:i + seg]) > 8 else 0
    e = np.sin(np.pi * t / dur) ** 2
    return out * e / (np.abs(out * e).max() + 1e-9) * 0.35


def gasp():
    n = int(0.4 * SR); t = np.arange(n) / SR
    x = bandpass(noise(n, 7), 300, 3000)
    e = np.minimum(1, t / 0.06) * np.exp(-np.maximum(0, t - 0.08) / 0.12)
    y = x * e
    # breathy formant-ish
    y += 0.3 * np.sin(2 * np.pi * (700 + 300 * t) * t) * e * bandpass(noise(n, 8), 100, 2000)
    return y / np.abs(y).max() * 0.4


def ping():
    n = int(0.6 * SR); t = np.arange(n) / SR
    y = (np.sin(2 * np.pi * 1318 * t) + 0.5 * np.sin(2 * np.pi * 1975 * t)) * np.exp(-t / 0.18) * np.minimum(1, t / 0.003)
    return y / np.abs(y).max() * 0.35


def shutter():
    a = click(11, 3000); b = click(12, 2500)
    gap = int(0.07 * SR)
    y = np.zeros(len(a) + gap + len(b)); y[:len(a)] += a; y[gap:gap + len(b)] += b * 0.8
    return y * 0.9


def cuffs_click():
    y = np.zeros(int(0.35 * SR))
    for k in range(6):
        c = click(20 + k, 6000) * (0.6 + 0.08 * k)
        p = int(k * 0.04 * SR); y[p:p + len(c)] += c
    m = bandpass(noise(int(0.08 * SR), 30), 2000, 9000) * env(int(0.08 * SR), 0.001, 0.02) * 0.4
    y[-len(m):] += m
    return y


def door_slam():
    n = int(0.5 * SR); t = np.arange(n) / SR
    y = np.sin(2 * np.pi * 70 * t) * np.exp(-t / 0.09) + 0.6 * bandpass(noise(n, 40), 100, 1500) * np.exp(-t / 0.05)
    return y / np.abs(y).max() * 0.6


def siren(dur=2.2):
    n = int(dur * SR); t = np.arange(n) / SR
    f = 950 + 350 * np.sin(2 * np.pi * 1.4 * t)
    ph = 2 * np.pi * np.cumsum(f) / SR
    y = np.sign(np.sin(ph)) * 0.3 + np.sin(ph) * 0.7
    y = bandpass(y, 300, 4000)
    e = np.minimum(1, t / 0.3) * np.minimum(1, (dur - t) / 0.6)
    return y * e / np.abs(y).max() * 0.22


def engine(dur):
    n = int(dur * SR); t = np.arange(n) / SR
    f = 45 + 35 * np.minimum(1, t / 2.0)
    ph = 2 * np.pi * np.cumsum(f) / SR
    y = 0.6 * np.sin(ph) + 0.3 * np.sin(2 * ph) + 0.2 * bandpass(noise(n, 50), 60, 400)
    e = np.minimum(1, t / 0.4) * np.exp(-np.maximum(0, t - 1.5) / 2.0)
    return y * e / np.abs(y).max() * 0.3


def sfx_track():
    L = int(N / FPS * SR) + SR
    tr = np.zeros(L)
    def put(sig, t, g=1.0):
        p = int(t * SR); m = min(len(sig), L - p); tr[p:p + m] += sig[:m] * g
    put(click(1), 1.13); put(whoosh(), 1.18)                       # sends the selfie
    for i, t in enumerate(np.arange(5.25, 6.55, 0.13)):              # typing while bored
        put(keytap(100 + i), t + 0.03 * math.sin(i * 1.7), 0.8)
    put(click(2), 7.9, 0.6)                                          # click past the button
    put(click(3), 8.3, 0.7)
    put(gasp(), 10.90)                                               # offended gasp
    put(ping(), 12.32, 0.8)                                          # station: notification
    put(shutter(), (491 - 1) / FPS)                                  # webcam shutter
    put(click(4), (517 - 1) / FPS); put(whoosh(), (517 - 1) / FPS + 0.04)
    put(ping(), 18.25)                                               # cop gets the photo
    put(cuffs_click(), (622 - 1) / FPS)                              # handcuffs
    put(door_slam(), 21.95)                                          # car door
    put(engine(4.6), 24.45, 1.0)                                     # drives away
    put(siren(2.4), 24.7)
    return tr


def write_wav(path, x):
    x = np.clip(x, -1, 1)
    y = (np.stack([x, x], 1) * 32767).astype(np.int16)
    with wave.open(path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(y.tobytes())


def audio(out_dir, t0, t1):
    tr = sfx_track()
    sfx = out_dir + '/sfx.wav'; write_wav(sfx, tr * 0.8)
    voice = out_dir + '/voice.wav'
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', VOICE, '-af', f'apad=whole_dur={N / FPS}', '-ar', str(SR), '-ac', '2', voice], check=True)
    mix = out_dir + '/mix.wav'
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', voice, '-i', sfx, '-filter_complex',
                    '[0:a]volume=1.0[v];[1:a]volume=0.45[s];[v][s]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95',
                    '-ar', str(SR), mix], check=True)
    return voice, sfx, mix


def mux(frames, f0, f1, mix, out, upscale=False):
    vf = 'scale=1080:1920:flags=lanczos' if upscale else 'null'
    t0 = (f0 - 1) / FPS; dur = (f1 - f0 + 1) / FPS
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-start_number', str(f0), '-i', f'{frames}/%04d.png',
                    '-ss', f'{t0}', '-t', f'{dur}', '-i', mix, '-vf', vf, '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18',
                    '-preset', 'medium', '-c:a', 'aac', '-b:a', '192k', '-shortest', out], check=True)


if __name__ == '__main__':
    src, out, f0, f1 = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
    up = '--upscale' in sys.argv
    work = src + '_post'
    overlay(src, work, f0, f1)
    v, s, m = audio(os.path.dirname(os.path.abspath(out)), 0, 0)
    mux(work, f0, f1, m, out, up)
    print('WROTE', out)
