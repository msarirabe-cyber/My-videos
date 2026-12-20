"""hazel_eyes_short mix. v2: Solo's new recording is audio/voice_new.mp3 (used as is). Before it: (from six_million_short/audio/make_audio.py). Times = voice seconds of the ESTIMATED new script
(hz_words.json). Until Solo's new recording arrives, the voice is the old recording with 3.10 s of silence put in at
3.0 s where the three-nipples line will go (so the red hair line still says "fourteen hundred").
Old docstring follows.
Six million mix: Solo's voice (loudest) + soft numpy-made SFX + a soft music bed. 48 kHz mono-to-stereo wav.
Built like blue_eyes_short/audio/make_audio.py. All times are voice seconds (sm_words.json / PLAN.txt):
  whooshes on the camera travels: 0.0 fast pull-back from her eye, 3.9-5.3 glide north to the big man, 5.8 crane up,
  7.3-8.0 down into the phone, 9.3-10.6 long rising lift over the city, 11.0-11.9 dive down to the hand;
  soft 'ting' as each 3D number appears (2.15, 5.75, 9.4); a soft phone tap + tiny pop on 'Subscribed' (8.17);
  a small soft knock/creak as the ring finger lifts (12.9); a low 'uh-oh' sting + drone swell as the crowd stares
  (13.5, held to the end) while the music bed fades out under it.
usage: python3 make_audio.py OUT.wav"""
import os, sys, subprocess, numpy as np, wave
from scipy.signal import lfilter, butter
import json
SR = 48000
_W = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'hz_words.json')))
LAST = int(round((_W[-1][1] + 1.6) * 24)) + 1; DUR = LAST / 24 + 0.2     # = hz_scene.LAST
HERE = os.path.dirname(os.path.abspath(__file__))
N = int(DUR * SR); rng = np.random.default_rng(23)


def load_voice():
    new = f'{HERE}/voice_new.mp3'                     # Solo's new recording, when it arrives
    raw = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', new if os.path.exists(new) else f'{HERE}/voice.mp3', '-f', 's16le',
                          '-ac', '1', '-ar', str(SR), '-'], capture_output=True, check=True).stdout
    v = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
    if not os.path.exists(new):                       # placeholder: room for the three-nipples line
        cut = int(3.0 * SR); v = np.concatenate([v[:cut], np.zeros(int(3.10 * SR), np.float32), v[cut:]])
    out = np.zeros(N, np.float32); out[:min(N, len(v))] = v[:N]; return out
def bp(x, lo, hi, o=2):
    b, a = butter(o, [lo / (SR / 2), hi / (SR / 2)], 'band'); return lfilter(b, a, x).astype(np.float32)
def lowp(x, hi, o=2):
    b, a = butter(o, hi / (SR / 2)); return lfilter(b, a, x).astype(np.float32)
def norm(x): return (x / (np.abs(x).max() + 1e-6)).astype(np.float32)
def put(buf, x, at, gain=1.0):
    i = int(at * SR); j = min(N, i + len(x))
    if j > i: buf[i:j] += gain * x[:j - i]
def noise(d): return rng.standard_normal(int(d * SR)).astype(np.float32)


def whoosh(d, lo=300, hi=2500, rise=True, peak=0.5):
    """band-swept noise; peak = where in the move it is loudest (0.15 = fast start that lands soft)"""
    n = int(d * SR); x = noise(d + 0.1); out = np.zeros(n, np.float32); K = 24; step = n // K
    for k in range(K):
        u = k / (K - 1) if rise else 1 - k / (K - 1); c = lo * (hi / lo) ** u
        seg = bp(x[k * step:k * step + step + 2000], c * 0.7, min(c * 1.4, SR / 2 - 100))
        m = min(len(seg), n - k * step); out[k * step:k * step + m] += (seg * np.hanning(len(seg)))[:m]
    u = np.linspace(0, 1, n)
    e = np.where(u < peak, np.sin(np.pi / 2 * u / peak), np.cos(np.pi / 2 * (u - peak) / (1 - peak))) ** 2
    return norm(out) * e.astype(np.float32)
def ting(f0=1760, d=0.9):
    t = np.arange(int(d * SR)) / SR
    x = np.sin(2 * np.pi * f0 * t) + 0.4 * np.sin(2 * np.pi * f0 * 2.01 * t) + 0.2 * np.sin(2 * np.pi * f0 * 3.02 * t)
    return (x * np.exp(-t * 5) * np.minimum(1, t / 0.003)).astype(np.float32) / 1.6
def tap():                                          # soft fingertip tap on glass
    t = np.arange(int(0.04 * SR)) / SR
    return (0.6 * np.sin(2 * np.pi * 1900 * t) * np.exp(-t * 220) + 0.5 * bp(noise(0.04), 1500, 6000) * np.exp(-t * 300)).astype(np.float32)
def pop():                                          # tiny UI pop: quick upward blip
    t = np.arange(int(0.09 * SR)) / SR; f = 500 + 700 * (t / t[-1])
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 45) * np.minimum(1, t / 0.004)).astype(np.float32)
def knock_creak():                                  # knuckle on the wooden table + a short soft joint creak
    t = np.arange(int(0.12 * SR)) / SR
    knock = (np.sin(2 * np.pi * 170 * t) * np.exp(-t * 45) + 0.35 * lowp(noise(0.12), 900) * np.exp(-t * 70)).astype(np.float32)
    d = 0.32; tc = np.arange(int(d * SR)) / SR
    fr = 18 + 10 * np.sin(2 * np.pi * 2.5 * tc)        # stick-slip pulses
    pulses = (np.sin(2 * np.pi * np.cumsum(fr) / SR) > 0.93).astype(np.float32)
    creak = bp(pulses + 0.15 * noise(d), 500, 1600, 2) * np.sin(np.linspace(0, np.pi, len(tc))).astype(np.float32)
    out = np.zeros(int((0.06 + d) * SR), np.float32)
    out[:len(knock)] += norm(knock); out[int(0.06 * SR):int(0.06 * SR) + len(creak)] += 0.45 * norm(creak)
    return out
def sting_drone(d):
    """low 'uh-oh': two soft brass-like notes falling a minor third (D3 -> B2), then a dark drone that swells to the end"""
    t = np.arange(int(d * SR)) / SR; n = len(t)
    def saw(f, tt): return 2 * ((f * tt) % 1) - 1
    f = np.where(t < 0.28, 146.8, 123.5)               # 'uh' ... 'oh'
    ph = np.cumsum(f) / SR; brass = (2 * (ph % 1) - 1) + 0.5 * (2 * ((ph * 2.003) % 1) - 1)
    bed = np.where(t < 0.28, np.minimum(1, t / 0.03) * np.minimum(1, (0.28 - t) / 0.03),
                   np.minimum(1, (t - 0.28) / 0.03) * np.exp(-(t - 0.28) * 1.6))
    brass = lowp(brass.astype(np.float32), 900, 2) * bed.astype(np.float32)
    drone = saw(61.7, t) + 0.8 * saw(61.9 * 1.5, t) + 0.6 * saw(87.3, t)   # B1 + F#2-ish + F2 (tritone rub = unease)
    swell = np.minimum(1, t / 0.4) * (0.35 + 0.65 * (t / t[-1]) ** 1.5) * np.minimum(1, (t[-1] - t) / 0.15 + 1e-3)
    drone = lowp(drone.astype(np.float32), 420, 2) * swell.astype(np.float32) * (1 + 0.15 * np.sin(2 * np.pi * 0.7 * t)).astype(np.float32)
    return 0.8 * norm(brass) + 0.6 * norm(drone)


def hum(d):
    """a muffled, nasal 'mmm' that strains (nose pinched): low tone with a little vibrato, heavily low-passed, fading"""
    t = np.arange(int(d * SR)) / SR; f = 165 * (1 + 0.012 * np.sin(2 * np.pi * 5.5 * t)) * (1 - 0.06 * t / t[-1])
    ph = np.cumsum(f) / SR; x = np.sin(2 * np.pi * ph) + 0.5 * np.sin(4 * np.pi * ph) + 0.25 * np.sin(6 * np.pi * ph)
    env = np.minimum(1, t / 0.08) * np.clip((t[-1] - t) / 0.25, 0, 1) * (1 - 0.5 * t / t[-1])
    return lowp((x * env).astype(np.float32), 600, 2)


import json
W = json.load(open(os.path.join(HERE, '..', 'hz_words.json')))
def wd(w, n=1):
    k = 0
    for a, b, x in W:
        if x.strip('.,!?').lower() == w:
            k += 1
            if k == n: return a, b
STING = wd('not')[0] - 0.05
TAP = wd('subscribed')[0] + 0.40
sfx = np.zeros(N, np.float32)
for n_, f0 in ((1, 1568), (2, 1661), (3, 1760), (4, 1976)): put(sfx, ting(f0), wd('one', n_)[0], 0.20)   # 3D numbers appear
put(sfx, whoosh(1.1, 400, 2600, False, peak=0.12), 0.0, 0.17)                 # fast pull-back from his eye
put(sfx, whoosh(0.8, 300, 2200, True, peak=0.3), 2.0, 0.12)                    # up and back to the row of 20
put(sfx, whoosh(0.9, 300, 2400, False, peak=0.4), wd('if', 2)[0] + 0.2, 0.13)   # glide in to his chest
put(sfx, whoosh(0.7, 350, 3000, True, peak=0.35), wd('one', 2)[0], 0.14)       # crane up over the square
put(sfx, whoosh(0.8, 300, 2400, False, peak=0.4), wd('if', 3)[0] + 0.1, 0.13)   # down to his hair
put(sfx, whoosh(1.0, 250, 4000, True, peak=0.5), wd('one', 3)[0], 0.17)        # way up over the town
put(sfx, whoosh(0.7, 300, 2400, False, peak=0.4), wd('if', 4)[0] + 0.2, 0.14)   # dive down to his phone
put(sfx, tap(), TAP, 0.40); put(sfx, pop(), TAP + 0.03, 0.22)                   # tap Subscribe -> 'Subscribed'
put(sfx, whoosh(1.3, 200, 5000, True, peak=0.6), wd('one', 4)[0] - 0.1, 0.22)  # long rising lift high over the city
put(sfx, whoosh(0.9, 250, 3000, False, peak=0.35), wd('and')[0] + 0.05, 0.17)   # dive down to the teen
put(sfx, hum(wd('pinched')[0] - wd('hum')[0] + 0.3), wd('hum')[0] + 0.05, 0.10) # his muffled hum
put(sfx, sting_drone(DUR - STING), STING, 0.14)                                # 'uh-oh' on 'not human', held to the end
# soft music bed: warm chord pad (Am - F - C - G, 2 s each) with a gentle pulse, ducked under the voice,
# fading out under the sting so the ending turns uneasy
t = np.arange(N) / SR; music = np.zeros(N, np.float32)
chords = [(220.0, 261.6, 329.6), (174.6, 220.0, 261.6), (261.6, 329.6, 392.0), (196.0, 246.9, 293.7)]
for k in range(int(DUR / 2) + 1):
    i0 = int(k * 2 * SR); i1 = min(N, int((k + 1) * 2 * SR))
    if i0 >= N: break
    tt = t[i0:i1] - k * 2
    seg = sum(np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(2 * np.pi * f * 2 * tt) for f in chords[k % 4])
    pulse = 0.65 + 0.35 * (np.sin(2 * np.pi * 4 * tt) > 0)
    music[i0:i1] = (seg * pulse * np.minimum(1, np.minimum(tt / 0.05, (2 - tt) / 0.1))).astype(np.float32)
music = lowp(norm(music), 2500) * np.clip((STING + 0.3 - t) / 0.6, 0, 1).astype(np.float32)
voice = load_voice()
venv = np.convolve(np.abs(voice), np.ones(4800) / 4800, mode='same'); duck = 1 - 0.55 * np.clip(venv / (venv.max() * 0.3), 0, 1)
mix = voice * 1.0 + sfx + music * 0.07 * duck.astype(np.float32)
mix = mix / max(1.0, np.abs(mix).max() / 0.95)
mix = (np.tanh(1.6 * mix) / np.tanh(1.6) * 0.95).astype(np.float32)   # gentle soft-knee peak rounding: the one-pass
# loudnorm in assemble.sh lands at ~-9.3 LUFS without it (blue_eyes: -9.1); with it, ~-8.7 (target -8)
out = sys.argv[1]
with wave.open(out, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    s = (np.clip(mix, -1, 1) * 32767).astype(np.int16); w.writeframes(np.repeat(s[:, None], 2, axis=1).tobytes())
print('wrote', out, f'{DUR:.3f} s')
