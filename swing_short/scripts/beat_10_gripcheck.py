# grips measured on the POSED (evaluated) mesh every frame: hand vertices vs the held object
print('=== GRIP gaps on the evaluated mesh (mm): min over hand verts; <0 = inside, want 0..3')
_GR = [(g['res'], g['side'], g['obj'], g['start'], g['end']) for g in GRIPS]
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
