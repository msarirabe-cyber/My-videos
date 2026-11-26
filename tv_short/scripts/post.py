"""SFX synthesis, audio mix, IDIOT pop-up overlay, assembly.
python post.py <frames_root> <out_dir> [width height]"""
import os, sys, json, glob, math, subprocess, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
FPS = 30; SR = 48000
CUTS = [0.0, 1.84, 3.60, 5.54, 7.18, 10.60]
DUR = CUTS[-1]
VOICE_END = 9.90           # "Subscribe" starts at 9.94 (Whisper) - the owner adds the subscribe ending
rng = np.random.default_rng(11)


def bandpass(x, lo, hi):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    m = np.clip((f - lo * 0.7) / (lo * 0.3 + 1e-9), 0, 1) * np.clip((hi * 1.3 - f) / (hi * 0.3), 0, 1)
    return np.fft.irfft(X * m, len(x))


def env(n, a, d):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d)


def slap():
    n = int(0.35 * SR); t = np.arange(n) / SR
    crack = bandpass(rng.normal(0, 1, n), 600, 6000) * env(n, 0.0008, 0.018)
    thump = np.sin(2 * np.pi * 140 * t) * env(n, 0.001, 0.05) * 0.8
    knock = np.sin(2 * np.pi * 620 * t) * env(n, 0.001, 0.06) * 0.35 + np.sin(2 * np.pi * 1130 * t) * env(n, 0.001, 0.03) * 0.2
    return 0.9 * crack / np.abs(crack).max() + thump + knock


def whoosh(d=0.42):
    n = int(d * SR); t = np.arange(n) / SR
    x = rng.normal(0, 1, n); out = np.zeros(n); seg = 2048
    for i in range(0, n, seg // 2):
        c = 250 + 1800 * (i / n) ** 2
        w = np.hanning(min(seg, n - i)); y = bandpass(x[i:i + len(w)], c * 0.6, c * 1.6) * w
        out[i:i + len(w)] += y
    e = (t / d) ** 2.2 * np.exp(-((t - d) / 0.06) ** 2 * 0) ; e = e / e.max()
    out = out * e; return out / np.abs(out).max() * 0.6


def glass():
    n = int(1.0 * SR); t = np.arange(n) / SR; out = np.zeros(n)
    out += bandpass(rng.normal(0, 1, n), 1500, 12000) * env(n, 0.0005, 0.012) * 3.0      # the crack
    out += np.sin(2 * np.pi * 95 * t) * env(n, 0.001, 0.07) * 0.9                         # hammer thud on the panel
    for k in range(26):                                                                    # fracture ticks + tinkles
        s0 = int(rng.uniform(0.0, 0.35) ** 1.6 * SR); L = int(0.06 * SR)
        if s0 + L >= n: continue
        f = rng.uniform(2500, 7500)
        tt = np.arange(L) / SR
        out[s0:s0 + L] += (np.sin(2 * np.pi * f * tt) * 0.25 + bandpass(rng.normal(0, 1, L), 3000, 10000) * 0.6) * env(L, 0.0003, rng.uniform(0.005, 0.03)) * rng.uniform(0.3, 1)
    return out / np.abs(out).max() * 0.95


def sparks(d=1.1):
    n = int(d * SR); t = np.arange(n) / SR; out = np.zeros(n)
    for k in range(70):
        s0 = int((rng.uniform(0, 1) ** 1.8) * d * SR); L = int(0.012 * SR)
        if s0 + L >= n: continue
        out[s0:s0 + L] += bandpass(rng.normal(0, 1, L), 2000, 9000) * env(L, 0.0002, 0.002) * rng.uniform(0.3, 1.0)
    buzz = (((t * 120) % 1) - 0.5) * env(n, 0.001, 0.12) * 0.25
    out = out / (np.abs(out).max() + 1e-9) * 0.7 + bandpass(buzz, 100, 3000)
    return out * np.exp(-t / 0.5)


def hiss(d=1.6):
    n = int(d * SR); t = np.arange(n) / SR
    x = bandpass(rng.normal(0, 1, n), 2500, 9000); x /= np.abs(x).max()
    e = np.minimum(1, t / 0.15) * np.clip((d - t) / 0.9, 0, 1)
    return x * e * 0.22


def gasp(d=0.45):
    """small breathy 'oh': noise + a faint voiced buzz through o-vowel formants"""
    n = int(d * SR); t = np.arange(n) / SR
    f0 = 210 - 40 * t / d
    ph = 2 * np.pi * np.cumsum(f0) / SR
    src = 0.35 * np.sign(np.sin(ph)) * 0.5 + rng.normal(0, 1, n) * 0.8
    out = 0
    for F, bw, g in ((480, 120, 1.0), (850, 160, 0.6), (2600, 300, 0.12)):
        out = out + bandpass(src, F - bw, F + bw) * g
    e = np.minimum(1, t / 0.04) * np.clip((d - t) / 0.3, 0, 1)
    out = out * e
    return out / np.abs(out).max() * 0.35


def read_voice():
    tmp = '/tmp/_tv_voice.wav'
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', os.path.join(REPO, 'tv_short/tv_voice.mp3'), '-ac', '1', '-ar', str(SR), tmp], check=True)
    with wave.open(tmp) as w:
        v = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(float) / 32768
    out = np.zeros(int(DUR * SR)); k = min(len(v), int(VOICE_END * SR))
    out[:k] = v[:k]
    fade = int(0.04 * SR); out[k - fade:k] *= np.linspace(1, 0, fade)
    return out


def write(path, x):
    x = np.clip(x, -1, 1)
    with wave.open(path, 'w') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype(np.int16).tobytes())


def sfx_track(slap_t):
    out = np.zeros(int(DUR * SR) + SR)
    def put(x, t, g=1.0):
        i = int(t * SR); out[i:i + len(x)] += x[:len(out) - i] * g
    put(slap(), slap_t, 0.55)
    put(whoosh(), CUTS[3] - 0.40, 0.45)
    put(glass(), CUTS[3], 0.6)
    put(sparks(), CUTS[3] + 0.03, 0.35)
    put(hiss(), CUTS[3] + 0.20, 0.8)
    put(gasp(), 8.62, 0.55)
    return out[:int(DUR * SR)]


def idiot_overlay(img, f, head2d, W, H):
    """'IDIOT' pop-up + arrow at the very beginning (the only allowed on-screen text)"""
    if f > 34: return img
    d = ImageDraw.Draw(img)
    s = min(1.0, f / 4.0) * (1.0 + 0.12 * max(0, 1 - abs(f - 4) / 3))          # pop in with a small overshoot
    a = 1.0 if f < 30 else (34 - f) / 4
    if s <= 0 or a <= 0: return img
    font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', int(W * 0.17 * s))
    txt = 'IDIOT'; bb = d.textbbox((0, 0), txt, font=font, stroke_width=int(W * 0.012))
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    x0, y0 = (W - tw) / 2, H * 0.10
    lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
    dl.text((x0, y0), txt, font=font, fill=(255, 225, 40, int(255 * a)), stroke_width=int(W * 0.012), stroke_fill=(0, 0, 0, int(255 * a)))
    hx, hy = head2d
    tx, ty = hx * W, (1 - hy) * H
    sx, sy = W / 2, y0 + th + H * 0.03
    # arrow from under the word to just above his head
    ex, ey = tx, ty - H * 0.10
    ang = math.atan2(ey - sy, ex - sx); L = math.hypot(ex - sx, ey - sy)
    if L > 10:
        w_ = W * 0.022
        for col, ww in (((0, 0, 0, int(255 * a)), w_ * 1.6), ((255, 60, 40, int(255 * a)), w_)):
            dl.line([(sx, sy), (ex - math.cos(ang) * ww, ey - math.sin(ang) * ww)], fill=col, width=int(ww))
            hl = ww * 2.6
            pts = [(ex, ey), (ex - hl * math.cos(ang - 0.5), ey - hl * math.sin(ang - 0.5)), (ex - hl * math.cos(ang + 0.5), ey - hl * math.sin(ang + 0.5))]
            dl.polygon(pts, fill=col)
    return Image.alpha_composite(img.convert('RGBA'), lay).convert('RGB')


def main(root, out, W=None, H=None):
    os.makedirs(out, exist_ok=True)
    seq = os.path.join(out, '_seq'); os.makedirs(seq, exist_ok=True)
    for f in glob.glob(seq + '/*.png'): os.remove(f)
    ex = json.load(open(os.path.join(root, 's1', 'extra.json')))
    h2d = {int(f): (x, y) for f, x, y in ex['head2d']}
    k = 0
    for s in range(1, 6):
        fs = sorted(glob.glob(os.path.join(root, f's{s}', '[0-9]*.png')))
        n = int(round((CUTS[s] - CUTS[s - 1]) * FPS))
        assert len(fs) == n, (s, len(fs), n)
        for i, fp in enumerate(fs):
            im = Image.open(fp).convert('RGB')
            if W: im = im.resize((W, H), Image.LANCZOS)
            if s == 1: im = idiot_overlay(im, i + 1, h2d[i + 1], im.width, im.height)
            im.save(os.path.join(seq, f'{k:05d}.png')); k += 1
    slap_f = json.load(open(os.path.join(root, 's2', 'extra.json')))['slap_frame']
    slap_t = CUTS[1] + (slap_f - 1) / FPS
    v = read_voice(); fx = sfx_track(slap_t)
    write(os.path.join(out, 'tv_voice_only.wav'), v)
    write(os.path.join(out, 'tv_sfx_only.wav'), fx)
    mix = v * 1.0 + fx * 0.8
    mix = mix / max(1.0, np.abs(mix).max() / 0.98)
    write(os.path.join(out, '_mix.wav'), mix)
    return seq, k


if __name__ == '__main__':
    root, out = sys.argv[1], sys.argv[2]
    W, H = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (None, None)
    seq, k = main(root, out, W, H)
    print('frames', k)


def make_video(root, out_dir, name, max_t=None, size=None, shots=(1, 2, 3, 4, 5)):
    """assemble frames (+ overlay) and audio into out_dir/name.mp4; size=(W,H) to scale"""
    os.makedirs(out_dir, exist_ok=True)
    seq = os.path.join(out_dir, '_seq_' + name); os.makedirs(seq, exist_ok=True)
    for f in glob.glob(seq + '/*.png'): os.remove(f)
    ex = json.load(open(os.path.join(root, 's1', 'extra.json')))
    h2d = {int(f): (x, y) for f, x, y in ex['head2d']}
    nmax = int(round((max_t or DUR) * FPS)); k = 0
    for s in shots:
        fs = sorted(glob.glob(os.path.join(root, f's{s}', '[0-9]*.png')))
        for i, fp in enumerate(fs):
            if k >= nmax: break
            im = Image.open(fp).convert('RGB')
            if s == 1: im = idiot_overlay(im, i + 1, h2d[i + 1], im.width, im.height)
            if size: im = im.resize(size, Image.LANCZOS)
            im.save(os.path.join(seq, f'{k:05d}.png')); k += 1
    slap_f = json.load(open(os.path.join(root, 's2', 'extra.json')))['slap_frame']
    v = read_voice(); fx = sfx_track(CUTS[1] + (slap_f - 1) / FPS)
    n = int(k / FPS * SR)
    mix = v * 1.0 + fx * 0.8; mix = mix / max(1.0, np.abs(mix).max() / 0.98)
    wav = os.path.join(out_dir, f'_{name}.wav'); write(wav, mix[:n])
    if name == 'tv_final_720':
        write(os.path.join(out_dir, 'tv_voice_only.wav'), v[:n]); write(os.path.join(out_dir, 'tv_sfx_only.wav'), fx[:n])
    mp4 = os.path.join(out_dir, name + '.mp4')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', os.path.join(seq, '%05d.png'), '-i', wav,
                    '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '17', '-preset', 'slow', '-c:a', 'aac', '-b:a', '192k',
                    '-shortest', '-movflags', '+faststart', mp4], check=True)
    return mp4, k
