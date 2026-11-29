"""SFX bed for the final (new 20.45 s voice, 21.45 s video). No music.
usage: python3 make_sfx_final.py OUT.wav"""
import sys, wave, numpy as np
SR = 48000; DUR = 21.45; out = sys.argv[1]
x = np.zeros(int(SR * DUR)); rng = np.random.default_rng(3)
def add(t, s, g=1.0):
    i = int(t * SR); n = min(len(s), len(x) - i)
    if n > 0 and i >= 0: x[i:i + n] += s[:n] * g
def noise(sec, smooth=1):
    n = rng.normal(0, 1, int(sec * SR)); return np.convolve(n, np.ones(smooth) / smooth, 'same') if smooth > 1 else n
def env(n, a, r):
    e = np.ones(n); A = max(1, int(a * SR)); R = max(1, int(r * SR)); e[:A] = np.linspace(0, 1, A); e[-R:] = np.linspace(1, 0, R); return e
def tone(f, sec, decay):
    t = np.arange(int(sec * SR)) / SR; return np.sin(2 * np.pi * f * t) * np.exp(-t * decay)
add(0, noise(DUR, 400) * 0.05)                                                   # park air
for t in np.arange(0.4, 10.8, 1.9):                                              # evening birds
    n = int(0.12 * SR); tt = np.arange(n) / SR
    add(t + rng.uniform(0, .5), np.sin(2 * np.pi * (3000 + 800 * np.sin(tt * 55)) * tt) * env(n, .01, .06) * .02)
add(0.15, noise(0.25, 40) * env(int(.25 * SR), .02, .2) * 0.05)                 # footsteps
add(0.45, noise(0.2, 40) * env(int(.2 * SR), .02, .15) * 0.05)
add(1.02, noise(0.06) * np.exp(-np.arange(int(.06 * SR)) / SR * 70), 0.7)       # handshake SLAP
for t in (1.24, 1.43, 1.60): add(t, noise(0.04) * np.exp(-np.arange(int(.04 * SR)) / SR * 90), 0.18)
add(1.18, noise(0.05) * np.exp(-np.arange(int(.05 * SR)) / SR * 80), 0.45)      # clap
t = 3.45                                                                         # soap glug
while t < 5.0:
    add(t, tone(rng.uniform(110, 190), .11, 28), .3); t += rng.uniform(.12, .19)
add(3.62, noise(.25, 30) * env(int(.25 * SR), .005, .2), .5)                    # splat on hair
for t in np.arange(5.15, 6.5, 0.32): add(t + rng.uniform(0, .08), tone(rng.uniform(900, 1400), .09, 30), .08)   # chain squeaks
add(5.4, noise(.6, 80) * env(int(.6 * SR), .05, .3), .12)                        # struggling rustle
add(6.86, noise(.08) * np.exp(-np.arange(int(.08 * SR)) / SR * 45), .8)         # confetti POP
add(6.90, noise(1.2, 8) * env(int(1.2 * SR), .02, .9), .07)                      # confetti rustle falling
for t in np.arange(8.1, 9.0, 0.28): add(t, noise(.15, 40) * env(int(.15 * SR), .01, .12), .05)   # friends walking off
for t in np.arange(10.95, 12.0, 0.11): add(t, tone(4200, .05, 60), .05)         # crickets (night)
for t in np.arange(12.1, 14.0, 0.7): add(t + rng.uniform(0, .2), tone(2600 + rng.uniform(0, 900), .15, 18), .05)  # morning birds
add(13.08, noise(.5, 6) * env(int(.5 * SR), .02, .3), .04)                       # scream breath
for t in (14.95, 15.62): add(t, tone(2200, .25, 30) + noise(.25) * np.exp(-np.arange(int(.25 * SR)) / SR * 50), .5)  # bolt-cutter SNAP
for t in (15.0, 15.68): add(t, tone(800, .3, 12), .2)                           # chain clink
sir = np.arange(int(5.0 * SR)) / SR                                              # ambulance siren (fades as it drives off)
add(16.4, np.sin(2 * np.pi * (700 + 250 * np.sign(np.sin(2 * np.pi * 1.3 * sir))) * sir) * np.linspace(.12, .02, len(sir)))
x = x / max(1e-6, np.abs(x).max()) * 0.5
w = wave.open(out, 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype('<i2').tobytes()); w.close()
