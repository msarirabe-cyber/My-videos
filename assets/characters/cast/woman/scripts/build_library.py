"""Retarget mocap clips onto cast/woman and save each as Action 'woman__<clip>' (fake user).
~/bpyenv/bin/python build_library.py -- <woman.blend> <out_part.blend> <report.json> clip1 clip2 ...
Per clip: mocap.apply (foot planting + arm-through-body fix) -> chair / ladder / floor fit where the clip needs it
-> sideways spine/neck/head lean removed (upright; not for lying/falling clips) -> Gaussian smoothing (more where the
jitter scan still flags) -> constant curves collapsed + tiny-error key reduction -> mocap.check (floor 1 cm, props,
self-intersection, knees/elbows) + jitter scan + joint-limit scan (Limit Rotation constraints active)."""
import bpy, sys, os, json, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import common, mocap, libtools, limits, outfits, expressions
import numpy as np

a = sys.argv[sys.argv.index("--") + 1:]
src, out, rep_path, clips = a[0], a[1], a[2], a[3:]
STRONG = os.environ.get("WOMAN_STRONG") == "1"
PASSES, WS, WP, LIFT = (10, 2.5, 6, 0.025) if STRONG else (6, 1.5, 4, 0.02)
if os.environ.get("WOMAN_STRONG") == "2":
    PASSES, WS, WP, LIFT = (14, 4.0, 8, 0.03)
EDGE_CROP = os.environ.get("WOMAN_STRONG") in ("2", "3")
if os.environ.get("WOMAN_STRONG") == "3":
    PASSES, WS, WP, LIFT = (14, 4.0, 8, 0.03)
CAP = 12.0                                  # seconds kept of long takes (they say "use a section")
SEATED = {"sit_down_get_up", "get_up_from_chair", "sit_stool_stand_up", "sit_on_stool", "typing_laptop",
          "tv_channel_surf", "drive"}
LADDER = {"climb_ladder", "climb_ladder_2"}
LYING = {"fall_on_face", "fall_banana_slip", "fall_rug_pull", "get_up_from_floor", "get_up_from_floor_2", "lay_down",
         "sit_ground", "kneel", "surprised", "walk_stumble", "cry"}
START = {"drag_heavy": 3.0}

bpy.ops.wm.open_mainfile(filepath=src)
rig = common.rig()
outfits.set_outfit(rig, "casual")
for o in bpy.data.objects:                  # checks on the base mesh (faster); renders use level 2
    for m in getattr(o, "modifiers", []):
        if m.type == 'SUBSURF':
            m.levels = 0

sc = bpy.context.scene
sc.render.fps = 30
T = limits.table(rig)
body = bpy.data.objects["Woman"]
MASKS = [m for m in body.modifiers if m.type == 'MASK' and m.show_viewport]


def masks(on):
    pass                                     # (labels are mask-aware now, see _vertex_parts)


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
mocap.vertex_parts = _vertex_parts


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
mocap.foot_plant = _smooth_then_plant
fb = common.face_bones()
csv = {r["name"]: r for r in __import__("csv").DictReader(open(os.path.join(common.ROOT, "mocap", "clips.csv")))}
report = {}


def dur(clip):
    p = os.path.join(common.ROOT, "mocap", "clips", clip + ".bvh")
    n = t = None
    for line in open(p):
        if line.startswith("Frames:"):
            n = int(line.split()[1])
        elif line.startswith("Frame Time:"):
            t = float(line.split()[2]); break
    return (n - 1) * t


for clip in clips:
    t0 = time.time()
    r = dict(clip=clip)
    try:
        s0 = START.get(clip, 0.0)
        e = min(dur(clip) - 0.05, s0 + CAP)
        seq = mocap.Sequence(fps=30); seq.add(clip, start=s0, end=e)
        res = mocap.apply(rig, seq, start_frame=1, at=(0, 0), heading=0, name=f"woman__{clip}")
        # source glitches (marker swaps) near the start/end of a take: a bone turning > 40 deg in one frame.
        # trim the take so it starts after / ends before the glitch (recorded in the README table)
        for _ in range(3):
            Mm = res.M
            tr = np.einsum('fbii->fb', np.swapaxes(Mm[:-1], -1, -2) @ Mm[1:])
            step = np.degrees(np.arccos(np.clip((tr - 1) / 2, -1, 1))).max(1)
            pops = np.nonzero(step > 40)[0]
            if not len(pops):
                break
            n = len(step)
            late, early = pops[pops > 0.6 * n], pops[pops < 0.4 * n]
            if len(late):
                e = s0 + (late.min() - 3) / 30.0
            if len(early):
                s0 = s0 + (early.max() + 4) / 30.0
            if not len(late) and not len(early):
                r["mid_pop_frames"] = pops.tolist(); break
            r["trimmed"] = [round(s0, 2), round(e, 2)]
            seq = mocap.Sequence(fps=30); seq.add(clip, start=s0, end=e)
            res = mocap.apply(rig, seq, start_frame=1, at=(0, 0), heading=0, name=f"woman__{clip}")
        act = res.action
        obstacles = []
        if clip in SEATED:
            try:
                masks(False)
                try:
                    obstacles = mocap.fit_chair(rig, res)
                except RuntimeError:
                    # clip seated from start to end: every frame with the hips well below standing height is seated
                    _sf = mocap._seated_frames
                    hz0 = res.T.head('Hips')[2]
                    mocap._seated_frames = lambda T_, P_, H_: np.nonzero(P_[:, T_.map['Hips'], 2] < 0.8 * hz0)[0]
                    obstacles = mocap.fit_chair(rig, res)
                    mocap._seated_frames = _sf
                    r["chair_all_seated"] = True
                mocap.fix_hands(rig, res, obstacles)
                masks(True)
            except RuntimeError as ex:
                r["chair"] = str(ex)
        if clip in LADDER:
            try:
                masks(False)
                obstacles = mocap.fit_ladder(rig, res)
                mocap.fix_hands(rig, res, obstacles)
                masks(True)
            except Exception as ex:
                r["ladder"] = str(ex)
        if clip in LYING or clip.startswith("fall"):
            r["floor_lift_cm"] = round(mocap.fix_floor(rig, res) * 100, 1)
        name = f"woman__{clip}"
        act = libtools.own_action(rig, name)
        f0, f1 = res.frames
        if clip not in LYING:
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
        for it in range(5 if EDGE_CROP else 3):
            sl, bad = libtools.foot_slide(rig, f0, f1, runs=True)
            if not bad:
                break
            libtools.sync_result(rig, res)
            r.setdefault("lifted", []).append(libtools.lift_drags(rig, res, bad, height=LIFT))
            mocap.write_action(res.T, res.M, res.hips, f0, name)
            act = libtools.own_action(rig, name)
            libtools.strip_bones(act, fb)
        r["slide0_cm"] = libtools.foot_slide(rig, f0, f1)
        r["feet_fix_cm"] = round(libtools.fix_feet(rig, f0, f1, T), 2)
        # jitter loop: upper body - smooth the shaky bone chain; legs - smooth only around the shaky frames
        LEG = ("UpLeg", "Leg", "Foot", "Hips")
        passes = 0
        for it in range(PASSES):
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
                libtools.smooth_window(act, chain | ({"Hips"} if "Hips" in legs else set()), sm["jitter_bad"], f0, WS, WP)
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
        if os.environ.get("WOMAN_STRONG") == "3":     # jitter loop again AFTER the feet/slide fixes
            LEG = ("UpLeg", "Leg", "Foot", "Hips")
            passes = 0
            for it in range(PASSES):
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
                    libtools.smooth_window(act, chain | ({"Hips"} if "Hips" in legs else set()), sm["jitter_bad"], f0, WS, WP)
            r["late_smooth_passes"] = passes
        nb, na = libtools.compress(act)
        r["keys"] = (nb, na)
        for attempt in range(3):
            # FINAL scans on exactly what is saved
            sm = libtools.scan_motion(rig, f0, f1, T)
            r["jitter"] = {b: v for b, v in sm["jitter"].items()}
            r["jitter_bad"] = len(sm["jitter_bad"])
            r["joints"] = {k: len(v) for k, v in sm["joints"].items()}
            r["joint_worst"] = {k: max(v, key=lambda x: abs(x[1]))[1] for k, v in sm["joints"].items()}
            r["slide_cm"], slide_runs = libtools.foot_slide(rig, f0, f1, runs=True)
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
            # a few bad frames only at the very start/end of the take -> crop the take (recorded as "cropped")
            if r["fails"] == 0 or not EDGE_CROP:
                break
            badf = set(sm["jitter_bad"]) | {f for _, f, _ in [(0, 0, 0)][:0]}
            for k_, v_ in sm["joints"].items():
                badf |= {f for f, _ in v_}
            for s_, a_, b_, d_ in slide_runs:
                badf |= set(range(a_, b_ + 1))
            badf |= {f for f, _ in chk["floor"]}
            for v_ in chk["props"].values():
                badf |= {f for f, _ in v_}
            for v_ in chk["self"].values():
                badf |= set(v_[2])
            for v_ in chk["joints"].values():
                badf |= set(v_)
            n_ = f1 - f0 + 1
            edge = max(12, int(0.15 * n_))
            head = [f for f in badf if f < f0 + edge]
            tail = [f for f in badf if f > f1 - edge]
            if len(head) + len(tail) < len(badf) or n_ < 45:
                break
            lo = (max(head) + 3) if head else f0
            hi = (min(tail) - 3) if tail else f1
            libtools.crop(act, lo, hi, f0); libtools.compress(act)
            res.M, res.hips = res.M[lo - f0:hi - f0 + 1], res.hips[lo - f0:hi - f0 + 1]
            res.frames = (f0, f0 + hi - lo)
            f0, f1 = res.frames
            r["cropped"] = r.get("cropped", []) + [[lo, hi]]
        r["frames"] = [f0, f1]
        if obstacles:
            ob = [o for o in obstacles if o.type == 'MESH']
            r["prop"] = {o.name: [round(x, 3) for x in o.location] + [round(x, 3) for x in o.dimensions] for o in ob}
            act["prop_boxes"] = json.dumps(r["prop"])
        act["clip"] = clip; act["fps"] = 30; act["source"] = f"CMU {csv.get(clip, {}).get('cmu_id', '')}"
        act.use_fake_user = True
        for o in obstacles:
            bpy.data.objects.remove(o)
        for c in [c for c in bpy.data.collections if c.name.startswith(("Chair", "Ladder"))]:
            bpy.data.collections.remove(c)
    except Exception as ex:
        import traceback; traceback.print_exc()
        r["error"] = repr(ex)
    r["secs"] = round(time.time() - t0, 1)
    report[clip] = r
    print("CLIP", clip, json.dumps(r)[:400], flush=True)
    json.dump(report, open(rep_path, "w"), indent=1)

# keep only the actions in the part file (the character lives in woman.blend)
rig.animation_data.action = None
bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
print("SAVED", out)
