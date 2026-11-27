"""scripted checks (CLAUDE.md 8 / 10.11 + PROMPT phone checks): python checks.py -> check/report.txt"""
import bpy, sys, os, numpy as np, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scene, anim, stage, rig, mocap
from mathutils import Vector
from mathutils.bvhtree import BVHTree
o = scene.build(); a = anim.animate(o); st = stage.stage(o, a); stage.make_camera(o, a)
stage.aim_head_at_camera(o, a, 'cashier', [1, 2, 3, 4, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16])
sc = bpy.context.scene
lines = []
def log(*x):
    s = ' '.join(str(v) for v in x); print(s, flush=True); lines.append(s)
# shot visibility of each character (only check frames where the character is in a shot that shows it)
counter = [ob for ob in o['set_meshes'] if ob.name.startswith('Cube_021') or ob.name.startswith('Cube_024')]
for key, obst in (('woman', counter), ('cashier', []), ('officer', counter), ('cust1', []), ('cust2', [])):
    res = a[key]; res.frames = (1, len(res.M))
    rep = mocap.check(o[key][1], res, obstacles=obst, every=3, verbose=False)
    log('==', key, json.dumps({k: (v if not isinstance(v, (list, dict)) or len(str(v)) < 600 else str(v)[:600]) for k, v in rep.items()}, default=str))
# phone pose A: gap between screen and the head skin, every 2nd frame where the phone is at the ear
c_r, R_r, Rh_r, wr_r, w_ear = a['ear']
ph = o['phone']; body = o['woman'][2][0]
gi = {g.index: g.name for g in body.vertex_groups}
head_idx = np.array([v.index for v in body.data.vertices if v.groups and gi.get(max(v.groups, key=lambda g: g.weight).group, '').endswith('Head')])
bad = []; gaps = []
for f in range(1, rig.NF + 1, 2):
    if w_ear[f - 1] < 0.999 or ph.hide_render: 
        sc.frame_set(f)
        if w_ear[f - 1] < 0.999: continue
    sc.frame_set(f)
    if ph.hide_render: continue
    dg = bpy.context.evaluated_depsgraph_get()
    e = body.evaluated_get(dg); me = e.to_mesh()
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    mw = np.array(e.matrix_world); P = co[head_idx] @ mw[:3, :3].T + mw[:3, 3]; e.to_mesh_clear()
    M = np.array(ph.matrix_world); R = M[:3, :3] / np.linalg.norm(M[:3, :3], axis=0); c = M[:3, 3]
    d = (P - c) @ R
    m = (np.abs(d[:, 0]) < 0.036) & (np.abs(d[:, 1]) < 0.075)
    if not m.any(): bad.append((f, 'no skin under phone')); continue
    # screen side faces the head (+Z); gap = distance from the screen plane (z=+0.004) to the nearest skin point
    g = (d[m, 2] - 0.004).min(); gaps.append(g)
    inside = ((np.abs(d[:, 0]) < 0.036) & (np.abs(d[:, 1]) < 0.075) & (np.abs(d[:, 2]) < 0.004)).sum()
    if g < -0.0005 or g > 0.004 or inside: bad.append((f, round(g * 1000, 1), int(inside)))
log('== phone pose A: frames checked', len(gaps), 'gap mm min/max', round(min(gaps) * 1000, 1) if gaps else None, round(max(gaps) * 1000, 1) if gaps else None, 'bad', bad[:40])
os.makedirs(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'check'), exist_ok=True)
open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'check', 'report.txt'), 'w').write('\n'.join(lines))
