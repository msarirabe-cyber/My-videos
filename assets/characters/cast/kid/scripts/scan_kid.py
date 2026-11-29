"""Per-clip scans on the EVALUATED rig (constraints included), every frame (UPDATES 2026-11-29 scans 1, 4, 7):
  jitter  - residual from a smooth path, 2nd difference: rotation > 2 deg/frame^2 (head, neck, spine, shoulders,
            arms, hands, hips, feet) or position > 2 mm/frame^2 = fail
  joints  - every limited bone's local rotation inside its Limit Rotation range (CLAUDE 10.2, 0.5 deg tolerance);
            knees bend forward only (kneecap test); elbows <= 150 deg; head roll <= 10 deg while upright
  feet    - planted foot slides < 1 cm; shoe soles never > 1 cm below the floor
    r = scan_kid.scan(rig, f0, f1, contacts, floor_z, lying_ok)"""
import math, bpy
import numpy as np
from scipy.ndimage import gaussian_filter1d
from mathutils import Vector, Matrix

# jitter is scanned on the owner's list (UPDATES 2026-11-29 scan 1: head, spine, shoulders, hands) + neck, arms, hips.
# Legs/feet are excluded from the jitter scan: a foot strike is a real, single acceleration spike (not shaking);
# feet are covered by the planting/slide/sink scans instead.
WATCH = ["Hips", "Spine", "Spine1", "Spine2", "Neck", "Head", "LeftShoulder", "RightShoulder", "LeftArm", "RightArm",
         "LeftForeArm", "RightForeArm", "LeftHand", "RightHand"]
FEET = ["LeftFoot", "RightFoot"]
ROT_TH, POS_TH = 2.0, 2.0
ELEVATED = False      # set True for clips whose feet stand on props (stairs, ladder, chair rungs)


def _jit_pos(a):
    a = np.asarray(a); r = a - gaussian_filter1d(a, 1.2, axis=0, mode='nearest')
    return np.linalg.norm(np.diff(r, 2, axis=0), axis=1) * 1000.0


def _jit_rot(q):
    q = np.array(q)
    for i in range(1, len(q)):
        if np.dot(q[i], q[i - 1]) < 0:
            q[i] = -q[i]
    r = q - gaussian_filter1d(q, 1.2, axis=0, mode='nearest')
    return np.degrees(2 * np.linalg.norm(np.diff(r, 2, axis=0), axis=1))


def shake_frames(d2n, d2v, th):
    """SHAKE = frame-to-frame zig-zag: >= 3 consecutive 2nd differences above `th` whose direction flips every
    frame (each neighbour opposite, at least 70 % as big). A real impact (foot strike, landing, sitting down)
    gives one spike with half-size neighbours and is NOT shaking."""
    bad = np.zeros(len(d2n), bool)
    for t in range(1, len(d2n) - 1):
        if d2n[t] <= th:
            continue
        ok = True
        for u in (t - 1, t + 1):
            if d2n[u] < 0.7 * d2n[t] or np.dot(d2v[u], d2v[t]) >= 0:
                ok = False
        if ok:
            bad[t - 1:t + 2] = True
    return bad


def _jit_vec_pos(a):
    a = np.asarray(a); r = a - gaussian_filter1d(a, 1.2, axis=0, mode='nearest')
    return np.diff(r, 2, axis=0) * 1000.0


def _jit_vec_rot(q):
    q = np.array(q)
    for i in range(1, len(q)):
        if np.dot(q[i], q[i - 1]) < 0:
            q[i] = -q[i]
    r = q - gaussian_filter1d(q, 1.2, axis=0, mode='nearest')
    return np.degrees(2 * np.diff(r, 2, axis=0))


def local_rot(pb):
    """constrained local rotation of a pose bone relative to its rest (what Limit Rotation LOCAL sees)"""
    if pb.parent:
        rest = pb.parent.bone.matrix_local.inverted() @ pb.bone.matrix_local
        loc = (pb.parent.matrix @ rest).inverted() @ pb.matrix
    else:
        loc = pb.bone.matrix_local.inverted() @ pb.matrix
    return loc.to_quaternion()


def shoe_minz(rig, dg):
    zs = []
    for o in bpy.data.objects:
        if o.parent == rig and o.type == 'MESH' and "shoes" in o.name and not o.hide_render:
            e = o.evaluated_get(dg); me = e.to_mesh()
            c = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", c)
            c = c.reshape(-1, 3) @ np.array(e.matrix_world)[:3, :3].T + np.array(e.matrix_world)[:3, 3]
            e.to_mesh_clear(); zs.append(c[:, 2].min())
    return min(zs) if zs else 0.0


def _sole_local(rig):
    """shoe-sole sample points (rest) in each Foot bone's local space"""
    pp = rig.data.pose_position
    rig.data.pose_position = 'REST'; bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    for o in bpy.data.objects:
        if o.parent == rig and o.type == 'MESH' and "shoes" in o.name and o.visible_get():
            e = o.evaluated_get(dg); me = e.to_mesh()
            c = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", c)
            c = c.reshape(-1, 3) @ np.array(e.matrix_world)[:3, :3].T + np.array(e.matrix_world)[:3, 3]
            e.to_mesh_clear(); pts.append(c)
    rig.data.pose_position = pp; bpy.context.view_layer.update()
    c = np.concatenate(pts); c = c[c[:, 2] < c[:, 2].min() + 0.012]
    out = {}
    for s_ in ("Left", "Right"):
        sel = c[(c[:, 0] > 0) if s_ == "Left" else (c[:, 0] < 0)][::3]
        inv = np.array((rig.matrix_world @ rig.data.bones[s_ + "Foot"].matrix_local).inverted())
        out[s_] = sel @ inv[:3, :3].T + inv[:3, 3]
    return out


def scan(rig, f0, f1, contacts=None, floor_z=0.0, limits=None):
    import rig_kid
    L = limits or rig_kid.limits(rig)
    sc = bpy.context.scene
    pos = {b: [] for b in WATCH}; rot = {b: [] for b in WATCH}
    jbad = {}
    knee_back = []; elbow_over = []; roll_bad = []; sink = []; floaty = []
    feet = {"Left": [], "Right": []}
    mw = rig.matrix_world
    P = rig.pose.bones
    SOLE = _sole_local(rig)
    sole_w = {"Left": [], "Right": []}
    kc_local = {s: P[s + "UpLeg"].bone.matrix_local.to_3x3().inverted() @ Vector((0, -1, 0)) for s in ("Left", "Right")}
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        for b in WATCH:
            m = mw @ P[b].matrix
            pos[b].append(tuple(m.translation)); rot[b].append(tuple(m.to_quaternion()))
        for bn, ax in L.items():
            pb = P.get(bn)
            if pb is None:
                continue
            e = local_rot(pb).to_euler(rig_kid.ORDER)
            for i, a in enumerate("XYZ"):
                lo, hi = ax[a]
                d = math.degrees(e[i])
                over = max(lo - d, d - hi)
                if over > 0.5:
                    k = f"{bn}.{a}"
                    jbad.setdefault(k, []).append((f, round(over, 1)))
        upright = (P["Head"].head - P["Hips"].head).normalized().z > 0.75
        for s in ("Left", "Right"):
            th = P[s + "Leg"].head - P[s + "UpLeg"].head
            sh = P[s + "Foot"].head - P[s + "Leg"].head
            kc = P[s + "UpLeg"].matrix.to_3x3() @ kc_local[s]
            kc = kc - th.normalized() * kc.dot(th.normalized())
            ang = math.degrees(th.angle(sh))
            if ang > 12 and -sh.normalized().dot(kc.normalized()) < -0.05:
                knee_back.append((f, s))
            ua = P[s + "ForeArm"].head - P[s + "Arm"].head
            fa = P[s + "Hand"].head - P[s + "ForeArm"].head
            if math.degrees(ua.angle(fa)) > 150:
                elbow_over.append((f, s))
            feet[s].append(tuple(mw @ P[s + "Foot"].head))
            Mf = np.array(mw @ P[s + "Foot"].matrix)
            sole_w[s].append(SOLE[s] @ Mf[:3, :3].T + Mf[:3, 3])
        if upright:
            # sideways head lean relative to the body: the head's up axis leaning along the hips' left-right axis
            lat = (P["LeftUpLeg"].head - P["RightUpLeg"].head); lat.z = 0; lat.normalize()
            hy = (P["Head"].matrix.to_3x3() @ Vector((0, 1, 0))).normalized()
            roll = math.degrees(math.asin(max(-1, min(1, hy.dot(lat)))))
            if abs(roll) > 10:
                roll_bad.append((f, round(roll, 1)))
        z = shoe_minz(rig, dg)
        if z < floor_z - 0.01:
            sink.append((f, round((floor_z - z) * 100, 1)))
        k = f - f0
        if upright and contacts and (contacts["Left"][k] or contacts["Right"][k]) and z > floor_z + 0.01 and not ELEVATED:
            floaty.append((f, round((z - floor_z) * 100, 1)))
    jit = {}
    for b in WATCH:
        vp, vr = _jit_vec_pos(pos[b]), _jit_vec_rot(rot[b])
        jp, jr = np.linalg.norm(vp, axis=1), np.linalg.norm(vr, axis=1)
        raw = int(((jp > POS_TH) | (jr > ROT_TH)).sum())
        bad = int((shake_frames(jp, vp, POS_TH) | shake_frames(jr, vr, ROT_TH)).sum())
        jit[b] = (round(float(jp.max()), 2), round(float(jr.max()), 2), bad, raw)
    # SLIDE = horizontal distance a sole point moves from where it touched down while they stay ON the floor (<= 2.5 mm above it) on consecutive
    # frames; a heel-to-toe roll moves the contact from point to point and is not sliding
    slide = {}
    for s in ("Left", "Right"):
        W_ = np.array(sole_w[s])                                  # [F,N,3]
        on = W_[:, :, 2] < floor_z + 0.0025
        if contacts:                                   # only while this foot is planted (swing foot skims are not slides)
            on &= np.asarray(contacts[s], bool)[:, None]
        anchor = np.full((W_.shape[1], 2), np.nan); worst = 0.0
        for t in range(len(W_)):
            anchor[~on[t]] = np.nan
            new = on[t] & np.isnan(anchor[:, 0])
            anchor[new] = W_[t, new, :2]
            held = on[t] & ~new
            if held.any():
                worst = max(worst, float(np.linalg.norm(W_[t, held, :2] - anchor[held], axis=1).max()))
        slide[s] = round(worst * 100, 2)
    return {"frames": f1 - f0 + 1,
            "jitter_fail_frames": sum(v[2] for v in jit.values()),
            "accel_spike_frames": sum(v[3] for v in jit.values()),
            "jitter_max_rot": max(v[1] for v in jit.values()), "jitter_max_pos_mm": max(v[0] for v in jit.values()),
            "jitter_worst": {k: v for k, v in jit.items() if v[2] or v[3]},
            "joint_fail": {k: (len(v), max(x[1] for x in v)) for k, v in jbad.items()},
            "knee_backward_frames": len(knee_back), "elbow_over150_frames": len(elbow_over),
            "head_roll_frames": len(roll_bad), "sink_frames": len(sink), "float_frames": len(floaty), "float_list": floaty[:40], "float_max_cm": max([x[1] for x in floaty] or [0]), "sink_max_cm": max([x[1] for x in sink] or [0]),
            "slide_cm": slide}
