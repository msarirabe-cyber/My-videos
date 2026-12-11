"""World-space BVH of evaluated meshes without bmesh.from_mesh (which segfaults intermittently in bpy 4.2
on evaluated MakeHuman meshes)."""
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree


def world_bvh(objs):
    dg = bpy.context.evaluated_depsgraph_get()
    verts, polys, off = [], [], 0
    for o in objs:
        e = o.evaluated_get(dg)
        me = e.to_mesh()
        n = len(me.vertices)
        co = np.empty(n * 3); me.vertices.foreach_get("co", co)
        mw = np.array(e.matrix_world)
        co = co.reshape(n, 3) @ mw[:3, :3].T + mw[:3, 3]
        verts.extend(map(tuple, co))
        for p in me.polygons:
            polys.append(tuple(i + off for i in p.vertices))
        off += n
        e.to_mesh_clear()
    return BVHTree.FromPolygons(verts, polys, all_triangles=False)
