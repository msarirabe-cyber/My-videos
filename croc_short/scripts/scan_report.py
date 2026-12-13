"""summarise croc_short/qa_scan.json -> printed table (used for QA_REPORT.md)"""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
r = json.load(open(os.path.join(ROOT, 'qa_scan.json'))); F = r['frames']
def rng(fr):
    if not fr: return '-'
    out = []; a = b = fr[0]
    for x in fr[1:]:
        if x - b <= 3: b = x
        else: out.append((a, b)); a = b = x
    out.append((a, b)); return ' '.join('%d-%d' % p if p[0] != p[1] else str(p[0]) for p in out)
CHK = [
 ('mom floor (feet on mud, |gap|<=1.5cm)', 'mom_low_cm', lambda v: abs(v) > 1.5),
 ('kid floor', 'kidB_low_cm', lambda v: abs(v) > 1.5),
 ('croc on the mud (before retreat)', 'croc_low_cm', lambda v: v > 3 or v < -2),
 ('mom x croc overlaps', 'ovl_mom_croc', lambda v: v > 0),
 ('mom inside croc (verts)', 'mom_in_croc', lambda v: v[0] > 3),
 ('kid x croc overlaps', 'ovl_kidB_croc', lambda v: v > 0),
 ('kid x mom overlaps', 'ovl_kidB_mom', lambda v: v > 0),
 ('kid legs x jaws/teeth', 'ovl_kidA_croc', lambda v: v > 0),
 ('keys x mom (nothing through the hand)', 'ovl_keys_mom', lambda v: v > 0),
 ('keys x croc (only at the stab)', 'ovl_keys_croc', lambda v: v > 0),
 ('eyes off target > 8 deg', 'eye_err_deg', lambda v: v > 8),
 ('head tilted sideways > 4 deg', 'head_roll_deg', lambda v: abs(v) > 4),
 ('head > 40 deg away from target', 'head_err_deg', lambda v: v > 40),
 ('keys held: < 3 fingers touching (0-3 mm)', 'keys_finger_gap_mm', lambda v: sum(1 for x in v.values() if x <= 3.0) < 3),
 ('mom self-intersection (mesh: hands/thighs/forearms/torso)', 'self_ovl', lambda v: sum(v.values()) > 0),
 ('croc not moving (<0.05 cm and <0.1 deg)', 'croc_motion', lambda v: v[0] < 0.05 and v[1] < 0.1),
 ('camera < 15 cm from a surface', 'cam_to_croc', lambda v: v is not None and v < 0.15),
]
for name, k, bad in CHK:
    fr = [x['f'] for x in F if k in x and bad(x[k])]
    vals = [x[k] for x in F if k in x]
    print('%-44s %4d bad  frames: %s' % (name, len(fr), rng(fr)[:160]))
for k in ('mom_mocap', 'kidB_mocap'): print(k, json.dumps(r.get(k))[:400])

# jitter: frame-to-frame acceleration spikes of heads / hands / feet (needs EVERY=1)
import numpy as np
keys_ = sorted({k for x in F for k in x.get('jit', {})})
fr = [x['f'] for x in F]
if len(fr) > 3 and fr[1] - fr[0] == 1:
    bad = {}
    for k in keys_:
        P = np.array([x['jit'].get(k, [np.nan] * 3) for x in F])
        a = np.linalg.norm(P[2:] - 2 * P[1:-1] + P[:-2], axis=1)
        med = np.nanmedian(a) + 1e-6
        for i, v in enumerate(a):
            if v > 0.02 and v > 6 * np.nanmedian(a[max(0, i - 6):i + 7]): bad.setdefault(k, []).append(fr[i + 1])
    print('%-44s %4d bad  frames: %s' % ('jitter spikes (head/hands/feet)', sum(len(v) for v in bad.values()), '; '.join('%s %s' % (k, rng(v)) for k, v in bad.items())[:300]))
else:
    print('jitter scan: needs EVERY=1')
print('heights', r.get('heights_m'))

# self-intersection detail per pair
from collections import Counter
c = Counter()
for x in F:
    for k, v in x.get('self_ovl', {}).items():
        if v: c[k] += 1
print('self-intersection frames per pair:', dict(c))
# face changes between beats (summed AK weights at the beat frames)
fs = {x['f']: x.get('face_sum') for x in F}
print('face sum every 15 frames:', [(f, fs[f]) for f in sorted(fs)[::15] if fs[f] is not None])
