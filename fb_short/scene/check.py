"""Scripted animation checks (run inside anim.py with --check, after baking).
Reports, per frame:
  feet      - lowest shoe point above the floor (floating) or below it (sinking)
  props     - sack resting height when on a surface
  set       - character vertices more than 1.5 cm inside a solid set box (walls, furniture, chair, desk...)
  body      - capsule overlaps: limb vs own torso/head, leg vs leg, character vs character
  joints    - elbows/knees bending the wrong way or past human limits, neck over-rotation
"""
import bpy, math, json
import numpy as np
from mathutils import Vector, Matrix
from actors import Frame

PEN = 0.015            # allowed penetration (contact), m


def seg_dist(p1, q1, p2, q2):
    """Closest distance between segments p1q1 and p2q2."""
    d1, d2, r = q1 - p1, q2 - p2, p1 - p2
    a, e, f = d1.dot(d1), d2.dot(d2), d2.dot(r)
    if a <= 1e-9 and e <= 1e-9:
        return (p1 - p2).length
    if a <= 1e-9:
        s, t = 0.0, max(0, min(1, f / e))
    else:
        c = d1.dot(r)
        if e <= 1e-9:
            t, s = 0.0, max(0, min(1, -c / a))
        else:
            b = d1.dot(d2)
            den = a * e - b * b
            s = max(0, min(1, (b * f - c * e) / den)) if den > 1e-9 else 0.0
            t = (b * s + f) / e
            if t < 0:
                t, s = 0.0, max(0, min(1, -c / a))
            elif t > 1:
                t, s = 1.0, max(0, min(1, (b - c) / a))
    return ((p1 + d1 * s) - (p2 + d2 * t)).length


CAPS = {  # name: (from bone, to bone, radius)
    'torso': ('Hips', 'Neck', 0.125),
    'head': ('Head', 'HeadTop_End', 0.095),
    'uarmL': ('LeftArm', 'LeftForeArm', 0.045), 'farmL': ('LeftForeArm', 'LeftHand', 0.038), 'handL': ('LeftHand', 'LeftHandMiddle2', 0.035),
    'uarmR': ('RightArm', 'RightForeArm', 0.045), 'farmR': ('RightForeArm', 'RightHand', 0.038), 'handR': ('RightHand', 'RightHandMiddle2', 0.035),
    'thighL': ('LeftUpLeg', 'LeftLeg', 0.075), 'shinL': ('LeftLeg', 'LeftFoot', 0.055),
    'thighR': ('RightUpLeg', 'RightLeg', 0.075), 'shinR': ('RightLeg', 'RightFoot', 0.055),
}
SELF_PAIRS = [('farmL', 'torso'), ('handL', 'torso'), ('farmR', 'torso'), ('handR', 'torso'),
              ('farmL', 'head'), ('farmR', 'head'), ('uarmL', 'head'), ('uarmR', 'head'),
              ('farmL', 'farmR'), ('handL', 'handR'), ('shinL', 'shinR'), ('thighL', 'thighR'),
              ('handL', 'thighL'), ('handR', 'thighR'), ('farmL', 'thighL'), ('farmR', 'thighR')]
# deliberate contacts in the script (hands laced for the knuckle crack, hands on cheeks/head, hands on hips)
ALLOW_SELF = {('handL', 'handR'), ('farmL', 'head'), ('farmR', 'head'), ('handL', 'torso'), ('handR', 'torso')}


def capsules(rig, frame_data):
    pose, loc, yaw, hide = frame_data
    F = Frame(rig, pose, loc, yaw)
    out = {}
    for k, (a, b, r) in CAPS.items():
        if a in pose.basis and b in pose.basis:
            out[k] = (F.head_w(a), F.head_w(b), r)
    return out, F


def anterior_local(rig, bone):
    """Bone-local axis that points to the character's front (-Y) in the rest pose."""
    R = rig.rest[bone].to_3x3().normalized()
    return R.inverted() @ Vector((0, -1, 0))


def joint_checks(rig, F):
    issues = []
    p = F.p
    for side in ('Left', 'Right'):
        # elbow: forearm must bend toward the arm's front (never hyperextend), max ~150 deg
        u = (p.head(side + 'ForeArm') - p.head(side + 'Arm')).normalized()
        fa = (p.head(side + 'Hand') - p.head(side + 'ForeArm')).normalized()
        ang = math.degrees(u.angle(fa))
        n = fa - u * fa.dot(u)
        front = (p.M[side + 'Arm'].to_3x3().normalized() @ anterior_local(rig, side + 'Arm'))
        if ang > 150:
            issues.append('%s elbow %.0f deg > 150' % (side, ang))
        if ang > 12 and n.length > 1e-6 and n.normalized().dot(front) < -0.35:
            issues.append('%s elbow bends backward (%.0f deg)' % (side, ang))
        # knee: shin must fold backward, max ~160 deg
        t = (p.head(side + 'Leg') - p.head(side + 'UpLeg')).normalized()
        sh = (p.head(side + 'Foot') - p.head(side + 'Leg')).normalized()
        ang = math.degrees(t.angle(sh))
        n = sh - t * sh.dot(t)
        back = -(p.M[side + 'UpLeg'].to_3x3().normalized() @ anterior_local(rig, side + 'UpLeg'))
        if ang > 160:
            issues.append('%s knee %.0f deg > 160' % (side, ang))
        if ang > 12 and n.length > 1e-6 and n.normalized().dot(back) < -0.35:
            issues.append('%s knee bends forward (%.0f deg)' % (side, ang))
    # neck/head: yaw relative to chest
    ch = p.M['Spine2'].to_3x3().normalized() @ anterior_local(rig, 'Spine2')
    hd = p.M['Head'].to_3x3().normalized() @ anterior_local(rig, 'Head')
    ch.z = hd.z = 0
    if ch.length > 0.1 and hd.length > 0.1:
        a = math.degrees(ch.angle(hd))
        if a > 85:
            issues.append('head turned %.0f deg vs chest' % a)
    return issues


def solid_boxes():
    """Oriented boxes of the solid set pieces (cube-based objects) for penetration tests."""
    out = []
    skip = ('floor', 'rug', 'ground', 'road', 'lane', 'sidewalk', 'walkway', 'curb', 'apt_rug', 'apt_floor', 'apt_porch',
            'step', 'paint', 'glass', 'curtain', 'mirror', 'pic', 'book', 'bb', 'w1_', 'bedwin', 'frame', 'mon_led', 'tower_led',
            'mousepad', 'keys', 'apt_win_glass', 'found', 'ceiling', 'slab', 'apt_ceiling', 'poster', 'dr_front', 'handle',
            'drawer', 'pizza', 'lane', 'mon_logo', 'tower_drive', 'jb_velvet', 'jb_lid_velvet')
    for o in bpy.data.objects:
        if o.type != 'MESH' or len(o.data.vertices) != 8:
            continue
        if any(o.name.startswith(sk) or sk in o.name for sk in skip):
            continue
        out.append(o)
    return out


def char_verts(meshes, dg):
    pts = []
    for m in meshes:
        if m.name.endswith('_removed') or m.hide_render:
            continue
        e = m.evaluated_get(dg)
        me = e.to_mesh()
        n = len(me.vertices)
        a = np.empty(n * 3)
        me.vertices.foreach_get('co', a)
        a = a.reshape(n, 3)
        M = np.array(e.matrix_world)
        a = a @ M[:3, :3].T + M[:3, 3]
        pts.append(a)
        e.to_mesh_clear()
    return np.concatenate(pts) if pts else np.zeros((0, 3))


def box_local(o):
    """World->local transform + local bounds of a box object."""
    Mi = np.array(o.matrix_world.inverted())
    bb = np.array([list(c) for c in o.bound_box])
    return Mi, bb.min(axis=0), bb.max(axis=0)


def run(S, P, pm, CAST, frames, sack, out_path, FAR):
    boxes = solid_boxes()
    # dynamic boxes (chair parts, door, lid) need per-frame bounds
    dyn = [o for o in bpy.data.objects if o.type == 'MESH' and (o.name.startswith('chair_') or o.name in ('front_door', 'jb_lid'))]
    rigs = {'parker': (P, pm)}
    for k, (r, m, a) in CAST.items():
        rigs[k] = (r, m)
    report = {}
    totals = {'feet': 0, 'props': 0, 'set': 0, 'body': 0, 'joints': 0}
    for f in frames:
        S.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        fr = {}
        caps = {}
        for name, (rig, meshes) in rigs.items():
            fd = rig.frames.get(f)
            if not fd or fd[3]:
                continue
            c, F = capsules(rig, fd)
            caps[name] = c
            # joints
            ji = joint_checks(rig, F)
            if ji:
                fr.setdefault('joints', []).extend(['%s: %s' % (name, x) for x in ji])
            # self overlaps
            for a, b in SELF_PAIRS:
                if a in c and b in c:
                    d = seg_dist(c[a][0], c[a][1], c[b][0], c[b][1])
                    if d < c[a][2] + c[b][2] - 0.025 and (a, b) not in ALLOW_SELF:
                        fr.setdefault('body', []).append('%s: %s through %s (%.1f cm)' % (name, a, b, (c[a][2] + c[b][2] - d) * 100))
            # set penetration + feet
            V = char_verts(meshes, dg)
            if len(V) == 0:
                continue
            shoes = char_verts([m for m in meshes if 'shoe' in m.name.lower() or 'footwear' in m.name.lower()], dg)
            if len(shoes):
                zmin = shoes[:, 2].min()
                cen = shoes.mean(axis=0)
                # floor height under the feet (couch/sill/stool cases are reported, then judged)
                if zmin > 0.04:
                    fr.setdefault('feet', []).append('%s: lowest shoe %.1f cm above floor' % (name, zmin * 100))
                if zmin < -0.02:
                    fr.setdefault('feet', []).append('%s: shoe %.1f cm below floor' % (name, -zmin * 100))
            hits = []
            for o in boxes + dyn:
                if o.hide_render:
                    continue
                Mi, lo, hi = box_local(o)
                L = V @ Mi[:3, :3].T + Mi[:3, 3]
                sc = np.array(o.matrix_world.to_scale())
                inside = np.all((L > lo + PEN / sc) & (L < hi - PEN / sc), axis=1)
                n = int(inside.sum())
                if n > 3:
                    Li = L[inside]
                    depth = np.minimum(Li - lo, hi - Li) * sc
                    hits.append('%s in %s (%d verts, %.1f cm deep)' % (name, o.name, n, depth.min(axis=1).max() * 100))
            if hits:
                fr.setdefault('set', []).extend(hits)
        # character vs character
        names = list(caps)
        for i in range(len(names)):
            for j in range(i + 1, len(names)):
                ca, cb = caps[names[i]], caps[names[j]]
                for ka, (p1, q1, r1) in ca.items():
                    for kb, (p2, q2, r2) in cb.items():
                        d = seg_dist(p1, q1, p2, q2)
                        if d < r1 + r2 - 0.02:
                            fr.setdefault('body', []).append('%s.%s through %s.%s' % (names[i], ka, names[j], kb))
        # sack mesh vs Parker's body capsules (vertex depth inside each capsule)
        if not sack.hide_render and 'parker' in caps and (sack.matrix_world.translation - FAR).length > 1:
            SV = char_verts([sack], dg)
            for kc, (p1, q1, r1) in caps['parker'].items():
                a_ = np.array(p1)
                ab = np.array(q1) - a_
                L2 = max(1e-9, ab.dot(ab))
                tt = np.clip((SV - a_) @ ab / L2, 0, 1)
                d = np.linalg.norm(SV - (a_ + tt[:, None] * ab), axis=1)
                depth = (r1 - d).max()
                if depth > 0.03:
                    fr.setdefault('body', []).append('sack through parker.%s (%.1f cm)' % (kc, depth * 100))
        # sack resting
        if not sack.hide_render and (sack.matrix_world.translation - FAR).length > 1:
            e = sack.evaluated_get(dg)
            me = e.to_mesh()
            zs = [(e.matrix_world @ v.co).z for v in me.vertices]
            e.to_mesh_clear()
            zmin = min(zs)
            fr['sack_zmin'] = round(zmin, 3)
        for k in totals:
            if k in fr:
                totals[k] += 1
        if any(k in fr for k in totals):
            report[f] = fr
    # render-setting checks (rule 10)
    report['settings'] = {'motion_blur': S.render.use_motion_blur, 'compositor_nodes': bool(S.use_nodes),
                          'view_transform': S.view_settings.view_transform, 'look': S.view_settings.look}
    report['totals_frames_flagged'] = totals
    json.dump(report, open(out_path, 'w'), indent=1)
    print('CHECK totals', totals, flush=True)
    return report
