"""Synthesise music bed + sound effects and mix them under the voice.
usage: python3 sound.py voice.mp3 out.wav [duration_s]"""
import sys, subprocess, numpy as np, wave
sys.path.insert(0, __file__.rsplit('/', 1)[0])
from timeline import SFX, HUM, TOTAL

SR = 48000
rng = np.random.default_rng(4)


def t_(d):
    return np.arange(int(d * SR)) / SR


def env(n, a=0.005, r=0.1, sus=None):
    e = np.ones(n)
    na = max(1, int(a * SR)); nr = max(1, int(r * SR))
    e[:na] = np.linspace(0, 1, na)
    if nr < n:
        e[-nr:] *= np.linspace(1, 0, nr)
    return e


def lp(x, a):
    """one-pole low-pass, a in (0,1): smaller = darker"""
    y = np.empty_like(x); acc = 0.0
    for i in range(len(x)):
        acc += a * (x[i] - acc); y[i] = acc
    return y


def lpf(x, cutoff):
    # fast FFT low-pass
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    X[f > cutoff] *= np.exp(-(f[f > cutoff] - cutoff) / (cutoff * 0.3))
    return np.fft.irfft(X, len(x))


def hpf(x, cutoff):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    X[f < cutoff] *= (f[f < cutoff] / cutoff) ** 2
    return np.fft.irfft(X, len(x))


def noise(d):
    return rng.standard_normal(int(d * SR))


# ------------------------------------------------------------------ effects
def fx(kind):
    if kind == 'boom':
        t = t_(1.0); f = 90 * np.exp(-t * 4) + 40
        x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 4)
        x += lpf(noise(1.0), 900) * np.exp(-t * 12) * 0.5
        return x
    if kind == 'pop':
        t = t_(0.15); f = 900 * np.exp(-t * 30) + 300
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 30)
    if kind == 'whoosh':
        d = 0.45; t = t_(d); n = noise(d)
        x = lpf(n, 2500) * np.sin(np.pi * t / d) ** 2
        return hpf(x, 300) * 0.8
    if kind == 'wind':
        d = 3.0; t = t_(d)
        return lpf(noise(d), 600) * (0.5 + 0.5 * np.sin(np.pi * t / d)) * 0.5
    if kind == 'wink':
        t = t_(0.35)
        return (np.sin(2 * np.pi * 2400 * t) + 0.5 * np.sin(2 * np.pi * 3600 * t)) * np.exp(-t * 14) * 0.5
    if kind == 'ding':
        t = t_(1.2)
        return sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t * dcy) for f, a, dcy in
                   ((1568, 1.0, 3), (3136, 0.4, 5), (4704, 0.2, 7), (2093, 0.3, 4)))
    if kind == 'dundun':
        out = np.zeros(int(1.6 * SR))
        for st, f0 in ((0.0, 98), (0.42, 92.5)):
            t = t_(0.9 if st else 0.4)
            tone = sum(np.sin(2 * np.pi * f0 * h * t) / h for h in range(1, 7)) * np.exp(-t * (2.5 if st else 6))
            i = int(st * SR); out[i:i + len(tone)] += tone
        return out * 0.7
    if kind == 'phone':
        out = np.zeros(int(2.1 * SR))
        for st in (0.0, 1.1):
            t = t_(0.8)
            r = np.sin(2 * np.pi * 480 * t) + np.sin(2 * np.pi * 440 * t)
            r *= (np.sign(np.sin(2 * np.pi * 20 * t)) + 1) / 2
            i = int(st * SR); out[i:i + len(r)] += r * 0.4
        return out
    if kind == 'snap':
        t = t_(0.12)
        return hpf(noise(0.12), 1500) * np.exp(-t * 60) * 1.4
    if kind == 'cash':
        out = np.zeros(int(2.2 * SR))
        for k in range(7):
            t = t_(0.25); x = hpf(noise(0.25), 2000) * np.exp(-t * 25) * 0.5
            i = int(k * 0.3 * SR); out[i:i + len(x)] += x
        t = t_(1.0); bell = (np.sin(2 * np.pi * 2637 * t) + 0.6 * np.sin(2 * np.pi * 3951 * t)) * np.exp(-t * 4)
        i = int(1.7 * SR); out[i:i + len(bell)][:len(out) - i] += bell[:len(out) - i] * 0.7
        return out
    if kind == 'sparks':
        d = 2.4; x = np.zeros(int(d * SR))
        for k in range(60):
            i = int(rng.uniform(0, d - 0.05) * SR); n = int(0.03 * SR)
            x[i:i + n] += hpf(noise(0.03), 3000) * np.exp(-np.arange(n) / n * 5) * rng.uniform(0.3, 1)
        return x
    if kind == 'laser':
        out = np.zeros(int(1.5 * SR))
        for k in range(3):
            t = t_(0.3); f = 2200 * np.exp(-t * 9) + 300
            x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 6) * 0.5
            i = int(k * 0.45 * SR); out[i:i + len(x)] += x
        return out
    if kind == 'siren':
        d = 2.2; t = t_(d); f = 700 + 350 * np.sin(2 * np.pi * 1.6 * t)
        x = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.25 + np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.3
        return lpf(x, 3500) * env(len(t), 0.05, 0.3)
    if kind == 'spit':
        d = 0.5; t = t_(d)
        return lpf(noise(d), 3000) * np.exp(-t * 7) * (1 + 0.5 * np.sin(2 * np.pi * 30 * t)) * 0.8
    if kind == 'steps':
        out = np.zeros(int(2.0 * SR))
        for k in range(8):
            t = t_(0.12); x = lpf(noise(0.12), 700) * np.exp(-t * 40) + np.sin(2 * np.pi * 80 * t) * np.exp(-t * 30)
            i = int(k * 0.24 * SR); out[i:i + len(x)] += x * 0.8
        return out
    if kind == 'thud':
        t = t_(0.4)
        return (np.sin(2 * np.pi * 70 * t) + lpf(noise(0.4), 400)) * np.exp(-t * 14)
    if kind == 'fan_on':
        d = 2.4; t = t_(d)
        blade = 0.3 * np.sin(2 * np.pi * np.cumsum(30 + 30 * np.minimum(t / 0.6, 1)) / SR)
        return (lpf(noise(d), 1200) * 0.5 + blade) * env(len(t), 0.3, 0.6) * 0.6
    if kind == 'robots':
        d = 3.2; x = np.zeros(int(d * SR))
        for k in range(5):
            t = t_(0.45); f = 300 + 250 * np.sin(np.pi * t / 0.45)
            s = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.15
            i = int(k * 0.62 * SR); x[i:i + len(s)] += lpf(s, 1800) * env(len(s), 0.03, 0.1)
        return x
    if kind == 'belt_on':
        return np.zeros(10)
    raise KeyError(kind)


def hum(n):
    t = np.arange(n) / SR
    x = 0.15 * np.sin(2 * np.pi * 60 * t) + 0.08 * np.sin(2 * np.pi * 120 * t)
    x += lpf(noise(n / SR), 400) * 0.25
    x += 0.05 * np.sin(2 * np.pi * 8 * t) * lpf(noise(n / SR), 900)   # roller clatter
    return x


# ------------------------------------------------------------------ music
def music(n):
    bpm = 118; beat = 60 / bpm
    out = np.zeros(n)
    prog = [(48, 52, 55), (43, 47, 50), (45, 48, 52), (41, 45, 48)]   # C G Am F (MIDI)
    def mtof(m): return 440 * 2 ** ((m - 69) / 12)
    nb = int(n / SR / beat) + 1
    for b in range(nb):
        i = int(b * beat * SR)
        chord = prog[(b // 4) % 4]
        # kick on every beat
        t = t_(0.25); k = np.sin(2 * np.pi * np.cumsum(120 * np.exp(-t * 20) + 45) / SR) * np.exp(-t * 12)
        seg = out[i:i + len(k)]; seg += k[:len(seg)] * 0.55
        # clap on 2 and 4
        if b % 2 == 1:
            t = t_(0.15); c = hpf(noise(0.15), 1200) * np.exp(-t * 30) * 0.3
            seg = out[i:i + len(c)]; seg += c[:len(seg)]
        # bouncy bass on the off-beats
        for half, note in ((0.0, chord[0] - 12), (0.5, chord[0])):
            j = int((b + half) * beat * SR); t = t_(beat * 0.45)
            f = mtof(note); bs = (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(4 * np.pi * f * t)) * np.exp(-t * 6) * 0.35
            seg = out[j:j + len(bs)]; seg += bs[:len(seg)]
        # marimba arpeggio in 8ths
        for q in range(2):
            j = int((b + q * 0.5) * beat * SR); t = t_(0.3)
            note = chord[(b * 2 + q) % 3] + 24
            f = mtof(note); m = (np.sin(2 * np.pi * f * t) + 0.25 * np.sin(2 * np.pi * 4 * f * t)) * np.exp(-t * 14) * 0.22
            seg = out[j:j + len(m)]; seg += m[:len(seg)]
        # hats
        for q in range(2):
            j = int((b + q * 0.5 + 0.25) * beat * SR); t = t_(0.05)
            h = hpf(noise(0.05), 6000) * np.exp(-t * 80) * 0.12
            seg = out[j:j + len(h)]; seg += h[:len(seg)]
    return out


def main():
    voice_path, out_path = sys.argv[1], sys.argv[2]
    dur = float(sys.argv[3]) if len(sys.argv) > 3 else TOTAL
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', voice_path, '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'],
                         capture_output=True, check=True).stdout
    voice = np.frombuffer(raw, np.float32).astype(np.float64)
    n = int(dur * SR)
    mix_v = np.zeros(n); mix_v[:min(n, len(voice))] = voice[:n]
    bed = music(n) * 0.11
    sfx = np.zeros(n)
    for t, kind, g in SFX:
        if t >= dur:
            continue
        x = fx(kind) * g
        i = int(t * SR); m = min(len(x), n - i)
        sfx[i:i + m] += x[:m]
    h = hum(n)
    hm = np.zeros(n)
    for a, b in HUM:
        i0, i1 = int(a * SR), min(n, int(b * SR))
        if i1 > i0:
            w = np.ones(i1 - i0); r = min(len(w) // 2, int(0.15 * SR))
            w[:r] = np.linspace(0, 1, r); w[-r:] = np.linspace(1, 0, r)
            hm[i0:i1] = w
    amb = h * hm * 0.10
    # duck music + sfx slightly under the voice
    venv = np.convolve(np.abs(mix_v), np.ones(4800) / 4800, mode='same')
    duck = 1 - 0.45 * np.clip(venv / (venv.max() * 0.3 + 1e-9), 0, 1)
    mix = mix_v * 1.0 + (bed + amb) * duck + sfx * 0.32
    mix /= max(1.0, np.abs(mix).max() / 0.95)
    st = np.stack([mix, mix], 1)
    st = (st * 32767).astype(np.int16)
    with wave.open(out_path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(st.tobytes())
    print('wrote', out_path, dur)


if __name__ == '__main__':
    main()
