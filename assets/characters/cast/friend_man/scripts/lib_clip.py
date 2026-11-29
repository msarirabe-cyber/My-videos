"""Retarget mocap clips onto friend_man and save each as a clean named Action `friend_man__<clip>`.
Per clip: smoothed source (Gaussian over ~5 frames, no shaking), mocap.apply (proportions kept, arms out of the body,
foot planting = no sliding), head/neck/spine levelled (no sideways lean), face + finger curves stripped (relaxed hand
pose keyed), props fitted where the clip needs one (chair / ladder), floor fix for falls, Limit Rotation constraints
active, then the checks: mocap.check (floor, props, self, knees/elbows) + jitter scan + joint-angle scan + head roll.
    ~/bpyenv/bin/python lib_clip.py -- <base.blend> <out.blend> <results.json> clip1,clip2,...
"""
import bpy, sys, os, json, math, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import fm_tools, limits
from fm_tools import mocap, pose_cast
from scipy.ndimage import gaussian_filter1d

MAX_S = 15.0
# clip sections (seconds) where the clip notes say "use a section" or the take is very long
SECTION = {"sit_on_stool": (0, 3.6), "walk_frustrated_2": (0, 13.0), "drag_heavy": (3.5, 10.5), "walk_drunk": (0, 15), "sad": (0, 15), "scared": (0, 15),
           "walk_frustrated": (0, 15),  "walk_sneaky_2": (0, 15),
           "point_direct_traffic": (0, 15), "joy": (0, 15), "quarrel": (0, 15), "sit_stool_stand_up": (0, 15),
           "sit_ground": (0, 15)}
CHAIR = {"sit_down_get_up", "get_up_from_chair", "sit_on_stool"}
STOOL = {"typing_laptop", "tv_channel_surf", "drive", "sit_stool_stand_up"}     # perched on a high stool
LADDER = {"climb_ladder", "climb_ladder_2"}
ARMS_MORE = {"cry", "laugh", "idle_standing", "laugh_2", "argue", "scared", "sad", "look_at_device", "typing_laptop",
             "get_up_from_floor", "idle_sit", "get_up_from_chair", "walk_frustrated_2"}
LYING = {"fall_on_face", "fall_banana_slip", "fall_rug_pull", "get_up_from_floor", "get_up_from_floor_2",
         "lay_down", "sit_ground"}
WATCH = ["Head", "Neck", "Spine", "Spine1", "Spine2", "LeftShoulder", "RightShoulder", "LeftArm", "RightArm",
         "LeftForeArm", "RightForeArm", "LeftHand", "RightHand", "Hips", "LeftFoot", "RightFoot",
         "LeftUpLeg", "RightUpLeg", "LeftLeg", "RightLeg"]
SIGMA = 1.6          # source smoothing (frames at 30 fps)
CLIP_SIGMA = {"place_object": 2.3, "run_short": 2.3, "sit_down_get_up": 2.3}   # a little more on clips with a 1-frame wobble
_SIG = [SIGMA]


# ---------------------------------------------------------------- source smoothing (patched into Sequence.build)
_orig_build = mocap.Sequence.build


def _smooth_build(self):
    ref, local, root, marks = _orig_build(self)
    q = mocap.mat_to_quat(local)                      # F,B,4
    for t in range(1, len(q)):
        flip = (q[t] * q[t - 1]).sum(-1) < 0
        q[t, flip] *= -1
    q = gaussian_filter1d(q, _SIG[0], axis=0, mode='nearest')
    q /= np.linalg.norm(q, axis=-1, keepdims=True)
    local = mocap.quat_to_mat(q)
    root = gaussian_filter1d(root, _SIG[0] * 0.8, axis=0, mode='nearest')
    return ref, local, root, marks


mocap.Sequence.build = _smooth_build


def clip_len(name):
    b = mocap.load_clip(name)
    return (len(b.local) - 1) * b.frame_time


def section(name):
    if name in SECTION:
        return SECTION[name]
    return (0.0, min(clip_len(name) - 0.05, MAX_S))


# ---------------------------------------------------------------- scans on the evaluated rig (constraints on)
def bone_tracks(rig, f0, f1):
    sc = bpy.context.scene
    pos = {b: [] for b in WATCH}; rot = {b: [] for b in WATCH}
    ang = {k: [] for k in ("LeftElbow", "RightElbow", "LeftKnee", "RightKnee", "LeftWrist", "RightWrist")}
    roll = []
    mw = rig.matrix_world
    P = rig.pose.bones
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        for b in WATCH:
            m = mw @ P[b].matrix
            pos[b].append(tuple(m.translation)); rot[b].append(tuple(m.to_quaternion()))

        def seg(b):
            return (mw @ P[b].tail) - (mw @ P[b].head)
        for s in ("Left", "Right"):
            ang[s + "Elbow"].append(math.degrees(seg(s + "Arm").angle(seg(s + "ForeArm"))))
            ang[s + "Knee"].append(math.degrees(seg(s + "UpLeg").angle(seg(s + "Leg"))))
            # wrist bend = angle between forearm and hand (the hand bone points to the knuckles)
            ang[s + "Wrist"].append(math.degrees(seg(s + "ForeArm").angle(seg(s + "Hand"))))
        # head side-tilt (ear toward shoulder) relative to the chest: the head's up axis in the chest frame
        Rc = (mw @ P["Spine2"].matrix).to_3x3().normalized()
        u = (mw @ P["Head"].matrix).to_3x3().normalized().col[1]
        uc = Rc.transposed() @ u
        roll.append(math.degrees(math.atan2(uc.x, uc.y)))
    return pos, rot, ang, roll


def _zigzag(d2, thr):
    """frames where the acceleration flips back and forth (shaking): d2[t].d2[t+1] < 0 and d2[t+1].d2[t+2] < 0
    with all three above the threshold. A single hard stop (foot strike) is NOT shaking."""
    n = np.linalg.norm(d2, axis=1)
    dots = (d2[:-1] * d2[1:]).sum(1)
    z = (dots[:-1] < 0) & (dots[1:] < 0) & (n[:-2] > thr) & (n[1:-1] > thr) & (n[2:] > thr)
    return z


def _angvel(q):
    """per-frame rotation vectors (deg) between consecutive quaternions"""
    from mathutils import Quaternion
    out = []
    for i in range(1, len(q)):
        d = Quaternion(q[i]) @ Quaternion(q[i - 1]).inverted()
        out.append(np.array(d.to_axis_angle()[0]) * np.degrees(d.to_axis_angle()[1]))
    return np.array(out)


def jitter(pos, rot):
    """UPDATES 2026-11-29 scan 1. Per bone: position 2nd difference (mm/frame^2) and rotation acceleration
    (deg/frame^2). SHAKING = back-and-forth acceleration above 2 mm / 2 deg on 3 frames in a row (zig-zag).
    Also reports the raw peak acceleration (includes real impacts like foot strikes)."""
    out = {}
    worst = 0
    for b in WATCH:
        a = np.array(pos[b]) * 1000.0
        d2p = np.diff(a, 2, axis=0)
        q = np.array(rot[b])
        for i in range(1, len(q)):
            if np.dot(q[i], q[i - 1]) < 0:
                q[i] = -q[i]
        w = _angvel(q)
        d2r = np.diff(w, 1, axis=0)
        from scipy.signal import savgol_filter
        zp = _zigzag(d2p, 2.0); zr = _zigzag(d2r, 2.0)
        # a real shake also has a visible high-frequency DISPLACEMENT: residual from a 5-frame quadratic fit
        if len(a) >= 7:
            rp = np.linalg.norm(a - savgol_filter(a, 5, 2, axis=0), axis=1)            # mm
            rw = np.linalg.norm(w - savgol_filter(w, 5, 2, axis=0), axis=1)            # deg/frame
            zp = zp & (rp[2:-2][:len(zp)] > 0.8)
            zr = zr & (rw[1:-2][:len(zr)] > 0.8)
        bad = int(zp.sum() + zr.sum())
        fr = sorted(set((np.nonzero(zp)[0] + 2).tolist() + (np.nonzero(zr)[0] + 2).tolist()))
        out[b] = (round(float(np.linalg.norm(d2p, axis=1).max()), 2), round(float(np.linalg.norm(d2r, axis=1).max()), 2), bad, fr[:12])
        worst += bad
    return out, worst


def fit_stool(rig, res, every=1):
    """round bar stool under a character perched on it (CMU 79 typing/TV/driving are captured on a high stool:
    knees only 30-50 deg bent, hips near standing height). Seat top = lowest buttocks/thigh skin over the seat,
    radius shrunk so no shin/thigh-front ever enters the seat slab. Returns the parts (seat, post, ring, base)."""
    import bmesh
    from mathutils import Vector
    T = res.T
    P = mocap.target_fk(T, res.M, res.hips)
    seated = mocap._seated_frames(T, P, np.linalg.norm(T.head('Head') - T.head('LeftFoot')) + 0.1)
    if not len(seated):
        seated = np.arange(len(P))
    hz = P[:, T.map['Hips'], 2]
    # frames where he is perched: hips within 12 cm of their lowest
    seated = seated[hz[seated] < hz[seated].min() + 0.12]
    meshes = mocap.body_meshes(rig)
    labels = mocap.vertex_parts(meshes, step=1)
    grp = np.array([mocap._part_group(l) for l in labels])
    butt = np.isin(grp, ('hips', 'thigh', 'torso'))
    legs = np.isin(grp, ('shin', 'foot', 'thigh'))
    c = P[seated, T.map['Hips'], :2].mean(0)
    fwd = mocap._facing(T, P, int(seated[len(seated) // 2]))[:2]
    fwd = fwd / (np.linalg.norm(fwd) + 1e-9)
    c = c - fwd * 0.05
    top = np.inf
    pts_all = []
    for f in seated[::every]:
        bpy.context.scene.frame_set(res.frames[0] + int(f))
        pts = mocap._eval_points(meshes, bpy.context.evaluated_depsgraph_get(), step=1)
        pts_all.append(pts)
        d = np.linalg.norm(pts[:, :2] - c, axis=1)
        sel = butt & (d < 0.10)
        if sel.any():
            top = min(top, pts[sel, 2].min())
    top -= 0.002
    th = 0.045
    r = 0.19
    for _ in range(3):
        # radius: no shin/foot inside the seat slab; top: lowest buttocks/thigh skin over the (new) seat disc
        for pts in pts_all:
            d = np.linalg.norm(pts[:, :2] - c, axis=1)
            inslab = np.isin(grp, ('shin', 'foot')) & (pts[:, 2] < top + 0.01) & (pts[:, 2] > top - th - 0.01)
            if inslab.any():
                r = min(r, d[inslab].min() - 0.012)
        r = max(r, 0.075)
        for pts in pts_all:
            d = np.linalg.norm(pts[:, :2] - c, axis=1)
            sel = butt & (d < r)
            if sel.any():
                top = min(top, pts[sel, 2].min() - 0.002)
    r = max(r, 0.075)
    wood = bpy.data.materials.get("stool_wood") or bpy.data.materials.new("stool_wood")
    wood.use_nodes = True
    b = wood.node_tree.nodes["Principled BSDF"]; b.inputs['Base Color'].default_value = (0.28, 0.16, 0.08, 1)
    b.inputs['Roughness'].default_value = 0.45
    parts = []
    seat_bm = bmesh.new()
    bmesh.ops.create_cone(seat_bm, cap_ends=True, segments=48, radius1=r, radius2=r, depth=th)
    bmesh.ops.bevel(seat_bm, geom=[e for e in seat_bm.edges if not e.is_boundary], offset=0.012, segments=3,
                    affect='EDGES', clamp_overlap=True)
    me = bpy.data.meshes.new("Stool_seat"); seat_bm.to_mesh(me); seat_bm.free()
    for p_ in me.polygons:
        p_.use_smooth = True
    me.materials.append(wood)
    so = bpy.data.objects.new("Stool_seat", me); bpy.context.scene.collection.objects.link(so)
    so.location = (c[0], c[1], top - th / 2); parts.append(so)
    # 4 splayed wooden legs: from under the seat rim down and outward; pick the 4 directions (>= 70 deg apart)
    # with the most clearance from the legs/feet over the whole clip
    lp = np.concatenate([p_[legs] for p_ in pts_all]) if pts_all else np.zeros((0, 3))
    lp = lp[lp[:, 2] < top - 0.01]

    def seg_clear(ang):
        d0 = np.array([math.cos(ang), math.sin(ang)])
        a3 = np.array([c[0], c[1], top - th]) + np.r_[d0 * (r - 0.03), 0]
        b3 = np.array([c[0], c[1], res.floor_z]) + np.r_[d0 * (r + 0.07), 0]
        if not len(lp):
            return 1.0
        ab = b3 - a3
        t = np.clip(((lp - a3) @ ab) / (ab @ ab), 0, 1)
        return float(np.linalg.norm(lp - (a3 + t[:, None] * ab), axis=1).min())
    cands = [(seg_clear(math.radians(k)), math.radians(k)) for k in range(0, 360, 10)]
    chosen = []
    for cl, ang in sorted(cands, reverse=True):
        if all(abs((ang - c2 + math.pi) % (2 * math.pi) - math.pi) > math.radians(70) for c2 in chosen):
            chosen.append(ang)
        if len(chosen) == 4:
            break
    for i, ang in enumerate(chosen):
        d0 = Vector((math.cos(ang), math.sin(ang), 0))
        a3 = Vector((c[0], c[1], top - th)) + d0 * (r - 0.03)
        b3 = Vector((c[0], c[1], res.floor_z)) + d0 * (r + 0.07)
        bpy.ops.mesh.primitive_cylinder_add(radius=0.016, depth=(b3 - a3).length, location=(a3 + b3) / 2, vertices=16)
        lg = bpy.context.object; lg.name = f"Stool_leg{i}"
        lg.rotation_euler = (b3 - a3).to_track_quat('Z', 'Y').to_euler()
        lg.data.materials.append(wood)
        bpy.ops.object.shade_smooth()
        parts.append(lg)
    print("STOOL r", round(r, 3), "legs clearance", [round(seg_clear(x), 3) for x in chosen])
    bpy.context.view_layer.update()
    return parts


def wrist_rest(rig):
    out = {}
    for s in ("Left", "Right"):
        a = rig.data.bones[s + "ForeArm"]; h = rig.data.bones[s + "Hand"]
        out[s] = math.degrees((a.tail_local - a.head_local).angle(h.tail_local - h.head_local))
    return out


SPECIAL = {}     # name -> list of Sequence.add kwargs (idle_stand / idle_sit are built in idle_actions.py)


def process(rig, clip, base_loc):
    t0 = time.time()
    _SIG[0] = CLIP_SIGMA.get(clip, SIGMA)
    rig.location = base_loc
    seq = mocap.Sequence(fps=30)
    if clip in SPECIAL:
        for it in SPECIAL[clip]:
            seq.add(**it)
        s0, s1 = SPECIAL[clip][0].get("start", 0.0), SPECIAL[clip][-1].get("end", 0.0)
    else:
        s0, s1 = section(clip)
        seq.add(clip, start=s0, end=s1)
    res = mocap.apply(rig, seq, start_frame=1, at=(0, 0), heading=0, name=f"friend_man__{clip}")
    # de-pop: per-frame arm fixes (arms pushed out of the torso) and IK switching can leave 1-frame pops.
    # Smooth the final world rotations a little (upper body 1.5 frames, legs 1.0) + the hips path, rewrite.
    T = res.T
    import mocap_patch
    rad = res.rad or mocap.capsule_radii(T)
    if not os.environ.get('NOLEGFIX'):
      res.M, nlegfix = mocap_patch.fix_legs(mocap, T, res.M, res.hips, rad, res.info.get('contacts'))
    if clip in ARMS_MORE:
        res.M = mocap.fix_arms(T, res.M, res.hips, rad, max_deg=70)
    q = mocap.mat_to_quat(res.M)
    for t in range(1, len(q)):
        flip = (q[t] * q[t - 1]).sum(-1) < 0
        q[t, flip] *= -1
    import mocap_patch
    legs = set()
    for n in ("pelvis.L", "pelvis.R", "LeftUpLeg", "RightUpLeg"):
        if n in T.bi:
            legs |= set(mocap_patch._subtree(T, T.bi[n]))
    qs = q.copy()
    hip_i = T.map['Hips']
    for i in range(q.shape[1]):
        if i in legs or i == hip_i:
            continue            # legs are solved by the foot-planting IK: smoothing them would make the feet slide
        qs[:, i] = gaussian_filter1d(q[:, i], 1.5, axis=0, mode='nearest')
    qs /= np.linalg.norm(qs, axis=-1, keepdims=True)
    res.M = mocap.quat_to_mat(qs)
    res.M = mocap_patch.lock_foot_rotation(mocap, T, res.M, res.info.get('contacts'), hips=res.hips)
    res.M = mocap_patch.cap_elbows(T, res.M)
    res.M = mocap_patch.level_head(mocap, T, res.M)
    # local de-shake around back-and-forth frames (legs included only where the foot is not planted)
    if not os.environ.get('NOZIG'):
      for _ in range(2):
        res.M, nzig = mocap_patch.dezigzag(mocap, T, res.M, res.hips, contacts=res.info.get('contacts'))
      # last resort for 1-2 frame foot-strike pops: a light local pass on the legs too (slide is re-measured)
      res.M, nzig2 = mocap_patch.dezigzag(mocap, T, res.M, res.hips, contacts=res.info.get('contacts'), legs_too=True)
      res.M, nzig3 = mocap_patch.dezigzag(mocap, T, res.M, res.hips, contacts=res.info.get('contacts'), legs_too=True)
    if clip in ARMS_MORE:          # again at the end: smoothing can bring a hand back onto the thigh
        res.M = mocap.fix_arms(T, res.M, res.hips, rad, max_deg=70, tol=0.012)
    bpy.data.actions.remove(res.action)
    res.action = mocap.write_action(T, res.M, res.hips, 1, f"friend_man__{clip}")
    act = res.action
    # head/neck: level_head() on the rotation arrays above (per-bone twist removal re-tilts the head)
    fm_tools.upright(rig, bones=("Spine", "Spine1", "Spine2"), amount=0.5 if clip in LYING else 1.0)
    fm_tools.strip(rig, fm_tools.face_bones() | set(pose_cast.finger_bones(rig)))
    pose_cast.relax_hands(rig, frame=1)
    # neutral face keyed once so a library action never carries an old expression
    f0, f1 = res.frames
    rep = mocap.check(rig, res, obstacles=[], verbose=False)
    lift = 0.0
    if rep['floor']:
        lift = mocap.fix_floor(rig, res)
        fm_tools.upright(rig, bones=("Spine", "Spine1", "Spine2"), amount=0.5 if clip in LYING else 1.0)
        fm_tools.strip(rig, fm_tools.face_bones() | set(pose_cast.finger_bones(rig)))
        pose_cast.relax_hands(rig, frame=1)
        rep = mocap.check(rig, res, obstacles=[], verbose=False)
    props = []
    note = ""
    if clip in CHAIR:
        try:
            mocap._force_seated = True
            props = mocap.fit_chair(rig, res, back=clip not in ("sit_on_stool", "sit_stool_stand_up"))
        except Exception as e:
            note += f"chair: {e}; "
        mocap._force_seated = False
    if clip in STOOL:
        try:
            props = fit_stool(rig, res)
        except Exception as e:
            note += f"stool: {e}; "
    if clip in LADDER:
        try:
            props = mocap.fit_ladder(rig, res)
        except Exception as e:
            note += f"ladder: {e}; "
    rep = mocap.check(rig, res, obstacles=props, verbose=False)
    # a seat the buttocks/thighs sink into: lower the seat by the deepest penetration (+3 mm), re-check
    for _ in range(3):
        deep = [max(d for _, d in v) for k, v in rep['props'].items() if 'seat' in k.lower()]
        if not deep:
            break
        for p_ in props:
            if 'seat' in p_.name.lower():
                p_.location.z -= max(deep) / 100.0 + 0.003
        bpy.context.view_layer.update()
        rep = mocap.check(rig, res, obstacles=props, verbose=False)
    if props and rep['props']:
        try:
            mocap.fix_hands(rig, res, props)
            fm_tools.upright(rig, bones=("Spine", "Spine1", "Spine2"), amount=0.5 if clip in LYING else 1.0)
            fm_tools.strip(rig, fm_tools.face_bones() | set(pose_cast.finger_bones(rig)))
            pose_cast.relax_hands(rig, frame=1)
            rep = mocap.check(rig, res, obstacles=props, verbose=False)
        except Exception as e:
            note += f"fix_hands: {e}; "
    nfail = (len(rep['floor']) + sum(len(v) for v in rep['props'].values()) +
             sum(v[0] for v in rep['self'].values()) + sum(len(v) for v in rep['joints'].values()))
    pos, rot, ang, roll = bone_tracks(rig, f0, f1)
    jit, jbad = jitter(pos, rot)
    wr = wrist_rest(rig)
    jl = {}
    lim = {"Elbow": 150.0, "Knee": 145.0}
    jbad_lim = 0
    for k, v in ang.items():
        v = np.array(v)
        kind = k.replace("Left", "").replace("Right", "")
        if kind == "Wrist":
            dev = np.abs(v - wr["Left" if k.startswith("Left") else "Right"])
            jl[k] = round(float(dev.max()), 1); n = int((dev > 80).sum())
        else:
            jl[k] = round(float(v.max()), 1); n = int((v > lim[kind]).sum())
        jbad_lim += n
    roll = np.abs(np.array(roll))
    upright_frames = [i for i in range(len(roll))]
    roll_bad = 0 if clip in LYING else int((roll > 10).sum())
    # fix_floor / fix_hands rewrite the action (new datablock): keep only the final one under the clean name
    act = rig.animation_data.action
    for a_ in list(bpy.data.actions):
        if a_ != act and a_.name.split(".")[0] == f"friend_man__{clip}":
            bpy.data.actions.remove(a_)
    act.name = f"friend_man__{clip}"
    res.action = act
    # foot slide on the evaluated rig during every planted contact (cm)
    slide = {}
    cf = res.info.get('contacts', {})
    for s_ in ("Left", "Right"):
        fp = np.array(pos[s_ + "Foot"])
        worst = 0.0
        if s_ in cf:
            c = np.asarray(cf[s_])
            for (a_, b_) in mocap._intervals(c):
                seg = fp[a_:b_, :2]
                if len(seg) > 1:
                    worst = max(worst, float(np.linalg.norm(seg - seg.mean(0), axis=1).max()))
        slide[s_] = round(worst * 100, 2)
    act.use_fake_user = True
    out = dict(clip=clip, section=[round(s0, 2), round(s1, 2)], frames=f1 - f0 + 1,
               check_fail=nfail, floor=len(rep['floor']), props={k: len(v) for k, v in rep['props'].items()},
               self={k: v[0] for k, v in rep['self'].items()}, joints={k: len(v) for k, v in rep['joints'].items()},
               slide_cm=rep['slide_cm'], slide_eval_cm=slide, jitter_bad=jbad, jitter_worst=max((max(v[0], v[1]) for v in jit.values())),
               jitter_by_bone={k: v for k, v in jit.items() if v[2]}, angle_max=jl, angle_bad=jbad_lim,
               head_roll_max=round(float(roll.max()), 1), head_roll_bad=roll_bad, floor_lift_cm=round(lift * 100, 1),
               props_objs=[p.name for p in props], note=note, secs=round(time.time() - t0, 1))
    act["fm_result"] = json.dumps(out)
    # keep props for the library (renamed per clip), hidden
    for p in props:
        p.name = f"friend_man__{clip}__{p.name}"
        p["for_action"] = act.name
    return out, props


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]
    src, outp, rjson, clips = a[0], a[1], a[2], a[3].split(",")
    import addon_utils
    addon_utils.enable("bl_ext.user_default.mpfb", default_set=True)
    bpy.ops.wm.open_mainfile(filepath=src)
    rig = fm_tools.rig()
    if not os.environ.get("NOLIM"): limits.add(rig)
    # the hair curves and inactive outfits don't matter for the checks: hide curls for speed
    curls = bpy.data.objects.get("FriendMan.curls")
    if curls:
        curls.hide_viewport = True
    # speed: the checks evaluate the skinned meshes every frame - no viewport subdivision while checking
    subs = [m for o in bpy.data.objects for m in getattr(o, 'modifiers', []) if m.type == 'SUBSURF' and m.show_viewport]
    for m_ in subs:
        m_.show_viewport = False
    base = rig.location.copy()
    results = {}
    if os.path.exists(rjson):
        results = json.load(open(rjson))
    allprops = []
    for c in clips:
        try:
            r, props = process(rig, c, base)
        except Exception as e:
            import traceback; traceback.print_exc()
            r, props = dict(clip=c, error=repr(e)), []
        results[c] = r
        allprops += props
        for p in props:
            p.hide_viewport = True; p.hide_render = True
        json.dump(results, open(rjson, "w"), indent=1)
        print("CLIP", json.dumps(r)[:600], flush=True)
    rig.animation_data.action = None
    rig.location = base
    if curls:
        curls.hide_viewport = False
    for m_ in subs:
        m_.show_viewport = True
    bpy.ops.wm.save_as_mainfile(filepath=outp, compress=True)
    print("SAVED", outp)
