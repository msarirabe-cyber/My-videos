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
# grips measured on the POSED (evaluated) mesh every frame: hand vertices vs the held object
print('=== GRIP gaps on the evaluated mesh (mm): min over hand verts; <0 = inside, want 0..3')
_GR = [(g['res'], g['side'], g['obj'], g['start'], g['end']) for g in GRIPS] + [(I_res, 'Left', jmesh, REL[1] - F0, N), (I_res, 'Right', jmesh, REL[1] - F0, N)]
for _res, _sd, _ob, _st, _en in _GR:
    _sets = hp._finger_vertex_sets(mocap.body_meshes(_res.T.arm), _sd)
    _idx = [(o, sum(s_.values(), [])) for o, s_ in _sets]
    _vals = []
    for fr in range(F0, F1 + 1):
        scn.frame_set(fr)
        _tr = hp._bvh(_ob)
        _vals.append(min(hp._depth(*_tr, hp._eval_verts(o, ix)) for o, ix in _idx if ix))
    _v = np.array(_vals)[_st:_en] * 1000          # from the frame the hand is meant to be on it
    print('  >5mm or <-0.5mm at', [(F0 + _st + i, round(float(x), 1)) for i, x in enumerate(_v) if x > 5 or x < -0.5][:12])
    print('  per4', ' '.join(f'{F0+i}:{x:.0f}' for i, x in enumerate(_v, _st) if i % 4 == 0))
    print(f'GRIP {_res.T.arm.name} {_sd} -> {_ob.name}: min {(_v.min()):.1f} max {(_v.max()):.1f} mm, frames >4mm: {int((_v > 4).sum())}, inside(<-0.5mm): {int((_v < -0.5).sum())}')
