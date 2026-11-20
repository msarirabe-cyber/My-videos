"""Synthesised sound design + mix with the voice (all procedural, no external samples)."""
import numpy as np, subprocess, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from timeline import SFX
SR = 48000
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
rng = np.random.default_rng(7)

def load_voice():
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", os.path.join(ROOT, "million_voice.mp3"), "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).copy()

def env(n, a=0.005, d=0.2):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d)

def tone(f, dur, d=0.3, a=0.004, harm=(1, 0.3, 0.1)):
    n = int(dur * SR); t = np.arange(n) / SR
    y = sum(h * np.sin(2 * np.pi * f * (i + 1) * t) for i, h in enumerate(harm))
    return y * env(n, a, d)

def noise(dur): return rng.standard_normal(int(dur * SR))

def lp(x, k):  # one-pole low-pass, k in (0,1)
    from scipy.signal import lfilter
    return lfilter([k], [1, -(1 - k)], x)

def hp(x, k): return x - lp(x, k)

def sfx(name):
    if name == "slap":
        n = noise(0.25) * env(int(0.25 * SR), 0.001, 0.035)
        thump = tone(90, 0.25, 0.06, 0.001, (1,))
        return 0.9 * hp(n, 0.15) + 0.8 * thump
    if name == "doors":
        n = noise(1.1); e = np.sin(np.linspace(0, np.pi, len(n))) ** 2
        return 0.35 * lp(n, 0.05) * e + 0.25 * tone(60, 1.1, 0.8, 0.2, (1,))
    if name == "cart_rattle":
        out = np.zeros(int(1.3 * SR))
        for k in range(26):
            p = int(k * 0.05 * SR + rng.integers(0, 600)); b = hp(noise(0.03), 0.3) * env(int(0.03 * SR), 0.001, 0.008)
            out[p:p + len(b)] += b * 0.6
        return out
    if name == "record_scratch":
        dur = 0.55; t = np.arange(int(dur * SR)) / SR
        f = 900 * np.exp(-t * 4) + 150
        ph = 2 * np.pi * np.cumsum(f) / SR
        return 0.5 * np.sign(np.sin(ph)) * np.exp(-t * 3) * 0.6 + 0.4 * hp(noise(dur), 0.2) * np.exp(-t * 5)
    if name == "phone_ring":
        dur = 1.2; t = np.arange(int(dur * SR)) / SR
        y = (np.sin(2 * np.pi * 440 * t) + np.sin(2 * np.pi * 480 * t)) * (np.sin(2 * np.pi * 20 * t) > 0)
        return 0.3 * y * (t < 0.9) * np.minimum(1, (0.9 - t) * 30).clip(0, 1)
    if name == "police_radio":
        dur = 1.1; n = hp(lp(noise(dur), 0.3), 0.05)
        t = np.arange(len(n)) / SR
        chirp = 0.3 * np.sin(2 * np.pi * 1200 * t) * (t < 0.08)
        burst = 0.25 * n * ((t > 0.1) & (t < 0.9)) * (0.6 + 0.4 * np.sin(2 * np.pi * 7 * t))
        return chirp + burst
    if name == "cuffs":
        out = np.zeros(int(0.5 * SR))
        for p0 in (0.0, 0.09, 0.18):
            b = tone(3200, 0.08, 0.02, 0.0005, (1, 0.6, 0.3)) + 0.4 * hp(noise(0.08), 0.4) * env(int(0.08 * SR), 0.0005, 0.01)
            p = int(p0 * SR); out[p:p + len(b)] += b * 0.5
        return out
    if name == "click":
        a = 0.7 * hp(noise(0.06), 0.4) * env(int(0.06 * SR), 0.0005, 0.006); return a + 0.4 * tone(1800, 0.06, 0.015, 0.0005, (1,))[:len(a)]
    if name == "beep":
        return 0.25 * tone(1850, 0.12, 0.5, 0.002, (1,)) * (np.arange(int(0.12 * SR)) < 0.09 * SR)
    if name == "tick":
        return 0.3 * hp(noise(0.015), 0.4) * env(int(0.015 * SR), 0.0005, 0.004)
    raise KeyError(name)

def music(total):
    """Dry deadpan comedy bed: plucky staccato bass + muted mallet, 104 bpm."""
    out = np.zeros(int(total * SR)); beat = 60 / 104
    bass = [48, 48, 55, 55, 53, 53, 50, 52]     # C C G G F F D E (midi)
    mel = [72, None, 71, None, 69, 67, None, 64, 65, None, 67, None, 64, None, 62, None]
    m2f = lambda m: 440 * 2 ** ((m - 69) / 12)
    i = 0; t = 0.0
    while t < total:
        p = int(t * SR)
        b = 0.30 * tone(m2f(bass[i % 8] - 12), beat * 0.9, 0.12, 0.003, (1, 0.5, 0.25))
        out[p:p + len(b)] += b[:len(out) - p]
        for h in (0, 1):
            m = mel[(2 * i + h) % 16]
            if m is not None:
                ph = int((t + h * beat / 2) * SR)
                k = 0.10 * tone(m2f(m), beat * 0.45, 0.07, 0.002, (1, 0.15, 0.05))
                if ph < len(out): out[ph:ph + len(k)] += k[:len(out) - ph]
        i += 1; t += beat
    return out

def ambience(total, beeps=None):
    n = int(total * SR); t = np.arange(n) / SR
    hum = 0.02 * np.sin(2 * np.pi * 120 * t) + 0.015 * lp(noise(total)[:n], 0.02)
    out = hum
    for bt in (beeps or []):
        b = sfx("beep"); p = int(bt * SR)
        if 0 <= p < n: out[p:p + len(b)] += b[:n - p] * 0.5
    return out

def mix(path, t_start, dur, slap_t=0.6, extra=None):
    total = 34.0
    v = load_voice(); voice = np.zeros(int(total * SR)); voice[:len(v)] = v[:len(voice)]
    voice *= 0.9 / (np.abs(voice).max() + 1e-9)
    mus = music(total)
    # duck music under the voice
    envv = lp(np.abs(voice), 0.0005); duck = 1 - 0.55 * np.clip(envv / (envv.max() + 1e-9) * 4, 0, 1)
    beeps = [1.6, 3.9, 12.7, 16.6, 18.9, 30.4]
    amb = ambience(total, beeps)
    fx = np.zeros(int(total * SR))
    events = [(n, (slap_t if t is None else t), g) for n, t, g in SFX] + (extra or [])
    for name, t, g in events:
        s = sfx(name); p = int(t * SR)
        if 0 <= p < len(fx): fx[p:p + len(s)] += g * s[:len(fx) - p]
    out = voice + 0.22 * mus * duck + 0.6 * amb + 0.55 * fx
    out = out[int(t_start * SR):int((t_start + dur) * SR)]
    out = np.tanh(out * 1.1) * 0.95
    st = np.stack([out, out], 1).astype(np.float32)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", path],
                   input=st.tobytes(), check=True)
