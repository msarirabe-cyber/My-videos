"""mix: voice (loudest) + music-box bed + timed sound effects -> wav"""
import numpy as np, wave, subprocess, sys, json
SR = 48000; SFX = '/home/user/work/sfx'
VOICE = '/home/user/My-videos/closet_short/closet_voice.mp3'
# (time s, effect, gain, max duration s or None)
CUES = [
    (0.00, 'fridge_hum', 0.30, 1.75), (0.00, 'fridge_door', 0.45, None),
    (1.72, 'whoosh', 0.35, None), (1.95, 'step', 0.25, None), (2.55, 'beep', 0.45, None),
    (3.10, 'swell', 0.35, None), (4.40, 'creak1', 0.45, None), (5.05, 'creak2', 0.4, None),
    (5.65, 'whoosh', 0.3, None), (5.70, 'ambience', 0.35, 3.9),
    (8.25, 'whoosh', 0.3, None), (9.55, 'door', 0.45, None), (10.9, 'fridge_door', 0.45, None), (10.9, 'fridge_hum', 0.25, 1.8),
    (15.9, 'beep', 0.4, None), (17.9, 'key', 0.4, None), (18.15, 'key', 0.4, None), (18.4, 'key', 0.4, None),
    (20.75, 'buzz', 0.55, None), (23.2, 'swell', 0.4, None), (25.5, 'slide', 0.45, None), (25.9, 'creak3', 0.35, None),
    (26.3, 'slide', 0.45, None), (28.35, 'slide', 0.5, None), (30.7, 'gasp', 0.5, None), (34.6, 'tick', 0.4, 2.0),
    (36.7, 'slide', 0.4, None), (37.0, 'creak1', 0.35, None), (38.4, 'spoon', 0.45, None), (38.8, 'spoon', 0.4, None),
    (39.3, 'water', 0.4, 1.1), (40.5, 'creak2', 0.35, None), (41.0, 'slide', 0.45, None), (41.3, 'door', 0.45, None),
]
def read(p):
    if p.endswith('.mp3'):
        raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-f', 's16le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True).stdout
        return np.frombuffer(raw, np.int16).reshape(-1, 2) / 32768.0
    with wave.open(p) as w:
        return np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, 2) / 32768.0
def main(out, dur):
    N = int(dur * SR); mixb = np.zeros((N, 2))
    v = read(VOICE)[:N]; mixb[:len(v)] += v * 1.0
    mb = read(f'{SFX}/musicbox.wav')[:N]; fade = np.minimum(1, np.arange(len(mb)) / (0.5 * SR))
    mb = mb * fade[:, None]; mixb[:len(mb)] += mb * 0.16
    for t, name, g, d in CUES:
        if t >= dur: continue
        x = read(f'{SFX}/{name}.wav')
        if d: x = x[:int(d * SR)]; x[-int(0.08 * SR):] *= np.linspace(1, 0, int(0.08 * SR))[:, None]
        i0 = int(t * SR); n = min(len(x), N - i0); mixb[i0:i0 + n] += x[:n] * g
    tail = int(0.4 * SR); mixb[-tail:] *= np.linspace(1, 0, tail)[:, None]
    pk = np.abs(mixb).max()
    if pk > 0.98: mixb *= 0.98 / pk
    with wave.open(out, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mixb * 32767).astype(np.int16).tobytes())
if __name__ == '__main__':
    main(sys.argv[1], float(sys.argv[2]))
