"""Same PS1 voice the owner approved on snakebite_short (copied from snakebite_short/audio/make_audio.py ps1_voice):
band 200-3900 Hz, sample-and-hold to 12 kHz, 8-bit steps, tanh soft clip, short SPU-style echo, same loudness as the clean voice.
usage: python3 ps1_voice_snakebite.py IN OUT.wav"""
import sys, os, subprocess, wave, numpy as np
E=lambda k,d: float(os.environ.get(k,d))  # owner 12-08 'still not enough': heavier via RATE/BITS/CLIP/LO/HI/ECHO
SR = 48000
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', sys.argv[1], '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True, check=True).stdout
V = np.frombuffer(raw, np.float32).reshape(-1, 2).astype(np.float64)
def band(x, lo, hi):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); m = np.ones_like(f)
    if lo > 0: m *= 1 / (1 + (lo / np.maximum(f, 1e-3)) ** 4)
    if hi: m *= 1 / (1 + (f / hi) ** 4)
    return np.fft.irfft(X * m, len(x))
def ps1_voice(V, rate=int(E('RATE',12000)), bits=int(E('BITS',8))):
    out = np.zeros_like(V); n = len(V)
    idx = np.minimum((np.floor(np.arange(n) * rate / SR) * SR / rate).astype(int), n - 1)
    q = 2 ** (bits - 1) - 1
    for c in range(V.shape[1]):
        x = band(V[:, c], E('LO',200), E('HI',3900))
        pk = np.abs(x).max() + 1e-9; x = x / pk
        x = x[idx]; x = np.round(x * q) / q; x = np.tanh(E('CLIP',2.0) * x) / np.tanh(E('CLIP',2.0))
        wet = np.zeros_like(x)
        for dms, g in ((47, 0.19), (83, 0.13), (131, 0.085), (197, 0.05)):
            d = int(dms * SR / 1000); wet[d:] += x[:-d] * g * E('ECHO',1.0)
        x = band(x + wet, 110, 6800)
        out[:, c] = x
    r0 = np.sqrt(np.mean(V ** 2)) + 1e-12; r1 = np.sqrt(np.mean(out ** 2)) + 1e-12
    return out * (r0 / r1)
o = ps1_voice(V); o /= max(1.0, np.abs(o).max() / 0.98)
with wave.open(sys.argv[2], 'w') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((o * 32767).astype('<i2').tobytes())
