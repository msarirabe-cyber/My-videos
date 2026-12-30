"""voice (Solo's Dec 30 recording) + the warm chord-pad music bed used in rare_traits_long (C-Am-F-G), ducked under the
voice, 0.6 s fade-out to the last frame. usage: audio.py VOICE OUT.wav DURATION"""
import sys, subprocess, numpy as np, wave
from scipy.signal import lfilter, butter
SR = 48000; VO, OUT, DUR = sys.argv[1], sys.argv[2], float(sys.argv[3]); N = int(round(DUR * SR))
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', VO, '-ac', '1', '-ar', str(SR), '-f', 's16le', '-'], capture_output=True).stdout
v = np.frombuffer(raw, np.int16).astype(np.float32) / 32768; voice = np.zeros(N, np.float32); voice[:min(N, len(v))] = v[:N]
t = np.arange(N) / SR; music = np.zeros(N, np.float32)
chords = [(261.6, 329.6, 392.0), (220.0, 261.6, 329.6), (174.6, 220.0, 261.6), (196.0, 246.9, 293.7)]; bass = [130.8, 110.0, 87.3, 98.0]
for k in range(int(DUR / 2) + 1):
    i0 = int(k * 2 * SR); i1 = min(N, int((k + 1) * 2 * SR))
    if i0 >= N: break
    tt = t[i0:i1] - k * 2
    seg = sum(np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(2 * np.pi * f * 2 * tt) for f in chords[k % 4])
    seg += 0.9 * np.sin(2 * np.pi * bass[k % 4] * tt) * np.exp(-tt * 1.2)
    pulse = 0.65 + 0.35 * (np.sin(2 * np.pi * 4 * tt) > 0)
    music[i0:i1] = (seg * pulse * np.minimum(1, np.minimum(tt / 0.05, (2 - tt) / 0.1))).astype(np.float32)
b, a = butter(2, 2400 / (SR / 2)); music = lfilter(b, a, music).astype(np.float32); music /= np.abs(music).max()
# smooth the pulse edges (no clicks): short ramps are already there; lowpass softens the 4 Hz gate
venv = np.convolve(np.abs(voice), np.ones(4800) / 4800, mode='same')
duck = (1 - 0.55 * np.clip(venv / (venv.max() * 0.3 + 1e-6), 0, 1)).astype(np.float32)
fade = np.minimum(1, np.minimum(t / 0.3, (DUR - t) / 0.6)).astype(np.float32)
voice *= 0.9 / (np.abs(voice).max() + 1e-6)
mix = voice + music * 0.12 * duck
mix *= fade
mix /= max(1.0, np.abs(mix).max() / 0.9)
with wave.open(OUT, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    s16 = (np.clip(mix, -1, 1) * 32767).astype(np.int16); w.writeframes(np.repeat(s16[:, None], 2, axis=1).tobytes())
