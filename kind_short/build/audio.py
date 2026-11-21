"""Music + sound effects, all synthesised here (no samples, no copyrighted music).
    python audio.py <events dir> <out.wav> [seconds]
Music: one cheerful walking tune at 120 bpm - plucked bass, whistled melody, brushed drums.
It drops out at the strap snap (33.6 s + ~1.5 s), two beats of silence, then swells back.
Sound effects come from the events_*.json files the shots write (footsteps etc.)."""
import sys, os, json, glob, wave
import numpy as np

SR = 44100
BPM = 120.0
BEAT = 60.0 / BPM
rng = np.random.default_rng(7)


def env(n, a=0.005, d=0.2, s=0.0, r=0.05):
    t = np.arange(n) / SR
    e = np.minimum(1, t / max(a, 1e-4)) * np.exp(-np.maximum(0, t - a) / max(d, 1e-4)) * (1 - s) + s * np.minimum(1, t / max(a, 1e-4))
    tail = int(r * SR)
    if tail < n: e[-tail:] *= np.linspace(1, 0, tail)
    return e


def lowpass(x, fc):
    a = np.exp(-2 * np.pi * fc / SR); y = np.empty_like(x); z = 0.0
    for i in range(len(x)):
        z = (1 - a) * x[i] + a * z; y[i] = z
    return y


def fir_lp(x, fc):
    n = 101; t = np.arange(n) - n // 2
    h = np.sinc(2 * fc / SR * t) * np.hanning(n); h /= h.sum()
    return np.convolve(x, h, 'same')


def bandnoise(n, lo, hi):
    x = rng.standard_normal(n)
    return fir_lp(x, hi) - fir_lp(x, lo)


def note(f, dur, kind):
    n = int(dur * SR); t = np.arange(n) / SR
    if kind == 'bass':          # plucked upright bass
        x = (np.sin(2 * np.pi * f * t) + 0.45 * np.sin(4 * np.pi * f * t) * np.exp(-t * 9) + 0.2 * np.sin(6 * np.pi * f * t) * np.exp(-t * 14))
        return x * env(n, 0.004, 0.32) * 0.9
    if kind == 'whistle':       # soft whistle: sine + vibrato + breath
        vib = 1 + 0.006 * np.sin(2 * np.pi * 5.5 * t) * np.minimum(1, t / 0.15)
        ph = 2 * np.pi * np.cumsum(f * vib) / SR
        x = np.sin(ph) + 0.08 * np.sin(2 * ph)
        e = np.minimum(1, t / 0.03) * np.minimum(1, (dur - t) / 0.06).clip(0, 1)
        return (x * e + bandnoise(n, f * 0.9, f * 1.3) * e * 0.5) * 0.5
    if kind == 'pluck':         # ukulele-ish chord pluck
        x = sum(np.sin(2 * np.pi * f * k * t) / k ** 1.5 for k in (1, 2, 3, 4))
        return x * env(n, 0.002, 0.18) * 0.35
    if kind == 'pad':           # warm pad for the swell
        x = sum(np.sin(2 * np.pi * f * k * t + k) / k ** 2 for k in (1, 2, 3))
        e = np.minimum(1, t / 0.4) * np.minimum(1, (dur - t) / 0.4).clip(0, 1)
        return x * e * 0.25


def brush(dur=0.12, bright=1.0):
    n = int(dur * SR)
    return bandnoise(n, 2500, 9000) * env(n, 0.012, dur * 0.5) * 0.30 * bright


def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def add(buf, x, t, gain=1.0, pan=0.0):
    i = int(t * SR)
    if i >= len(buf) or i < 0: return
    x = x[:len(buf) - i]
    buf[i:i + len(x), 0] += x * gain * (1 - max(0, pan)) ; buf[i:i + len(x), 1] += x * gain * (1 + min(0, pan))


def music(total, drop=None, back=None):
    """8-bar tune in C, 120 bpm. `drop`: time the music cuts out; `back`: time it swells back in."""
    buf = np.zeros((int(total * SR), 2))
    chords = [(48, (60, 64, 67)), (45, (57, 60, 64)), (41, (53, 57, 60)), (43, (55, 59, 62))]      # C Am F G
    mel = [  # (beat within the 16-beat phrase, midi, beats)
        (0, 76, 1), (1, 79, 0.5), (1.5, 76, 0.5), (2, 72, 1), (3, 74, 1),
        (4, 76, 1), (5, 72, 0.5), (5.5, 69, 0.5), (6, 72, 2),
        (8, 77, 1), (9, 81, 0.5), (9.5, 77, 0.5), (10, 72, 1), (11, 76, 1),
        (12, 74, 1), (13, 71, 0.5), (13.5, 74, 0.5), (14, 79, 1.5)]
    nb = int(total / BEAT) + 1
    t_end = total - 1.9 if total > 40 else 1e9          # last bar: one held chord, ending ~0.6 s before the picture
    for b in range(nb):
        t = b * BEAT
        if t >= t_end - 1e-6:
            if abs(t - t_end) < BEAT / 2:
                for m in (48, 55, 60, 64, 67, 72): add(buf, note(hz(m), 1.25, 'pad'), t, 1.0)
                add(buf, note(hz(36), 1.2, 'bass'), t, 0.7); add(buf, note(hz(84), 1.0, 'whistle'), t, 0.4, -0.25)
            continue
        if drop is not None and t >= drop - 1e-6 and (back is None or t < back - 1e-6):
            continue
        full = back is not None and t >= back
        root, ch = chords[(b // 4) % 4]
        # bass: root on 1, fifth on 3, walking notes on 2 and 4
        bn = [root, root + 7, root + 12, root + 7][b % 4]
        add(buf, note(hz(bn - 12), BEAT * 0.95, 'bass'), t, 0.55)
        add(buf, brush(0.14), t, 0.5, 0.2); add(buf, brush(0.09, 0.7), t + BEAT / 2, 0.35, -0.2)
        if b % 2 == 1:
            for m in ch: add(buf, note(hz(m), 0.3, 'pluck'), t, 0.5, 0.3)
            for m in ch: add(buf, note(hz(m), 0.2, 'pluck'), t + BEAT / 2, 0.3, 0.3)
        if full and b % 4 == 0:
            for m in ch: add(buf, note(hz(m - 12), BEAT * 4, 'pad'), t, 0.9)
            for m in ch: add(buf, note(hz(m), BEAT * 4, 'pad'), t, 0.6)
    for ph in range(int(total / (16 * BEAT)) + 1):
        for bt, m, d in mel:
            t = (ph * 16 + bt) * BEAT
            if t >= total or t + d * BEAT > t_end: continue
            if drop is not None and t + d * BEAT > drop and (back is None or t < back): continue
            g = 0.42 if not (back is not None and t >= back) else 0.55
            add(buf, note(hz(m), d * BEAT * 0.92, 'whistle'), t, g, -0.25)
            if back is not None and t >= back:
                add(buf, note(hz(m - 12), d * BEAT * 0.92, 'whistle'), t, 0.3, 0.25)
    return buf


# ------------------------------------------------------------------ sound effects
def sfx_step(heavy=1.0):
    n = int(0.11 * SR); t = np.arange(n) / SR
    thud = np.sin(2 * np.pi * (95 - 180 * t) * t) * np.exp(-t * 45)
    return (thud * 0.9 + bandnoise(n, 600, 3500) * np.exp(-t * 70) * 0.5) * 0.5 * heavy


def sfx_door_start():
    n = int(0.5 * SR); t = np.arange(n) / SR
    f = 320 + 180 * np.sin(2 * np.pi * 2.2 * t) + 60 * t
    creak = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * np.sin(2 * np.pi * 31 * t) ** 2
    creak = fir_lp(creak, 2500) * np.minimum(1, t / 0.05) * np.exp(-t * 3) * 0.25
    k = int(0.36 * SR); m = n - k; tt = np.arange(m) / SR
    creak[k:] += (np.sin(2 * np.pi * 70 * tt) * np.exp(-tt * 30) + bandnoise(m, 300, 2000) * np.exp(-tt * 60) * 0.6) * 0.8
    return creak


def sfx_sip():
    n = int(0.45 * SR); t = np.arange(n) / SR
    s = bandnoise(n, 1800, 6000) * np.minimum(1, t / 0.08) * np.exp(-((t - 0.2) / 0.12) ** 2) * 0.35
    k = int(0.36 * SR); m = n - k; tt = np.arange(m) / SR
    s[k:] += bandnoise(m, 500, 2500) * np.exp(-tt * 40) * 0.5          # soft "ahh"/lip smack
    return s


def sfx_roll(dur, speed0=0.4, speed1=1.0):
    """small hard wheels rattling over paving joints, speeding up"""
    n = int(dur * SR); t = np.arange(n) / SR
    rumble = bandnoise(n, 120, 900) * (0.25 + 0.5 * t / dur)
    out = rumble * 0.5
    x = 0.0; tt = 0.0
    while tt < dur:
        v = speed0 + (speed1 - speed0) * tt / dur
        tt += 0.14 / v * (0.8 + 0.4 * rng.random())
        if tt >= dur: break
        m = int(0.03 * SR); q = np.arange(m) / SR
        c = (np.sin(2 * np.pi * 900 * q) + bandnoise(m, 1500, 5000)) * np.exp(-q * 160) * 0.35
        i = int(tt * SR); c = c[:n - i]; out[i:i + len(c)] += c
    return out * np.minimum(1, t / 0.1)


def sfx_thump(f=120, bright=0.5):
    n = int(0.22 * SR); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * (f - 150 * t) * t) * np.exp(-t * 28) + bandnoise(n, 800, 4000) * np.exp(-t * 60) * bright) * 0.8


def sfx_squeak():
    n = int(0.28 * SR); t = np.arange(n) / SR
    f = 1500 + 500 * np.sin(2 * np.pi * 7 * t)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-((t - 0.12) / 0.09) ** 2) * 0.12 + bandnoise(n, 150, 900) * np.exp(-t * 9) * 0.5


def sfx_gasp():
    n = int(0.5 * SR); t = np.arange(n) / SR
    e = np.minimum(1, t / 0.05) * np.exp(-t * 5)
    x = bandnoise(n, 700, 1500) * 1.0 + bandnoise(n, 2200, 3600) * 0.6          # breathy "hah!"
    return x * e * 0.55


def sfx_rip():
    n = int(0.35 * SR); t = np.arange(n) / SR
    x = bandnoise(n, 1500, 9000) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 70 * t * (1 + 2 * t)))) * np.minimum(1, t / 0.01) * np.exp(-t * 7)
    return x * 0.7


def sfx_creak(dur):
    n = int(dur * SR); t = np.arange(n) / SR
    f = 180 + 60 * np.sin(2 * np.pi * 0.9 * t) + 80 * t / dur
    saw = 2 * ((np.cumsum(f) / SR) % 1) - 1
    stick = (np.sin(2 * np.pi * 9 * t + 3 * np.sin(2 * np.pi * 1.3 * t)) > 0.2).astype(float)
    x = fir_lp(saw * stick, 1800) * (0.3 + 0.7 * t / dur)
    return x * 0.22 * np.minimum(1, t / 0.1) * np.minimum(1, (dur - t) / 0.05).clip(0, 1)


def sfx_wind(dur):
    n = int(dur * SR); t = np.arange(n) / SR
    x = bandnoise(n, 250, 1400) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.7 * t)) + bandnoise(n, 1400, 4000) * 0.25 * (0.5 + 0.5 * np.sin(2 * np.pi * 1.1 * t + 1))
    return x * 0.5 * np.minimum(1, t / 0.25) * np.minimum(1, (dur - t) / 0.5).clip(0, 1)


def sfx_flutter(dur):
    n = int(dur * SR); t = np.arange(n) / SR; out = np.zeros(n)
    tt = 0.0
    while tt < dur:
        tt += rng.uniform(0.03, 0.11)
        m = int(rng.uniform(0.02, 0.05) * SR); i = int(tt * SR)
        if i + m >= n: break
        q = np.arange(m) / SR
        out[i:i + m] += bandnoise(m, 1800, 7500) * np.sin(np.pi * q / q[-1]) ** 2 * rng.uniform(0.2, 0.6)
    env_ = np.minimum(1, t / 0.05) * np.exp(-t / (dur * 0.6))
    return out * env_ * 0.8


def sfx_coin():
    n = int(0.3 * SR); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * 4200 * t) + 0.6 * np.sin(2 * np.pi * 6100 * t) + 0.4 * np.sin(2 * np.pi * 8700 * t)) * np.exp(-t * 22) * 0.12


def sfx_ting(f=2100):
    n = int(0.9 * SR); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t * 6) + 0.25 * np.sin(2 * np.pi * f * 5.4 * t) * np.exp(-t * 12)) * np.exp(-t * 5) * 0.22


def sfx_rustle():
    n = int(0.7 * SR); t = np.arange(n) / SR
    x = bandnoise(n, 2500, 9000) * (0.5 + 0.5 * np.abs(np.sin(2 * np.pi * 11 * t))) * np.minimum(1, t / 0.02) * np.exp(-t * 5)
    k = int(0.03 * SR); x[:k] += bandnoise(k, 600, 3000) * 1.2 * np.linspace(1, 0, k)        # the smack on the branch
    return x * 0.55


def sfx_whoosh(dur=0.35):
    n = int(dur * SR); t = np.arange(n) / SR
    return bandnoise(n, 400, 3000) * np.sin(np.pi * t / dur) ** 2 * 0.4


def sfx_snap():
    n = int(0.35 * SR); t = np.arange(n) / SR
    x = bandnoise(n, 900, 7000) * np.exp(-t * 60) * 1.4 + np.sin(2 * np.pi * (260 - 500 * t) * t) * np.exp(-t * 25) * 0.9
    tw = np.sin(2 * np.pi * (700 - 900 * t) * t) * np.exp(-t * 14) * 0.25                         # the twang
    return x + tw


def sfx_paper():
    n = int(0.08 * SR); t = np.arange(n) / SR
    return bandnoise(n, 1200, 6000) * np.exp(-t * 60) * 0.5


def sfx_door(kind):
    if kind == 'open':
        n = int(0.45 * SR); t = np.arange(n) / SR
        return (np.sin(2 * np.pi * 90 * t) * np.exp(-t * 30) + bandnoise(n, 300, 2500) * np.exp(-t * 35) * 0.6) * 0.8 + sfx_whoosh(0.45)[:n] * 0.5
    if kind == 'shut':
        n = int(0.4 * SR); t = np.arange(n) / SR
        return (np.sin(2 * np.pi * (75 - 60 * t) * t) * np.exp(-t * 20) * 1.2 + bandnoise(n, 400, 3500) * np.exp(-t * 45) * 0.9 + np.sin(2 * np.pi * 1900 * t) * np.exp(-t * 30) * 0.08)
    return sfx_creak(0.5) * 1.6


def sfx_cheer():
    """a small, warm crowd: a few 'yaay' voices (formant-shaped) and light clapping"""
    dur = 2.6; n = int(dur * SR); t = np.arange(n) / SR; out = np.zeros(n)
    for v in range(7):
        f0 = rng.uniform(150, 330) * (1 + 0.25 * np.minimum(1, t / 0.35)) * (1 - 0.12 * np.clip((t - 0.9) / 1.5, 0, 1))
        ph = 2 * np.pi * np.cumsum(f0 * (1 + 0.012 * np.sin(2 * np.pi * rng.uniform(4.5, 6.5) * t))) / SR
        src = sum(np.sin(k * ph) / k for k in range(1, 14))
        voc = fir_lp(src, 1250) - fir_lp(src, 550) + 0.5 * (fir_lp(src, 2900) - fir_lp(src, 2200))      # 'ah/ay' formants
        d0 = rng.uniform(0, 0.25); e = np.clip((t - d0) / 0.12, 0, 1) * np.exp(-np.clip(t - d0 - 0.7, 0, None) / 0.7)
        out += voc * e * rng.uniform(0.5, 1.0)
    out *= 0.11
    tt = 0.15
    while tt < dur - 0.2:
        tt += rng.uniform(0.02, 0.07)
        m = int(0.012 * SR); i = int(tt * SR); q = np.arange(m) / SR
        out[i:i + m] += bandnoise(m, 900, 4500) * np.exp(-q * 300) * rng.uniform(0.2, 0.6) * np.exp(-max(0, tt - 1.2) / 0.8)
    return out


def sfx_tok(f=880):
    n = int(0.12 * SR); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * f * 2.4 * t)) * np.exp(-t * 55) * 0.5


SFX = {'step': lambda e: (sfx_step(), 0.42 if e.get('who', 'hero') == 'hero' else 0.3), 'door': lambda e: (sfx_door_start(), 0.7), 'sip': lambda e: (sfx_sip(), 0.55),
       'stroller_roll': lambda e: (sfx_roll(e['dur']), 0.6), 'stroller_stop': lambda e: (sfx_thump(110, 0.7), 0.9),
       'stroller_nudge': lambda e: (sfx_squeak(), 0.8),
       'paper_rip': lambda e: (sfx_rip(), 0.9), 'apple_thud': lambda e: (sfx_thump(140, 0.3), 0.5), 'apple_catch': lambda e: (sfx_thump(200, 0.15), 0.35),
       'creak': lambda e: (sfx_creak(e['dur']), 0.9), 'ladder_thunk': lambda e: (sfx_thump(160, 0.9), 0.9), 'bucket': lambda e: (sfx_ting(900), 0.5),
       'cart_roll': lambda e: (sfx_roll(e['dur'], 1.0, 1.6), 0.7), 'cart_clank': lambda e: (sfx_ting(1300) + np.pad(sfx_thump(180, 1.0), (0, len(sfx_ting(1300)) - len(sfx_thump(180, 1.0)))), 0.8),
       'wind': lambda e: (sfx_wind(e['dur']), 0.9), 'stomp': lambda e: (sfx_thump(90, 0.5), 1.0), 'hat_drop': lambda e: (sfx_thump(220, 0.2), 0.4), 'coin': lambda e: (sfx_coin(), 0.8),
       'glass_slide': lambda e: (sfx_whoosh(0.25), 0.5), 'ting': lambda e: (sfx_ting(2100), 0.9), 'ting2': lambda e: (sfx_ting(2500), 0.6),
       'rustle': lambda e: (sfx_rustle(), 1.0), 'flutter': lambda e: (sfx_flutter(e['dur']), 0.8),
       'door_open': lambda e: (sfx_door('open'), 0.8), 'door_creak': lambda e: (sfx_door('creak'), 0.7), 'door_shut': lambda e: (sfx_door('shut'), 0.8),
       'box_wobble': lambda e: (sfx_thump(240, 0.4), 0.4), 'snap': lambda e: (sfx_snap(), 1.0), 'bag_drop': lambda e: (sfx_thump(100, 0.8), 0.9),
       'paper': lambda e: (sfx_paper(), 0.5), 'knot': lambda e: (sfx_whoosh(0.2), 0.4), 'cheer_group': lambda e: (sfx_cheer(), 1.0),
       'tok': lambda e: (sfx_tok(), 0.5)}
SILENT = {'gasp', 'yelp', 'phew', 'hup', 'grunt', 'cheer1'}       # no voices: these beats are carried by the action and the music
FIX_BEATS = [5.0, 9.5, 13.0, 17.0, 20.0, 24.5, 28.0, 31.5]       # each fix lands on a beat: a little woodblock accent


def main(evdir, out, total):
    buf = music(total, drop=None if total < 35 else 35.0, back=None if total < 37 else 36.0) * 0.55
    ev = []
    for f in sorted(glob.glob(os.path.join(evdir, 'events_*.json'))):
        ev += json.load(open(f))
    missing = set()
    ev += [dict(t=b_, kind='tok') for b_ in FIX_BEATS]
    for e in ev:
        if e['t'] >= total or e['kind'] in SILENT: continue
        if e['kind'] not in SFX: missing.add(e['kind']); continue
        x, g = SFX[e['kind']](e)
        add(buf, x, e['t'], g, float(np.clip(-e.get('x', 0) / 4, -0.5, 0.5)) if 'x' in e else 0.0)
    if missing: print('no sound for:', missing)
    # ambience: quiet morning street air
    n = len(buf); air = bandnoise(n, 200, 1800) * 0.012
    buf[:, 0] += air; buf[:, 1] += np.roll(air, 2000)
    k = int(0.05 * SR); buf[-k:] *= np.linspace(1, 0, k)[:, None]
    buf = np.tanh(buf * 1.2) / 1.2
    buf = buf / max(1e-6, np.abs(buf).max()) * 0.89
    w = wave.open(out, 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((buf * 32767).astype('<i2').tobytes()); w.close()
    print('wrote', out, '%.2fs' % (n / SR), len(ev), 'events')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 46.0)
