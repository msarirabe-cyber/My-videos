"""hazel_eyes_short v2 'just the voice' (Solo, Dec 20): no new rendering. The v1 frames were rendered to an ESTIMATE of
the voice (VOICE=est in hz_words.py); this maps each new frame to a v1 frame so every word anchor (hazel, three,
nipples, red, hair, subscribed, six million, hum, nose, pinched, not, human...) lands on the same picture as before.
The time map is a monotone cubic through the anchors (no sudden speed jumps); each new frame shows the nearest v1
frame (no blending: no ghosting). Writes symlinks FRAMES_OUT/0001.png.. and xpos_v2.json for the red X.
usage: [MI=DIR:FIRST:LAST,DIR2:FIRST:LAST] python3 hz_retime.py V1_FRAMES OUT_DIR
(MI_DIR made by: ffmpeg -framerate 24 -start_number 80 -i frames/%04d.png -vf "trim=end_frame=46,minterpolate=fps=96:
mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1" -start_number 0 MI_DIR/%05d.png)"""
import sys, os, json, subprocess
import numpy as np
from scipy.interpolate import PchipInterpolator
HERE = os.path.dirname(os.path.abspath(__file__))
IN, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
subprocess.run([sys.executable, f'{HERE}/hz_words.py', '/tmp/hz_words_est.json'], env=dict(os.environ, VOICE='est'),
               capture_output=True, check=True)
est = json.load(open('/tmp/hz_words_est.json'))
new = json.load(open(f'{HERE}/../hz_words.json'))
def wd(W, w, n=1, end=False):
    k = 0
    for a, b, x in W:
        if x.strip('.,!?').lower() == w:
            k += 1
            if k == n: return b if end else a
    raise KeyError(w)
# only the beats where the camera changes shot (more anchors = speed jumps): the row on "twenty", the chest on "three",
# held on the chest to the end of "nipples", the hair on "red", the tap on "subscribed", the dive to the teen on "and", the nose on "pinched", the X on "not"
A = [('twenty', 1, 0), ('three', 1, 0), ('nipples', 1, 1), ('red', 1, 0), ('subscribed', 1, 0), ('and', 1, 0), ('pinched', 1, 0), ('not', 1, 0)]
o = [0.0] + [wd(est, w, n, e) for w, n, e in A]
t = [0.0] + [wd(new, w, n, e) for w, n, e in A]
LAST0, FPS = 442, 24
LAST1 = int(round((new[-1][1] + 1.6) * FPS)) + 1
o.append((LAST0 - 1) / FPS); t.append((LAST1 - 1) / FPS)
assert all(b > a for a, b in zip(o, o[1:])) and all(b > a for a, b in zip(t, t[1:])), (o, t)
m = PchipInterpolator(t, o)
tn = np.arange(LAST1) / FPS; to = m(tn)
src = np.clip(np.round(to * FPS).astype(int) + 1, 1, LAST0)
sp = np.diff(to) * FPS
print('new frames', LAST1, '| speed vs v1: min %.2f max %.2f' % (sp.min(), sp.max()),
      '| repeats', int((np.diff(src) == 0).sum()), 'skips', int((np.diff(src) > 1).sum()))
for (a, b), w in zip(zip(t[1:-1], o[1:-1]), A): print(f'  {w[0]:10s} new {a:5.2f}s  <- v1 {b:5.2f}s')
XP = {int(k): v for k, v in json.load(open(f'{HERE}/../xpos.json')).items()}
xp = {}
# where the map slows a shot a lot (the chest push-in on "three nipples", ~0.55x), nearest-frame repeats would stutter:
# there use in-between frames made by motion interpolation (ffmpeg minterpolate, 4x) of v1 frames MI_A..MI_B, if given
MIS = [(d_, int(a_), int(b_)) for d_, a_, b_ in (x.split(':') for x in os.environ.get('MI', '').split(',') if x)]
fs = to * FPS + 1; used_mi = 0
for n, f in enumerate(src, start=1):
    d = f'{OUT}/{n:04d}.png'
    if os.path.lexists(d): os.remove(d)
    s_ = os.path.abspath(f'{IN}/{f:04d}.png')
    for MI, MI_A, MI_B in MIS:
        if MI_A + 5 <= fs[n - 1] <= MI_B - 6 and sp[min(n - 1, len(sp) - 1)] < 0.85 and abs(fs[n - 1] - f) > 0.12:
            s_ = os.path.abspath(f'{MI}/{int(round((fs[n - 1] - MI_A) * 4)):05d}.png'); used_mi += 1
    os.symlink(s_, d)
    if f in XP: xp[n] = XP[f]
json.dump(xp, open(f'{OUT}/xpos_v2.json', 'w'))
print('in-between frames used', used_mi)
json.dump({int(n): int(f) for n, f in enumerate(src, start=1)}, open(f'{OUT}/map.json', 'w'))
