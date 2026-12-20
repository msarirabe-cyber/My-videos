"""Camera clearance: distance from camera to Jake's and the gorillas' evaluated meshes, every frame."""
import bpy, sys
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0]); f0, f1 = int(a[1]), int(a[2])
sc = bpy.context.scene; cam = sc.camera
meshes = [o for o in bpy.data.objects if o.type == 'MESH' and o.parent and o.parent.type == 'ARMATURE' and not o.hide_render]
print('MESHES', len(meshes))
for f in range(f0, f1 + 1):
    sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); c = cam.matrix_world.translation
    best = (9, '')
    for o in meshes:
        oe = o.evaluated_get(dg); me = oe.to_mesh()
        if not me.vertices: oe.to_mesh_clear(); continue
        mw = oe.matrix_world
        # quick reject by bbox distance
        bb = [mw @ __import__('mathutils').Vector(v) for v in oe.bound_box]
        lo = [min(v[i] for v in bb) for i in range(3)]; hi = [max(v[i] for v in bb) for i in range(3)]
        dd = sum(max(lo[i] - c[i], 0, c[i] - hi[i]) ** 2 for i in range(3)) ** 0.5
        if dd > 0.5: oe.to_mesh_clear(); continue
        t = BVHTree.FromPolygons([mw @ v.co for v in me.vertices], [p.vertices[:] for p in me.polygons])
        loc, nrm, idx, dist = t.find_nearest(c)
        inside = (c - loc).dot(nrm) < 0 if loc else False
        if dist is not None and dist < best[0]: best = (dist, o.name + (' INSIDE' if inside else ''))
        oe.to_mesh_clear()
    if best[0] < 0.25: print('F', f, round(best[0], 3), best[1], flush=True)
print('END')
