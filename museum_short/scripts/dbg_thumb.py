import bpy, sys, os, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import grip, pen_test
from mathutils import Vector
from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, '..', 'build', 'museum_anim.blend'))
sc = bpy.context.scene; G = bpy.data.objects['Guard']; body = bpy.data.objects['Fool.body']; pen = bpy.data.objects['Pen']
for f in (318, 370):
    sc.frame_set(f)
    co, pl = pen_test.eval_obj(body); pc, ppl = pen_test.eval_obj(pen)
    tr = BVHTree.FromPolygons([tuple(v) for v in pc], ppl)
    pm = pen.matrix_world; c = np.array(pm.translation); d = np.array(pm.to_3x3() @ Vector((0, 0, 1)))
    print('F', f, 'solve-style', {k: round(float(v), 2) for k, v in grip._gaps(G, body, c + d * 0.09, d, -0.09, 0.043).items()})
    for fn in ('thumb3.R', 'index3.R', 'middle3.R'):
        t = np.array(G.matrix_world @ G.pose.bones[fn].tail); h = np.array(G.matrix_world @ G.pose.bones[fn].head)
        reg = co[np.linalg.norm(co - t, axis=1) < 0.018]
        ds = []
        for p in reg:
            loc, n, i, dist = tr.find_nearest(Vector(p)); ds.append(dist if (Vector(p) - loc).dot(n) >= 0 else -dist)
        print('  scan-style', fn, len(reg), round(min(ds) * 1000, 2) if ds else None, 'tip->axis mm', round(float(np.linalg.norm(np.cross(t - c, d))) * 1000, 1), 'head->axis', round(float(np.linalg.norm(np.cross(h - c, d))) * 1000, 1))
sc.frame_set(370)
co, pl = pen_test.eval_obj(body)
for obn in ['Pen'] + [c.name for c in pen.children]:
    o = bpy.data.objects[obn]; pc, ppl = pen_test.eval_obj(o)
    w = pen_test.winding(pc, co, pen_test.tris(pl))
    inside = pc[w > 0.5]
    loc = np.array([pen.matrix_world.inverted() @ Vector(p) for p in inside]) if len(inside) else np.zeros((0, 3))
    tr = BVHTree.FromPolygons([tuple(v) for v in co], pl)
    print('IN', obn, len(inside), np.round(loc[:, 2], 3)[:10] if len(loc) else '', 'depth mm', [round(tr.find_nearest(Vector(p))[3] * 1000, 1) for p in inside][:10])
