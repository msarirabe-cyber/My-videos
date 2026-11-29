"""Merge qa.py chunk outputs (raw pickles) and compute the pass/fail numbers.  python qa_report.py out.json chunk1.raw.pkl ..."""
import sys, json, pickle, math
import numpy as np
from scipy.ndimage import gaussian_filter1d
out = sys.argv[1]; D = [pickle.load(open(p, "rb")) for p in sys.argv[2:]]
D.sort(key=lambda d: d["FR"][0])
FR = sum((d["FR"] for d in D), [])
cat = lambda k: {b: sum((d[k][b] for d in D), []) for b in D[0][k]}
pos, rot, angles = cat("pos"), cat("rot"), cat("angles")
camp = sum((d["camp"] for d in D), []); camr = sum((d["camr"] for d in D), []); feet = sum((d["feet"] for d in D), [])
hits = {}
for d in D:
    for k, v in d["hits"].items():
        hits.setdefault(k, []).extend(v)
def jitter_pos(arr):
    a_ = np.array(arr); res = a_ - gaussian_filter1d(a_, 1.2, axis=0, mode='nearest')
    return np.linalg.norm(np.diff(res, 2, axis=0), axis=1) * 1000.0
def jitter_rot(arr):
    q = np.array(arr)
    for i in range(1, len(q)):
        if np.dot(q[i], q[i - 1]) < 0:
            q[i] = -q[i]
    res = q - gaussian_filter1d(q, 1.2, axis=0, mode='nearest')
    return np.degrees(2 * np.linalg.norm(np.diff(res, 2, axis=0), axis=1))
SEG_JUMPS = [int(round(18.9 * 30)) + 1, int(round(40.0 * 30)) + 1]
mask = np.ones(len(FR) - 2, bool); mask[:30] = False; mask[-3:] = False
for j in SEG_JUMPS:
    for k in range(j - 6, j + 6):
        if 0 <= k - FR[0] - 1 < len(mask):
            mask[k - FR[0] - 1] = False
R = {"frames_checked": len(FR)}
jit = {}
for b in pos:
    jp = jitter_pos(pos[b]) * mask; jr = jitter_rot(rot[b]) * mask
    bad = np.where((jp > 2.0) | (jr > 2.0))[0] + FR[0] + 1
    jit[b] = dict(max_mm=round(float(jp.max()), 2), max_deg=round(float(jr.max()), 2), bad=len(bad), frames=bad[:20].tolist())
cp, cr = jitter_pos(camp), jitter_rot(camr)
bad = np.where((cp > 2.0) | (cr > 2.0))[0] + FR[0] + 1
jit["Camera"] = dict(max_mm=round(float(cp.max()), 2), max_deg=round(float(cr.max()), 2), bad=len(bad), frames=bad[:20].tolist())
R["jitter"] = jit
lim = {"Elbow": 145, "Knee": 140, "Wrist": 80}
R["joints"] = {k: dict(max_deg=round(float(max(v)), 1), over=int(sum(x > lim[k.replace("Left", "").replace("Right", "")] for x in v))) for k, v in angles.items()}
fz = np.array([[x[0], x[1]] for x in feet]); fxy = np.array([[x[2], x[3]] for x in feet]); ank = np.array([[x[4], x[5]] for x in feet])
low = fz.min(1)
sl = []
for s_ in (0, 1):
    v = np.linalg.norm(np.diff(fxy[:, s_], axis=0), axis=1)
    flat = (ank[1:, s_] < ank[:, s_].min() + 0.012) & (ank[:-1, s_] < ank[:, s_].min() + 0.012)
    mk = np.append(mask, [False, False])[:len(v)]
    sl += (np.where((v > 0.01) & flat & mk)[0] + FR[0] + 1).tolist()
R["feet"] = dict(sink=(np.where(low < -0.01)[0] + FR[0]).tolist(), float=(np.where(low > 0.01)[0] + FR[0]).tolist(), slide=sorted(sl),
                 min_z_mm=round(float(fz.min() * 1000), 1))
for k in ("sink", "float", "slide"):
    R["feet"][k + "_count"] = len(R["feet"][k]); R["feet"][k] = R["feet"][k][:40]
R["intersections"] = {k: dict(frames=len(set(x[0] for x in v)), worst=max(x[1] for x in v), first=sorted(set(x[0] for x in v))[:30]) for k, v in hits.items()}
json.dump(R, open(out, "w"), indent=1)
print(json.dumps(R)[:4000])
