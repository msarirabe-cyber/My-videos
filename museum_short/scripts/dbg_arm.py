import bpy, sys, os, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import anim, pen_test
from mathutils.bvhtree import BVHTree
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, '..', 'build', 'museum_anim.blend'))
sc = bpy.context.scene; G = bpy.data.objects['Guard']; body = bpy.data.objects['Fool.body']
lab = anim.mesh_labels(body); SIDE = anim.arm_masks(lab)
domw = np.array([max((g.weight for g in v.groups), default=0) / max(sum(g.weight for g in v.groups), 1e-9) for v in body.data.vertices])
pure = domw >= 0.97
ps = [SIDE[p.vertices[0]] for p in body.data.polygons]
for f in [int(x) for x in sys.argv[-1].split(',')]:
    sc.frame_set(f); co, pl = pen_test.eval_obj(body)
    for sd in 'LR':
        idx = np.nonzero((SIDE == sd) & pure)[0]
        w = pen_test.winding(co[idx], co, pen_test.tris(pl))
        bad = idx[w > 1.0]
        tr = BVHTree.FromPolygons([tuple(v) for v in co], [pp for i, pp in enumerate(pl) if ps[i] != sd])
        sh = np.array(G.matrix_world @ G.pose.bones['upper_arm.' + sd].head)
        out = []
        for k in bad:
            loc, n, i, d = tr.find_nearest(Vector(co[k]))
            if d < 0.03: out.append((lab[k], round(d * 1000, 1), round(float(np.linalg.norm(co[k] - sh)) * 100, 1)))
        from collections import Counter
        print('F', f, sd, len(out), Counter(o[0] for o in out).most_common(5), sorted(out, key=lambda x: -x[1])[:4])
