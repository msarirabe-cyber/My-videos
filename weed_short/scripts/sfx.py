"""Synthesised sound effects (no music) + voice track.  python3 sfx.py <until_seconds>
Writes build/voice.wav, build/sfx.wav (48 kHz stereo) - all SFX are generated here (no third-party audio)."""
import sys, os, json, subprocess, wave
import numpy as np
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = os.path.join(R, 'build'); os.makedirs(B, exist_ok=True)
SR = 48000
DUR = float(sys.argv[1]) if len(sys.argv) > 1 else 19.5
rng = np.random.default_rng(3)
N = int(DUR * SR)
L = np.zeros(N); Rr = np.zeros(N)


def env(n, a=0.005, r=0.05):
    e = np.ones(n); na, nr = int(a * SR), int(r * SR)
    if na: e[:na] = np.linspace(0, 1, na)
    if nr: e[-nr:] *= np.linspace(1, 0, nr)
    return e


def bandnoise(n, lo, hi):
    x = rng.standard_normal(n)
    X = np.fft.rfft(x); f = np.fft.rfftfreq(n, 1 / SR)
    X[(f < lo) | (f > hi)] = 0
    y = np.fft.irfft(X, n); return y / (np.abs(y).max() + 1e-9)


def add(t, sig, gain=1.0, pan=0.0):
    i = int(t * SR); j = min(N, i + len(sig))
    if i >= N: return
    s = sig[:j - i] * gain
    L[i:j] += s * (1 - max(0, pan)); Rr[i:j] += s * (1 + min(0, pan))


def rustle(dur, density=60):
    """crinkly plastic: many tiny high-band crackles"""
    n = int(dur * SR); y = np.zeros(n)
    for _ in range(int(dur * density)):
        k = int(rng.uniform(0.002, 0.02) * SR); p = rng.integers(0, max(1, n - k))
        y[p:p + k] += bandnoise(k, 2500, 12000) * np.exp(-np.linspace(0, 6, k)) * rng.uniform(0.2, 1)
    return y * env(n, 0.02, 0.08) / (np.abs(y).max() + 1e-9)


def sniff(dur=0.45):
    n = int(dur * SR); y = bandnoise(n, 900, 5000) * np.sin(np.linspace(0, np.pi, n)) ** 1.5
    return y * 0.6


def cough():
    n = int(0.28 * SR)
    burst = bandnoise(n, 150, 2500) * np.exp(-np.linspace(0, 7, n))
    tone = np.sin(2 * np.pi * np.cumsum(np.linspace(230, 140, n)) / SR) * np.exp(-np.linspace(0, 9, n))
    return (burst * 0.8 + tone * 0.5) * env(n, 0.004, 0.05)


def dtmf(lo, hi, dur=0.13):
    n = int(dur * SR); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * lo * t) + np.sin(2 * np.pi * hi * t)) * 0.3 * env(n, 0.004, 0.01)


def siren(dur):
    n = int(dur * SR); t = np.arange(n) / SR
    f = 950 + 350 * np.sin(2 * np.pi * 0.9 * t)
    y = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.25 + np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.4
    return y * env(n, 0.15, 0.4)


def thud(f0=70, dur=0.25, click=0.3):
    n = int(dur * SR); t = np.arange(n) / SR
    y = np.sin(2 * np.pi * f0 * t) * np.exp(-t * 18) + bandnoise(n, 200, 3000) * np.exp(-t * 60) * click
    return y


def metal_click():
    n = int(0.09 * SR); t = np.arange(n) / SR
    y = sum(np.sin(2 * np.pi * f * t) * np.exp(-t * d) for f, d in ((2900, 60), (4700, 90), (6300, 120)))
    return (y + bandnoise(n, 3000, 12000) * np.exp(-t * 200)) * 0.4


def whoosh(dur=0.5):
    n = int(dur * SR); y = bandnoise(n, 300, 2500) * np.sin(np.linspace(0, np.pi, n)) ** 2
    return y * 0.5


def engine(dur, rise=True):
    n = int(dur * SR); t = np.arange(n) / SR
    f = 45 + (25 * t / dur if rise else 0)
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.5 + np.sin(2 * np.pi * np.cumsum(2 * f) / SR) * 0.25 + bandnoise(n, 60, 400) * 0.3
    return y * env(n, 0.2, 0.5)


# ---- events (seconds; word times from Whisper -> words.json)
EV = [
    (0.05, rustle(0.75), 0.35, 0.2),        # proudly shakes the bag up ("He bought weed")
    (1.25, rustle(0.45, 40), 0.3, 0.2),     # bag up to the nose
    (1.62, sniff(), 0.5, 0.0),              # sniff
    (3.05, cough(), 0.7, 0.0), (3.38, cough(), 0.6, 0.0),   # coughs ("bad weed")
    (3.1, rustle(0.5, 30), 0.2, 0.2),       # bag shakes in his fingers
    (4.40, dtmf(852, 1477), 0.6, -0.2), (4.62, dtmf(697, 1209), 0.6, -0.2), (4.84, dtmf(697, 1209), 0.6, -0.2),  # 9-1-1
    (5.20, rustle(1.4, 80), 0.45, 0.25),    # angrily shakes the bag at the phone
    (7.3, engine(2.9), 0.35, 0.0),          # police car driving ("the police")
    (8.75, siren(1.4), 0.25, -0.2),         # short siren as they come to his house
    (10.2, thud(70, 0.25), 0.6, 0.1), (10.32, thud(65, 0.25), 0.5, -0.1),   # car doors
    (10.6, thud(110, 0.18, 0.6), 0.35, 0.0), (10.78, thud(110, 0.18, 0.6), 0.35, 0.0),   # knock-knock on the door frame
    (11.0, rustle(0.5, 50), 0.4, 0.0),      # bag changes hands
    (12.35, rustle(0.45, 40), 0.4, 0.1),    # drops into the evidence bag
    (12.6, whoosh(0.55), 0.35, -0.2),       # sad little bye wave
    (13.0, metal_click(), 0.8, 0.0),        # handcuff click
    (14.1, thud(70, 0.25), 0.55, 0.0),      # car door shuts
    (14.8, engine(4.7, True), 0.45, 0.0),   # car drives off
]
for t, sig, g, pan in EV:
    if t < DUR: add(t, sig, g, pan)

sfx = np.stack([L, Rr], 1)
sfx = sfx / max(1.0, np.abs(sfx).max() / 0.5)       # SFX peak <= -6 dBFS, voice stays loudest


def write(path, x):
    x = np.clip(x, -1, 1)
    with wave.open(path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((x * 32767).astype('<i2').tobytes())


write(os.path.join(B, 'sfx.wav'), sfx)
# voice: loud and clear - normalised over the WHOLE voice file to -14 LUFS, true peak -1 dB, then cut to length
# voice file is already dry (owner replaced it with a no-echo version) - no dereverb
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', os.path.join(R, 'weed_voice.mp3'),
                '-af', 'loudnorm=I=-14:TP=-1.0:LRA=11', '-ar', str(SR), '-ac', '2', os.path.join(B, 'voice_full.wav')], check=True)
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', os.path.join(B, 'voice_full.wav'), '-t', str(DUR),
                '-af', f'apad=whole_dur={DUR}', os.path.join(B, 'voice.wav')], check=True)
# SFX: ~12 dB under the voice (about -26 LUFS-ish), never above -12 dBFS peak
def lufs(path):
    out = subprocess.run(['ffmpeg', '-hide_banner', '-i', path, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
    return float([l for l in out.splitlines() if l.strip().startswith('I:')][-1].split()[1])
cur = lufs(os.path.join(B, 'sfx.wav'))
g = min(10 ** ((-26 - cur) / 20), 10 ** (-12 / 20) / max(1e-9, np.abs(sfx).max()))
write(os.path.join(B, 'sfx.wav'), sfx * g)
print('wrote voice.wav + sfx.wav', DUR, 's')
