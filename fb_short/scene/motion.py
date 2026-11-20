"""Motion building blocks on top of rig/poses/actors."""
import math
from mathutils import Vector, Matrix, Quaternion
import poses
from poses import smooth
from actors import Frame, yaw_facing
import actors

WALK = {
    # action key, first frame, last frame, stride (m per cycle), drift per cycle in character-local (m)
    'parker': ('walking', 0.8, 28.8, 1.69, Vector((0, -1.69, 0))),
    'mrman': ('mixamo.com', 0.0, 24.8, 1.60, Vector((0, 0, 0))),
}


def walk_sample(rig, acts, kind, anim_f):
    """Pose of a walk cycle at anim-frame anim_f (>=0, any length), plus the local offset that
    cancels the action's own root drift."""
    key, a, b, stride, drift = WALK[kind]
    L = b - a
    ph = anim_f % L
    p = rig.sample(acts[key], a + ph)
    back = -drift * (ph / L)
    return p, back


def walk_frame(rig, acts, kind, t, path, rate=1.0, fps=24):
    """Character walking along a polyline 'path' (list of (x,y)) starting at t=0.
    Returns (pose, loc, yaw, done) for time t seconds."""
    key, a, b, stride, drift = WALK[kind]
    L = b - a
    af = t * fps * rate
    s = stride * af / L
    # position along the polyline
    pts = [Vector((x, y, 0)) for x, y in path]
    segs = [(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
    total = sum((q - p).length for p, q in segs)
    done = s >= total
    s = min(s, total)
    acc = 0
    for p0, p1 in segs:
        l = (p1 - p0).length
        if acc + l >= s - 1e-9:
            u = (s - acc) / l if l else 0
            pos = p0.lerp(p1, u)
            d = (p1 - p0).normalized()
            break
        acc += l
    yaw = yaw_facing(d.x, d.y)
    pose, back = walk_sample(rig, acts, kind, af)
    off = Matrix.Rotation(yaw, 3, 'Z') @ back
    return pose, pos + off, yaw, done


def tiptoe(F, t, sack_side='Right'):
    """Sneaky overlay on a (slowed) walk: hunched, head up, free arm raised, toes pointed."""
    p = F.p
    poses.spine_bend(p, fwd=0.5)
    poses.look(p, pitch=-0.42)
    other = 'Left' if sack_side == 'Right' else 'Right'
    s = 1 if other == 'Left' else -1
    # free hand up in front of the chest, wrist bent, fingers loosely curled (cartoon sneak)
    sh = F.head_w(other + 'Arm')
    tgt = sh + F.fwd * 0.30 + Vector((0, 0, -0.18)) + F.left * (s * 0.04)
    F.hand(other, tgt, -F.fwd * 0.2 + Vector((0, 0, -1)) + F.left * s, F.fwd * 0.4 + Vector((0, 0, -1)),
           F.fwd * 0.2 + F.left * (-s) * 0.3 + Vector((0, 0, -1)), curl=0.55, thumb=0.3)


def place_hips(rig, pose, yaw, want_hips_w, loc0=(0, 0, 0)):
    """Root location so the Hips joint sits at a world point."""
    F = Frame(rig, pose, loc0, yaw)
    return Vector(loc0) + (Vector(want_hips_w) - F.head_w('Hips'))


def aim_leg(F, side, knee_w, foot_w):
    """Thigh toward a knee point, shin toward the ankle point (both world)."""
    F.p.aim(side + 'UpLeg', F.da(knee_w - F.head_w(side + 'UpLeg')))
    F.p.aim(side + 'Leg', F.da(foot_w - F.head_w(side + 'Leg')))


def lerpv(a, b, u):
    return Vector(a).lerp(Vector(b), u)


_FOOT_REF = {}


def ground(rig, pose, loc, yaw):
    """Shift the root up/down so the lowest foot/toe joint sits at its standing height (feet on the floor)."""
    from actors import Frame
    import poses as _poses
    key = id(rig)
    if key not in _FOOT_REF:
        Fs = Frame(rig, _poses.stand(rig.rest_pose()), (0, 0, 0), 0.0)
        _FOOT_REF[key] = min(Fs.head_w(b).z for b in ('LeftFoot', 'RightFoot', 'LeftToeBase', 'RightToeBase'))
    F = Frame(rig, pose, loc, yaw)
    low = min(F.head_w(b).z for b in ('LeftFoot', 'RightFoot', 'LeftToeBase', 'RightToeBase'))
    return Vector(loc) + Vector((0, 0, _FOOT_REF[key] - low))
