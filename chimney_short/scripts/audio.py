"""Chimney Short sound: voice + procedural sound effects (NO music - the owner adds it in editing).
Writes the full mix, and stems: voice only, sfx only."""
import numpy as np, subprocess, os, json
from scipy.signal import lfilter, butter, sosfilt
SR = 48000
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
rng = np.random.default_rng(11)
M = json.load(open(os.path.join(ROOT, "build", "words.json")))["marks"]

def load_voice():
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", os.path.join(ROOT, "chimney_voice.mp3"), "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).copy()

def N(d): return rng.standard_normal(int(d * SR))
def env(n, a=0.005, d=0.2): t = np.arange(n) / SR; return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d)
def bp(x, lo, hi, order=2): return sosfilt(butter(order, [lo, hi], "bandpass", fs=SR, output="sos"), x)
def lpf(x, f): return sosfilt(butter(2, f, "lowpass", fs=SR, output="sos"), x)
def hpf(x, f): return sosfilt(butter(2, f, "highpass", fs=SR, output="sos"), x)
def tone(f, d, dec=0.3, a=0.003, harm=(1,)):
    n = int(d * SR); t = np.arange(n) / SR
    return sum(h * np.sin(2 * np.pi * f * (i + 1) * t) for i, h in enumerate(harm)) * env(n, a, dec)

def crickets(d):
    n = int(d * SR); t = np.arange(n) / SR; out = np.zeros(n)
    for k, (f, rate, ph) in enumerate(((4400, 2.6, 0.0), (4750, 2.1, 0.7), (4100, 3.0, 1.9))):
        gate = (np.sin(2 * np.pi * rate * t + ph) > 0.55).astype(float)
        trill = (np.sin(2 * np.pi * 45 * t) > 0).astype(float)
        out += 0.025 * np.sin(2 * np.pi * f * t) * lpf(gate * trill, 400)
    return out

def traffic(d):
    n = int(d * SR); t = np.arange(n) / SR
    rumble = lpf(N(d)[:n], 180) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.07 * t) ** 2)
    hiss = bp(N(d)[:n], 400, 1500) * 0.15 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.11 * t + 1) ** 4)
    return 0.05 * (rumble + hiss)

def breathing(d, rate=0.75, gain=0.06):
    n = int(d * SR); t = np.arange(n) / SR
    cyc = (t * rate) % 1.0
    e = np.where(cyc < 0.4, np.sin(np.pi * cyc / 0.4), np.where(cyc < 0.85, 0.8 * np.sin(np.pi * (cyc - 0.4) / 0.45), 0)) ** 2
    return gain * bp(N(d)[:n], 300, 2400) * e

def step():  # sneaker on concrete: soft thud + scuff
    return 0.35 * lpf(N(0.09), 300) * env(int(0.09 * SR), 0.002, 0.02) + 0.06 * bp(N(0.09), 1500, 5000) * env(int(0.09 * SR), 0.005, 0.03)

def clank():  # aluminium ladder rung
    return tone(1180, 0.25, 0.06, 0.001, (1, 0.5, 0.35, 0.2)) * 0.25 + 0.15 * hpf(N(0.25), 2000) * env(int(0.25 * SR), 0.001, 0.01)

def scrape(d, gain=0.25):  # cloth/body on brick
    n = int(d * SR); x = bp(N(d)[:n], 500, 3500) * (0.6 + 0.4 * lpf(np.abs(N(d)[:n]), 25) * 3)
    return gain * x * np.minimum(1, np.minimum(np.arange(n), n - np.arange(n)) / (0.04 * SR))

def grunt(d=0.35, f0=120):
    n = int(d * SR); t = np.arange(n) / SR
    saw = 2 * ((f0 * (1 - 0.15 * t / d) * t) % 1) - 1
    v = bp(saw, 250, 900) + 0.5 * bp(saw, 1000, 1600)
    return 0.22 * v * np.sin(np.pi * np.clip(t / d, 0, 1)) ** 0.7

def thud():
    n = int(0.3 * SR); return 0.6 * lpf(N(0.3), 120)[:n] * env(n, 0.002, 0.06) + 0.3 * tone(55, 0.3, 0.08)[:n]

def dtmf(k):
    rows = (697, 770, 852, 941); cols = (1209, 1336, 1477)
    f1, f2 = rows[k % 4], cols[k % 3]; n = int(0.12 * SR); t = np.arange(n) / SR
    return 0.12 * (np.sin(2 * np.pi * f1 * t) + np.sin(2 * np.pi * f2 * t)) * env(n, 0.002, 0.2)

def ringback(d=1.0):
    n = int(d * SR); t = np.arange(n) / SR
    return 0.05 * (np.sin(2 * np.pi * 440 * t) + np.sin(2 * np.pi * 480 * t)) * (t < 0.8)

def siren(d=2.2):
    n = int(d * SR); t = np.arange(n) / SR
    f = 950 + 450 * np.sin(2 * np.pi * 0.55 * t - 1.2)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return 0.13 * (np.sin(ph) + 0.3 * np.sin(2 * ph)) * np.minimum(1, t / 0.3) * np.minimum(1, (d - t) / 0.5)

def radio(d=1.0):
    n = int(d * SR); t = np.arange(n) / SR
    chirp = 0.18 * np.sin(2 * np.pi * 1250 * t) * (t < 0.07)
    burst = 0.16 * bp(N(d)[:n], 500, 2600) * ((t > 0.1) & (t < d - 0.1)) * (0.55 + 0.45 * np.sin(2 * np.pi * 6.5 * t))
    return chirp + burst

def brick_pull():
    a = 0.3 * bp(N(0.35), 300, 2500) * env(int(0.35 * SR), 0.01, 0.12); b = 0.4 * tone(420, 0.2, 0.03, 0.001, (1, 0.6, 0.4))
    a[:len(b)] += b; return a

def cuff_click():
    out = np.zeros(int(0.45 * SR))
    for p0 in (0.0, 0.07, 0.14, 0.24):
        b = tone(3300, 0.07, 0.015, 0.0005, (1, 0.6, 0.3)) * 0.35 + 0.25 * hpf(N(0.07), 3000) * env(int(0.07 * SR), 0.0005, 0.008)
        p = int(p0 * SR); out[p:p + len(b)] += b
    return out

def shutter():
    a = 0.4 * hpf(N(0.05), 2500) * env(int(0.05 * SR), 0.0005, 0.006)
    b = 0.3 * hpf(N(0.06), 1800) * env(int(0.06 * SR), 0.0005, 0.008)
    out = np.zeros(int(0.2 * SR)); out[:len(a)] += a; p = int(0.09 * SR); out[p:p + len(b)] += b; return out

def bell():
    return sum(g * tone(f, 0.9, dec, 0.001) for f, g, dec in ((2100, 0.16, 0.35), (3350, 0.1, 0.25), (5150, 0.06, 0.15), (2160, 0.1, 0.3)))

def car_door():
    n = int(0.35 * SR); return 0.7 * lpf(N(0.35), 220)[:n] * env(n, 0.001, 0.05) + 0.15 * tone(140, 0.35, 0.05)[:n]

def drive_off(d=2.0):
    n = int(d * SR); t = np.arange(n) / SR
    f = 38 + 30 * np.clip(t / d, 0, 1) ** 0.8
    ph = 2 * np.pi * np.cumsum(f) / SR
    eng = (np.sin(ph) + 0.5 * np.sin(2 * ph) + 0.25 * np.sin(3 * ph)) * 0.18
    tires = 0.06 * bp(N(d)[:n], 200, 900)
    return (eng + tires) * np.minimum(1, t / 0.2) * (1 - 0.5 * t / d)

def sfx_track(total):
    n = int(total * SR); out = np.zeros(n)
    def add(x, at, g=1.0):
        p = int(at * SR)
        if p < 0: x = x[-p:]; p = 0
        if p < n: out[p:p + len(x)] += g * x[:n - p]
    sh = {k: v for k, v in json.load(open(os.path.join(ROOT, "build", "shots.json"))).items()}
    inside = [sh["s01"], (sh["s10"][0], sh["s16"][1])]
    # outdoor ambience: crickets + distant traffic, muffled while we are inside the chimney
    amb = crickets(total) + traffic(total)
    gainc = np.ones(n)
    for a, b in inside:
        gainc[int(a * SR):int(b * SR)] = 0.3
    gainc = lpf(gainc, 3)
    out += amb * gainc
    # breathing in the dark
    for a, b in inside:
        add(breathing(b - a, 0.8, 0.05), a)
    # sneaker steps on the sidewalk (shots 3 and 6)
    for a, b, rate in ((sh["s03"][0], sh["s03"][1], 1.3), (sh["s06"][0] + 0.3, sh["s06"][0] + 1.6, 1.4)):
        tt = a
        while tt < b: add(step(), tt, 0.9); tt += 1 / rate
    # ladder rattle while he climbs
    tt = sh["s06"][0] + (sh["s06"][1] - sh["s06"][0]) * 0.45
    while tt < sh["s06"][1]: add(clank(), tt, 0.8); tt += 0.42 + rng.uniform(-0.05, 0.05)
    # the dive + squeeze + slide: scrape, grunts, a thud when he jams
    add(grunt(0.3, 135), sh["s07"][0] + 0.45)
    add(scrape(1.4, 0.18), sh["s08"][0] + 0.2); add(grunt(0.45, 115), sh["s09"][0] + 0.3); add(scrape(1.2, 0.25), sh["s09"][0] + 0.2)
    add(scrape(1.0, 0.3), sh["s10"][0]); add(thud(), sh["s10"][0] + (sh["s10"][1] - sh["s10"][0]) * 0.55, 0.9)
    add(grunt(0.5, 100), M["stuck"] + 0.2)
    add(scrape(0.6, 0.2), M["up"] + 0.2); add(scrape(0.6, 0.2), M["down"] + 0.2)
    add(scrape(1.0, 0.15), M["phone"] - 0.3)
    # dialing 9-1-1, ringback
    for k, dt in enumerate((0.0, 0.22, 0.42)): add(dtmf((9, 1, 1)[k]), M["911"] + dt)
    add(ringback(), M["911"] + 0.8)
    # rescue: siren + radio, bricks pulled away, cuffs, phone photo, jingle bell, car door, drive off
    add(siren(2.3), sh["s17"][0] - 0.2, 0.9); add(radio(0.9), sh["s17"][0] + 0.7, 0.8)
    for dt in (0.35, 0.7, 1.0): add(brick_pull(), sh["s17"][0] + dt, 0.8)
    add(cuff_click(), sh["s18"][0] + (sh["s18"][1] - sh["s18"][0]) * 0.55)
    add(shutter(), sh["s19"][0] + (sh["s19"][1] - sh["s19"][0]) * 0.45)
    add(bell(), sh["s20"][0] + 0.55)
    add(car_door(), sh["s21"][0] + 0.05); add(drive_off(sh["s21"][1] - sh["s21"][0]), sh["s21"][0] + 0.25)
    return out

def to_file(path, x):
    st = np.stack([x, x], 1).astype(np.float32)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", path], input=st.tobytes(), check=True)

def mix(path, t_start, dur, voice_only_path=None, sfx_path=None):
    total = max(dur + t_start, 48.5)
    v = load_voice(); voice = np.zeros(int(total * SR)); voice[:len(v)] = v[:len(voice)]
    voice *= 0.89 / (np.abs(voice).max() + 1e-9)
    fx = sfx_track(total)
    # voice always loudest: duck effects under speech
    envv = lpf(np.abs(voice), 8); duck = 1 - 0.45 * np.clip(envv / (envv.max() + 1e-9) * 5, 0, 1)
    fxd = fx * duck
    a, b = int(t_start * SR), int((t_start + dur) * SR)
    out = voice + 0.75 * fxd
    pk = np.abs(out).max(); g = min(1.0, 0.95 / pk)
    to_file(path, (out * g)[a:b])
    if voice_only_path: to_file(voice_only_path, (voice * g)[a:b])
    if sfx_path: to_file(sfx_path, (0.75 * fx * g)[a:b])
