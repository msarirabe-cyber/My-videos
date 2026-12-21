"""Segment A checks, every frame (UPDATES 2026-11-27 / 11-29). Called by seg_A.py -- scan. Prints a table and writes
/mnt/project-files/bokito_video/seg_A/scan_A.txt."""
import bpy, math, os, sys
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import mocap

OUT = '/mnt/project-files/bokito_video/seg_A/'


def bvh_of(objs, dg):
    verts, polys, off = [], [], 0
    for o in objs:
        oe = o.evaluated_get(dg); me = oe.to_mesh(); mw = o.matrix_world
        verts += [mw @ v.co for v in me.vertices]; polys += [[off + i for i in p.vertices] for p in me.polygons]
        off += len(me.vertices); oe.to_mesh_clear()
    return BVHTree.FromPolygons(verts, polys), verts


def lowest_above(objs, dg, floor_bvh, mask=None):
    """for each body vertex near the ground: height above the surface straight below it (min over vertices)"""
    worst_in, n = 0.0, 0
    for o in objs:
        oe = o.evaluated_get(dg); me = oe.to_mesh(); mw = o.matrix_world
        P = np.array([tuple(mw @ v.co) for v in me.vertices]); oe.to_mesh_clear()
        low = P[P[:, 2] < P[:, 2].min() + 0.04]
        for p in low[::3]:
            hit = floor_bvh.ray_cast(Vector((p[0], p[1], p[2] + 0.5)), Vector((0, 0, -1)))
            if hit[0] is None: continue
            d = p[2] - hit[0].z; worst_in = min(worst_in, d); n += 1
    return worst_in


def skin_bvh(objs, dg, skip=('opacity', 'lash', 'hair')):
    """BVH of the body without eyelash / hair cards (transparent cards are not skin)"""
    verts, polys, off = [], [], 0
    for o in objs:
        oe = o.evaluated_get(dg); me = oe.to_mesh(); mw = o.matrix_world
        bad = {i for i, m in enumerate(me.materials) if m and any(k in m.name.lower() for k in skip)}
        verts += [mw @ v.co for v in me.vertices]
        polys += [[off + i for i in p.vertices] for p in me.polygons if p.material_index not in bad]
        off += len(me.vertices); oe.to_mesh_clear()
    return BVHTree.FromPolygons(verts, polys)


def inside_parity(bvh, v, dirs=((0, 0, 1), (0, 0, -1), (1, 0, 0))):
    """inside a closed mesh = an odd number of surface crossings along a ray; majority of 3 rays"""
    votes = 0
    for dv in dirs:
        dv = Vector(dv); o = v.copy(); n = 0
        for _ in range(50):
            hit = bvh.ray_cast(o, dv, 10.0)
            if hit[0] is None: break
            n += 1; o = hit[0] + dv * 1e-4
        votes += n % 2
    return votes >= 2


def run(R):
    sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
    S, baby, mom, yv, cam = R['S'], R['baby'], R['mom'], R['yv'], R['cam']
    import seg_A as A
    f0, f1 = A.F0, A.F1; N = f1 - f0 + 1
    rows = []
    # 1) mocap.check per character
    for name, c, res, obs in ([('Mother', mom, R['rm'], [])] if mom else []) + [('Newborn', R['nb'], R['rn'], []), ('Baby (4 months)', baby, R['rb'], []), ('Yvonne', yv, R['ry'], S['glass_panes']), ('Visitor', R['vis'], R['rv'], [])]:
        try:
            rep = mocap.check(c['arm'], res, obstacles=obs, every=1, verbose=False)
            self_n = len({f for v in rep['self'].values() for f in v[2]})
            props_n = sum(len(v) for v in rep['props'].values()) if isinstance(rep['props'], dict) else len(rep['props'])
            joints_n = sum(len(v) for v in rep['joints'].values()) if isinstance(rep['joints'], dict) else len(rep['joints'])
            slide = max((v[1] if isinstance(v, (tuple, list)) else v) for v in rep['slide_cm'].values()) if rep['slide_cm'] else 0.0
            rows.append((f'{name}: mocap.check self-intersection frames', N, self_n))
            if self_n: rows.append((f'{name}: self-intersection parts (frames, depth)', N, '; '.join('%s %d fr %.1f cm' % (k, v[0], v[1]) for k, v in list(rep['self'].items())[:6])))
            rows.append((f'{name}: through glass/props frames', N, props_n))
            rows.append((f'{name}: joint-limit frames', N, joints_n))
            rows.append((f'{name}: floor frames (mocap.check)', N, len(rep['floor'])))
            rows.append((f'{name}: foot slide max cm (mocap foot planting)', N, round(slide, 2)))
            P = mocap.target_fk(res.T, res.M, res.hips); worst = 0.0
            for sd in ('LeftFoot', 'RightFoot'):
                p = P[:, res.T.map[sd]]; low = p[:, 2] < p[:, 2].min() + 0.02
                v = np.linalg.norm(np.diff(p[:, :2], axis=0), axis=1); on = low[1:] & low[:-1]
                # longest stretch of travel while the foot stays down (cm)
                run = best = 0.0
                for i in range(len(v)):
                    run = run + v[i] if on[i] and v[i] > 0.0005 else 0.0; best = max(best, run)
                worst = max(worst, best)
            if name != 'Newborn':                                # he is carried: his feet never touch the floor
                rows.append((f'{name}: foot sliding on the floor, longest slide cm', N, round(worst * 100, 2)))
        except Exception as e:
            rows.append((f'{name}: mocap.check FAILED {e}', 0, -1))

    # her hand on her heart: forearm/hand/finger skin inside her front (mesh ray test; it misreads a hand hanging beside
    # the hips, so it runs from 12.1 s, when the hand is in front of her) + the palm's gap to the jacket
    d = A.arm_depth(yv, R['ry'], list(range(A.fr(12.1), f1 + 1)))
    rows.append(('Yvonne: hand/forearm into her jacket, deepest mm (12.1 s on)', len(d), round(max(d.values()) * 1000, 1)))
    rows.append(('Yvonne: palm gap to jacket while on her heart, mm', 2, round(A.palm_gap(yv, R['ry'], [A.fr(13.0), A.fr(14.0)]), 1)))
    # per-frame mesh checks
    straw = S['straw_bed']; sb, _ = bvh_of([straw], dg)
    set_objs = [o for o in S['floor_objects'] if o.type == 'MESH'] + list(S['glass_panes'])
    set_objs += [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith(('zb_kerb', 'zb_mull', 'zb_wall', 'zb_lintel'))]
    set_bvh, _ = bvh_of(set_objs, dg)
    gbody = lambda g: [o for o in g['ms'] if o.type == 'MESH' and not o.hide_render]
    ybody = [o for o in yv['ms'] if o.type == 'MESH' and not o.hide_render]
    gy = S['glass'].matrix_world.translation.y
    dress_objs = [o for o in S['dressing'].objects if o.type == 'MESH']
    dress_bvh, _ = bvh_of(dress_objs, dg)
    yv_vis, dress_hits, yv_glass, bb_depth = [], [], [], [0.0]
    bb_hits, ins_b, ins_m, cam_bad, cam_glass, heart_bad, roll_bad = [], [], [], [], [], [], []
    cam_loc, head_q = [], []
    float_b, float_m = [], []
    hb = A.head_bone(yv['arm'])
    for f in range(f0, f1 + 1):
        sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
        face_bvh = skin_bvh(ybody, dg)
        kid = R['nb'] if f < A.take('A3')[2] else baby          # the newborn in 1996 (A1-A2), the 4-month baby after
        people = f >= A.take('A3')[2]
        bB, _ = bvh_of(gbody(kid), dg); bM = bvh_of(gbody(mom), dg)[0] if mom else None
        if bM and bB.overlap(bM):                                    # touching is fine (she holds him): how deep is it?
            mv = [v for o in gbody(kid) for v in [o.matrix_world @ x.co for x in o.evaluated_get(dg).to_mesh().vertices][::3]]
            dep = 0.0
            for v in mv:
                p, nrm, i, d = bM.find_nearest(v)
                if p is not None and (v - p).dot(nrm) < 0 and inside_parity(bM, v): dep = max(dep, d)
            for o in gbody(kid): o.evaluated_get(dg).to_mesh_clear()
            if dep > 0.004: bb_hits.append(f)
            bb_depth.append(dep)
        if people:
            bY, _ = bvh_of(ybody, dg); bV, _ = bvh_of([o for o in R['vis']['ms'] if o.type == 'MESH'], dg)
            if bY.overlap(bV): yv_vis.append(f)
            if bV.overlap(dress_bvh) or bY.overlap(dress_bvh): dress_hits.append(f)
            if bY.overlap(bvh_of(list(S['glass_panes']), dg)[0]): yv_glass.append(f)
        ins_b.append(lowest_above(gbody(kid), dg, sb)); ins_m.append(lowest_above(gbody(mom), dg, sb) if mom else 0.0)
        # camera: not inside any mesh, never on the far side of / inside the glass
        cl = cam.matrix_world.translation.copy(); cam_loc.append(tuple(cl))
        for bv in [b for b in ((set_bvh, bB, bM, bvh_of(ybody, dg)[0]) if people else (set_bvh, bB, bM)) if b is not None]:
            p, nrm, i, d = bv.find_nearest(cl)
            if p is not None and (d < 0.03 or (cl - p).dot(nrm) < 0 and d < 0.25):
                cam_bad.append(f); break
        if abs(cl.y - gy) < 0.05: cam_glass.append(f)          # A2 looks in from the visitors' side, A1/A3-A5 from inside
        # hearts never inside her face
        for h in R['hearts']:
            if h.matrix_world.to_scale().x < 1e-3: continue
            hb_, hv = bvh_of([h], dg)
            # depth test: any heart vertex inside the skin/lid (behind the nearest face surface) = through
            fb_ = face_bvh if f == f0 or False else face_bvh
            for v in hv[::4]:
                p, nrm, i, d = fb_.find_nearest(v)
                if p is not None and d < 0.0005 or (p is not None and (v - p).dot(nrm) < 0 and d < 0.01):
                    heart_bad.append(f); break
            if heart_bad and heart_bad[-1] == f: break
        # head roll (side tilt) relative to the world horizontal
        Rw = yv['arm'].matrix_world.to_3x3().normalized()
        m = (Rw @ hb.matrix.to_3x3().normalized()) @ (Rw @ hb.bone.matrix_local.to_3x3().normalized()).inverted()
        side = m @ Vector((1, 0, 0))      # the head's own left-right axis (rest = world X), turned with the head
        roll = math.degrees(math.asin(max(-1, min(1, side.normalized().z))))
        if abs(roll) > 10: roll_bad.append(f)
        head_q.append(tuple(m.to_quaternion()))
    rows.append(('Baby (newborn, then 4-month) into mother > 4 mm (touching is fine: she holds him)', N, len(bb_hits)))
    rows.append(('Baby into mother, deepest mm', N, round(max(bb_depth) * 1000, 1)))
    rows.append(('Yvonne touching/through the glass', N, len(yv_glass)))
    rows.append(('Yvonne vs visitor touching/through', N, len(yv_vis)))
    rows.append(('Yvonne / visitor vs bench, planters, plants, rail', N, len(dress_hits)))
    rows.append(('Baby deepest vertex into straw bed (m, <-0.03 = error)', N, round(min(ins_b), 3)))
    rows.append(('Mother deepest vertex into straw bed (m, <-0.03 = error)', N, round(min(ins_m), 3)))
    rows.append(('Camera inside / within 3 cm of a mesh', N, len(cam_bad)))
    rows.append(('Camera within 5 cm of the glass plane', N, len(cam_glass)))
    rows.append(('Hearts touching her face', N, len(heart_bad)))
    rows.append(('Yvonne head roll > 10 deg', N, len(roll_bad)))
    C_ = np.array(cam_loc); acc = np.linalg.norm(C_[2:] - 2 * C_[1:-1] + C_[:-2], axis=1)
    for (n0, a0, b0, o0), (n_, a_, b_, o_) in zip(A.TAKES, A.TAKES[1:]):   # the jump at a cut is the cut, not jitter
        j = A.fr(a_)                                          # first frame of the new take
        if o0 != 'IN': acc[max(0, j - 1 - 2):j - 2 + 1] = 0   # acc[i] is centred on frame f0 + 1 + i (f0 = 1)
    rows.append(('Camera jitter: max 2nd difference (mm/frame^2), frame %d' % (f0 + 1 + int(acc.argmax())), N, round(acc.max() * 1000, 2)))
    Q = np.array(head_q); Q *= np.sign(Q[:, :1] + 1e-9)
    ang = 2 * np.degrees(np.arccos(np.clip(np.abs((Q[1:] * Q[:-1]).sum(1)), -1, 1)))
    jerk = np.abs(np.diff(ang))
    rows.append(('Yvonne head: max rotation accel (deg/frame^2, >2 = shake), frame %d' % (f0 + 1 + int(jerk.argmax())), N, round(float(jerk.max()), 2)))
    os.makedirs(OUT, exist_ok=True)
    lines = ['| scan | frames | result |', '|---|---|---|'] + [f'| {a} | {b} | {c} |' for a, b, c in rows]
    detail = dict(bb=bb_hits, cam=cam_bad, glass=cam_glass, hearts=heart_bad, roll=roll_bad)
    txt = '\n'.join(lines) + '\n\nframes: ' + repr(detail) + '\n'
    open(OUT + 'scan_A.txt', 'w').write(txt); print(txt, flush=True)
