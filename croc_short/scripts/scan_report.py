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
 ('keys x mom (fist contact, intended small)', 'ovl_keys_mom', lambda v: v > 40),
 ('keys x croc (only at the stab)', 'ovl_keys_croc', lambda v: v > 0),
 ('eyes off target > 8 deg', 'eye_err_deg', lambda v: v > 8),
 ('head tilted sideways > 4 deg', 'head_roll_deg', lambda v: abs(v) > 4),
 ('head > 40 deg away from target', 'head_err_deg', lambda v: v > 40),
 ('keys fob > 6 cm from palm', 'keys_fob_palm_cm', lambda v: v > 6),
 ('camera < 15 cm from a surface', 'cam_to_croc', lambda v: v is not None and v < 0.15),
]
for name, k, bad in CHK:
    fr = [x['f'] for x in F if k in x and bad(x[k])]
    vals = [x[k] for x in F if k in x]
    print('%-44s %4d bad  frames: %s' % (name, len(fr), rng(fr)[:160]))
for k in ('mom_mocap', 'kidB_mocap'): print(k, json.dumps(r.get(k))[:400])
