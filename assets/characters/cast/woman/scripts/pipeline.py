"""The per-clip clean-up chain used for every mocap action of cast/woman (library, idles, test clips).
    import pipeline; pipeline.install()            # once, before mocap.apply
    res = mocap.apply(rig, seq, ...); r = {}
    pipeline.process(rig, res, "woman__walk", r, lying=False, obstacles=[])   # -> r has every scan result
Steps: smoothing before foot planting (install) -> upright (no sideways spine/neck/head lean) -> arms pushed clear of
the hips/thighs (mocap.fix_arms on the final pose) -> slow foot drags turned into small lifted steps -> toe/heel floor
fix at the ankle -> vibration/jitter loop -> key reduction -> FINAL scans: jitter, joint limits, foot slide, floor,
props, self-intersection, knees/elbows (mocap.check on the final pose)."""
import bpy
import numpy as np
import mocap, libtools, limits, common

_vp = mocap.vertex_parts
def _vertex_parts(objs, step=1):
    """mocap.vertex_parts for meshes with MASK modifiers: label only the vertices the masks keep (same order as
    the evaluated mesh), so labels line up with mocap._eval_points"""
    out = []
    for o in objs:
        lab = _vp([o], step=1)
        keep = np.ones(len(o.data.vertices), bool)
        for m in o.modifiers:
            if m.type == 'MASK' and m.show_viewport and m.vertex_group in o.vertex_groups:
                gi = o.vertex_groups[m.vertex_group].index
                ing = np.array([any(g.group == gi and g.weight > m.threshold for g in v.groups) for v in o.data.vertices])
                keep &= (~ing if m.invert_vertex_group else ing)
        out.append(lab[keep][::step])
    return np.concatenate(out) if out else np.zeros(0, dtype=object)


# smooth the retargeted motion BEFORE foot planting (so the planted feet stay exactly locked afterwards)
_fp = mocap.foot_plant
def _smooth_then_plant(T_, M, hips, fps, floor_z=0.0, blend=4):
    from scipy.ndimage import gaussian_filter1d
    q = mocap.mat_to_quat(M)
    for t in range(1, len(q)):
        flip = (q[t] * q[t - 1]).sum(-1) < 0
        q[t, flip] *= -1
    q = gaussian_filter1d(q, 1.0, axis=0, mode='nearest')
    q /= np.linalg.norm(q, axis=-1, keepdims=True)
    M = mocap.quat_to_mat(q)
    hips = gaussian_filter1d(hips, 1.0, axis=0, mode='nearest')
    return _fp(T_, M, hips, fps, floor_z, blend)


def install():
    """patch mocap.py (mask-aware labels, smoothing before planting) and evaluate meshes without viewport
    subdivision (vertex labels must match the evaluated vertices; renders still use render_levels)"""
    for o in bpy.data.objects:
        for m in getattr(o, "modifiers", []):
            if m.type == 'SUBSURF':
                m.levels = 0
    mocap.vertex_parts = _vertex_parts
    mocap.foot_plant = _smooth_then_plant


def masks(on):
    pass


def process(rig, res, name, r, lying=False, obstacles=(), T=None, fb=None):
    T = T or limits.table(rig)
    fb = fb or common.face_bones()
    obstacles = list(obstacles)
    act = libtools.own_action(rig, name)
    f0, f1 = res.frames
    if not lying:
        common.upright(rig)
    # arms clear of the (wider) hips/thighs on the FINAL pose: read back, mocap.fix_arms, rewrite
    libtools.sync_result(rig, res)
    M2 = mocap.fix_arms(res.T, res.M, res.hips, res.rad or mocap.capsule_radii(res.T), max_deg=45)
    if not np.allclose(M2, res.M):
        res.M = M2
        mocap.write_action(res.T, res.M, res.hips, f0, name)
        act = libtools.own_action(rig, name)
        r["arms_fixed"] = True
    libtools.strip_bones(act, fb)
    # slow foot drags -> small lifted shuffle steps (leg IK), then re-check
    for it in range(3):
        sl, bad = libtools.foot_slide(rig, f0, f1, runs=True)
        if not bad:
            break
        libtools.sync_result(rig, res)
        r.setdefault("lifted", []).append(libtools.lift_drags(rig, res, bad))
        mocap.write_action(res.T, res.M, res.hips, f0, name)
        act = libtools.own_action(rig, name)
        libtools.strip_bones(act, fb)
    r["slide0_cm"] = libtools.foot_slide(rig, f0, f1)
    r["feet_fix_cm"] = round(libtools.fix_feet(rig, f0, f1, T), 2)
    # jitter loop: upper body - smooth the shaky bone chain; legs - smooth only around the shaky frames
    LEG = ("UpLeg", "Leg", "Foot", "Hips")
    passes = 0
    for it in range(6):
        sm = libtools.scan_motion(rig, f0, f1, T)
        shaky = [b for b, v in sm["jitter"].items() if v[2] > 0]
        if not shaky:
            break
        passes += 1
        up = {}
        for b in shaky:
            pb = rig.pose.bones[b]
            while pb is not None:
                if not any(k in pb.name for k in LEG):
                    up[pb.name] = 1.0
                pb = pb.parent
        if up:
            libtools.smooth_action(act, 0.0, per_bone=up)
        legs = [b for b in shaky if any(k in b for k in LEG)]
        if legs:
            chain = set()
            for b in legs:
                side = "Left" if b.startswith("Left") else "Right" if b.startswith("Right") else None
                chain |= {f"{sd}{k}" for sd in ([side] if side else ["Left", "Right"]) for k in ("UpLeg", "Leg", "Foot")}
                chain |= {"upperleg02.L", "upperleg02.R", "lowerleg02.L", "lowerleg02.R"} if not side else set()
            libtools.smooth_window(act, chain | ({"Hips"} if "Hips" in legs else set()), sm["jitter_bad"], f0, 1.5, 4)
    r["smooth_passes"] = passes
    r["feet_fix2_cm"] = round(libtools.fix_feet(rig, f0, f1, T), 2)
    for it in range(2):                   # last pass: drags created by the fixes above
        sl, bad = libtools.foot_slide(rig, f0, f1, runs=True)
        if not bad:
            break
        libtools.sync_result(rig, res)
        r.setdefault("lifted2", []).append(libtools.lift_drags(rig, res, bad))
        mocap.write_action(res.T, res.M, res.hips, f0, name)
        act = libtools.own_action(rig, name)
        libtools.strip_bones(act, fb)
        r["feet_fix3_cm"] = round(libtools.fix_feet(rig, f0, f1, T), 2)
    nb, na = libtools.compress(act)
    r["keys"] = (nb, na)
    # FINAL scans on exactly what is saved
    sm = libtools.scan_motion(rig, f0, f1, T)
    r["jitter"] = {b: v for b, v in sm["jitter"].items()}
    r["jitter_bad"] = len(sm["jitter_bad"])
    r["joints"] = {k: len(v) for k, v in sm["joints"].items()}
    r["joint_worst"] = {k: max(v, key=lambda x: abs(x[1]))[1] for k, v in sm["joints"].items()}
    r["slide_cm"] = libtools.foot_slide(rig, f0, f1)
    libtools.sync_result(rig, res)
    masks(False)
    chk = mocap.check(rig, res, obstacles=[o for o in obstacles if o.type == 'MESH'], floor_tol=0.01, verbose=False)
    masks(True)
    seat = [o for o in obstacles if o.name.startswith("Chair_seat")]
    for _ in range(3):              # a seat the body sinks into -> lower the seat (legs shorten with it)
        pen = [max(d for _, d in v) for k, v in chk["props"].items() if k.startswith("Chair_seat")
                   and any(x in k for x in ("hips", "thigh", "torso"))]     # only the sitting parts lower the seat
        if not seat or not pen:
            break
        dz = (max(pen) + 0.3) / 100
        seat[0].location.z -= dz
        for o in obstacles:
            if o.name.startswith("Chair_leg"):
                o.scale.z *= (o.dimensions.z - dz) / o.dimensions.z; o.location.z -= dz / 2
        bpy.context.view_layer.update()
        r["seat_lowered_cm"] = r.get("seat_lowered_cm", 0) + round(dz * 100, 1)
        chk = mocap.check(rig, res, obstacles=[o for o in obstacles if o.type == 'MESH'], floor_tol=0.01, verbose=False)
    r["check"] = dict(floor=len(chk["floor"]), floor_worst=max([d for _, d in chk["floor"]] or [0]),
                      props={k: len(v) for k, v in chk["props"].items()},
                      props_worst={k: max(d for _, d in v) for k, v in chk["props"].items()},
                      self={k: v[0] for k, v in chk["self"].items()},
                      self_worst={k: round(v[1], 1) for k, v in chk["self"].items()},
                      joints={k: len(v) for k, v in chk["joints"].items()})
    r["fails"] = (r["jitter_bad"] + sum(r["joints"].values()) + r["check"]["floor"] + sum(r["check"]["props"].values())
                  + sum(r["check"]["self"].values()) + sum(r["check"]["joints"].values())
                  + sum(1 for v in r["slide_cm"].values() if v > 1.0))
    r["frames"] = [f0, f1]
    return r
