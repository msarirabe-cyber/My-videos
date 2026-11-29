# beat 10 scripted checks (exec'd from beat_10.py --check): mocap.check per character with the
# props as obstacles, body-to-body distance between characters, hands touching what they hold.
import bpy as _bpy
_obst = [seat, stool_ms[0]] + list(parts.values())
_rep = {}
for _name, (_arm, _res) in CHARS.items():
    print('=== CHECK', _name)
    _obs = [o for o in _obst if not (_name == 'ffB' and o in parts.values())]
    _rep[_name] = mocap.check(_arm, _res, obstacles=_obs, every=3)
# character vs character: min distance between skinned meshes (sampled verts) every 3rd frame
def _pts(arm):
    return cu.body_pts(mocap.body_meshes(arm))
_pairs = [('idiot', 'ffA'), ('idiot', 'ffB'), ('ffA', 'ffB'), ('idiot', 'worker')]
def _mind(A, B):
    lo = np.maximum(A.min(0), B.min(0)) - 0.05; hi = np.minimum(A.max(0), B.max(0)) + 0.05
    A = A[np.all((A > lo) & (A < hi), 1)]; B = B[np.all((B > lo) & (B < hi), 1)]
    if not len(A) or not len(B):
        return 9.0
    return min(float(np.sqrt(((A[i:i + 500, None] - B[None]) ** 2).sum(-1)).min()) for i in range(0, len(A), 500))
for fr in range(F0, F1 + 1, 3):
    scn.frame_set(fr)
    P_ = {n: _pts(a)[::4] for n, (a, r) in CHARS.items()}
    for a_, b_ in _pairs:
        d_ = _mind(P_[a_], P_[b_])
        if d_ < 0.03:
            print('CLOSE', fr, a_, b_, round(float(d_), 3))
_hd = []
for fr in range(F0, F1 + 1):
    _hd.append(min(np.linalg.norm(mocap.target_fk(CHARS[x][1].T, CHARS[x][1].M[fr - F0:fr - F0 + 1], CHARS[x][1].hips[fr - F0:fr - F0 + 1])[0][CHARS[x][1].T.j('Head')]
                                  - mocap.target_fk(I_res.T, I_res.M[fr - F0:fr - F0 + 1], I_res.hips[fr - F0:fr - F0 + 1])[0][I_res.T.j('Head')]) for x in ('ffA', 'ffB')))
print('HEAD-HEAD min distance idiot vs firefighters (m):', round(min(_hd), 3))
_sm = []
for fr in range(F0, F1 + 1, 3):
    scn.frame_set(fr); _sm.append((fr, round(float(cu.body_pts([seat])[:, 2].min() - GROUND), 4)))
print('BUCKET bottom above mulch (m) per 3rd frame:', _sm[-6:])
print('CHECK done')

# helmet/head clearance: min mesh distance between each firefighter's head region (helmet+mask) and the idiot's head
def _headpts(arm_, res_, r=0.22):
    P_ = cu.body_pts(mocap.body_meshes(arm_)); f_ = scn.frame_current - F0
    hd = mocap.target_fk(res_.T, res_.M[f_:f_ + 1], res_.hips[f_:f_ + 1])[0][res_.T.j('Head')]
    return P_[np.linalg.norm(P_ - hd, axis=1) < r]
_hmin = {}
for fr in range(F0, F1 + 1, 2):
    scn.frame_set(fr)
    ih = _headpts(a_arm, I_res, 0.16)
    for nm in ('ffA', 'ffB'):
        fh = _headpts(CHARS[nm][0], CHARS[nm][1])[::3]
        d_ = min(float(np.sqrt(((ih[k:k + 300, None] - fh[None]) ** 2).sum(-1)).min()) for k in range(0, len(ih), 300)) if len(ih) and len(fh) else 9.0
        if d_ < _hmin.get(nm, (9, 0))[0]:
            _hmin[nm] = (round(d_, 3), fr)
print('HELMET/HEAD mesh min distance to the idiot head (m, frame):', _hmin)
