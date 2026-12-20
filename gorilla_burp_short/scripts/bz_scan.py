"""Human-pose + pass-through scan for the gorilla burp Short (CLAUDE.md 8 / 10.11): mocap.check on Jake,
Jake vs gorillas / wall / ground on the skinned meshes, every 2nd frame."""
import bpy, sys, numpy as np, json
sys.path[:0] = ['/tmp/work/burp/scripts', '/home/user/My-videos/mocap']
import bz_scene, bz_layout as L, mocap
S = bz_scene.build(samples=4, dense_grass=False)
sc = bpy.context.scene; J = S['arm']
rep = mocap.check(J, S['res'], obstacles=[o for o in S.get('obstacles', []) if o.type == 'MESH' and o.name != S['ground'].name], every=2, verbose=False)
try: mocap.print_report(rep)
except Exception as e: print('REPORT', rep if not isinstance(rep, dict) else {k: (v if not isinstance(v, list) else v[:8]) for k, v in rep.items()})
def pts(o, dg, step=5):
    e = o.evaluated_get(dg); me = e.to_mesh(); n = len(me.vertices); co = np.empty(n * 3); me.vertices.foreach_get('co', co)
    co = co.reshape(-1, 3)[::step]; M = np.array(o.matrix_world); P = co @ M[:3, :3].T + M[:3, 3]; e.to_mesh_clear(); return P
jm = [o for o in J.children if o.type == 'MESH' and not o.hide_render]
gm = [(g['name'], g['mesh']) for g in S['gorillas']]
worst = {}
for f in range(1, L.LAST + 1, 2):
    sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); t = (f - 1) / 24
    P = np.concatenate([pts(o, dg) for o in jm])
    zmin = P[:, 2].min(); xmax = P[:, 0].max()
    if zmin < -0.025: print('FLOOR', round(t, 2), round(zmin, 3))
    inside_door = (P[:, 1] > 5.46) & (P[:, 1] < 6.54) & (P[:, 2] < 2.04)
    if (P[~inside_door, 0] > 1.0).any(): print('WALL', round(t, 2), round(float(P[~inside_door, 0].max()), 3))
    for n, m in gm:
        G = pts(m, dg, 9)
        lo = G.min(0) - 0.3; hi = G.max(0) + 0.3
        if ((P > lo) & (P < hi)).all(1).any():
            from scipy.spatial import cKDTree
            d = cKDTree(G).query(P)[0].min()
        else: d = 9.0
        worst[n] = min(worst.get(n, 9), d)
        if d < 0.05: print('TOUCH', n, round(t, 2), round(d, 3))
print('MIN Jake-gorilla distances', {k: round(v, 3) for k, v in worst.items()})
