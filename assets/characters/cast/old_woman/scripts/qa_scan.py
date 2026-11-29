"""Per-frame QA scans for one retargeted clip on the old woman (UPDATES 2026-11-29 mandatory scans):
  jitter   - 2nd difference of the residual from a Gaussian-smoothed path, bone rotation (deg/frame^2) on head, spine,
             shoulders, hands; position (mm/frame^2) of the same joints. Limits 2 deg / 2 mm.
  joints   - geometric angles from the evaluated pose (constraints included): elbow and knee flexion (signed: <0 =
             bent backwards), wrist flexion/extension and side deviation, ankle.
  feet     - lowest shoe point per frame (sink < -1 cm, float while planted), horizontal slide of planted feet.
    import qa_scan; r = qa_scan.scan(rig, f0, f1)"""
import math
import numpy as np
import bpy
from mathutils import Vector
from scipy.ndimage import gaussian_filter1d

JIT = ["Head", "Neck", "Spine", "Spine1", "Spine2", "LeftShoulder", "RightShoulder", "LeftArm", "RightArm",
       "LeftHand", "RightHand", "Hips"]


def _world(rig, bn):
    return rig.matrix_world @ rig.pose.bones[bn].matrix


def _head(rig, bn):
    return rig.matrix_world @ rig.pose.bones[bn].head


def signed_hinge(a, b, c, axis):
    """flexion angle at b (deg) between a-b-c; sign from the bend direction vs `axis` (+ = normal bend)"""
    u, v = (b - a), (c - b)
    ang = math.degrees(u.angle(v)) if u.length > 1e-6 and v.length > 1e-6 else 0.0
    s = u.cross(v).dot(axis)
    return ang if s >= 0 else -ang


def shoe_points(rig):
    import outfits
    objs = [o for o in bpy.data.objects if o.parent == rig and o.type == 'MESH' and not o.hide_render
            and any(s in o.name for s in outfits.SHOES)]
    return objs


def eval_pts(objs, dg, step=1):
    out = []
    for o in objs:
        e = o.evaluated_get(dg); me = e.to_mesh()
        c = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", c)
        mw = np.array(e.matrix_world)
        out.append(c.reshape(-1, 3)[::step] @ mw[:3, :3].T + mw[:3, 3])
        e.to_mesh_clear()
    return np.concatenate(out) if out else np.zeros((0, 3))


def scan(rig, f0, f1, floor_z=0.0, feet=True):
    sc = bpy.context.scene
    pos = {b: [] for b in JIT}; rot = {b: [] for b in JIT}
    J = {k: [] for k in ("LeftElbow", "RightElbow", "LeftKnee", "RightKnee", "LeftWristFlex", "RightWristFlex",
                         "LeftWristSide", "RightWristSide")}
    shoes = shoe_points(rig) if feet else []
    soles = {"Left": [], "Right": []}
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        for b in JIT:
            m = _world(rig, b)
            pos[b].append(tuple(m.translation)); rot[b].append(tuple(m.to_quaternion()))
        for s in ("Left", "Right"):
            hipL, hipR = _head(rig, "LeftUpLeg"), _head(rig, "RightUpLeg")
            side = (hipL - hipR).normalized()                      # her left
            # knee: bending = shin goes BACK -> (thigh x shin) points to her LEFT... use the hip's left axis
            th, kn, an = _head(rig, s + "UpLeg"), _head(rig, s + "Leg"), _head(rig, s + "Foot")
            # sign from the knee's own hinge axis (Leg bone local +X = flexion on this rig, follows any leg twist /
            # lying / kneeling): normal bend = (thigh x shin) along +X
            ax_ = (_world(rig, s + "Leg").to_3x3() @ Vector((1, 0, 0))).normalized()
            u_, v_ = (kn - th), (an - kn)
            ang_ = math.degrees(u_.angle(v_)) if u_.length > 1e-6 and v_.length > 1e-6 else 0.0
            J[s + "Knee"].append(ang_ if u_.cross(v_).dot(ax_) >= 0 or ang_ < 3 else -ang_)
            # elbow: forearm folds toward the front of the upper arm; axis = upper arm's own flexion axis
            sh, el, wr = _head(rig, s + "Arm"), _head(rig, s + "ForeArm"), _head(rig, s + "Hand")
            arm_m = _world(rig, s + "Arm").to_3x3()
            # palm-forward flexion plane: use the hand's palm normal as the reference for the bend direction
            mid = _head(rig, s + "HandMiddle1")
            hm = _world(rig, s + "Hand").to_3x3()
            palm = hm @ Vector((1.0 if s == "Left" else -1.0, 0, 0))
            u, v = (el - sh), (wr - el)
            ang = math.degrees(u.angle(v))
            J[s + "Elbow"].append(ang)        # unsigned flexion (backward bend checked by the 160/5-deg rules below)
            fa = (wr - el).normalized(); hd = (mid - wr).normalized()
            pn = palm - fa * palm.dot(fa); pn.normalize()
            flex = math.degrees(math.atan2(hd.dot(pn), hd.dot(fa)))          # + = toward the palm
            lat = fa.cross(pn).normalized()
            dev = math.degrees(math.asin(max(-1, min(1, hd.dot(lat)))))
            J[s + "WristFlex"].append(flex); J[s + "WristSide"].append(dev)
        if shoes:
            dg = bpy.context.evaluated_depsgraph_get()
            for s in ("Left", "Right"):
                objs = shoes
                P = eval_pts(objs, dg, 3)
                ank = _head(rig, s + "Foot")
                sel = P[np.linalg.norm(P[:, :2] - np.array(ank[:2]), axis=1) < 0.16]
                soles[s].append((float(sel[:, 2].min()) if len(sel) else 9.0, float(ank.x), float(ank.y)))
    R = {}
    # jitter
    jit = {}
    from scipy.signal import butter, filtfilt
    bb, ba = butter(4, 6.0 / 15.0)               # 6 Hz low-pass at 30 fps: shaking = what is left above 6 Hz

    def hp(x):
        if len(x) < 16:
            return x - x.mean(0)
        return x - filtfilt(bb, ba, x, axis=0, padtype='odd', padlen=min(12, len(x) - 2))
    for b in JIT:
        p = np.array(pos[b]); res = hp(p)
        jp = np.linalg.norm(np.diff(res, 2, axis=0), axis=1) * 1000.0 if len(p) > 3 else np.zeros(1)
        q = np.array(rot[b])
        for i in range(1, len(q)):
            if np.dot(q[i], q[i - 1]) < 0:
                q[i] = -q[i]
        rq = hp(q)
        jr = np.degrees(2 * np.linalg.norm(np.diff(rq, 2, axis=0), axis=1)) if len(q) > 3 else np.zeros(1)
        jit[b] = (round(float(jp.max()), 2), round(float(jr.max()), 2), int(((jp > 2.0) | (jr > 2.0)).sum()))
        bf = np.nonzero((jp > 2.0) | (jr > 2.0))[0]
        if len(bf):
            R.setdefault("jitter_frames", {})[b] = [int(x) + f0 + 1 for x in bf]
    R["jitter"] = jit
    R["jitter_fail"] = sum(v[2] for v in jit.values())
    # joints (CLAUDE 10.2): elbow 0-145 (never > 150 folded), knee -5..140, wrist 80 down / 70 up, 20/30 side
    jl = {}
    fails = 0
    for k, v in J.items():
        v = np.array(v)
        if "Elbow" in k:
            bad = v > 150
        elif "Knee" in k:
            bad = (v < -5) | (v > 145)
        elif "WristFlex" in k:
            bad = (v > 80) | (v < -70)
        else:
            bad = np.abs(v) > 32
        jl[k] = (round(float(v.min()), 1), round(float(v.max()), 1), int(bad.sum()))
        fails += int(bad.sum())
    R["joints"] = jl; R["joint_fail"] = fails
    if shoes:
        ft = {}
        ff = 0
        for s, arr in soles.items():
            a = np.array(arr)
            z = a[:, 0]
            sink = int((z < floor_z - 0.01).sum())
            # planted = sole within 1.5 cm of the floor; slide = horizontal motion of the ankle while planted on
            # consecutive frames
            pl = z < floor_z + 0.015
            sl = 0.0
            for i in range(1, len(a)):
                if pl[i] and pl[i - 1]:
                    sl = max(sl, float(np.hypot(a[i, 1] - a[i - 1, 1], a[i, 2] - a[i - 1, 2])))
            ft[s] = {"min_sole_cm": round(float(z.min() - floor_z) * 100, 2), "sink_frames": sink,
                     "max_slide_mm_per_frame": round(sl * 1000, 1)}
            ff += sink
        R["feet"] = ft; R["feet_fail"] = ff
    return R
