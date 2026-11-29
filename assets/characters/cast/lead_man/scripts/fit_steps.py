"""Steps under the elevated foot contacts of a stair clip (like mocap.fit_ladder): one bevelled wooden tread
block per step height, from the floor up, under the ball of the foot. Returns the parts."""
import math, bpy, bmesh
import numpy as np
from mathutils import Matrix, Vector
import mocap


def _block(name, center, size, yaw, mat, col):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.008, segments=2, affect='EDGES')
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me); col.objects.link(o)
    o.matrix_world = Matrix.Translation(Vector(center)) @ Matrix.Rotation(yaw, 4, 'Z')
    return o


def fit_steps(arm, res, material=None):
    T = res.T
    P = mocap.target_fk(T, res.M, res.hips)
    flags = res.info['contacts']
    rest_ank = T.head('LeftFoot')[2] - res.floor_z
    pts = []
    for s in ('Left', 'Right'):
        ib = T.map[s + 'ToeBase'] if T.j(s + 'ToeBase') is not None else T.map[s + 'Foot']
        for a, b in mocap._intervals(flags[s]):
            ank = P[a:b, T.map[s + 'Foot']].mean(0)
            h = ank[2] - rest_ank - res.floor_z
            if h > 0.06:
                ball = P[a:b, ib].mean(0)
                pts.append(((ball + ank) / 2, h))
    if not pts:
        raise RuntimeError('no elevated foot contacts')
    start = (P[0, T.map['LeftFoot']] + P[0, T.map['RightFoot']]) / 2
    fwd = np.mean([p[0] for p in pts], axis=0) - start; fwd[2] = 0
    fwd /= np.linalg.norm(fwd)
    yaw = math.atan2(fwd[1], fwd[0]) - math.pi / 2
    # group contacts into levels
    levels = []
    for c, h in sorted(pts, key=lambda p: p[1]):
        if levels and abs(h - levels[-1][1][-1]) < 0.06:
            levels[-1][0].append(c); levels[-1][1].append(h)
        else:
            levels.append(([c], [h]))
    col = bpy.data.collections.new('Steps'); bpy.context.scene.collection.children.link(col)
    parts = []
    for cs, hs in levels:
        h = float(np.mean(hs)) + res.floor_z
        c = np.mean(cs, axis=0)
        u = float((c - start) @ fwd)
        depth = 0.32
        center = start + fwd * u; center[2] = res.floor_z + (h - res.floor_z) / 2
        parts.append(_block(f'Step{len(parts)}', center, (1.0, depth, h - res.floor_z), yaw, material, col))
    return parts
