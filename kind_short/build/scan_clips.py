"""print, for every mocap clip, when the hands are at the head / chest / low (to pick sections)"""
import sys, os, csv
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'mocap'))
import numpy as np, mocap
def runs(mask, fps=30, min_len=6):
    out = []; s = None
    for i, m in enumerate(list(mask) + [False]):
        if m and s is None: s = i
        if not m and s is not None:
            if i - s >= min_len: out.append(f'{s/fps:.1f}-{i/fps:.1f}')
            s = None
    return ' '.join(out[:8])
for row in csv.DictReader(open(os.path.join(os.path.dirname(mocap.__file__), 'clips.csv'))):
    b = mocap.load_clip(row['name']); W, P = b.fk(b.local, b.root_pos); P = P[1:]
    i = b.idx; H = P[:, i['Head']]; hips = P[:, i['Hips']]; L = P[:, i['LeftHand']]; R = P[:, i['RightHand']]
    u = np.linalg.norm(H - hips, axis=1).mean()          # torso length unit
    dl = np.linalg.norm(L - H, axis=1) / u; dr = np.linalg.norm(R - H, axis=1) / u
    rs = P[:, i['RightArm']]; ls = P[:, i['LeftArm']]
    both_head = (dl < 0.45) & (dr < 0.45)
    up = (L[:, 2] > H[:, 2]) & (R[:, 2] > H[:, 2])
    l_rsh = np.linalg.norm(L - rs, axis=1) / u < 0.45
    low = (L[:, 2] < hips[:, 2] * 0.45) & (R[:, 2] < hips[:, 2] * 0.45)
    sp = np.linalg.norm(np.diff(hips[:, :2], axis=0), axis=1).mean() * 30 / hips[:, 2].mean()
    s = f"{row['name']:22s} {len(P)/30:5.1f}s speed {sp:4.2f}"
    for nm, m in (('HEAD', both_head), ('UP', up), ('L@Rsh', l_rsh), ('LOW', low)):
        r = runs(m)
        if r: s += f' | {nm} {r}'
    print(s)
