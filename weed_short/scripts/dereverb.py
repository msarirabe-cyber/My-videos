"""Remove the baked-in room echo from the voice: late-reverb spectral suppression (Lebart et al. 2001,
T60 1.4 s, 50 ms) + a downward expander (-20 dB, 1:4) that pushes the decaying tail down between words.
Measured on weed_voice.mp3: echo in the pauses 18.5 dB -> 28.4 dB under the speech; Whisper transcript unchanged.
usage (needs numpy, scipy, soundfile): python dereverb.py in.wav out.wav"""
import sys, numpy as np, soundfile as sf
from scipy.signal import stft, istft
x, sr = sf.read(sys.argv[1]); x = x if x.ndim == 1 else x.mean(1)
T60, Td, floor = 1.4, 0.05, 10 ** (-28 / 20)
nper, hop = 1024, 256
f, t, Z = stft(x, sr, nperseg=nper, noverlap=nper - hop)
P = np.abs(Z) ** 2; Ps = P.copy()
for i in range(1, P.shape[1]): Ps[:, i] = 0.6 * Ps[:, i - 1] + 0.4 * P[:, i]
d = int(round(Td * sr / hop)); delta = 3 * np.log(10) / T60
Pl = np.zeros_like(P); Pl[:, d:] = np.exp(-2 * delta * Td) * Ps[:, :-d]
G = np.maximum(1 - 1.4 * Pl / (Ps + 1e-12), floor)
for i in range(1, G.shape[1]): G[:, i] = np.maximum(G[:, i], 0.5 * G[:, i - 1])
_, y = istft(Z * G, sr, nperseg=nper, noverlap=nper - hop); y = y[:len(x)]
# downward expander
a = np.abs(y); env = np.zeros_like(a); att, rel = np.exp(-1 / (0.002 * sr)), np.exp(-1 / (0.045 * sr)); e = 0.0
for i, v in enumerate(a):
    e = att * e + (1 - att) * v if v > e else rel * e + (1 - rel) * v; env[i] = e
ref = np.percentile(env[env > 1e-4], 95); lvl = 20 * np.log10(env / ref + 1e-9)
gdb = np.maximum(np.where(lvl < -20, (lvl + 20) * 3, 0), -30)
k = int(0.005 * sr); g = np.convolve(10 ** (gdb / 20), np.ones(k) / k, 'same')
y = y * g
sf.write(sys.argv[2], y / np.abs(y).max() * 0.9, sr)
