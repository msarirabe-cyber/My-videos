import bpy, bmesh
from mathutils import Vector
def fix_normals(me_o, arm):
    """the PSX woman's mirrored half has inverted faces: point every face away from its nearest bone segment"""
    W = arm.matrix_world; M = me_o.matrix_world; seg = [(W @ b.head_local, W @ b.tail_local) for b in arm.data.bones]
    me = me_o.data; bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); fl = []
    for f in bm.faces:
        p = M @ f.calc_center_median(); best = None
        for a, b in seg:
            ab = b - a; t = max(0.0, min(1.0, (p - a).dot(ab) / max(1e-9, ab.length_squared))); c = a + ab * t; d = (p - c).length
            if best is None or d < best[0]: best = (d, c)
        n = (M.to_3x3() @ f.normal).normalized()
        if n.dot(p - best[1]) < 0: fl.append(f)
    bmesh.ops.reverse_faces(bm, faces=fl); bm.to_mesh(me); bm.free(); me.update(); print('FLIPPED', len(fl), 'of', len(me.polygons))
