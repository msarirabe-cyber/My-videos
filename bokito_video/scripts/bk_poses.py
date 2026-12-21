"""Held poses built on real mocap frames (CLAUDE: all body motion from mocap; a held frame may be adjusted by IK so
hands and feet touch what they should).
  bed_recline(c, H): Yvonne sitting up in the hospital bed, leaning back on raised pillows, legs straight under the
                     blanket, hands resting on her lap (sit_ground 5 s frame, IK legs/arms, torso leaned back)."""
import bpy, math, os, sys
import numpy as np
from mathutils import Vector, Matrix
import mocap


def _sub(T, name):
    i0 = T.map[name]; return [i for i in T.order if i == i0 or i0 in _anc(T, i)]


def _anc(T, i):
    out = []; p = T.parent[i]
    while p >= 0: out.append(p); p = T.parent[p]
    return out


def _rot_sub(T, M, name, axis, ang):
    """rotate bone `name` and everything below it by ang (radians) about world axis[3]"""
    R = mocap.rot_axis(np.asarray(axis, float), ang)
    M = M.copy(); sub = _sub(T, name)
    M[:, sub] = np.einsum('ij,fbjk->fbik', R, M[:, sub])
    return M


def surface_z(x, y, z_from=1.5, skip=()):
    """height of the first surface straight below (x, y) in the scene, ignoring objects in skip"""
    sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
    o = Vector((x, y, z_from)); hidden = []
    for ob in skip:
        if not ob.hide_viewport: ob.hide_viewport = True; hidden.append(ob)
    dg.update(); hit, loc, nrm, idx, obj, mtx = sc.ray_cast(dg, o, Vector((0, 0, -1)))
    for ob in hidden: ob.hide_viewport = False
    dg.update()
    return loc.z if hit else None


def bed_top(H):
    """the real top of the mattress (the anchor sits a few cm low): highest of a few probes along the bed's middle"""
    head_end, foot_end = H['bed_axis']; zs = []
    for k in (0.3, 0.45, 0.6, 0.75):
        p = head_end.lerp(foot_end, k); z = surface_z(p.x, p.y, z_from=1.2)
        if z is not None and abs(z - head_end.z) < 0.15: zs.append(z)
    return max(zs) if zs else head_end.z


def bed_recline(c, H, frames=(1, 200), clip_t=5.0, back_deg=None, hip_from_pillow=0.36, look_at=None):
    arm = c['arm']; top = H.get('bed_top_z') or bed_top(H); H['bed_top_z'] = top
    print('BED top %.3f (anchor %.3f)' % (top, H['bed_axis'][0].z), flush=True)
    head_end, foot_end = H['bed_axis']
    along = (foot_end - head_end); along.z = 0; along.normalize()          # bed axis, head -> foot
    heading = math.degrees(math.atan2(along.x, -along.y))                   # 0 = facing -Y
    hip = H['bed_pillow'] + along * hip_from_pillow
    seq = mocap.Sequence(); seq.add('sit_ground', start=clip_t, end=clip_t + 0.1, hold=(frames[1] - frames[0]) / 30.0)
    res = mocap.apply(arm, seq, frames[0], at=(hip.x, hip.y), heading=heading, floor_z=top, plant_feet=False, fix_arm_collisions=False)
    T, M, hips = res.T, res.M.copy(), res.hips.copy()
    n = len(M)
    # one still pose for the whole hold (the median frame), no drift
    k = n // 2; M[:] = M[k]; hips[:] = hips[k]
    P = mocap.target_fk(T, M, hips)
    fwd = np.array([along.x, along.y, 0.0]); side = np.cross([0, 0, 1.0], fwd); side /= np.linalg.norm(side)
    # torso: lean back so the chest rests on the raised pillows (angle from vertical)
    up = P[0, T.map['Neck']] - P[0, T.map['Spine']]; up /= np.linalg.norm(up)
    cur = math.degrees(math.atan2(-np.dot(up, fwd), up[2]))       # + = leaning back
    want = float(os.environ.get('BED_BACK', 38.0)) if back_deg is None else back_deg
    for sgn in (1, -1):
        M2 = _rot_sub(T, M, 'Spine', side, sgn * math.radians(want - cur))
        P2 = mocap.target_fk(T, M2, hips); u2 = P2[0, T.map['Neck']] - P2[0, T.map['Spine']]; u2 /= np.linalg.norm(u2)
        if abs(math.degrees(math.atan2(-np.dot(u2, fwd), u2[2])) - want) < 2.0: M = M2; break
    # head: the neck bends forward again so she looks ahead (at the people by the bed), not at the ceiling
    for sgn in (1, -1):
        M2 = _rot_sub(T, M, 'Neck', side, -sgn * math.radians(want * 0.75))
        P2 = mocap.target_fk(T, M2, hips); u2 = P2[0, T.map['Head']] - P2[0, T.map['Neck']]; u2 /= np.linalg.norm(u2)
        if math.degrees(math.atan2(-np.dot(u2, fwd), u2[2])) < want * 0.5: M = M2; break
    # look at the people by the bed: turn the neck (and head) about the vertical, at most 55 deg
    if look_at is not None:
        P = mocap.target_fk(T, M, hips); mw = np.array(arm.matrix_world)
        hd = P[0, T.map['Head']]
        # positions here are in the rig's own space: bring the target into it
        inv = np.linalg.inv(mw); lt = (inv @ np.array([look_at[0], look_at[1], look_at[2], 1.0]))[:3]
        fl = (inv[:3, :3] @ fwd); fl[2] = 0; fl /= np.linalg.norm(fl)
        d = lt - hd; d[2] = 0; d /= np.linalg.norm(d)
        upl = inv[:3, :3] @ np.array([0, 0, 1.0]); upl /= np.linalg.norm(upl)
        # pick the turn by looking through her own eyes: eye bones' midpoint minus the head joint = where she faces
        sc_ = bpy.context.scene
        hb = next(b for b in arm.pose.bones if b.name.split(':')[-1] == 'Head')
        body = c['ms'][0]; gi = body.vertex_groups.get('Bip01 MNose')
        nose_ix = [v.index for v in body.data.vertices if gi and any(g.group == gi.index and g.weight > 0.5 for g in v.groups)][:40]
        def nose_pt():
            dg = bpy.context.evaluated_depsgraph_get(); oe = body.evaluated_get(dg); mm = oe.to_mesh()
            p = sum((body.matrix_world @ mm.vertices[i].co for i in nose_ix), Vector()) / len(nose_ix); oe.to_mesh_clear(); return p
        best = None; M0_look = M
        for deg in (-50, -25, 0, 25, 50):
            yaw = math.radians(deg)
            Mx = _rot_sub(T, _rot_sub(T, M, 'Neck', upl, yaw * 0.45), 'Head', upl, yaw * 0.55)
            mocap.write_action(T, Mx, hips, frames[0], 'bed_look_probe'); sc_.frame_set(frames[0]); bpy.context.view_layer.update()
            hp = arm.matrix_world @ hb.head
            ep = nose_pt() if nose_ix else hp + Vector((0, -0.1, 0))
            fv = ep - hp; fv.z = 0; tv = Vector(look_at) - hp; tv.z = 0
            sc2 = fv.normalized().dot(tv.normalized())
            if best is None or sc2 > best[0]: best = (sc2, yaw, Mx)
        _, yaw, M = best
        if os.environ.get('BED_YAW'):
            yaw = math.radians(float(os.environ['BED_YAW'])); M = _rot_sub(T, _rot_sub(T, M0_look, 'Neck', upl, yaw * 0.45), 'Head', upl, yaw * 0.55)
        print('BED_RECLINE look yaw %.0f deg' % math.degrees(yaw), flush=True)
    # seat: the hip joints sit ~0.10 m above the mattress (a seated pelvis), so the legs can lie flat
    P = mocap.target_fk(T, M, hips)
    hj = 0.5 * (P[0, T.map['LeftUpLeg']] + P[0, T.map['RightUpLeg']])
    hips = hips + np.array([0, 0, top + float(os.environ.get('BED_SEAT', 0.10)) - hj[2]])
    P = mocap.target_fk(T, M, hips)
    # legs straight out along the bed, heels on the mattress, a little apart
    for s, sx in (('Left', 1), ('Right', -1)):
        ihp = T.map[s + 'UpLeg']; L = np.linalg.norm(P[0, T.map[s + 'Leg']] - P[0, ihp]) + np.linalg.norm(P[0, T.map[s + 'Foot']] - P[0, T.map[s + 'Leg']])
        hp = P[0, ihp]; tgt = hp + fwd * (L * 0.95); tgt[2] = top + float(os.environ.get('BED_HEEL', 0.06))
        tgt = tgt + (P[0, ihp] - P[0, T.map['Hips']]) * 0.6
        M = mocap.leg_ik(T, M, hips, s, np.repeat(tgt[None], n, 0)); P = mocap.target_fk(T, M, hips)
    # hands resting on the lap (on the blanket over the thighs)
    for s in ('Left', 'Right'):
        thigh = (P[0, T.map[s + 'UpLeg']] * 0.45 + P[0, T.map[s + 'Leg']] * 0.55); thigh[2] = top + 0.20
        thigh = thigh + (P[0, T.map[s + 'UpLeg']] - P[0, T.map['Hips']]) * 0.5
        M = mocap.arm_ik(T, M, hips, s, np.repeat(thigh[None], n, 0)); P = mocap.target_fk(T, M, hips)
    mocap.write_action(T, M, hips, frames[0], 'bed_recline')
    res.M, res.hips = M, hips; res.action = arm.animation_data.action
    # seat the lowest point (her seat) on the mattress
    sc = bpy.context.scene; sc.frame_set(frames[0])
    dg = bpy.context.evaluated_depsgraph_get(); oe = c['ms'][0].evaluated_get(dg); mm = oe.to_mesh()
    z = min((c['ms'][0].matrix_world @ v.co).z for v in mm.vertices); oe.to_mesh_clear()
    res.fwd, res.side = fwd, side
    print('BED_RECLINE lowest point %.3f above the mattress' % (z - top), flush=True)
    if z < top - 0.005: res.hips = hips + np.array([0, 0, top - z]); mocap.write_action(T, M, res.hips, frames[0], 'bed_recline')
    return res


def bed_pillows(H, res, pillow_name=None, gap=0.015):
    """two copies of the room's own pillow stood up behind her back as a backrest, tilted to match her back.
    Returns the new objects."""
    T, M, hips = res.T, res.M, res.hips
    P = mocap.target_fk(T, M, hips)
    pl = H['bed_pillow']
    src = None
    for o in bpy.data.objects:
        if o.type != 'MESH': continue
        bb = [o.matrix_world @ Vector(b) for b in o.bound_box]; ctr = sum(bb, Vector()) / 8
        dims = [max(p[i] for p in bb) - min(p[i] for p in bb) for i in range(3)]
        if (ctr - pl).length < 0.12 and dims[2] < 0.25: src = o; break
    if src is None: print('BED_PILLOWS: no pillow found'); return []
    fwd = Vector(res.fwd); side = Vector(res.side)
    arm = T.arm; bpy.context.scene.frame_set(res.frames[0]); bpy.context.view_layer.update()
    def bw(n):
        pb = next(b for b in arm.pose.bones if b.name.split(':')[-1] == n); return arm.matrix_world @ pb.head
    sp, nk = bw('Spine'), bw('Neck')
    up = (nk - sp).normalized()
    back_n = -(up.cross(side)).normalized()                 # points out of her back
    if back_n.dot(-fwd) < 0: back_n = -back_n
    # her back surface: ~0.11 m behind the spine line
    out = []
    for k, (along_up, thick) in enumerate(((0.10, 0.0), (0.38, 0.0))):
        o = src.copy(); o.data = src.data.copy(); o.name = 'bed_backrest_%d' % k
        for c in src.users_collection: c.objects.link(o)
        # rest: pillow lies flat (thin along Z). Stand it so its thin axis = back_n, its long axis = side
        ctr_local = sum((Vector(b) for b in src.bound_box), Vector()) / 8
        R = Matrix((side, up, back_n)).transposed().to_4x4()      # local X->side, Y->up, Z->back_n
        half = (max(b[2] for b in src.bound_box) - min(b[2] for b in src.bound_box)) / 2 * src.matrix_world.to_scale().z
        c_world = sp + up * along_up + back_n * (0.115 + half + gap)
        S = Matrix.Diagonal(src.matrix_world.to_scale()).to_4x4()
        o.matrix_world = Matrix.Translation(c_world) @ R @ S @ Matrix.Translation(-ctr_local)
        out.append(o)
    # the lower one must not go into the mattress: lift both if needed
    bpy.context.view_layer.update()
    top = H['bed_axis'][0].z
    lowz = min((o.matrix_world @ Vector(b)).z for o in out for b in o.bound_box)
    if lowz < top - 0.03:
        for o in out: o.location.z += (top - 0.03 - lowz)
    print('BED_PILLOWS', [tuple(round(x, 2) for x in o.matrix_world.translation) for o in out], flush=True)
    return out


def bed_blanket(H, res, body, color=(0.16, 0.28, 0.42), half_w=0.66, smooth_iter=14):
    """a hospital blanket laid over her legs: a grid dropped straight down onto her body and the mattress (ray casts),
    relaxed so it tents between and over the legs, hanging a little over both sides, then frozen as a mesh"""
    import bmesh
    from mathutils.bvhtree import BVHTree
    top = H.get('bed_top_z') or bed_top(H); head_end, foot_end = H['bed_axis']
    fwd = Vector(res.fwd); side = Vector(res.side)
    arm = res.T.arm; sc = bpy.context.scene; sc.frame_set(res.frames[0])
    pb = next(b for b in arm.pose.bones if b.name.split(':')[-1] == 'Hips'); hip = arm.matrix_world @ pb.head
    dg = bpy.context.evaluated_depsgraph_get()
    bodies = body if isinstance(body, (list, tuple)) else [body]
    vs, fs = [], []
    for m in bodies:
        oe = m.evaluated_get(dg); mm = oe.to_mesh(); off = len(vs)
        names = {g.index: g.name for g in m.vertex_groups}
        leg = []
        for v in m.data.vertices:
            g = max(v.groups, key=lambda x: x.weight, default=None); nm = names.get(g.group, '') if g else ''
            leg.append(any(k in nm for k in ('UpLeg', 'Leg', 'Foot', 'Toe', 'Hips', 'Thigh', 'Calf')))
        vs += [m.matrix_world @ v.co for v in mm.vertices]
        fs += [[off + i for i in p.vertices] for p in mm.polygons if sum(leg[i] for i in p.vertices) * 2 > len(p.vertices)]
        oe.to_mesh_clear()
    tree = BVHTree.FromPolygons(vs, fs)
    s0 = (hip - head_end).dot(fwd) + 0.06; s1 = (foot_end - head_end).dot(fwd) - 0.04
    nu, nv = 48, 64
    me = bpy.data.meshes.new('blanket'); bm = bmesh.new(); grid = []
    mid_w = 0.56
    for j in range(nv + 1):
        row = []
        for i in range(nu + 1):
            u = -half_w + 2 * half_w * i / nu; v = s0 + (s1 - s0) * j / nv
            p = head_end + fwd * v + side * u
            mz = surface_z(p.x, p.y, z_from=top + 0.3, skip=bodies) if abs(u) <= mid_w else None
            z = (mz if (mz is not None and abs(mz - top) < 0.08) else top) + 0.012
            hit = tree.ray_cast(Vector((p.x, p.y, top + 0.8)), Vector((0, 0, -1)))
            if hit[0] is not None and z < hit[0].z: z = hit[0].z + 0.03
            over = abs(u) - mid_w
            if over > 0: z = top + 0.012 - min(over * 3.0, 0.22)
            row.append(bm.verts.new(Vector((p.x, p.y, z))))
        grid.append(row)
    for j in range(nv):
        for i in range(nu): bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
    # dilate: each point at least as high as its neighbours' leg hits (the legs are round: a grid point beside a
    # shin must still clear it)
    Z = [[grid[j][i].co.z for i in range(nu + 1)] for j in range(nv + 1)]
    for j in range(nv + 1):
        for i in range(nu + 1):
            m_ = max(Z[jj][ii] for jj in range(max(0, j - 2), min(nv, j + 2) + 1) for ii in range(max(0, i - 2), min(nu, i + 2) + 1))
            grid[j][i].co.z = max(grid[j][i].co.z, m_ - 0.01)
    # relax: smooth only upward (tents over the legs, never sinks into them)
    for it in range(smooth_iter):
        new = {}
        for v in bm.verts:
            nb = [e.other_vert(v) for e in v.link_edges]
            avg = sum((n.co for n in nb), Vector()) / len(nb)
            new[v] = max(v.co.z, avg.z) if True else avg.z
        for v, z in new.items(): v.co.z = 0.5 * v.co.z + 0.5 * z
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new('hospital_blanket', me); sc.collection.objects.link(o)
    sol = o.modifiers.new('thick', 'SOLIDIFY'); sol.thickness = 0.01; sol.offset = 1.0
    for p in o.data.polygons: p.use_smooth = True
    mat = bpy.data.materials.new('blanket_cotton'); mat.use_nodes = True; bs = mat.node_tree.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value = (*color, 1); bs.inputs['Roughness'].default_value = 0.85
    bs.inputs['Sheen Weight'].default_value = 0.6
    o.data.materials.append(mat)
    zs = [v.co.z for v in o.data.vertices]
    print('BED_BLANKET z %.3f..%.3f (mattress %.3f)' % (min(zs), max(zs), top), flush=True)
    return o
