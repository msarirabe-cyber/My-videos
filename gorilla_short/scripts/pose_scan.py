"""POSE SCAN - fails poses that don't look like a real body standing/crouching on the ground.
Added after the owner rejected the first gorilla stills ("they dont look human"): the gorilla crouched in mid-air,
Jake stiff on tiptoe and tilted back like a plank, Jake floating cross-legged in the burp crouch, a stiff raised arm.

Checks, per character, per frame (skinned mesh + bones, world space, floor z = 0):
  FLOAT       lowest point of the body more than 2 cm above the floor (a run's flight phase is allowed up to 15 cm)
  SINK        any part more than 1.5 cm under the floor
  OFF_BALANCE centre of mass (segment-weighted) more than 4 cm outside the area of the body touching the floor,
              while the body is not moving (centre of mass slower than 0.35 m/s; a step or lunge is meant to be in flight)
  TIPTOE      a standing foot on the floor with the heel lifted more than 22 deg (vs its rest pose)
  TOE_UP      a foot on the floor with the front tipped up more than 20 deg
  PLANK       whole body straight (knees and hips nearly unbent) but tilted more than 8 deg from vertical
  FOOT_TWIST  a foot on the floor pointing more than 70 deg away from where the body faces (feet at odd angles)
  LEAN_BACK   standing with the torso leaning back more than 15 deg
  KNEE_BACK   a knee bent backwards (behind the hip-ankle line by more than 1.5 cm)
  STIFF_ARM   a raised hand (above the shoulder) on an arm that is almost straight (elbow bent < 30 deg)
  FROZEN      (whole-run mode) no bone turns more than 0.3 deg over a full second
usage (inside Blender python):  import pose_scan; rep = pose_scan.scan(chars, frames)
   chars = [dict(name='Jake', arm=arm, meshes=[...], airborne=set_of_frames), ...]
CLI:  python pose_scan.py -- FRAMES|all OUT.txt     (builds the scene from g_scene, no render)"""
import math, sys
import numpy as np

FLOOR = 0.0
SEG = (  # (from, to, mass share) - Dempster body-segment masses
    ('Hips', 'Neck', 0.50), ('Neck', 'Head', 0.081),
    ('LeftArm', 'LeftForeArm', 0.028), ('RightArm', 'RightForeArm', 0.028),
    ('LeftForeArm', 'LeftHand', 0.022), ('RightForeArm', 'RightHand', 0.022),
    ('LeftUpLeg', 'LeftLeg', 0.10), ('RightUpLeg', 'RightLeg', 0.10),
    ('LeftLeg', 'LeftFoot', 0.0465), ('RightLeg', 'RightFoot', 0.0465),
    ('LeftFoot', 'LeftToeBase', 0.0145), ('RightFoot', 'RightToeBase', 0.0145))


def _joints(arm):
    import mocap
    W = arm.matrix_world; J = {}
    for pb in arm.pose.bones:
        c = mocap.canonical(pb.name)
        if c not in J:
            J[c] = np.array(W @ pb.head)
            J[c + '_tail'] = np.array(W @ pb.tail)
    if 'Neck' not in J: J['Neck'] = J['Head']
    for s in ('Left', 'Right'):
        if s + 'ToeBase' not in J: J[s + 'ToeBase'] = J[s + 'Foot_tail']
    return J


def _ang(a, b):
    a = a / (np.linalg.norm(a) + 1e-9); b = b / (np.linalg.norm(b) + 1e-9)
    return math.degrees(math.acos(max(-1.0, min(1.0, float(a @ b)))))


def _foot_pitch(J, s):
    v = J[s + 'ToeBase'] - J[s + 'Foot']
    return math.degrees(math.atan2(-v[2], math.hypot(v[0], v[1])))   # + = heel higher than ball


def _hull_dist(pts2, p):
    """signed distance of p outside the convex hull of pts2 (<0 inside). 1-2 points -> distance to the point/segment."""
    pts2 = np.unique(np.round(pts2, 3), axis=0)
    if len(pts2) == 0: return 9.9
    if len(pts2) < 3:
        if len(pts2) == 1: return float(np.linalg.norm(p - pts2[0]))
        a, b = pts2[0], pts2[1]; t = np.clip((p - a) @ (b - a) / ((b - a) @ (b - a) + 1e-12), 0, 1)
        return float(np.linalg.norm(p - (a + t * (b - a))))
    try:
        from scipy.spatial import ConvexHull
        h = ConvexHull(pts2)
    except Exception:
        return float(np.min(np.linalg.norm(pts2 - p, axis=1)))
    # max over the hull's half-planes of n.p + d  (>0 outside)
    return float(np.max(h.equations[:, :2] @ p + h.equations[:, 2]))


class Rest:
    def __init__(self, arm):
        import bpy
        saved = arm.data.pose_position; arm.data.pose_position = 'REST'; bpy.context.view_layer.update()
        J = _joints(arm)
        arm.data.pose_position = saved; bpy.context.view_layer.update()
        self.twist = {s: _foot_twist(J, s) for s in ('Left', 'Right')}   # some rigs' toe bones point off the foot line at rest
        self.pitch = {s: _foot_pitch(J, s) for s in ('Left', 'Right')}
        self.hip_h = float(J['Hips'][2] - min(J['LeftFoot'][2], J['RightFoot'][2]) + 0.08)


def _foot_twist(J, s):
    """signed angle (deg) from where the hips face to where this foot points, seen from above"""
    fwd = np.cross(J['LeftUpLeg'] - J['RightUpLeg'], np.array([0, 0, 1.0]))
    d = J[s + 'ToeBase'] - J[s + 'Foot']
    return math.degrees(math.atan2(fwd[0] * d[1] - fwd[1] * d[0], fwd[0] * d[0] + fwd[1] * d[1]))


MOVING = 0.35   # m/s of centre-of-mass travel: above this the body is stepping or lunging, where the weight is meant to be in flight


def _com(J):
    return sum(m * (J[a] + J[b]) / 2 for a, b, m in SEG) / sum(m for _, _, m in SEG)


def check_frame(J, pts, rest, airborne=False, moving=False):
    bad = []
    mz = float(pts[:, 2].min())
    if mz > FLOOR + (0.15 if airborne else 0.02): bad.append(('FLOAT', round((mz - FLOOR) * 100, 1)))
    if mz < FLOOR - 0.015: bad.append(('SINK', round((FLOOR - mz) * 100, 1)))
    touching = pts[pts[:, 2] < max(mz, FLOOR) + 0.025]
    com = sum(m * (J[a] + J[b]) / 2 for a, b, m in SEG) / sum(m for _, _, m in SEG)
    if not airborne and not moving and mz <= FLOOR + 0.02:   # static balance only matters when the body is not mid-step
        d = _hull_dist(touching[:, :2], com[:2])
        if d > 0.04: bad.append(('OFF_BALANCE', round(d * 100, 1)))
    fwd = np.cross(J['LeftUpLeg'] - J['RightUpLeg'], np.array([0, 0, 1.0])); fwd[2] = 0   # where the hips face
    fwd = fwd / (np.linalg.norm(fwd) + 1e-9)
    standing = (J['Hips'][2] - FLOOR) > 0.78 * rest.hip_h
    knees = {}
    for s in ('Left', 'Right'):
        knees[s] = 180 - _ang(J[s + 'UpLeg'] - J[s + 'Leg'], J[s + 'Foot'] - J[s + 'Leg'])
        on = min(J[s + 'Foot'][2], J[s + 'ToeBase'][2]) < FLOOR + 0.12
        dp = _foot_pitch(J, s) - rest.pitch[s]
        if on and standing and not airborne and dp > 22: bad.append(('TIPTOE', s, round(dp)))
        if on and dp < -20: bad.append(('TOE_UP', s, round(-dp)))
        # foot rolled onto its side (sole not facing the floor), e.g. a cross-legged squat
        tw = abs(_foot_twist(J, s) - rest.twist[s]); tw = min(tw, 360 - tw)
        if on and tw > 70: bad.append(('FOOT_TWIST', s, round(tw)))
        # knee behind the hip-ankle line (bent backwards)
        h, k, a = J[s + 'UpLeg'], J[s + 'Leg'], J[s + 'Foot']
        t = np.clip((k - h) @ (a - h) / ((a - h) @ (a - h) + 1e-12), 0, 1); off = k - (h + t * (a - h))
        lf = J[s + 'ToeBase'] - J[s + 'Foot']; lf[2] = 0; lf = lf / (np.linalg.norm(lf) + 1e-9)   # a knee points where its toes point
        if off @ lf < -0.015: bad.append(('KNEE_BACK', s, round(float(-(off @ lf)) * 100, 1)))
        # stiff raised arm
        sh, el, wr = J[s + 'Arm'], J[s + 'ForeArm'], J[s + 'Hand']
        elbow = 180 - _ang(sh - el, wr - el)
        if wr[2] > sh[2] + 0.02 and elbow < 30: bad.append(('STIFF_ARM', s, round(elbow)))
    ank = (J['LeftFoot'] + J['RightFoot']) / 2
    tilt = _ang(J['Head'] - ank, np.array([0, 0, 1.0]))
    hipflex = 180 - _ang(J['Neck'] - J['Hips'], ank - J['Hips'])
    if standing and tilt > 8 and max(knees.values()) < 12 and hipflex < 15: bad.append(('PLANK', round(tilt)))
    torso = J['Neck'] - J['Hips']
    back = math.degrees(math.atan2(-(torso @ fwd), torso[2]))
    if standing and back > 15: bad.append(('LEAN_BACK', round(back)))
    return bad


def scan(chars, frames, frozen=False, step=2):
    import bpy, mocap
    scn = bpy.context.scene; rep = {}
    rests = {c['name']: Rest(c['arm']) for c in chars}
    prev = {}; rots = {c['name']: [] for c in chars}
    for f in frames:
        scn.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
        for c in chars:
            pts = mocap._eval_points(c['meshes'], dg, step=step)
            J = _joints(c['arm'])
            com = _com(J)
            if (c['name'], f - 1) not in prev:      # a lone still frame: look one frame back to see if the body is moving
                scn.frame_set(f - 1); prev[(c['name'], f - 1)] = _com(_joints(c['arm'])); scn.frame_set(f)
                dg = bpy.context.evaluated_depsgraph_get(); J = _joints(c['arm'])
            prev[(c['name'], f)] = com
            speed = float(np.linalg.norm((com - prev[(c['name'], f - 1)])[:2])) * scn.render.fps
            b = check_frame(J, pts, rests[c['name']], f in c.get('airborne', ()), speed > MOVING)
            if b: rep.setdefault(c['name'], {})[f] = b
            if frozen:
                rots[c['name']].append(np.array([np.array(pb.matrix.to_quaternion()) for pb in c['arm'].pose.bones]))
    if frozen:
        for c in chars:
            R = np.array(rots[c['name']]); fr = list(frames)
            for i in range(0, len(R) - 24):
                d = np.abs(np.einsum('bk,bk->b', R[i], R[i + 24])).clip(0, 1)
                if math.degrees(2 * math.acos(float(d.min()))) < 0.3:
                    rep.setdefault(c['name'], {}).setdefault(fr[i], []).append(('FROZEN',))
    return rep


def text(rep, frames, chars):
    n = len(list(frames)); lines = []
    for c in chars:
        r = rep.get(c, {}); kinds = {}
        for f, bs in r.items():
            for b in bs: kinds.setdefault(b[0], []).append(f)
        lines.append(f'{c}: frames checked {n}, frames failing {len(r)}')
        for k, fs in sorted(kinds.items()): lines.append(f'   {k}: {len(fs)} frames, e.g. {sorted(fs)[:10]}')
        for f in sorted(r)[:400]: lines.append(f'     f{f}: {r[f]}')
    return '\n'.join(lines)


def scene_chars(S, airborne_gorilla=()):
    import mocap
    out = [dict(name='Jake', arm=S['arm'], meshes=[o for o in S['ms'] if not o.hide_render])]
    g = S.get('gorilla')
    if g: out.append(dict(name='Gorilla', arm=g, meshes=mocap.body_meshes(g), airborne=set(airborne_gorilla)))
    return out


if __name__ == '__main__':
    import os
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import g_scene as GS
    a = sys.argv[sys.argv.index('--') + 1:]
    S = GS.build(270, 480, 1, light=True)
    frames = range(1, GS.LAST + 1) if a[0] == 'all' else [int(x) for x in a[0].split(',')]
    chars = scene_chars(S, getattr(GS, 'GORILLA_AIRBORNE', ()))
    rep = scan(chars, frames, frozen=(a[0] == 'all'))
    t = text(rep, frames, [c['name'] for c in chars]); print(t)
    if len(a) > 1: open(a[1], 'w').write(t + '\n')
    sys.stdout.flush(); os._exit(0)
