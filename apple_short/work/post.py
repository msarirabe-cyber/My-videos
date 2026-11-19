"""Post: frames -> graded video with whip blur, pop-ups, word-by-word captions and a synthesized sound mix.
usage: python post.py FRAMES_ROOT OUT.mp4 [--end F] [--size W H] [--upscale W H]
FRAMES_ROOT holds one folder per shot (A1, A2, ...)."""
import sys, os, json, math, glob, subprocess, argparse, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
SHOTS = {'A1': (0, 44), 'A2': (45, 82), 'A3': (83, 110), 'B1': (111, 152), 'B2': (153, 180), 'B3': (181, 197),
         'C1': (198, 250), 'C2': (251, 281), 'D1': (282, 326), 'D2': (282, 326)}
FPS = 30; END = 326
ap = argparse.ArgumentParser(); ap.add_argument('root'); ap.add_argument('out')
ap.add_argument('--end', type=int, default=END); ap.add_argument('--upscale', nargs=2, type=int, default=None)
a = ap.parse_args()
FB = '/usr/share/fonts/opentype/inter/Inter-Black.otf'
WORDS = json.load(open(os.path.join(HERE, 'words.json')))
GROUPS = [(0, 3), (3, 5), (5, 7), (7, 8), (8, 11), (11, 14), (14, 16), (16, 17), (17, 19), (19, 22), (22, 24), (24, 25)]
MAJOR_CUTS = [45, 111, 198]           # whip-pans between the cities
MINOR_CUTS = [83, 153, 181, 251, 282]


def shot_of(f):
    for k in ('A1', 'A2', 'A3', 'B1', 'B2', 'B3', 'C1', 'C2'):
        x, y = SHOTS[k]
        if x <= f <= y: return k
    return 'D'


def load(f):
    sh = shot_of(f)
    if sh == 'D':
        t = Image.open(os.path.join(a.root, 'D1', f'{f:04d}.png')).convert('RGB')
        b = Image.open(os.path.join(a.root, 'D2', f'{f:04d}.png')).convert('RGB')
        im = Image.new('RGB', (t.width, t.height + b.height)); im.paste(t, (0, 0)); im.paste(b, (0, t.height))
        d = ImageDraw.Draw(im); w = max(3, t.width // 180)
        d.rectangle([0, t.height - w, t.width, t.height + w], fill=(255, 255, 255))
        return im
    return Image.open(os.path.join(a.root, sh, f'{f:04d}.png')).convert('RGB')


def tracks():
    T = {}
    for p in glob.glob(os.path.join(a.root, '*', 'track_*.json')):
        sh = os.path.basename(p)[6:-5]
        T[sh] = json.load(open(p))
    return T
TR = tracks()


def hblur(im, amount):
    if amount <= 0: return im
    n = 9; arr = np.asarray(im).astype(np.float32); acc = np.zeros_like(arr)
    for i in range(n):
        dx = int((i / (n - 1) - 0.5) * amount)
        acc += np.roll(arr, dx, axis=1)
    return Image.fromarray((acc / n).clip(0, 255).astype(np.uint8))


def grade(im):
    im = ImageEnhance.Contrast(im).enhance(1.12)
    im = ImageEnhance.Color(im).enhance(1.18)
    return ImageEnhance.Brightness(im).enhance(1.04)


def pop_scale(f, f_on, dur=6):
    u = (f - f_on) / dur
    if u < 0: return 0
    if u >= 1: return 1.0
    return 1.25 * math.sin(u * math.pi / 2) if u < 0.7 else 1.25 - 0.25 * (u - 0.7) / 0.3


def draw_text(im, text, cx, cy, size, fill, stroke=None, scale=1.0, angle=0):
    if scale <= 0.01: return
    W = im.width; fs = max(8, int(size * scale))
    check = text.endswith(' ✓')
    if check: text = text[:-2]
    f = ImageFont.truetype(FB, fs)
    tmp = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(tmp)
    extra = 1.05 * fs if check else 0
    tw = d.textlength(text, font=f) + extra
    if tw > 0.9 * W:  # never run off the frame (incl. pop overshoot)
        fs = max(8, int(fs * 0.9 * W / tw)); f = ImageFont.truetype(FB, fs)
        extra = 1.05 * fs if check else 0; tw = d.textlength(text, font=f) + extra
    sw = max(2, fs // 11)
    d.text((cx - extra / 2, cy), text, font=f, fill=fill, anchor='mm', stroke_width=sw, stroke_fill=stroke or (0, 0, 0))
    if check:  # drawn checkmark (font has no glyph for it)
        x0 = cx + tw / 2 - 0.8 * fs; c = (70, 230, 90)
        pts = [(x0, cy), (x0 + 0.28 * fs, cy + 0.3 * fs), (x0 + 0.78 * fs, cy - 0.38 * fs)]
        d.line(pts, fill=(0, 0, 0), width=int(fs * 0.3), joint='curve')
        d.line(pts, fill=c, width=int(fs * 0.17), joint='curve')
    if angle: tmp = tmp.rotate(angle, center=(cx, cy), resample=Image.BICUBIC)
    sh = tmp.split()[3].filter(ImageFilter.GaussianBlur(fs / 12))
    shadow = Image.new('RGBA', im.size, (0, 0, 0, 0)); shadow.putalpha(sh.point(lambda v: v * 0.6))
    im.paste(shadow, (int(fs * 0.05), int(fs * 0.07)), shadow); im.paste(tmp, (0, 0), tmp)


POPS = [  # text, frame on, frame off, (x, y) relative, size rel. width, colour, angle
    ('BIG APPLE', 155, 197, (0.5, 0.17), 0.17, (255, 50, 40), -3),
    ('MINI APPLE', 244, 281, (0.5, 0.17), 0.15, (130, 255, 120), 3),
]


def overlays(im, f):
    W, H = im.size
    for text, on, off, (x, y), sz, col, ang in POPS:
        if on <= f <= off:
            sc = pop_scale(f, on)
            draw_text(im, text, x * W, y * H, sz * W, col, scale=sc, angle=ang)
    # MINNEAPOLIS label just above the tiny apple, wherever it is on screen
    sh = shot_of(f); key = 'D2' if sh == 'D' else sh
    t = TR.get(key, {}).get('tiny', {}).get(str(f)) if key in ('C1', 'C2', 'D2') else None
    if t and 0 < t[0] < 1 and 0 < t[1] < 1 and t[2] > 0:
        cx = t[0] * W
        if key == 'D2':
            cy = (0.5 + 0.5 * t[1]) * H; h = 0.0095 / t[2] * H
        else:
            cy = t[1] * H; h = 0.0144 / t[2] * H
        ly = max(0.08 * H, cy - h * 0.55 - 0.045 * H)
        sc = pop_scale(f, {'C1': 198, 'C2': 251, 'D2': 282}[key])
        draw_text(im, 'MINNEAPOLIS', cx, ly, 0.085 * W, (120, 210, 255), scale=sc)
        if sc >= 1:  # small pointer down to the apple
            d = ImageDraw.Draw(im); py = ly + 0.035 * H; s_ = 0.018 * W
            d.polygon([(cx - s_, py), (cx + s_, py), (cx, py + s_ * 1.2)], fill=(120, 210, 255), outline=(0, 0, 0), width=max(2, W // 300))
    # captions: 2-3 words, word by word
    t = f / FPS
    for g0, g1 in GROUPS:
        ws = WORDS[g0:g1]
        if ws[0]['s'] - 0.05 <= t <= (WORDS[g1]['s'] - 0.02 if g1 < len(WORDS) else ws[-1]['e'] + 0.4):
            shown = [w for w in ws if w['s'] - 0.03 <= t]
            if not shown: continue
            full = ' '.join(w['w'].upper().strip(',.') for w in ws)
            fsz = int(0.10 * W) if len(full) < 13 else int(0.082 * W)
            fnt = ImageFont.truetype(FB, fsz)
            d = ImageDraw.Draw(im)
            total = d.textlength(full, font=fnt); x = (W - total) / 2; y = H * (0.69 if f < 282 else 0.5)
            for w in ws:
                txt = w['w'].upper().strip(',.')
                if w in shown:
                    cur = w is shown[-1] and t <= w['e'] + 0.05
                    d.text((x, y), txt, font=fnt, fill=(255, 255, 255), anchor='lm',
                           stroke_width=max(3, fsz // 9), stroke_fill=(0, 0, 0))
                x += d.textlength(txt + ' ', font=fnt)
            break


def frame_image(f):
    im = load(f)
    if a.upscale: im = im.resize(tuple(a.upscale), Image.LANCZOS)
    # whip-pan blur around the city-to-city cuts (in addition to the render's motion blur)
    for c in MAJOR_CUTS:
        dd = f - c
        if -4 <= dd <= 3:
            amt = (1 - abs(dd + 0.5) / 4.5) * im.width * 0.22
            im = hblur(im, amt)
    for c in MINOR_CUTS:
        dd = f - c
        if -1 <= dd <= 1: im = hblur(im, im.width * 0.05 * (1 - abs(dd) * 0.5))
    im = grade(im)
    overlays(im, f)
    return im


# ------------------------------------------------------------------ audio
SR = 48000


def tone(fr, dur, kind='sine', amp=1.0):
    t = np.arange(int(dur * SR)) / SR
    ph = 2 * np.pi * np.cumsum(np.broadcast_to(fr, t.shape) if np.ndim(fr) else np.full(t.shape, fr)) / SR
    if kind == 'sine': y = np.sin(ph)
    elif kind == 'square': y = np.sign(np.sin(ph)) * 0.6 + np.sin(ph) * 0.4
    elif kind == 'saw': y = 2 * ((ph / (2 * np.pi)) % 1) - 1
    return y * amp


def env(n, a_=0.005, r=0.2, sustain=None):
    t = np.arange(n) / SR; e = np.minimum(1, t / max(a_, 1e-4))
    return e * np.exp(-t / r) if sustain is None else e


def noise(dur, seed=0): return np.random.default_rng(seed).standard_normal(int(dur * SR))


def lp(x, k):
    from scipy.signal import butter, lfilter
    b, a_ = butter(2, k / (SR / 2), 'low'); return lfilter(b, a_, x)


def bp(x, lo, hi):
    from scipy.signal import butter, lfilter
    b, a_ = butter(2, [lo / (SR / 2), hi / (SR / 2)], 'band'); return lfilter(b, a_, x)


SFX_GAIN = 0.45   # user: reduce SFX


def place_(mix, sig, t, gain):
    gain = gain * SFX_GAIN
    i = int(t * SR); j = min(len(mix), i + len(sig))
    if i < len(mix) and j > i: mix[i:j] += sig[:j - i] * gain


def whoosh(dur=0.5, seed=1, up=True):
    n = noise(dur, seed); t = np.linspace(0, 1, len(n))
    from scipy.signal import butter, sosfilt
    out = np.zeros_like(n); seg = 40
    for k in range(seg):
        i0, i1 = k * len(n) // seg, (k + 1) * len(n) // seg; u = k / seg
        fc = 300 + 3500 * (u if up else 1 - u)
        sos = butter(2, [fc * 0.6 / (SR / 2), min(0.99, fc * 1.6 / (SR / 2))], 'band', output='sos')
        out[i0:i1] = sosfilt(sos, n[i0:i1])
    return out * np.sin(np.pi * t) ** 1.5 * 3


def build_audio(dur, path):
    mix = np.zeros(int(dur * SR))
    # music bed: 124 bpm, kick / hat / bass / stabs
    bpm = 124; beat = 60 / bpm
    kick = tone(np.linspace(140, 45, int(0.18 * SR)), 0.18) * env(int(0.18 * SR), 0.002, 0.08)
    hat = bp(noise(0.05, 3), 6000, 12000) * env(int(0.05 * SR), 0.001, 0.015) * 2
    music = np.zeros_like(mix)
    roots = [55.0, 55.0, 65.4, 49.0]
    nb = int(dur / beat) + 1
    for i in range(nb):
        t0 = i * beat
        place_(music, kick, t0, 0.9)
        place_(music, hat, t0 + beat / 2, 0.5)
        r = roots[(i // 4) % 4]
        bass = tone(r * 2, beat * 0.45, 'saw') * env(int(beat * 0.45 * SR), 0.005, 0.12)
        place_(music, lp(bass, 900), t0 + beat / 2, 0.35)
        if i % 2 == 1:
            st = sum(tone(r * 4 * m, 0.12, 'square') for m in (1, 1.26, 1.5)) * env(int(0.12 * SR), 0.003, 0.05)
            place_(music, lp(st, 3000), t0, 0.12)
    fade = np.ones_like(music); fe = min(len(music), int(0.6 * SR)); fade[len(music) - fe:] = np.linspace(1, 0.2, fe)
    mix += music * fade * 0.22 * 0.7 / SFX_GAIN   # music bed: only slightly lower (it is placed with place_ above)
    # city traffic beds (A1, B), wind (Minneapolis)
    def bed(t0, t1, kind, gain, seed):
        n = noise(t1 - t0, seed)
        if kind == 'traffic':
            y = lp(n, 500) * 2 + bp(noise(t1 - t0, seed + 1), 800, 2500) * 0.3
            y *= 1 + 0.3 * np.sin(np.linspace(0, 9, len(y)))
        else:
            y = bp(n, 150, 900) * (0.7 + 0.5 * np.sin(np.linspace(0, 6, len(n))) ** 2) * 2
        e = np.ones_like(y); k = int(0.12 * SR); e[:k] = np.linspace(0, 1, k); e[-k:] = np.linspace(1, 0, k)
        place_(mix, y * e, t0, gain)
    bed(0.0, 1.5, 'traffic', 0.05, 11); bed(3.7, 6.6, 'traffic', 0.09, 12)
    bed(1.5, 3.7, 'wind', 0.05, 13); bed(6.6, 9.4, 'wind', 0.10, 14); bed(9.4, 10.9, 'wind', 0.04, 15); bed(9.4, 10.9, 'traffic', 0.04, 16)
    # whooshes: dive + whip-pans
    place_(mix, whoosh(1.2, 21, False), 0.0, 0.10)  # quieter opening
    for c in MAJOR_CUTS: place_(mix, whoosh(0.35, c, True), c / FPS - 0.2, 0.12 if c / FPS < 4 else 0.25)
    for c in MINOR_CUTS: place_(mix, whoosh(0.22, c, True), c / FPS - 0.1, 0.05 if c / FPS < 4 else 0.10)
    # crunchy snow footsteps
    def crunch(seed):
        n = noise(0.22, seed); crack = (np.random.default_rng(seed).random(len(n)) > 0.985) * np.random.default_rng(seed + 1).standard_normal(len(n)) * 3
        return bp(n * 0.5 + crack, 900, 6000) * env(len(n), 0.004, 0.07) * 2
    for t in (2.1, 2.55, 6.9, 7.35): place_(mix, crunch(int(t * 100)), t, 0.18 if t < 4 else 0.35)
    # taxi honk (B3)
    honk = (tone(415, 0.32, 'square') + tone(520, 0.32, 'square')) * np.minimum(1, np.arange(int(0.32 * SR)) / (0.01 * SR))
    honk[-int(0.03 * SR):] *= np.linspace(1, 0, int(0.03 * SR))
    place_(mix, lp(honk, 2500), 6.05, 0.22); place_(mix, lp(honk[:int(0.16 * SR)], 2500), 6.42, 0.2)
    # BOOM on BIG APPLE
    n = int(1.4 * SR)
    boom = tone(np.linspace(90, 32, n), 1.4) * env(n, 0.003, 0.45) + lp(noise(1.4, 31), 300) * env(n, 0.002, 0.15) * 0.8
    place_(mix, boom, WORDS[14]['s'] - 0.02, 0.85)
    # tiny squeaky boop on MINI APPLE
    n = int(0.16 * SR)
    boop = tone(np.linspace(1100, 1900, n), 0.16) * np.sin(np.linspace(0, np.pi, n))
    place_(mix, boop, WORDS[22]['s'] + 0.02, 0.3)
    # rimshot (ba-dum-tss) at the end
    def drum(f0, dur, nz):
        n = int(dur * SR); return tone(np.linspace(f0 * 1.4, f0, n), dur) * env(n, 0.002, 0.09) + bp(noise(dur, int(f0)), 200, 5000) * env(n, 0.001, 0.04) * nz
    place_(mix, drum(220, 0.25, 0.6), 9.55, 0.45); place_(mix, drum(150, 0.3, 0.6), 9.78, 0.45)
    n = int(1.0 * SR); cym = bp(noise(1.0, 77), 4000, 14000) * env(n, 0.001, 0.35) * 2.5
    place_(mix, cym + drum(330, 0.2, 1.5)[:n] if False else cym, 10.0, 0.4); place_(mix, drum(400, 0.15, 2.0), 10.0, 0.4)
    # voice on top (loudest)
    vw = os.path.join(HERE, 'cache', 'voice48k.wav')
    # level + compress the voice so it sits loud and even (the opening was the quietest part)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', os.path.join(ROOT, 'apple_voice.mp3'), '-ar', str(SR), '-ac', '1',
                    '-af', 'dynaudnorm=f=120:g=5:p=0.9:m=20,acompressor=threshold=0.08:ratio=5:attack=3:release=60:makeup=3.5,'
                           'alimiter=limit=0.95:attack=2:release=40', vw], check=True)
    with wave.open(vw) as w: v = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    v = v / (np.abs(v).max() + 1e-9) * 0.95
    bgm = mix * 0.45
    k0, k1 = int(3.7 * SR), int(4.2 * SR)  # extra-quiet bed under the opening lines
    bgm[:k0] *= 0.35; bgm[k0:k1] *= np.linspace(0.35, 1, k1 - k0)
    # duck the background under the voice
    venv = np.convolve(np.abs(np.pad(v, (0, max(0, len(mix) - len(v))))[:len(mix)]), np.ones(2400) / 2400, mode='same')
    duck = 1 - 0.7 * np.clip(venv / 0.04, 0, 1)
    out = bgm * duck
    m = min(len(out), len(v)); out[:m] += v[:m]
    out = out / max(1.0, np.abs(out).max() / 0.97)
    with wave.open(path, 'w') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((out * 32767).astype(np.int16).tobytes())
    # final loudness push with a limiter (voice-led mix)
    tmpw = path + '.pre.wav'; os.replace(path, tmpw)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', tmpw, '-af', 'volume=5dB,alimiter=limit=0.95:attack=2:release=50', path], check=True)


if __name__ == '__main__':
    end = a.end
    tmpd = os.path.join(os.path.dirname(os.path.abspath(a.out)), '_post_' + os.path.basename(a.out).split('.')[0])
    os.makedirs(tmpd, exist_ok=True)
    for f in range(0, end + 1):
        frame_image(f).save(os.path.join(tmpd, f'{f:04d}.png'))
    wav = os.path.join(tmpd, 'mix.wav')
    build_audio((end + 1) / FPS, wav)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', str(FPS), '-i', os.path.join(tmpd, '%04d.png'), '-i', wav,
                    '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '17', '-preset', 'slow', '-c:a', 'aac', '-b:a', '192k',
                    '-shortest', a.out], check=True)
    import shutil; shutil.rmtree(tmpd)
    print('POST_DONE', a.out)
