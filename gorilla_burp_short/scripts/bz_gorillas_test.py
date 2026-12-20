"""build the 5 gorillas in an empty scene, save a .blend, print tracks + checks. python bz_gorillas_test.py -- OUT.blend"""
import bpy, sys, os, time, math, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
bpy.ops.wm.read_factory_settings(use_empty=True)
import bz_layout as L
sc = bpy.context.scene; sc.render.fps = 24; sc.frame_start = 1; sc.frame_end = L.LAST
import bz_gorillas as BG
t0 = time.time(); G = BG.build({}); print('BUILD_TIME', round(time.time() - t0, 1))
NF = L.LAST
for g in G:
    tr = g['track']
    print('TRACK', g['name'], ' '.join(f't{t}:({tr[min(int(t*24),NF-1)][0]:.2f},{tr[min(int(t*24),NF-1)][1]:.2f})' for t in (0, 1, 1.5, 2.5, 4, 6, 7, 8, 8.5, 9.5, 11, 12.5, 14.5)))
    fist = g['fist']; hw = g['hold_w'] > 0.95
    print('FIST', g['name'], 'in crouched holds: lowest fist above floor  L max %.1f cm  R max %.1f cm  (median L %.1f R %.1f)' % (
        fist[hw, 0].max() * 100, fist[hw, 1].max() * 100, np.median(fist[hw, 0]) * 100, np.median(fist[hw, 1]) * 100))
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.save_as_mainfile(filepath=a[0])


def man_xy(t):
    """Jake's ground position (bz_layout): lying at (0,0) (body y -0.95..+0.9) to 2.3, getup (0,-0.2), run to JAKE_STOP 2.4-3.4,
    stays to 11.9, strolls to GATE_IN by ~13.9, through the doorway (x 1.0 -> 1.6) by 14.5. Returns list of points (segment samples)."""
    if t < 2.3: return [np.array([0.0, y]) for y in np.linspace(-0.95, 0.9, 6)]
    if t < 2.4: return [np.array(L.JAKE_GETUP)]
    if t < 3.4:
        w = (t - 2.4) / 1.0; return [np.array(L.JAKE_GETUP) * (1 - w) + np.array(L.JAKE_STOP) * w]
    if t < 11.9: return [np.array(L.JAKE_STOP)]
    if t < 13.9:
        w = (t - 11.9) / 2.0; return [np.array(L.JAKE_STOP) * (1 - w) + np.array(L.GATE_IN) * w]
    w = min(1.0, (t - 13.9) / 0.6); return [np.array(L.GATE_IN) * (1 - w) + np.array((1.6, 6.0)) * w]


if os.environ.get('CHECK', '1') == '1':
    import mocap
    for g in G:
        rep = mocap.check(g['arm'], g['res'], every=2, verbose=False)
        print('CHECK', g['name'], 'floor frames', len(rep['floor']), rep['floor'][:6], 'self', {k: (v[0], round(v[1], 1), v[2][:3], v[2][-1]) for k, v in rep['self'].items()},
              'joints', {k: (len(v), v[:3], v[-1]) for k, v in rep['joints'].items()}, 'slide_cm', rep['slide_cm'])
    mind = {}; man = {}; wall = {}
    for f in range(1, NF + 1, 2):
        sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); pts = []; t = (f - 1) / 24
        for g in G:
            ev = g['mesh'].evaluated_get(dg); m = ev.to_mesh()
            co = np.array([v.co[:] for v in m.vertices])[::20]; ev.to_mesh_clear()
            W = np.array(g['mesh'].matrix_world); pts.append(co @ W[:3, :3].T + W[:3, 3])
        mp = man_xy(t)
        for i, g in enumerate(G):
            d = min(np.linalg.norm(pts[i][:, :2] - p, axis=1).min() for p in mp)
            if d < man.get(g['name'], (9,))[0]: man[g['name']] = (d, round(t, 2))
            wx = L.WALL_X - pts[i][:, 0].max()
            if wx < wall.get(g['name'], (9,))[0]: wall[g['name']] = (wx, round(t, 2))
        for i in range(len(G)):
            for j in range(i + 1, len(G)):
                a_, b_ = pts[i], pts[j]
                if np.linalg.norm(a_.mean(0) - b_.mean(0)) > 4: continue
                d = np.sqrt(((a_[:, None, :] - b_[None, :, :]) ** 2).sum(-1)).min()
                k = (G[i]['name'], G[j]['name'])
                if d < mind.get(k, (9,))[0]: mind[k] = (d, round(t, 2))
    print('PAIR_MIN (gorilla-gorilla, m, at t)', {k: (round(v[0], 2), v[1]) for k, v in sorted(mind.items(), key=lambda x: x[1][0])})
    print('MAN_MIN (closest body point to Jake, m, at t)', {k: (round(v[0], 2), v[1]) for k, v in man.items()})
    print('WALL_MIN (body to wall plane x=1.0, m, at t)', {k: (round(v[0], 2), v[1]) for k, v in wall.items()})
    for g in G:
        arm = g['arm']; tr = {n: [] for n in ('Hips', 'LeftHand', 'RightHand', 'Spine2', 'Jaw')}
        for f in range(1, NF + 1):
            sc.frame_set(f)
            for n in tr: tr[n].append(np.array(arm.matrix_world @ arm.pose.bones[n if n == 'Jaw' else 'mixamorig:' + n].head))
        out = []
        for n, p in tr.items():
            p = np.array(p); acc = np.linalg.norm(p[2:] - 2 * p[1:-1] + p[:-2], axis=1) * 24 * 24
            hp_ = p - mocap.smooth(p, 1.5); jit = np.linalg.norm(hp_, axis=1)
            out.append(f'{n}: acc_max {acc.max():.0f} jit_max {jit.max()*100:.1f}cm @t{(jit.argmax())/24:.2f}')
        print('JITTER', g['name'], ' | '.join(out))
        if g['name'] == 'G3':
            s2 = np.array(tr['Spine2']); hp = np.array(tr['Hips'])
            print('G3_CHEST Spine2 z by t:', ' '.join('%.2f:%.3f' % (t, s2[int(t * 24), 2]) for t in np.arange(10.3, 12.2, 0.1)))
        # stillness: hips/Spine2 motion in the watch phase (never frozen): std of Spine2 z 8.5-10.4 s
        s2 = np.array(tr['Spine2']); a0, a1 = int(8.5 * 24), int(10.4 * 24)
        print('ALIVE', g['name'], 'Spine2 z range 8.5-10.4: %.1f cm, 11.7-14.5: %.1f cm; hips xy drift after arrival %.1f cm' % (
            np.ptp(s2[a0:a1, 2]) * 100, np.ptp(s2[int(11.7 * 24):NF, 2]) * 100,
            np.linalg.norm(np.ptp(np.array(tr['Hips'])[int(g['arrive'] * 24) + 12:, :2], axis=0)) * 100))
    bpy.ops.wm.save_as_mainfile(filepath=a[0])
