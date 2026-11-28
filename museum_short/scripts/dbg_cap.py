import bpy, sys, os, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import pen_test, anim
from mathutils import Vector
from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, '..', 'build', 'museum_anim.blend'))
sc = bpy.context.scene; body = bpy.data.objects['Fool.body']; G = bpy.data.objects['Guard']
lab = anim.mesh_labels(body)
mats = [m.name for m in body.data.materials]
vm = {}
for p in body.data.polygons:
    for v in p.vertices: vm[v] = mats[p.material_index]
sc.frame_set(200)
co, pl = pen_test.eval_obj(body)
for cn in ('Cap', 'CapVisor'):
    pc, ppl = pen_test.eval_obj(bpy.data.objects[cn]); tr = BVHTree.FromPolygons([tuple(v) for v in pc], ppl)
    near = np.nonzero(np.linalg.norm(co - pc.mean(0), axis=1) < 0.3)[0]
    w = pen_test.winding(co[near], pc, pen_test.tris(ppl))
    ins = near[w > 0.5]
    hd = np.array(G.matrix_world @ G.pose.bones['Head'].head)
    print(cn, len(ins), [(lab[i], vm.get(i), round(tr.find_nearest(Vector(co[i]))[3] * 1000, 2), tuple(np.round(co[i] - hd, 3))) for i in ins][:12])
