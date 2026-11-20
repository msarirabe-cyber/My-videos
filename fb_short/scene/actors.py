"""Shared actor helpers: world<->armature conversion, props that follow hands, common poses."""
import bpy, math
from mathutils import Vector, Matrix, Quaternion
import poses, sets


def yaw_facing(dx, dy):
    """Yaw so the character (default facing -Y) faces world direction (dx,dy)."""
    return math.atan2(dx, -dy)


class Frame:
    """A rig placed in the world for one frame: loc, yaw, pose."""

    def __init__(self, rig, pose, loc, yaw):
        self.rig, self.p, self.loc, self.yaw = rig, pose, Vector(loc), yaw
        self.A = rig.arm_matrix(self.loc, yaw)
        self.Ai = self.A.inverted()
        self.R = self.A.to_3x3().normalized()
        self.Ri = self.R.inverted()

    def pa(self, pw):          # world point -> armature
        return self.Ai @ Vector(pw)

    def da(self, dw):          # world dir -> armature
        return (self.Ri @ Vector(dw)).normalized()

    def pw(self, bone, local=(0, 0, 0)):
        M = self.A @ self.p.M[bone]
        return M @ Vector(local) if False else (self.A @ (self.p.M[bone] @ Vector(local)))

    def head_w(self, bone):
        return self.A @ self.p.head(bone)

    def bone_w(self, bone):
        """World matrix (unit scale) of a posed bone."""
        M = self.A @ self.p.M[bone]
        loc, rot, sc = M.decompose()
        return Matrix.Translation(loc) @ rot.to_matrix().to_4x4()

    # character-frame vectors in world
    @property
    def fwd(self):
        return Vector((math.sin(self.yaw), -math.cos(self.yaw), 0))

    @property
    def left(self):
        return Vector((math.cos(self.yaw), math.sin(self.yaw), 0))

    def hand(self, side, target_w, pole_w, finger_w, palm_w, curl=0.0, thumb=None):
        poses.hand_to(self.p, side, self.pa(target_w), self.da(pole_w), self.da(finger_w), self.da(palm_w), curl, thumb)

    def foot(self, side, target_w, pole_w, foot_w=None):
        poses.foot_to(self.p, side, self.pa(target_w), self.da(pole_w), self.da(foot_w) if foot_w is not None else None)

    def palm_center(self, side):
        """World point in the middle of the palm (where a gripped handle sits)."""
        h = self.bone_w(side + 'Hand')
        m = self.head_w(side + 'HandMiddle1')
        c = (h.translation + m) / 2
        z = h.to_3x3().col[2]
        return c + z * 0.025


def place(obj, M):
    """Key-ready: set object world matrix (no parent)."""
    obj.matrix_world = M


def key_obj(obj, frame, M=None, hide=None):
    if M is not None:
        obj.matrix_world = M
        obj.keyframe_insert('location', frame=frame)
        obj.rotation_mode = 'QUATERNION'
        obj.keyframe_insert('rotation_quaternion', frame=frame)
        obj.keyframe_insert('scale', frame=frame)
    if hide is not None:
        for o in [obj] + list(obj.children_recursive):
            o.hide_render = hide
            o.keyframe_insert('hide_render', frame=frame)


# --------------------------------------------------------------------------- common poses
def carry_sack_pose(F, side='Right'):
    """Fist at the front of the shoulder, sack slung over it. Returns sack world matrix."""
    s = 1 if side == 'Left' else -1
    sh = F.head_w(side + 'Arm')
    tgt = sh + F.fwd * 0.2 + Vector((0, 0, -0.06)) + F.left * (s * 0.07)
    pole = -F.fwd * 0.3 + Vector((0, 0, -1)) + F.left * s * 0.6
    finger = (-F.fwd * 0.6 + Vector((0, 0, -0.5)) + F.left * s * 0.2)
    palm = -F.fwd
    F.hand(side, tgt, pole, finger, palm, curl=1.1, thumb=0.7)
    return sack_over_shoulder(F, side)


def sack_over_shoulder(F, side='Right'):
    s = 1 if side == 'Left' else -1
    neck = F.palm_center(side)
    sh = F.head_w(side + 'Arm')
    body = sh - F.fwd * 0.42 + Vector((0, 0, -0.1)) + F.left * s * 0.2
    return sack_matrix(neck, body, scale=0.2)


def sack_matrix(neck, body, scale=0.21):
    """Sack mesh: local +Z from body center to neck (neck top at local z≈1.5*scale)."""
    up = (neck - body).normalized()
    q = Vector((0, 0, 1)).rotation_difference(up)
    center = neck - up * (1.45 * scale)
    return Matrix.Translation(center) @ q.to_matrix().to_4x4() @ Matrix.Diagonal((scale, scale, scale, 1))


def sack_hanging(F, side):
    """Sack held by the neck at the side, hanging down."""
    neck = F.palm_center(side)
    return sack_matrix(neck, neck + Vector((0, 0, -1)))


def sack_on_floor(pos, scale=0.21, tilt=0.0):
    up = Vector((math.sin(tilt), 0, math.cos(tilt)))
    q = Vector((0, 0, 1)).rotation_difference(up)
    return Matrix.Translation(Vector(pos) + Vector((0, 0, scale * 0.97))) @ q.to_matrix().to_4x4() @ Matrix.Diagonal((scale, scale, scale * 0.92, 1))


def type_pose(F, t=0.0, kb_center=None):
    """Both hands on the keyboard, fingertips on keys; small alternating finger taps by t."""
    d = sets.DESK
    kc = Vector(kb_center) if kb_center is not None else Vector((d['x'] + 0.58, d['y'], d['top'] + 0.035))
    for side, off in (('Left', -0.09), ('Right', 0.07)):
        s = 1 if side == 'Left' else -1
        # wrist sits ~8 cm behind the fingertips, ~4 cm above the keys
        tip = kc + F.left * (s * 0.085) + F.fwd * 0.0
        wrist = tip - F.fwd * 0.115 + Vector((0, 0, 0.065))
        pole = -F.fwd * 0.4 + Vector((0, 0, -1)) + F.left * s * 0.5
        finger = F.fwd + Vector((0, 0, -0.32))
        palm = Vector((0, 0, -1)) + F.fwd * 0.3
        F.hand(side, wrist, pole, finger, palm, curl=0.5, thumb=0.25)
        # tap: one finger dips per hand, cycling
        if t:
            fingers = ['Index', 'Middle', 'Ring', 'Index']
            k = int(t * 9 + (0 if side == 'Left' else 2)) % 4
            f = fingers[k]
            ph = (t * 9) % 1.0
            dip = math.sin(ph * math.pi) * 0.35
            n = '%sHand%s1' % (side, f)
            F.p.basis[n][1] = Quaternion((1, 0, 0), 0.5 * 0.8 + dip)
            F.p.dirty()


def mouse_pose(F, side, mouse_obj, scroll=0.0):
    """Hand resting on the mouse; index finger on the wheel (curled a bit less)."""
    mp = mouse_obj.matrix_world.translation
    wrist = mp - F.fwd * 0.085 + Vector((0, 0, 0.078))
    s = 1 if side == 'Left' else -1
    pole = -F.fwd * 0.4 + Vector((0, 0, -1)) + F.left * s * 0.6
    F.hand(side, wrist, pole, F.fwd + Vector((0, 0, -0.45)), Vector((0, 0, -1)) + F.fwd * 0.2, curl=0.45, thumb=0.3)
    # index finger on the wheel: roll motion
    F.p.basis['%sHandIndex1' % side][1] = Quaternion((1, 0, 0), 0.3 + 0.25 * math.sin(scroll))
    F.p.basis['%sHandIndex2' % side][1] = Quaternion((1, 0, 0), 0.35 + 0.2 * math.sin(scroll))
    F.p.dirty()
