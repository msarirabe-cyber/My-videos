"""Retarget mocap clips onto the officer and save them as actions officer__<clip>.
~/bpyenv/bin/python lib_worker.py <out.blend> <out.json> clip1,clip2,...
Per clip: CMU clip -> mocap.apply (smoothed retarget, arm-collision fix, foot planting) -> face/finger curves stripped
(fingers keyed once in a relaxed curl) -> spine/neck/head sideways lean removed (head level) -> joint-limit constraints
evaluated -> scans on the evaluated pose: mocap.check (floor, props, self-intersection, knees/elbows, foot slide),
CLAUDE 10.2 joint angles (joints.py), jitter (UPDATES 2026-11-29)."""
import sys, os, json, time, math, bpy
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import common, mocap, pose_cast, joints, outfit, kneefix, headlevel, fixes, selfmesh
from scipy.ndimage import gaussian_filter1d

out_blend, out_json, clips = sys.argv[-3], sys.argv[-2], sys.argv[-1].split(",")
SIGMA = float(os.environ.get("LIB_SIGMA", "1.5"))

_orig_retarget = mocap.retarget


CUR = {}
NO_GROUND = {"climb_ladder", "climb_ladder_2", "climb_stairs", "climb_stairs_2", "jump_forward", "jump_up", "jump_vertical"}


def smooth_retarget(T, src, local, root):
    """Gaussian smoothing of the retargeted world rotations + hips (removes CMU marker shake) BEFORE foot planting"""
    M, hips, scale = _orig_retarget(T, src, local, root)
    F, B = M.shape[:2]
    if CUR.get("clip") not in NO_GROUND:
        # some CMU subjects (e.g. 79) have a T-pose frame whose hips height does not match the take: seated takes then
        # come out at STANDING hips height and the foot planting straightens the legs (a 'seated' man standing up).
        # Put the lower ankle back at its rest height when the clip's feet would otherwise float.
        P = mocap.target_fk(T, M, hips)
        low = np.minimum(P[:, T.map['LeftFoot'], 2], P[:, T.map['RightFoot'], 2])
        gap = low - T.head('LeftFoot')[2]
        if np.median(gap) > 0.08:
            hips = hips.copy()
            hips[:, 2] -= gaussian_filter1d(gap, 3.0, mode='nearest')
            print("SEATED-HEIGHT fix", CUR.get("clip"), round(float(np.median(gap)), 3))
    if F > 6:
        q = mocap.mat_to_quat(M)                     # F,B,4
        for t in range(1, F):
            flip = (q[t] * q[t - 1]).sum(-1) < 0
            q[t, flip] *= -1
        q = gaussian_filter1d(q, SIGMA, axis=0, mode='nearest')
        q /= np.linalg.norm(q, axis=-1, keepdims=True)
        M = mocap.quat_to_mat(q)
        hips = gaussian_filter1d(hips, SIGMA, axis=0, mode='nearest')
    return M, hips, scale


mocap.retarget = smooth_retarget
_orig_plant = mocap.foot_plant
PLANT_BLEND = int(os.environ.get("LIB_PBLEND", "8"))
mocap.foot_plant = lambda T, M, hips, fps, floor_z=0.0, blend=4: _orig_plant(T, M, hips, fps, floor_z, blend=PLANT_BLEND)
ANK_SIGMA = float(os.environ.get("LIB_ANK", "2.0"))
POST = float(os.environ.get("LIB_POST", "2.0"))


def smooth_quats(M, sigma):
    q = mocap.mat_to_quat(M)
    for t in range(1, len(q)):
        flip = (q[t] * q[t - 1]).sum(-1) < 0
        q[t, flip] *= -1
    q = gaussian_filter1d(q, sigma, axis=0, mode='nearest')
    q /= np.linalg.norm(q, axis=-1, keepdims=True)
    return mocap.quat_to_mat(q)


FCS = float(os.environ.get("LIB_FCS", "1.0"))


LEGS = ("Hips", "pelvis", "UpLeg", "upperleg", "Leg", "lowerleg", "Foot", "toe")


def quat_continuity(act):
    """make every bone's quaternion keys sign-continuous (q and -q are the same rotation; smoothing across a flip
    would create a pop)"""
    groups = {}
    for fc in act.fcurves:
        if fc.data_path.endswith("rotation_quaternion"):
            groups.setdefault(fc.data_path, {})[fc.array_index] = fc
    for dp, g in groups.items():
        if len(g) != 4:
            continue
        n = len(g[0].keyframe_points)
        if any(len(g[i].keyframe_points) != n for i in range(4)) or n < 2:
            continue
        C = [np.empty(n * 2) for _ in range(4)]
        for i in range(4):
            g[i].keyframe_points.foreach_get("co", C[i])
        Q = np.stack([c[1::2] for c in C], 1)
        for t in range(1, n):
            if np.dot(Q[t], Q[t - 1]) < 0:
                Q[t:] *= -1
        for i in range(4):
            C[i][1::2] = Q[:, i]; g[i].keyframe_points.foreach_set("co", C[i]); g[i].update()


def smooth_fcurves(act, sigma):
    quat_continuity(act)
    """gaussian pass over the dense pose curves of the finished action (what Blender actually plays);
    hips + legs are left exact (already smoothed + IK-planted, smoothing them would slide the feet)"""
    for fc in act.fcurves:
        if not fc.data_path.startswith('pose.bones["'):
            continue
        bn = fc.data_path.split('"')[1]
        leg = bn.startswith(LEGS) or any(k in bn for k in ("UpLeg", "Leg", "Foot", "toe", "pelvis", "upperleg", "lowerleg"))
        sg = sigma if leg else sigma * UPPER
        kp = fc.keyframe_points
        if len(kp) < 16:
            continue
        co = np.empty(len(kp) * 2); kp.foreach_get("co", co); co = co.reshape(-1, 2)
        co[:, 1] = gaussian_filter1d(co[:, 1], sg, mode='nearest')
        kp.foreach_set("co", co.ravel()); fc.update()


UPPER = float(os.environ.get("LIB_UPPER", "2.0"))


def smooth_fcurves_u(act, sigma, upper):
    global UPPER
    keep = UPPER; UPPER = upper / sigma
    try:
        smooth_fcurves(act, sigma)
    finally:
        UPPER = keep


def floor_lift(rig, res, tol=0.002):
    """last step for floor clips: nothing of the skinned mesh below the floor - lift the hips curve by the depth"""
    meshes = mocap.body_meshes(rig)
    f0, f1 = res.frames
    lift = np.zeros(f1 - f0 + 1)
    for k, f in enumerate(range(f0, f1 + 1)):
        sc.frame_set(f)
        pts = mocap._eval_points(meshes, bpy.context.evaluated_depsgraph_get(), step=1)
        lift[k] = max(0.0, res.floor_z + tol - pts[:, 2].min())
    if lift.max() <= tol:
        return 0.0
    from scipy.ndimage import maximum_filter1d
    lift = np.maximum(gaussian_filter1d(maximum_filter1d(lift, 9), 2.0), lift)
    act = rig.animation_data.action
    hb = rig.data.bones["Hips"]
    Rl = np.array(hb.matrix_local)[:3, :3]
    W = np.array(rig.matrix_world)[:3, :3]
    fcs = [act.fcurves.find('pose.bones["Hips"].location', index=i) for i in range(3)]
    for k in range(3):
        kp = fcs[k].keyframe_points
        co = np.empty(len(kp) * 2); kp.foreach_get("co", co); co = co.reshape(-1, 2)
        idx = np.clip(co[:, 0].astype(int) - f0, 0, len(lift) - 1)
        for t in range(len(co)):
            d_local = Rl.T @ np.linalg.solve(W, np.array([0, 0, lift[idx[t]]]))
            co[t, 1] += d_local[k]
        kp.foreach_set("co", co.ravel()); fcs[k].update()
    return float(lift.max())


def local_smooth(act, mask, sigma, f0):
    """blend a sigma-smoothed copy of every dense pose curve into the curve where mask (per frame) is set"""
    quat_continuity(act)
    w = gaussian_filter1d(np.convolve(mask.astype(float), np.ones(9), 'same').clip(0, 1), 2.0).clip(0, 1)
    for fc in act.fcurves:
        if not fc.data_path.startswith('pose.bones["'):
            continue
        bn = fc.data_path.split('"')[1]
        if bn.startswith(LEGS) or any(k in bn for k in ("UpLeg", "Leg", "Foot", "toe", "pelvis", "upperleg", "lowerleg")):
            continue
        kp = fc.keyframe_points
        if len(kp) < 16:
            continue
        co = np.empty(len(kp) * 2); kp.foreach_get("co", co); co = co.reshape(-1, 2)
        idx = np.clip(co[:, 0].astype(int) - f0, 0, len(w) - 1)
        sm = gaussian_filter1d(co[:, 1], sigma, mode='nearest')
        co[:, 1] = co[:, 1] * (1 - w[idx]) + sm * w[idx]
        kp.foreach_set("co", co.ravel()); fc.update()


def final_smooth(rig, res, sigma):
    """last pass against shake: smooth every bone rotation + the hips, then re-solve the legs so the ankles follow
    their (lightly smoothed) planted path - no foot slide, no IK pops at contact changes"""
    T = res.T
    P = mocap.target_fk(T, res.M, res.hips)
    flags = res.info.get('contacts', {})
    ank = {}
    for s in ("Left", "Right"):
        raw = P[:, T.map[s + 'Foot']]
        sm = gaussian_filter1d(raw, ANK_SIGMA, axis=0, mode='nearest')
        c = np.asarray(flags.get(s, np.zeros(len(raw), bool)), float)[:len(raw)]
        if len(c) < len(raw):
            c = np.concatenate([c, np.zeros(len(raw) - len(c))])
        w = gaussian_filter1d(c, 1.0)              # 1 = planted (exact lock), 0 = swing (smoothed path)
        ank[s] = raw * w[:, None] + sm * (1 - w[:, None])
    res.M = smooth_quats(res.M, sigma)
    res.hips = gaussian_filter1d(res.hips, sigma, axis=0, mode='nearest')
    P = mocap.target_fk(T, res.M, res.hips)
    for s in ("Left", "Right"):
        res.M = mocap.leg_ik(T, res.M, res.hips, s, ank[s], P)
        P = mocap.target_fk(T, res.M, res.hips)
    old = rig.animation_data.action
    res.action = mocap.write_action(T, res.M, res.hips, res.frames[0], old.name)
    if old != res.action:
        bpy.data.actions.remove(old)


def vertex_parts_eval(objs, step=1):
    """mocap.vertex_parts on the EVALUATED meshes (body masks under clothes change the vertex count)"""
    dg = bpy.context.evaluated_depsgraph_get()
    out = []
    for o in objs:
        bones = set(rig.data.bones.keys())
        g = {x.index: mocap.canonical(x.name) for x in o.vertex_groups if x.name in bones}
        e = o.evaluated_get(dg); me = e.to_mesh()
        lab = []
        for v in me.vertices:
            gs = [q for q in v.groups if q.group in g]
            lab.append(g[max(gs, key=lambda q: q.weight).group] if gs else '?')
        e.to_mesh_clear()
        out.append(np.array(lab, dtype=object)[::step])
    return np.concatenate(out) if out else np.zeros(0, dtype=object)


mocap.vertex_parts = vertex_parts_eval


def seated_frames(T, P, H):
    """mocap._seated_frames uses the clip's own 95th percentile as 'standing' - fails for clips seated from start to
    end (drive, typing, tv, stools): use the rig's standing hips height when that is higher"""
    hz = P[:, T.map['Hips'], 2]
    return np.nonzero(hz < max(np.percentile(hz, 95), T.head('Hips')[2]) - 0.18 * H)[0]


mocap._seated_frames = seated_frames

rig = common.open_officer()
outfit.set_outfit(rig, "police")
for o in bpy.data.objects:            # scans run on the base cage (render subdivision is unchanged)
    for m in getattr(o, 'modifiers', []):
        if m.type == 'SUBSURF':
            m.show_viewport = False
FB = common.face_bones()
FINGERS = [b.name for b in rig.data.bones if "Hand" in b.name and b.name[-1] in "123"]
sc = bpy.context.scene
results = {}
NEEDS = {"sit_down_get_up": "chair", "get_up_from_chair": "chair", "sit_stool_stand_up": "chair", "sit_on_stool": "chair",
         
         "climb_ladder": "ladder", "climb_ladder_2": "ladder"}
FLOOR_CLIPS = {"fall_on_face", "fall_banana_slip", "fall_rug_pull", "fall_banana_slip", "fall_rug_pull", "get_up_from_floor", "get_up_from_floor_2", "lay_down",
               "sit_ground", "kneel", "jockey_ride", "cry", "dig", "dig_hole"}


# the two tested idles (CLAUDE 10.3 / 10.12 A): real CMU idle mocap, slowed, + blinks every 2.6-5 s (4 frames)
SPECIAL = {"idle_stand": [dict(clip="idle_still", start=0.0, end=11.3, speed=0.85)],
           "idle_sit": [dict(clip="get_up_from_chair", start=0.0, end=3.0, speed=0.6),
                        dict(clip="get_up_from_chair", start=0.0, end=3.0, speed=0.6, blend=0.5)]}
NEEDS.update({"idle_sit": "chair", "test_seq": "chair"})
# mocap_test.mp4: walk -> wave (smile + blink keyed by the render script) -> sit down on a chair
SPECIAL["test_seq"] = [dict(clip="walk", start=0.3, end=1.9), dict(clip="wave_hello", start=0.1, end=2.3, blend=0.4),
                       dict(clip="sit_down_get_up", start=0.4, end=3.2, blend=0.4)]
BLINKS = [2.6, 4.1, 3.3, 5.0, 2.9, 4.4, 3.6]


def key_blinks(rig, f0, f1):
    t = 1.2
    rig["face_blink"] = 0.0
    rig.keyframe_insert('["face_blink"]', frame=f0, group="face")
    i = 0
    while True:
        f = f0 + int(t * 30)
        if f + 3 > f1:
            break
        for df, v in ((-2, 0.0), (0, 1.0), (1, 1.0), (3, 0.0)):
            rig["face_blink"] = v
            rig.keyframe_insert('["face_blink"]', frame=f + df, group="face")
        t += BLINKS[i % len(BLINKS)]; i += 1


LADDER_W = {"climb_ladder_2": 0.95}


def strip(rig, bones):
    pose_cast.strip_fcurves(rig, bones)


for clip in clips:
    t0 = time.time()
    rig.rotation_euler = (0, 0, 0)
    CUR["clip"] = clip
    seq = mocap.Sequence(fps=30)
    for it in SPECIAL.get(clip, [dict(clip=clip, end=float(os.environ["LIB_END"]) if "LIB_END" in os.environ else None)]):
        seq.add(**it)
    res = mocap.apply(rig, seq, start_frame=1, at=(0, 0), heading=0)
    res.M, res.hips, nk = kneefix.fix_knees(res.T, res.M, res.hips)
    if nk:
        old = rig.animation_data.action
        res.action = mocap.write_action(res.T, res.M, res.hips, res.frames[0], old.name)
        bpy.data.actions.remove(old)
    props = []
    need = NEEDS.get(clip)
    try:
        if need == "chair":
            props = mocap.fit_chair(rig, res)
        elif need == "ladder":
            props = mocap.fit_ladder(rig, res, width=LADDER_W.get(clip))
    except Exception as e:      # no seated frames etc.
        print("PROP-FAIL", clip, e)
    if clip in FLOOR_CLIPS:
        old = rig.animation_data.action
        mocap.fix_floor(rig, res)
        if rig.animation_data.action != old:
            bpy.data.actions.remove(old)
        res.action = rig.animation_data.action
    seat = [p for p in props if "seat" in p.name.lower()]
    if seat:
        print("SEATLIFT", clip, fixes.fix_seat(rig, res, seat[0]))
    print("FEETLIFT", clip, fixes.fix_feet_floor(rig, res))
    if props:
        try:
            old = rig.animation_data.action
            mocap.fix_hands(rig, res, props, passes=3, margin=0.02)
            if rig.animation_data.action != old:
                bpy.data.actions.remove(old)
            res.action = rig.animation_data.action
        except Exception as e:
            print("FIXHANDS-FAIL", clip, e)
    print("ARMFIX", clip, selfmesh.fix_arm_contacts(rig, res))
    final_smooth(rig, res, POST)
    act = rig.animation_data.action
    strip(rig, FB | set(FINGERS))
    common.upright(rig)
    for _ in range(3):
        headlevel.level_head(rig, res.frames)
    # anti-shake: upper body sigma 2 everywhere; where the jitter scan still flags frames, blend in a stronger
    # smoothing (sigma 4 -> 6 -> 8, all bones) only around those frames (fast real gestures stay as they are elsewhere)
    base = rig.animation_data.action
    smooth_fcurves_u(base, FCS, UPPER)
    up = UPPER
    for heavy in (4.0, 6.0, 8.0):
        rec0 = joints.Recorder(rig)
        for f in range(res.frames[0], res.frames[1] + 1):
            sc.frame_set(f); rec0.add()
        nbad, mask = rec0.jitter_mask(res.info.get('contacts'))
        if nbad == 0:
            break
        local_smooth(base, mask, heavy, res.frames[0])
        up = heavy
    used = base
    act.name = base_name if (base_name := f"officer__{clip}") else act.name
    if clip in FLOOR_CLIPS or clip in ("place_object", "walk_stumble", "get_up_from_floor", "get_up_from_floor_2"):
        print("FLOORLIFT", clip, floor_lift(rig, res))
    # fingers: one relaxed key (no per-frame finger curves in the library)
    pose_cast.relax_hands(rig, frame=1)
    if clip in SPECIAL:
        key_blinks(rig, *res.frames)
    act.name = f"officer__{clip}"
    act.use_fake_user = True
    f0, f1 = res.frames
    act["clip"] = clip; act["frames"] = [f0, f1]; act["needs"] = need or ""
    # ---- scans on the evaluated pose (constraints included)
    rep = mocap.check(rig, res, obstacles=props, verbose=False)
    rec = joints.Recorder(rig)
    import limits as _lim
    LB = [b for b in _lim.ranges() if b in rig.pose.bones]
    eul = {b: [] for b in LB}
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        rec.add()
        for b in LB:
            e = rig.pose.bones[b].matrix_basis.to_euler('XYZ')
            eul[b].append((e.x, e.y, e.z))
    eul_rng = {b: [[round(math.degrees(float(np.min(np.array(v)[:, i]))), 1), round(math.degrees(float(np.max(np.array(v)[:, i]))), 1)]
                   for i in range(3)] for b, v in eul.items()}
    jfails, jmax = rec.report()
    jbad, jit = rec.jitter(res.info.get('contacts')); jexc = rec.excused
    # planted-foot slide on the final evaluated pose (CLAUDE 10.11: < 1 cm) and floating while planted
    slide = {}
    flags = res.info.get('contacts', {})
    for sd in ("Left", "Right"):
        fp = np.array([d[0] for d in rec.data[sd + "Foot"]])
        worst = 0.0
        for a, b in mocap._intervals(flags.get(sd, np.zeros(0, bool))):
            if b - a >= 3 and b <= len(fp):
                seg = fp[a + 1:b - 1, :2]
                worst = max(worst, float(np.linalg.norm(seg - seg[0], axis=1).max()) if len(seg) else 0.0)
        slide[sd] = round(worst * 100, 2)
    # mocap.check floor check is skipped for raised contacts (ladders / stairs): report as is
    r = dict(frames=f1 - f0 + 1, needs=need or "",
             floor=len(rep['floor']), props={k: (len(v), max(d for _, d in v)) for k, v in rep['props'].items()},
             self={k: (v[0], round(v[1], 1)) for k, v in rep['self'].items()},
             mjoints={k: len(v) for k, v in rep['joints'].items()}, slide=rep['slide_cm'], slide_final_cm=slide,
             joints=jfails, jmax=jmax, jitter_bad=jbad, jitter_excused_fast=jexc, jitter={k: v for k, v in jit.items() if v[2]},
             euler=eul_rng, smooth_upper=up, secs=round(time.time() - t0, 1))
    if rep['self']:
        r["self_mesh"] = selfmesh.confirm(rig, rep['self'])
    results[clip] = r
    print("CLIP", clip, json.dumps(r)[:400], flush=True)
    for p in props:
        p.name = f"prop__{clip}__{p.name}"
        p.hide_render = True; p.hide_viewport = True
    rig.animation_data.action = None
    json.dump(results, open(out_json, "w"), indent=1)

acts = {a for a in bpy.data.actions if a.name.startswith("officer__")}
props = {o for o in bpy.data.objects if o.name.startswith("prop__")}
bpy.data.libraries.write(out_blend, acts | props, compress=True, fake_user=True)
print("WROTE", out_blend, len(acts))
