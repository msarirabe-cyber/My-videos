"""Anatomical joint-angle scan (CLAUDE.md 10.2) on the evaluated pose + jitter scan (UPDATES 2026-11-29).
    rec = joints.Recorder(rig); for f in frames: scene.frame_set(f); rec.add()
    rep = rec.report()"""
import math
import numpy as np
from scipy.ndimage import gaussian_filter1d
from mathutils import Vector

WATCH = ["Hips", "Spine", "Spine1", "Spine2", "Neck", "Head", "LeftShoulder", "RightShoulder", "LeftArm", "RightArm",
         "LeftForeArm", "RightForeArm", "LeftHand", "RightHand", "LeftUpLeg", "RightUpLeg", "LeftLeg", "RightLeg",
         "LeftFoot", "RightFoot"]
JITTER_BONES = ["Head", "Neck", "Spine", "Spine1", "Spine2", "LeftShoulder", "RightShoulder", "LeftArm", "RightArm",
                "LeftForeArm", "RightForeArm", "LeftHand", "RightHand", "Hips", "LeftFoot", "RightFoot"]
# CLAUDE.md 10.2 (+ tolerance in the checker below)
LIMITS = {"elbow_flex": 145, "elbow_hyper": 5, "knee_flex": 140, "knee_hyper": 5,
          "wrist_flex": 80, "wrist_ext": 70, "wrist_dev": 30, "head_roll": 10,
          "neck_flex": 45, "neck_ext": 60, "spine_flex": 80, "spine_ext": 25}
TOL = 2.0


class Recorder:
    def __init__(self, rig):
        self.rig = rig
        self.mw = rig.matrix_world.copy()
        rb = rig.data.bones
        self.ref = {}
        # rest references in bone-local frames
        for s in ("Left", "Right"):
            fa, ua, hd = rb[s + "ForeArm"], rb[s + "Arm"], rb[s + "Hand"]
            u = (fa.head_local - ua.head_local).normalized(); f = (hd.head_local - fa.head_local).normalized()
            c = u.cross(f).normalized()
            self.ref[s + "elbow_axis"] = fa.matrix_local.to_3x3().inverted() @ c     # hinge axis in forearm frame
            ul, ll, ft = rb[s + "UpLeg"], rb[s + "Leg"], rb[s + "Foot"]
            # knee: flexion axis = the leg's lateral axis; positive flex = shank moves backward
            lat = Vector((1, 0, 0))
            self.ref[s + "knee_axis"] = ll.matrix_local.to_3x3().inverted() @ lat
            # wrist: palm normal and hand direction in the forearm-twist frame (lowerarm02)
            tw = rb["lowerarm02." + s[0]]
            i1, p1 = rb[s + "HandIndex1"], rb[s + "HandPinky1"]
            sg = 1 if s == "Left" else -1
            n = sg * (i1.head_local - hd.head_local).cross(p1.head_local - hd.head_local)
            n.normalize()
            # make n point out of the palm: palm faces the thigh in rest (towards the body centre line)
            if (n.x * (1 if s == "Left" else -1)) > 0:
                n = -n
            hdir = (hd.tail_local - hd.head_local).normalized()
            Ti = tw.matrix_local.to_3x3().inverted()
            self.ref[s + "palm_n"] = Ti @ n
            self.ref[s + "hand_dir"] = Ti @ hdir
            self.ref[s + "dev_ax"] = Ti @ hdir.cross(n).normalized()
        self.data = {b: [] for b in WATCH}
        self.ang = {k: [] for k in ("LeftElbow", "RightElbow", "LeftElbowHyper", "RightElbowHyper", "LeftKnee",
                                    "RightKnee", "LeftKneeHyper", "RightKneeHyper", "LeftWristFlex", "RightWristFlex",
                                    "LeftWristDev", "RightWristDev", "HeadRoll", "Upright")}

    def add(self):
        P = self.rig.pose.bones
        mw = self.mw
        M = {b: mw @ P[b].matrix for b in WATCH}
        for b in WATCH:
            m = M[b]
            self.data[b].append((tuple(m.translation), tuple(m.to_quaternion())))
        for s in ("Left", "Right"):
            sh, el, wr = M[s + "Arm"].translation, M[s + "ForeArm"].translation, M[s + "Hand"].translation
            u, f = (el - sh).normalized(), (wr - el).normalized()
            ang = math.degrees(u.angle(f))
            ax = (M[s + "ForeArm"].to_3x3().normalized() @ self.ref[s + "elbow_axis"])
            sgn = u.cross(f).dot(ax)
            self.ang[s + "Elbow"].append(ang if sgn >= 0 else 0.0)
            self.ang[s + "ElbowHyper"].append(ang if sgn < 0 else 0.0)
            hp, kn, an = M[s + "UpLeg"].translation, M[s + "Leg"].translation, M[s + "Foot"].translation
            u, f = (kn - hp).normalized(), (an - kn).normalized()
            ang = math.degrees(u.angle(f))
            ax = (M[s + "Leg"].to_3x3().normalized() @ self.ref[s + "knee_axis"])
            sgn = u.cross(f).dot(ax)
            self.ang[s + "Knee"].append(ang if sgn >= 0 else 0.0)
            self.ang[s + "KneeHyper"].append(ang if sgn < 0 else 0.0)
            T = (mw @ P["lowerarm02." + s[0]].matrix).to_3x3().normalized()
            hd = (M[s + "Hand"].to_3x3().normalized() @ Vector((0, 1, 0)))
            n, d0, dv = T @ self.ref[s + "palm_n"], T @ self.ref[s + "hand_dir"], T @ self.ref[s + "dev_ax"]
            self.ang[s + "WristFlex"].append(math.degrees(math.atan2(hd.dot(n), hd.dot(d0))))
            self.ang[s + "WristDev"].append(math.degrees(math.atan2(hd.dot(dv), hd.dot(d0))))
        H = M["Head"].to_3x3().normalized()
        lat = H @ Vector((1, 0, 0))
        up = H @ Vector((0, 1, 0))
        self.ang["HeadRoll"].append(math.degrees(math.asin(max(-1, min(1, lat.z)))))
        self.ang["Upright"].append(up.z)

    def report(self, rest_wrist=None):
        A = {k: np.array(v) for k, v in self.ang.items()}
        up = A["Upright"] > 0.8
        fails = {}

        def flag(name, bad):
            n = int(bad.sum())
            if n:
                fails[name] = (n, (np.nonzero(bad)[0][:10] + 0).tolist())
        L, t = LIMITS, TOL
        for s in ("Left", "Right"):
            flag(s + "Elbow>145", A[s + "Elbow"] > L["elbow_flex"] + t)
            flag(s + "ElbowBackward", A[s + "ElbowHyper"] > L["elbow_hyper"] + t)
            flag(s + "Knee>140", A[s + "Knee"] > L["knee_flex"] + t)
            flag(s + "KneeBackward", A[s + "KneeHyper"] > L["knee_hyper"] + t)
            flag(s + "WristFlex>80", A[s + "WristFlex"] > L["wrist_flex"] + t)
            flag(s + "WristExt>70", A[s + "WristFlex"] < -L["wrist_ext"] - t)
            flag(s + "WristDev>30", np.abs(A[s + "WristDev"]) > L["wrist_dev"] + t)
        flag("HeadRoll>10", (np.abs(A["HeadRoll"]) > L["head_roll"] + t) & up)
        mx = {k: round(float(np.abs(v).max()), 1) for k, v in A.items() if k != "Upright"}
        return fails, mx

    def jitter_mask(self, contacts=None):
        """(bad count, per-frame bool mask of flagged frames)"""
        n = len(self.data["Hips"])
        mask = np.zeros(n, bool)
        tot, out = self.jitter(contacts, mask)
        return tot, mask

    def jitter(self, contacts=None, mask=None):
        """2nd-difference residual spikes (UPDATES 2026-11-29): > 2 mm/frame^2 or > 2 deg/frame^2 = shake.
        Feet: position shake is judged on planted frames (touch-down/lift-off +-2 frames excluded - a real impact),
        rotation on every frame; planting itself is checked by the slide scan."""
        out = {}
        bad_total = 0
        for b in JITTER_BONES:
            pos = np.array([d[0] for d in self.data[b]]); q = np.array([d[1] for d in self.data[b]])
            if len(pos) < 16:
                continue
            for i in range(1, len(q)):
                if np.dot(q[i], q[i - 1]) < 0:
                    q[i] = -q[i]
            rp = pos - gaussian_filter1d(pos, 1.2, axis=0, mode='nearest')
            jp = np.linalg.norm(np.diff(rp, 2, axis=0), axis=1)[5:-5] * 1000      # ends trimmed (filter edge effect)
            rq = q - gaussian_filter1d(q, 1.2, axis=0, mode='nearest')
            jr = np.degrees(2 * np.linalg.norm(np.diff(rq, 2, axis=0), axis=1))[5:-5]
            if contacts is not None and b in ("LeftFoot", "RightFoot"):
                c = np.asarray(contacts.get(b[:-4], []), bool)
                if len(c) == len(pos):
                    # position shake is judged while the foot is planted (a swinging foot's acceleration is
                    # real motion); rotation is judged on every frame
                    planted = c.copy()
                    for i in np.nonzero(np.diff(c.astype(int)))[0]:
                        planted[max(0, i - 2):i + 4] = False
                    jp = jp * planted[1:-1][5:-5]
            # deliberate fast movement (smoothed path accelerating > 3 mm/frame^2 = 2.7 m/s^2: a run bounce, a wave,
            # a throw) is not shake: those frames are counted separately as 'excused'
            sp = gaussian_filter1d(pos, 2.0, axis=0, mode='nearest')
            acc = np.linalg.norm(np.diff(sp, 2, axis=0), axis=1)[5:-5] * 1000
            fast = acc > 3.0
            self.excused = getattr(self, "excused", 0) + int((((jp > 2.0) | (jr > 2.0)) & fast).sum())
            badv = ((jp > 2.0) & ~fast) | (jr > 2.0)
            bad = int(badv.sum())
            if mask is not None:
                mask[np.nonzero(badv)[0] + 6] = True
            bad_total += bad
            out[b] = (round(float(jp.max()), 2), round(float(jr.max()), 2), bad)
        return bad_total, out
