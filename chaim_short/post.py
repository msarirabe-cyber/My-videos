"""Post: whip-blur transitions, pop-ups, word-timed captions, sound design, encode.
usage: python post.py FRAMES_DIR OUT.mp4 [--start F] [--end F] [--upscale W H]"""
import sys, os, json, math, re, glob, argparse, subprocess, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)
FPS = 24
VOICE = sorted(glob.glob(os.path.join(REPO, 'ElevenLabs_*.mp3')))[-1]
FONT = '/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf'
from shots_timing import SHOTS, TOTAL_FRAMES, POPUPS

SCRIPT = ("The boy didn't show up for prayers... So the dorm counselor went to wake him up. "
          "He found him dead, with severe injuries to his head. His feet were on the bed... while his head was on the floor. "
          "The student was Chaim Weiss, a top student at a Talmudic school in New York. "
          "Sometime after midnight, the killer came in... and killed him without a struggle. "
          "Police searched for clues... but found almost nothing... except a candle burning next to him. "
          "They never figured out why it happened. And it remains a mystery... to this day.")

# ------------------------------------------------------------------ captions
def caption_groups():
    words = json.load(open(os.path.join(HERE, 'words.json')))
    disp = SCRIPT.split()
    assert len(disp) == len(words), (len(disp), len(words))
    toks = [(d, s, e) for d, (w, s, e) in zip(disp, words)]
    # split into phrases at punctuation / pauses, then into balanced chunks of 2-3 words
    phrases, cur = [], []
    for i, tk in enumerate(toks):
        cur.append(tk)
        nxt = toks[i + 1] if i + 1 < len(toks) else None
        if nxt is None or re.search(r'[.,!?]$', tk[0]) or (nxt[1] - tk[2]) > 0.22:
            phrases.append(cur); cur = []
    out = []
    for ph in phrases:
        n = len(ph)
        c = max(1, math.ceil(n / 3))
        sizes = [n // c + (1 if k < n % c else 0) for k in range(c)]
        i = 0
        for sz in sizes:
            out.append(ph[i:i + sz]); i += sz
    res = []
    for i, g in enumerate(out):
        t0 = g[0][1]
        t1 = out[i + 1][0][1] if i + 1 < len(out) else g[-1][2] + 0.6
        t1 = min(t1, g[-1][2] + 0.6)
        text = ' '.join(w for w, _, _ in g).replace('...', '').strip(' ,.')
        res.append((t0, t1, text.upper(), [(w.replace('...', '').strip(',.').upper(), s, e) for w, s, e in g]))
    return res

def draw_caption(img, text, t, t0, scale):
    W, H = img.size
    d = ImageDraw.Draw(img)
    fs = int(64 * scale)
    font = ImageFont.truetype(FONT, fs)
    # small pop-in on each new group
    k = min(1.0, (t - t0) / 0.08)
    fs2 = int(fs * (0.86 + 0.14 * k))
    font = ImageFont.truetype(FONT, fs2)
    y = int(H * 0.69)
    bbox = d.textbbox((0, 0), text, font=font, stroke_width=int(6 * scale))
    tw = bbox[2] - bbox[0]
    if tw > W * 0.9:
        font = ImageFont.truetype(FONT, int(fs2 * W * 0.9 / tw))
    d.text((W / 2, y), text, font=font, fill=(255, 255, 255), stroke_width=int(6 * scale), stroke_fill=(0, 0, 0), anchor='mm')

def draw_popup(img, text, f, f0, f1, scale, style):
    W, H = img.size
    t = (f - f0) / FPS
    if t < 0 or f > f1: return
    # back-ease pop
    p = min(1.0, t / 0.22)
    s = 1 + 2.2 * (p - 1) ** 3 + 1.2 * (p - 1) ** 2 if p < 1 else 1.0
    s = max(0.05, s)
    out_t = (f1 - f) / FPS
    alpha = min(1.0, out_t / 0.12)
    fs = int((96 if style == 'big' else 66) * scale * s)
    font = ImageFont.truetype(FONT, max(8, fs))
    layer = Image.new('RGBA', img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    cx, cy = W / 2, H * 0.25
    bb = d.textbbox((cx, cy), text, font=font, anchor='mm')
    pad = int(22 * scale * s)
    col = (200, 20, 30) if style != 'loc' else (15, 15, 18)
    d.rounded_rectangle((bb[0] - pad, bb[1] - pad, bb[2] + pad, bb[3] + pad), radius=int(14 * scale), fill=(*col, int(235 * alpha)))
    d.text((cx, cy), text, font=font, fill=(255, 255, 255, int(255 * alpha)), anchor='mm')
    img.alpha_composite(layer)

# ------------------------------------------------------------------ whip
def whip_amount(f):
    """0..1 blur strength and signed shift for frames around each cut (6-frame whip)."""
    for name, (a, b) in SHOTS.items():
        if a == 0: continue
        k = f - a      # -3..2 around the cut at frame a
        if -3 <= k <= 2:
            w = [0.35, 0.7, 1.0, 1.0, 0.7, 0.35][k + 3]
            return w, (1 if k < 0 else -1)
    return 0.0, 0

def whip(arr, w, direction):
    if w <= 0: return arr
    H, W, _ = arr.shape
    L = int(W * 0.22 * w)
    acc = np.zeros_like(arr, dtype=np.float32)
    n = 12
    for i in range(n):
        sh = int(L * i / (n - 1)) * direction
        acc += np.roll(arr, sh, axis=1)
    out = acc / n
    shift = int(W * 0.08 * w) * direction
    out = np.roll(out, shift, axis=1)
    return out

# ------------------------------------------------------------------ audio
SR = 48000
def tone_env(n, a=0.005, r=0.2):
    t = np.arange(n) / SR
    return np.minimum(1, t / a) * np.exp(-t / r)

def lowpass(x, cutoff):
    # one-pole
    a = math.exp(-2 * math.pi * cutoff / SR)
    y = np.empty_like(x); acc = 0.0
    # vectorised via scipy if available
    try:
        from scipy.signal import lfilter
        return lfilter([1 - a], [1, -a], x)
    except Exception:
        for i, v in enumerate(x): acc = (1 - a) * v + a * acc; y[i] = acc
        return y

def bandpass(x, lo, hi):
    from scipy.signal import butter, sosfilt
    sos = butter(4, [lo, hi], btype='band', fs=SR, output='sos')
    return sosfilt(sos, x)

def build_audio(dur, events, out_wav):
    from scipy.io import wavfile
    rng = np.random.default_rng(3)
    N = int(dur * SR)
    mix = np.zeros(N)
    # voice
    tmp = os.path.join(REPO, 'build', 'voice.wav')
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', VOICE, '-ac', '1', '-ar', str(SR), tmp], check=True)
    sr, v = wavfile.read(tmp); v = v.astype(np.float64) / 32768
    v = v / (np.abs(v).max() + 1e-9) * 0.89
    voice = np.zeros(N); voice[:min(N, len(v))] = v[:N]
    # room tone (very quiet brown noise)
    room = np.cumsum(rng.standard_normal(N)); room -= lowpass(room, 2.0); room = lowpass(room, 400)
    room = room / (np.abs(room).max() + 1e-9) * 0.018
    mix += room
    # eerie music bed: low drone + minor-third pad + slow shimmer
    t = np.arange(N) / SR
    pad = np.zeros(N)
    for f, a in ((55.0, 0.5), (65.4, 0.32), (82.4, 0.28), (110.0, 0.18), (130.8, 0.1)):
        pad += a * np.sin(2 * np.pi * f * t + 0.3 * np.sin(2 * np.pi * 0.07 * t)) * (0.75 + 0.25 * np.sin(2 * np.pi * 0.11 * t + f))
    sh = np.sin(2 * np.pi * 1318.5 * t) * 0.03 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.23 * t)) + np.sin(2 * np.pi * 987.8 * t) * 0.02 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.17 * t + 1))
    music = pad + sh
    music = lowpass(music, 1800)
    fade = np.minimum(1, t / 1.0) * np.minimum(1, (dur - t) / 1.2)
    music = music / np.abs(music).max() * 0.085 * fade
    mix += music
    def add(x, at):
        i = int(at * SR)
        if i >= N: return
        n = min(len(x), N - i); mix[i:i + n] += x[:n]
    # footsteps on the stairs
    for fr in events.get('steps', []):
        n = int(0.18 * SR)
        thump = np.sin(2 * np.pi * 70 * np.arange(n) / SR) * tone_env(n, 0.002, 0.04)
        scuff = bandpass(rng.standard_normal(n), 300, 2500) * tone_env(n, 0.001, 0.025)
        add(0.22 * thump + 0.08 * scuff * rng.uniform(0.7, 1.2), fr / FPS + rng.uniform(-0.01, 0.01))
    # door creaks
    def creak(length, base):
        n = int(length * SR); tt = np.arange(n) / SR
        f = base * (1 + 0.25 * np.sin(2 * np.pi * 1.3 * tt) + 0.1 * rng.standard_normal(n).cumsum() / np.sqrt(n))
        ph = 2 * np.pi * np.cumsum(f) / SR
        saw = (ph / (2 * np.pi)) % 1.0 * 2 - 1
        stick = (rng.random(n) < 0.004).astype(float)
        x = bandpass(saw * (0.6 + 0.4 * np.sin(2 * np.pi * 7 * tt)), 400, 3500) + bandpass(stick, 800, 4000) * 0.5
        env = np.minimum(1, tt / 0.05) * np.minimum(1, (length - tt) / 0.15)
        return x * env / (np.abs(x).max() + 1e-9)
    for fr in events.get('creak', []): add(0.07 * creak(0.7, 260), fr / FPS)
    for fr in events.get('creak_slow', []): add(0.08 * creak(1.4, 150), fr / FPS)
    # low thud on the cut to black
    if 'black' in events:
        n = int(1.2 * SR); tt = np.arange(n) / SR
        th = np.sin(2 * np.pi * (48 - 10 * tt) * tt) * np.exp(-tt / 0.28) + 0.3 * lowpass(rng.standard_normal(n), 200) * np.exp(-tt / 0.08)
        add(0.42 * th / np.abs(th).max(), events['black'] / FPS)
    # faint police radio in line 7
    for fr in events.get('radio', []):
        n = int(1.6 * SR); tt = np.arange(n) / SR
        chat = bandpass(rng.standard_normal(n), 500, 2600) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 3.1 * tt + rng.random() * 6)))
        chat *= (0.6 + 0.4 * np.sin(2 * np.pi * 5.5 * tt))
        beep_n = int(0.09 * SR); beep = np.sin(2 * np.pi * 1450 * np.arange(beep_n) / SR) * 0.6
        x = np.zeros(n); x[:beep_n] += beep; x += chat * np.minimum(1, (tt - 0.12).clip(0) / 0.05) * np.minimum(1, (1.6 - tt) / 0.1)
        x[-int(0.15 * SR):] += bandpass(rng.standard_normal(int(0.15 * SR)), 1000, 4000) * 0.8
        add(0.03 * x / np.abs(x).max(), fr / FPS)
    # duck everything under the voice a little; voice loudest
    env = np.abs(voice); env = lowpass(env, 6.0); env = env / (env.max() + 1e-9)
    mix *= (1 - 0.45 * np.clip(env * 3, 0, 1))
    final = voice + mix
    final = final / max(1.0, np.abs(final).max() / 0.97)
    wavfile.write(out_wav, SR, (final * 32767).astype(np.int16))

def load_events():
    ev = {}
    for p in glob.glob(os.path.join(REPO, 'build', 'events_*.json')):
        for k, v in json.load(open(p)).items():
            if isinstance(v, list): ev.setdefault(k, []).extend(v)
            else: ev[k] = v
    # dedupe
    for k in list(ev):
        if isinstance(ev[k], list): ev[k] = sorted(set(ev[k]))
    return ev

# ------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('frames'); ap.add_argument('out')
    ap.add_argument('--start', type=int, default=0); ap.add_argument('--end', type=int, default=TOTAL_FRAMES - 1)
    ap.add_argument('--upscale', nargs=2, type=int, default=None)
    a = ap.parse_args()
    groups = caption_groups()
    black = load_events().get('black', None)
    tmpdir = os.path.join(REPO, 'build', 'post_' + os.path.basename(a.out).split('.')[0])
    os.makedirs(tmpdir, exist_ok=True)
    for f in range(a.start, a.end + 1):
        src = os.path.join(a.frames, f'{f:04d}.png')
        img = Image.open(src).convert('RGB')
        W, H = img.size
        scale = W / 720.0
        arr = np.asarray(img).astype(np.float32)
        if black is not None and black <= f <= SHOTS['s6'][1]:
            arr[:] = 0
        w, dr = whip_amount(f)
        arr = whip(arr, w, dr)
        img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert('RGBA')
        for text, f0, f1, style in POPUPS:
            if f0 <= f <= f1: draw_popup(img, text, f, f0, f1, scale, style)
        t = f / FPS
        for t0, t1, text, ws in groups:
            if t0 <= t < t1:
                draw_caption(img, text, t, t0, scale); break
        img.convert('RGB').save(os.path.join(tmpdir, f'{f:04d}.png'))
    dur = (a.end - a.start + 1) / FPS
    wav = os.path.join(REPO, 'build', 'mix.wav')
    full = TOTAL_FRAMES / FPS
    build_audio(full, load_events(), wav)
    vf = []
    if a.upscale: vf = ['-vf', f'scale={a.upscale[0]}:{a.upscale[1]}:flags=lanczos']
    cmd = ['ffmpeg', '-loglevel', 'error', '-y', '-framerate', str(FPS), '-start_number', str(a.start), '-i', os.path.join(tmpdir, '%04d.png'),
           '-ss', f'{a.start / FPS:.4f}', '-t', f'{dur:.4f}', '-i', wav] + vf + \
          ['-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', a.out]
    subprocess.run(cmd, check=True)
    print('wrote', a.out)

if __name__ == '__main__':
    main()
