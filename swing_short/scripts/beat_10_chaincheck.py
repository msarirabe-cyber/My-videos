bad = {}
for fr in range(F0, F1 + 1, 3):
    scn.frame_set(fr)
    for i in range(len(EYES)):
        for pj, (a_, b_) in enumerate(chain_pieces(i, fr)):
            n = max(2, int(np.linalg.norm(b_ - a_) / 0.01)); CP = a_ + np.linspace(0, 1, n)[:, None] * (b_ - a_)
            for name, (arm_, r_) in CHARS.items():
                B = cu.body_pts(mocap.body_meshes(arm_))[::2]
                lo = CP.min(0) - 0.05; hi = CP.max(0) + 0.05; B = B[np.all((B > lo) & (B < hi), 1)]
                if not len(B): continue
                D = np.sqrt(((CP[:, None] - B[None]) ** 2).sum(-1)); k = np.unravel_index(D.argmin(), D.shape)
                if D[k] < 0.012:
                    bad.setdefault((name, i, pj), []).append((fr, round(float(D[k]), 3), np.round(CP[k[0]], 2).tolist()))
for k, v in bad.items():
    print('CHAINHIT', k, 'side', EYES[k[1]][0], 'eye', np.round(EYES[k[1]][1], 2).tolist(), len(v), v[:3])
