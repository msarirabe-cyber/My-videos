"""iq30 scene 2B "30 IQ" (13.40 s, 24 fps, hard cuts at 3.60 / 5.80 / 8.20).
usage: python scene2b.py -- OUT SHOT MODE F0 F1 [--check f,f,...]     SHOT 1|2|3|4, MODE raw|ps1
Frames are numbered on the scene-2B timeline (frame 1 = 0.00 s)."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, math, json, random
from build2b import *
from cast34 import load_role
import mocap
args = sys.argv[sys.argv.index('--') + 1:]; OUT, SHOT, MODE, F0, F1 = args[0], args[1], args[2], int(args[3]), int(args[4])
FPS = 24
def fr(t): return int(round(t * FPS)) + 1
def ss(u): u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)
def ease(u): u = max(0.0, min(1.0, u)); return 1 - (1 - u) ** 3
CUTS = [fr(0.0), fr(3.60), fr(5.80), fr(8.20), fr(13.40)]
S, E = CUTS[int(SHOT) - 1], CUTS[int(SHOT)] - 1
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.fps = FPS; sc.frame_start = S; sc.frame_end = E
dg = lambda: bpy.context.evaluated_depsgraph_get()
def down(x, y, z=30.0):
    bpy.context.view_layer.update()
    h = sc.ray_cast(dg(), Vector((x, y, z)), Vector((0, 0, -1))); return h[1].z if h[0] else 0.0
def bone(arm, c): return [b.name for b in arm.pose.bones if mocap.canonical(b.name) == c][0]
def wpos(arm, c, tail=False):
    pb = arm.pose.bones[bone(arm, c)]; return arm.matrix_world @ (pb.tail if tail else pb.head)
def seq(*items):
    def f():
        q = mocap.Sequence(fps=FPS)
        for it in items:
            n, a, b = it[:3]; kw = it[3] if len(it) > 3 else {}
            q.add(n, start=a, end=b, **kw)
        return q
    return f
def quat_continuous(arm):
    """flip quaternion keys so consecutive keys are on the same hemisphere (averaging q with -q breaks rotations)."""
    act = arm.animation_data.action; byb = {}
    for fc in act.fcurves:
        if fc.data_path.endswith('rotation_quaternion'): byb.setdefault(fc.data_path, {})[fc.array_index] = fc
    for dp, fcs in byb.items():
        if len(fcs) < 4: continue
        kps = [list(fcs[i].keyframe_points) for i in range(4)]
        n = min(len(k) for k in kps); prev = None
        for j in range(n):
            q = [kps[i][j].co[1] for i in range(4)]
            if prev is not None and sum(a * b for a, b in zip(q, prev)) < 0:
                for i in range(4):
                    k = kps[i][j]; k.co[1] = -k.co[1]; k.handle_left[1] = -k.handle_left[1]; k.handle_right[1] = -k.handle_right[1]
                q = [-x for x in q]
            prev = q
        for i in range(4): fcs[i].update()
def cast(role, seq_fn, start, at, fwd, floor_z, frames=None):
    arm, ms, ex = load_role(role)
    top = arm
    while top.parent is not None: top = top.parent
    lo_, hi_ = eval_bbox(ms); top.location.z += floor_z - lo_.z; bpy.context.view_layer.update()   # stand on the floor first
    res = apply_facing(arm, seq_fn, start, at, fwd, floor_z)
    upright(arm, frames or range(S, E + 1))
    quat_continuous(arm)                                        # q and -q are the same rotation: align signs before averaging
    smooth_action(arm, S, E, lambda f: 1.8)                     # owner: no shaking - gaussian over ~7 frames
    act = arm.animation_data.action; ARMB = [b.name for b in arm.pose.bones if any(k in mocap.canonical(b.name) for k in ('Arm', 'Hand', 'Shoulder'))]
    keep = [fc for fc in act.fcurves if not any(f'"{n}"' in fc.data_path for n in ARMB)]
    import numpy as np
    for fc in act.fcurves:      # arms: one more pass (removes the small kinks left by the arm-collision correction)
        if fc in keep or not fc.data_path.startswith('pose.bones'): continue
        kp = [k for k in fc.keyframe_points if S - 12 <= k.co[0] <= E + 12]
        if len(kp) < 5: continue
        xs = np.array([k.co[0] for k in kp]); ys = np.array([k.co[1] for k in kp]); out = ys.copy()
        for i, x in enumerate(xs):
            w = np.exp(-0.5 * ((xs - x) / 3.0) ** 2); out[i] = (w * ys).sum() / w.sum()
        for k, v in zip(kp, out): d_ = v - k.co[1]; k.co[1] = v; k.handle_left[1] += d_; k.handle_right[1] += d_
        fc.update()
    hipsb = [b.name for b in arm.pose.bones if mocap.canonical(b.name) == 'Hips'][0]
    for fc in arm.animation_data.action.fcurves:     # root path: one more smoothing pass (foot-planting leaves small kinks)
        if fc.data_path == f'pose.bones["{hipsb}"].location':
            kp = [k for k in fc.keyframe_points if S - 12 <= k.co[0] <= E + 12]
            if len(kp) < 5: continue
            xs = np.array([k.co[0] for k in kp]); ys = np.array([k.co[1] for k in kp]); out = ys.copy()
            for i, x in enumerate(xs):
                w = np.exp(-0.5 * ((xs - x) / 3.0) ** 2); out[i] = (w * ys).sum() / w.sum()
            for k, v in zip(kp, out): d_ = v - k.co[1]; k.co[1] = v; k.handle_left[1] += d_; k.handle_right[1] += d_
            fc.update()
    floor_lock(top, ms, floor_z, range(S, E + 1))
    RES[arm.name] = (res, floor_z)
    return arm, ms, ex, res
def floor_lock(top, ms, floor_z, frames):
    """lowest point of the body = the floor on every frame (no sinking during clip blends, no floating)."""
    import numpy as np
    from scipy.ndimage import gaussian_filter1d
    frames = list(frames); off = []
    for f in frames:
        sc.frame_set(f); lo_, hi_ = eval_bbox(ms); off.append(floor_z - lo_.z)
    raw = np.array(off); off = gaussian_filter1d(raw, 2.0, mode='nearest')
    for _ in range(80):     # smoothest curve that keeps the feet within -6 mm .. +9 mm of the floor (limit 10 mm)
        off = np.clip(gaussian_filter1d(off, 1.2, mode='nearest'), raw - 0.006, raw + 0.009)
    z0 = top.location.z
    for f, o in zip(frames, off):
        top.location.z = z0 + o; top.keyframe_insert('location', index=2, frame=f)
def snap_to_skin(obj, ms, frames, local_pt, radius):
    """move a held object each frame so its grip point sits on the hand's skin (gap 0-3 mm, never inside)."""
    from mathutils.bvhtree import BVHTree
    for f in frames:
        sc.frame_set(f); d = dg(); p = obj.matrix_world @ Vector(local_pt); best = None
        for o in ms:
            e = o.evaluated_get(d); t = BVHTree.FromObject(e, d); lp = o.matrix_world.inverted() @ p
            loc, nrm, idx, dist = t.find_nearest(lp)
            if loc is not None:
                w = o.matrix_world @ loc
                if best is None or (w - p).length < (best - p).length: best = w
        v = best - p; gap = v.length - radius - 0.001
        if gap > 0: obj.matrix_world = Matrix.Translation(v.normalized() * gap) @ obj.matrix_world
        bpy.context.view_layer.update(); p = obj.matrix_world @ Vector(local_pt); best2 = None
        for o in ms:
            e = o.evaluated_get(d); t = BVHTree.FromObject(e, d); loc, nrm, idx, dist = t.find_nearest(o.matrix_world.inverted() @ p)
            if loc is not None:
                w = o.matrix_world @ loc
                if best2 is None or (w - p).length < (best2 - p).length: best2 = w
        v = best2 - p; gap = v.length - radius - 0.0005
        if gap > 0: obj.matrix_world = Matrix.Translation(v.normalized() * gap) @ obj.matrix_world
        obj.keyframe_insert('location', frame=f)
        if obj.rotation_mode == 'QUATERNION': obj.keyframe_insert('rotation_quaternion', frame=f)
        else: obj.keyframe_insert('rotation_euler', frame=f)
def smooth_cam(sigma=2.5):
    import numpy as np
    for idb in (cam, cam.data):
        if not idb.animation_data or not idb.animation_data.action: continue
        for fc in idb.animation_data.action.fcurves:
            kp = list(fc.keyframe_points)
            if len(kp) < 5: continue
            xs = np.array([k.co[0] for k in kp]); ys = np.array([k.co[1] for k in kp]); out = ys.copy()
            for i, x in enumerate(xs):
                w = np.exp(-0.5 * ((xs - x) / sigma) ** 2); out[i] = (w * ys).sum() / w.sum()
            for k, v in zip(kp, out): k.co[1] = v; k.handle_left[1] = v; k.handle_right[1] = v
            fc.update()
def fist(arm, frames, side='R', deg=62):
    names = [b.name for b in arm.pose.bones if ('Fingers_' + side) in b.name and not b.name.endswith('_end')]
    for f in frames:
        for n in names:
            b_ = arm.pose.bones[n]; b_.rotation_mode = 'XYZ'; b_.rotation_euler = (math.radians(deg + (8 if 'Lower' in n else 0)), 0, 0); b_.keyframe_insert('rotation_euler', frame=f)
def ik(arm, side, frames, target_fn, pole_fn, infl=lambda f: 1.0):
    fa = bone(arm, side + 'ForeArm'); t = bpy.data.objects.new('IKT_' + arm.name, None); p = bpy.data.objects.new('IKP_' + arm.name, None)
    for o in (t, p): sc.collection.objects.link(o)
    c = arm.pose.bones[fa].constraints.new('IK'); c.target = t; c.pole_target = p; c.chain_count = 2; c.pole_angle = math.radians(-90)
    for f in frames:
        c.influence = 0.0; sc.frame_set(f)
        t.location = target_fn(f); p.location = pole_fn(f); c.influence = infl(f)
        t.keyframe_insert('location', frame=f); p.keyframe_insert('location', frame=f); c.keyframe_insert('influence', frame=f)
    return c
def surface_gap(meshes, point_fn, radius=0.0, side_bone=None, arm=None):
    """distance (m) from a contact point to the nearest skin of the given meshes (minus the held object's radius)."""
    from mathutils.bvhtree import BVHTree
    def fn(f):
        sc.frame_set(f); p = point_fn(f)
        if p is None: return None
        d = dg(); best = 9.0
        for o in meshes:
            e = o.evaluated_get(d); t = BVHTree.FromObject(e, d)
            lp = o.matrix_world.inverted() @ Vector(p); loc, nrm, idx, dist = t.find_nearest(lp)
            if loc is not None: best = min(best, ((o.matrix_world @ loc) - Vector(p)).length)
        return max(0.0, best - radius)
    return fn
cam = camera((0, 0, 0), (0, 1, 0), 30)
def put(f, loc, look, lens, roll=0.0):
    loc = Vector(loc); q = (Vector(look) - loc).to_track_quat('-Z', 'Y')
    if roll: q = q @ Matrix.Rotation(math.radians(roll), 3, 'Z').to_quaternion()
    cam.location = loc; cam.rotation_mode = 'QUATERNION'; cam.rotation_quaternion = q; cam.data.lens = lens
    cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_quaternion', frame=f); cam.data.keyframe_insert('lens', frame=f)
info = {}; props = []; chars = []; RES = {}; CONTACT = []   # CONTACT: (label, fn(f)->distance m or None)

def daylight(bath_R=None):
    world((0.62, 0.72, 0.9), 0.9); sun((48, 0, 160), 3.2, (1.0, 0.93, 0.82))
    if bath_R is not None:
        area(tuple(bath_R @ Vector((3.7, 3.7, 2.6))), (0, 0, 0), 1.6, 90, (1.0, 0.93, 0.85))
        area(tuple(bath_R @ Vector((3.7, 4.6, 1.9))), (0, 0, 0), 0.8, 25, (0.9, 0.95, 1.0))

# =====================================================================================
if SHOT == '1':
    city = build_city(); bath = bath_in_building(); facade_window_glass(city['set'], bath['win_box'])
    split_front_door(city['set']); R = bath['R']
    bfz = down(-0.88, -2.0, 6.5); gz = 0.035; print('BFZ', bfz)
    # ---- You: brushing, big grin, facing the open window (continuity with the end of scene 2) ----
    you, ym, _, _ = cast('you', seq(('drink_coffee', 1.0, 4.4, {'hold': 0.6})), S, (-0.88, -1.95), (0, -1, 0), bfz)
    chin_down(you, range(S, E + 1), 8)
    side, fwd, hip = body_axes(you, S + 10)
    HB = bone(you, 'Head')
    def mouth(f):
        hb = you.pose.bones[HB]; return you.matrix_world @ (hb.head + (hb.tail - hb.head) * 0.25) + fwd * 0.1 + Vector((0, 0, -0.035))
    ik(you, 'Right', range(S, E + 1), lambda f: mouth(f) + side * 0.16 + Vector((0, 0, -0.02)), lambda f: mouth(f) + side * 0.7 + Vector((0, 0, -0.15)) - fwd * 0.1)
    fist(you, range(S, E + 1))
    tb = make_toothbrush('TB'); tb.rotation_mode = 'QUATERNION'; props.append(tb)
    # the brush runs THROUGH his closed fist (handle inside the hand) and its head sits in his mouth, at the lips
    for f in range(S, E + 1):
        sc.frame_set(f); hp = wpos(you, 'RightHand'); ht = wpos(you, 'RightHand', True); grip = hp + (ht - hp) * 0.45
        m_ = mouth(f) - fwd * 0.075 + Vector((0, 0, 0.012))              # inside the lips, mouth corner level
        d_ = (m_ - grip).normalized(); up_ = Vector((0, 0, 1)); y_ = up_.cross(d_).normalized(); z_ = d_.cross(y_)
        R_ = Matrix((d_, y_, z_)).transposed().to_4x4()
        tb.matrix_world = Matrix.Translation(m_) @ R_ @ Matrix.Translation((-0.172, 0, 0))   # bristle head centre (x=0.172) at the mouth
        tb.keyframe_insert('location', frame=f); tb.keyframe_insert('rotation_quaternion', frame=f)
    sc.frame_set(S); print('BRUSH grip->mouth', round((mouth(S) - wpos(you, 'RightHand')).length, 3))
    faces.key(ym, S, 'big grin'); faces.key(ym, fr(1.4), 'blink'); faces.key(ym, fr(1.4) + 4, 'big grin')
    chars.append(('you', you, ym, [tb]))
    def brush_in_fist(f):
        sc.frame_set(f); hp = wpos(you, 'RightHand'); ht = wpos(you, 'RightHand', True); g = hp + (ht - hp) * 0.45
        a0 = tb.matrix_world @ Vector((0, 0, 0)); a1 = tb.matrix_world @ Vector((0.19, 0, 0)); d = (a1 - a0).normalized()
        return ((g - a0) - d * (g - a0).dot(d)).length    # how far the fist centre is from the handle axis (m)
    CONTACT.append(('toothbrush handle through his right fist (fist centre to handle axis; hand radius ~25 mm)', brush_in_fist))
    # ---- street gags (all running for the whole shot; seen from ~1.6 s) ----
    LPX, LPY = 2.6, -11.3
    lp, lpp = make_lamp_post('LAMPPOST', (LPX, LPY, gz), math.pi); props += lpp
    # 1) walks straight into the lamp post, bounces back
    T_HIT = 2.85
    w_arm, w_ms, _, _ = cast('driver_red', seq(('walk', 0.4, 0.4 + T_HIT), ('idle_still', 0.5, 2.5, {'blend': 0.3})), S, (-1.0, LPY), (1, 0, 0), gz)
    # his FACE meets the pole at T_HIT: forehead point = head bone + 11 cm forward + 6 cm up
    top_ = w_arm
    while top_.parent is not None: top_ = top_.parent
    sc.frame_set(fr(T_HIT)); ws, wf, _ = body_axes(w_arm, fr(T_HIT)); sc.frame_set(fr(T_HIT))
    fh = wpos(w_arm, 'Head') + wf * 0.11 + Vector((0, 0, 0.06))
    want = Vector((LPX - 0.065 - 0.004, LPY, fh.z))
    top_.location += Vector((want.x - fh.x, want.y - fh.y, 0)); bpy.context.view_layer.update()
    # then back him off so NO part of his body is ever inside the pole (whole-body clearance >= 3 mm, every frame)
    import numpy as np
    PROF = [(0.0, 0.11), (0.05, 0.11), (0.08, 0.095), (0.3, 0.09), (0.4, 0.075), (0.5, 0.07), (0.7, 0.065), (4.68, 0.06), (5.2, 0.05)]
    def pole_clear(ms_, f):
        sc.frame_set(f); d_ = dg(); mn = 9.0
        for o in ms_:
            e = o.evaluated_get(d_); me = e.to_mesh(); n = len(me.vertices)
            co = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
            M = np.array(o.matrix_world); P_ = co @ M[:3, :3].T + M[:3, 3]; e.to_mesh_clear()
            z = P_[:, 2] - gz; ok = (z > 0) & (z < 5.2)
            c = np.hypot(P_[ok, 0] - LPX, P_[ok, 1] - LPY) - np.interp(z[ok], [a for a, _ in PROF], [b for _, b in PROF])
            if len(c): mn = min(mn, float(c.min()))
        return mn
    for it in range(3):
        mc = min(pole_clear(w_ms, f) for f in range(S, E + 1, 2))
        if abs(mc - 0.003) < 0.002: break
        top_.location -= Vector((wf.x, wf.y, 0)).normalized() * (0.003 - mc) * 1.05; bpy.context.view_layer.update()
    print('LAMP min clearance', round(mc * 1000, 1), 'mm')
    for f in range(S, E + 1):
        sc.frame_set(f); lo_, hi_ = eval_bbox(w_ms)
        if f % 12 == 0 or f == fr(T_HIT): print('LAMPCHK', f, round(hi_.x, 3), 'pole', LPX - 0.075)
    chars.append(('lamp_walker', w_arm, w_ms, []))
    # 2) waters a parked car with a garden hose (standpipe tap at the edge of his building's yard)
    car_h = load_car('coupe66', 'CAR_HOSE', color=(0.75, 0.2, 0.15), loc=(-8.8, -15.55, 0.012), heading=math.radians(-90))
    tap_m = mat('tap_metal', (0.45, 0.45, 0.47), rough=0.35, spec=0.6)
    tap = stick('TAP', 0.022, tap_m); set_between(tap, (-10.6, -10.45, 0.0), (-10.6, -10.45, 0.62)); props.append(tap)
    h_arm, h_ms, _, _ = cast('walker_green', seq(('idle_still', 0.5, 0.5 + (E - S) / FPS + 0.2)), S, (-8.6, -13.75), (0, -1, 0), gz)
    hs, hf, hh = body_axes(h_arm, S)
    sh0 = wpos(h_arm, 'RightShoulder')
    noz = sh0 + hf * 0.42 + hs * 0.06 + Vector((0, 0, -0.25))
    ik(h_arm, 'Right', range(S, E + 1), lambda f: noz, lambda f: hh + hs * 0.6 + Vector((0, 0, 0.1)) - hf * 0.3)
    fist(h_arm, range(S, E + 1))
    sc.frame_set(S); hand = wpos(h_arm, 'RightHand'); handt = wpos(h_arm, 'RightHand', True); tip = hand + (handt - hand) * 0.55; print('HOSETIP', tip, noz, hf)
    hose, nz = make_hose('HOSE', [(-10.6, -10.47, 0.58), (-10.6, -10.6, 0.05), (-10.3, -11.6, 0.05), (-9.6, -12.8, 0.05), (-9.05, -13.75, 0.05), (-8.9, -14.05, 0.42),
                                   tuple(tip - hf * 0.14 + Vector((0, 0, -0.08))), tuple(tip - hf * 0.02)])
    props += [nz]; snap_to_skin(nz, h_ms, range(S, E + 1), (0, 0, 0.04), 0.016)
    wm = mat('water', (0.62, 0.78, 0.95), rough=0.05, spec=0.9, alpha=0.7)
    drops = []; rnd = random.Random(3); v0 = (hf + Vector((0, 0, 0.12))).normalized() * 3.4; P0 = tip + hf * 0.12
    for i in range(40):
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.018 + 0.008 * rnd.random()); d = obj_from_bm(bm, f'DROP{i}', wm); drops.append(d)
        ph = rnd.random() * 0.4
        for f in range(S, E + 1):
            t = ((f - S) / FPS + ph) % 0.4; p = P0 + v0 * t + Vector((0, 0, -4.905 * t * t)) + Vector((rnd.gauss(0, 0.01), rnd.gauss(0, 0.01), 0)) * (1 + 6 * t)
            d.location = p; d.keyframe_insert('location', frame=f)
    chars.append(('hose_man', h_arm, h_ms, [nz]))
    CONTACT.append(('hose nozzle in his right fist', surface_gap(h_ms, lambda f: nz.matrix_world @ Vector((0, 0, 0.04)), 0.016)))
    # 3) tries to walk a fire hydrant on a leash (leans back and pulls, it doesn't move)
    hyd, hp_ = make_hydrant('HYDRANT'); hyd.location = (-5.2, -11.6, gz); props += hp_
    d_arm, d_ms, _, _ = cast('walker_yellow', seq(('drag_heavy', 4.5, 4.5 + (E - S) / FPS + 0.2)), S, (-3.6, -11.6), (-1, 0, 0), gz)
    leash = stick('LEASH', 0.007, mat('leash_red', (0.7, 0.1, 0.1), rough=0.6))
    for f in range(S, E + 1):
        sc.frame_set(f); a = (wpos(d_arm, 'RightHand') + wpos(d_arm, 'LeftHand')) / 2
        rh = wpos(d_arm, 'RightHand'); rt = wpos(d_arm, 'RightHand', True); a = rh + (rt - rh) * 0.5
        set_between(leash, a, Vector((-5.2, -11.6, gz + 0.7)), f)
    fist(d_arm, range(S, E + 1), 'R'); fist(d_arm, range(S, E + 1), 'L')
    chars.append(('hydrant_man', d_arm, d_ms, [leash]))
    CONTACT.append(('leash end inside his closed right fist (gap = depth inside the fist, must be > 0)', surface_gap(d_ms, lambda f: (sc.frame_set(f), leash.matrix_world.translation)[1], 0.0)))
    # traffic (far lane only - the near lane has the parked car)
    cars = [load_car('wagon', 'CAR_T1', color=(0.2, 0.35, 0.7), heading=math.radians(90)), load_car('coupe2', 'CAR_T2', color=(0.85, 0.8, 0.3), heading=math.radians(90))]
    for f in range(S, E + 1):
        t = (f - S) / FPS
        cars[0].location = (14.0 - 8.0 * t, -20.4, 0.012); cars[1].location = (34.0 - 8.0 * t, -20.4, 0.012)
        for c in cars: c.keyframe_insert('location', frame=f)
    # ---- camera: face -> back out through the window -> crane up to the street (pull-back / crane up) ----
    sc.frame_set(S); H0 = wpos(you, 'Head') + Vector((0, 0, 0.06)); print('H0', H0, you.location)
    win_c = Vector(((bath['win_box'][0][0] + bath['win_box'][0][1]) / 2, bath['win_box'][1][0] - 0.4, H0.z + 0.06))
    P = [H0 + Vector((0.04, -0.62, -0.02)), Vector((win_c.x, -2.62, 5.88)), Vector((win_c.x, -4.6, 6.1)), Vector((-2.6, -15.0, 6.8)), Vector((-3.4, -22.6, 5.3))]
    T = [0.0, 0.55, 0.95, 2.1, 3.6]
    street = Vector((-3.4, -12.9, 0.5))
    for f in range(S, E + 1):
        t = (f - S) / FPS
        k = max(i for i in range(len(T) - 1) if T[i] <= t) if t < T[-1] else len(T) - 2
        u = (t - T[k]) / (T[k + 1] - T[k])
        u = ss(u) if k == 0 else (u if k in (1, 2) else ss(u) * 0.5 + u * 0.5 if k == 3 else ease(u) * 0.5 + u * 0.5)
        loc = P[k].lerp(P[k + 1], u)
        w = ss((t - 0.95) / 1.25)
        look = (H0 + Vector((0, 0, -0.02))).lerp(street, w)
        put(f, loc, look, 30 - 8 * ss((t - 0.9) / 1.5))
    daylight(R)
    ps1_sets = city; extra_ps1 = props + [hose] + drops + [car_h] + cars

# =====================================================================================
elif SHOT == '2':
    # owner 2026-12-02: HARD CUT to the 1980s TV in the living room; the screen shows the WORLD IQ graph crashing to 30
    root, setm = load_set('apt')
    for o in setm:
        if o.name == 'Material3.008': o.hide_render = True; o.hide_viewport = True     # the modern flat TV -> replaced by the retro TV
    tv_objs = build._new_objs(lambda: bpy.ops.wm.usd_import(filepath=A + '/props/retro_tv/Retro_TV.usdz', import_textures_mode='IMPORT_PACK'))
    tvm = [o for o in tv_objs if o.type == 'MESH']
    tvr = build._root(tv_objs, 'TV', 0.0028); tvr.rotation_euler.z = math.pi; bpy.context.view_layer.update()
    lo_, hi_ = bbox(tvm); tvr.location += Vector((-2.64 - (lo_.x + hi_.x) / 2, -0.3 - (lo_.y + hi_.y) / 2, 0.625 - lo_.z)); bpy.context.view_layer.update()
    lo_, hi_ = bbox(tvm); print('TV', lo_, hi_)
    for o in tvm:     # no brand text on screen (owner rule): remove the logo letters and its plate
        if o.name.startswith(('Text_brand', 'Cylinder_017_brand_border')): o.hide_render = True; o.hide_viewport = True
    # body: blue plastic -> brown (as in the owner's reference)
    for o in tvm:
        for sl in o.material_slots:
            m = sl.material
            if m and m.name.startswith('tv_base') and m.node_tree and not any(n.name == 'TO_BROWN' for n in m.node_tree.nodes):
                nt = m.node_tree; bsdf = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]; inp = bsdf.inputs['Base Color']
                bw = nt.nodes.new('ShaderNodeRGBToBW'); bw.name = 'TO_BROWN'
                mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1.0
                mx.inputs[7].default_value = (0.62, 0.34, 0.16, 1)
                if inp.is_linked: nt.links.new(inp.links[0].from_socket, bw.inputs[0])
                nt.links.new(bw.outputs[0], mx.inputs[6]); nt.links.new(mx.outputs[2], inp)
    # the screen: emission image sequence of the graph (iq30_video/tv_graph/graph_####.png)
    scr = [o for o in tvm if o.name.startswith('Cube_001_screen')][0]
    gdir = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tv_graph')
    img = bpy.data.images.load(os.path.join(gdir, f'graph_{S:04d}.png')); img.source = 'SEQUENCE'
    sm = bpy.data.materials.new('TV_SCREEN'); sm.use_nodes = True; nt = sm.node_tree; nt.nodes.clear()
    ti = nt.nodes.new('ShaderNodeTexImage'); ti.image = img; ti.interpolation = 'Closest'
    ti.image_user.frame_duration = E - S + 1; ti.image_user.frame_start = S; ti.image_user.frame_offset = S - 1; ti.image_user.use_auto_refresh = True
    import numpy as np
    # planar UV facing the viewer: s = left->right (+y), t = bottom->top, image aspect kept (dark CRT edge beyond)
    bpy.context.view_layer.update(); Mw = scr.matrix_world; vs = [Mw @ v.co for v in scr.data.vertices]
    y0, y1 = min(v.y for v in vs), max(v.y for v in vs); z0, z1 = min(v.z for v in vs), max(v.z for v in vs)
    # the part of the screen a viewer can see through the bezel opening (ray tests from the front)
    hit = []
    for yy in np.linspace(y0, y1, 60):
        for zz in np.linspace(z0, z1, 50):
            h = sc.ray_cast(dg(), Vector((max(v.x for v in vs) + 0.4, yy, zz)), Vector((-1, 0, 0)))
            if h[0] and h[4] == scr: hit.append((yy, zz))
    y0, y1 = min(p[0] for p in hit), max(p[0] for p in hit); z0, z1 = min(p[1] for p in hit), max(p[1] for p in hit)
    print('VISIBLE SCREEN', y0, y1, z0, z1)
    ih = min((y1 - y0) * 606 / 822, (z1 - z0)) * 0.94; iw = ih * 822 / 606; yc = (y0 + y1) / 2; zc = (z0 + z1) / 2
    pl = scr.data.uv_layers.new(name='graph_uv')
    for poly in scr.data.polygons:
        for li, vi in zip(poly.loop_indices, poly.vertices):
            w = Mw @ scr.data.vertices[vi].co; pl.data[li].uv = ((w.y - yc) / iw + 0.5, (w.z - zc) / ih + 0.5)
    ti.extension = 'EXTEND'
    uvm = nt.nodes.new('ShaderNodeUVMap'); uvm.uv_map = 'graph_uv'
    mp = nt.nodes.new('ShaderNodeMapping')
    nt.links.new(uvm.outputs[0], mp.inputs[0]); nt.links.new(mp.outputs[0], ti.inputs[0])
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Strength'].default_value = 1.25
    gl = nt.nodes.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = 0.15
    ad = nt.nodes.new('ShaderNodeAddShader'); out = nt.nodes.new('ShaderNodeOutputMaterial')
    gl.inputs['Color'].default_value = (0.04, 0.04, 0.04, 1)
    nt.links.new(ti.outputs[0], em.inputs[0]); nt.links.new(em.outputs[0], out.inputs[0])
    scr.material_slots[0].material = sm
    info['screen_uv'] = [tuple(scr.data.uv_layers[0].data[i].uv) for i in range(0, len(scr.data.uv_layers[0].data), max(1, len(scr.data.uv_layers[0].data) // 8))]
    # screen centre in world
    sc.frame_set(S); bpy.context.view_layer.update(); slo, shi = bbox([scr]); SCR = Vector(((slo.x + shi.x) / 2, yc, zc)); FRONT = shi.x
    print('SCREEN', slo, shi)
    T_FILL = 4.6
    for f in range(S, E + 1):   # slow push-in from the room toward the screen; the graph fills most of the frame by ~4.6 s, still creeping
        t = (f - S) / FPS + 3.60
        u = ease(min(1.0, (t - 3.60) / (T_FILL - 3.60))) * 0.85 + 0.15 * (t - 3.60) / (5.80 - 3.60)
        loc = Vector((FRONT + 2.6, SCR.y - 0.25, SCR.z + 0.35)).lerp(Vector((FRONT + 0.5, SCR.y - 0.02, SCR.z + 0.02)), u)
        put(f, loc, SCR + Vector((0, 0, 0.0)), 30)
    world((0.6, 0.7, 0.85), 0.3)
    area((-0.4, -2.45, 1.4), (90, 0, 0), 3.5, 500, (1.0, 0.9, 0.78))
    area((-0.8, -0.6, 2.05), (0, 0, 0), 2.0, 180, (1.0, 0.95, 0.9))
    ps1_sets = None; extra_ps1 = tvm; bath = dict(set=setm)

# =====================================================================================
elif SHOT == '3':
    city = build_city(); bath = bath_in_building(); facade_window_glass(city['set'], bath['win_box']); R = bath['R']; Rl = lambda p: R @ Vector(p)
    # open the bathroom door (leaf + its handles) 95 deg into the room, hinge on the y=3.09 jamb
    Ri = R.inverted()
    def lbox(o):
        pts = [Ri @ (o.matrix_world @ Vector(c)) for c in o.bound_box]
        return Vector([min(p[i] for p in pts) for i in range(3)]), Vector([max(p[i] for p in pts) for i in range(3)])
    leaf = []; shell = None
    for o in bath['set']:
        l_, h_ = lbox(o)
        if 4.80 < l_.x < 4.82 and 4.80 < h_.x < 4.85 and abs(l_.y - 3.09) < 0.02 and abs(h_.y - 3.98) < 0.02 and h_.z > 2.2: leaf.append(o)
        if o.material_slots and o.material_slots[0].material and o.material_slots[0].material.name.startswith('Gray8') and (shell is None or (h_ - l_).length > (lbox(shell)[1] - lbox(shell)[0]).length): shell = o
    print('LEAF', [o.name for o in leaf], 'SHELL', shell.name if shell else None)
    hinge = bpy.data.objects.new('BATH_HINGE', None); sc.collection.objects.link(hinge); hinge.location = Rl((4.825, 3.09, 0.0)); hinge.rotation_euler.z = math.radians(BATH_ROT)
    bpy.context.view_layer.update()
    for o in leaf:
        mw = o.matrix_world.copy(); o.parent = hinge; o.matrix_parent_inverse = hinge.matrix_world.inverted(); o.matrix_world = mw
    hinge.rotation_euler.z = math.radians(BATH_ROT - 100)   # swung out into the hallway
    # the hallway behind the door: a wall + floor in the bathroom's own grey wall material
    gm = shell.material_slots[0].material
    for nm, sz, loc in (('HALL_WALL', (0.05, 3.0, 2.9), (6.3, 3.5, 1.45)), ('HALL_FLOOR', (1.6, 3.0, 0.02), (5.6, 3.5, -0.01)), ('HALL_SIDE', (1.6, 0.05, 2.9), (5.6, 2.2, 1.45))):
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=sz, verts=bm.verts)
        o = obj_from_bm(bm, nm, gm); o.matrix_world = R @ Matrix.Translation(loc)
    bfz = down(-0.88, -2.0, 6.5)
    T_BONK = 6.62
    st = Rl((3.05, 2.93, 0))
    you, ym, _, _ = cast('you', seq(('walk', 0.4, 0.4 + (T_BONK - 5.80)), ('idle_still', 0.6, 2.5, {'blend': 0.3})), S, (st.x, st.y), tuple(R.to_3x3() @ Vector((1, 0, 0))), bfz)
    # his FACE (head-weighted skin, nose included) stops ON the door-frame face (local x = 4.79), 2 mm off, never inside
    import numpy as np
    top_ = you
    while top_.parent is not None: top_ = top_.parent
    big = max(ym, key=lambda o: len(o.data.vertices))
    hg = {g.index for g in big.vertex_groups if g.name.startswith('Head') or g.name.endswith('Head')}
    hidx = [v.index for v in big.data.vertices if any(g.group in hg and g.weight > 0.3 for g in v.groups)]
    fwdw = R.to_3x3() @ Vector((1, 0, 0)); Ri = R.inverted()
    def face_front(f):
        sc.frame_set(f); d = dg(); e = big.evaluated_get(d); me = e.to_mesh()
        xs = [(Ri @ (big.matrix_world @ me.vertices[i].co)).x for i in hidx]; e.to_mesh_clear(); return max(xs)
    worst = max(face_front(f) for f in range(fr(T_BONK) - 2, E + 1))
    shift = (4.79 - 0.002) - worst
    top_.location += fwdw * shift; bpy.context.view_layer.update(); print('BONK shift', shift, 'head verts', len(hidx))
    # head recoil on impact (allowed on top of mocap: head nod): snaps back ~12 deg in 3 frames, settles over 10
    FB = fr(T_BONK)
    for f in range(FB - 1, FB + 12):
        k = f - FB; a = 0.0 if k < 0 else (k / 2.0 if k < 2 else max(0.0, 1.0 - (k - 2) / 8.0) ** 2)
        chin_down(you, [f], -7.0 * a)
    level_head(you, range(FB + 6, E + 1), weight=lambda f: ss((f - (FB + 6)) / 8.0) * 0.85)    # back to a level head ~0.4 s after the recoil
    faces.key(ym, S, 'smile'); faces.key(ym, fr(T_BONK), 'shocked'); faces.key(ym, fr(T_BONK) + 9, 'blink'); faces.key(ym, fr(T_BONK) + 13, 'big grin')
    chars.append(('you', you, ym, []))
    # camera: just inside the bathroom door (ahead of him, his right), turning with him - his face meets the frame
    # meets the edge of the door frame on "wonder"
    for f in range(S, E + 1):
        sc.frame_set(f); hl = R.inverted() @ wpos(you, 'Head')
        cl = Vector((4.88, 3.62 - 0.1 * ss((f - S) / (E - S)), 1.6)); look = Vector((hl.x - 0.05, hl.y, hl.z - 0.04))
        put(f, R @ cl, R @ look, 22)
    area(tuple(R @ Vector((5.4, 3.5, 2.5))), (0, 0, 0), 1.0, 8, (1.0, 0.95, 0.9))
    daylight(R)
    ps1_sets = city; extra_ps1 = []

# =====================================================================================
elif SHOT == '4':
    city = build_city(); split = split_front_door(city['set']); gz = 0.035
    hingeL = [h for h, o in split if h.name.endswith('L')][0]; hingeR = [h for h, o in split if h.name.endswith('R')][0]
    # props left from shot 1 (same street, a little later)
    lp, lpp = make_lamp_post('LAMPPOST', (2.6, -11.3, gz), math.pi); props += lpp
    hyd, hp_ = make_hydrant('HYDRANT'); hyd.location = (-5.2, -11.6, gz); props += hp_
    car_h = load_car('coupe66', 'CAR_HOSE', color=(0.75, 0.2, 0.15), loc=(-8.8, -15.55, 0.012), heading=math.radians(-90))
    T_DOOR0, T_DOOR1 = 8.40, 9.45
    # he stands right at the double door (palms reach it), pushes both leaves open, the doors swing on outward
    you, ym, _, _ = cast('you', seq(('idle_standing', 0.5, 0.5 + (11.75 - 8.20)), ('shrug', 0.6, 2.6, {'blend': 0.4})), S, (-0.88, -2.3), (0, -1, 0), 0.03)
    side, fwd, hip = body_axes(you, S)
    # owner rule (UPDATES 2026-11-29 #1): no clean mocap for pushing a door open -> simplified: the double door already
    # stands open when we cut in; he waits on the threshold looking out at the street, shrugs on "weird".
    hingeL.rotation_euler.z = math.radians(-80); hingeR.rotation_euler.z = math.radians(80)
    props += [o for h_, o in split]
    faces.key(ym, S, 'smile'); faces.key(ym, fr(10.9 - 8.2) + S - 1, 'blink'); faces.key(ym, fr(10.9 - 8.2) + S + 3, 'smile')
    faces.key(ym, fr(11.70 - 8.2) + S - 1, 'sad'); faces.key(ym, fr(12.9 - 8.2) + S - 1, 'blink'); faces.key(ym, fr(12.9 - 8.2) + S + 3, 'sad')
    chars.append(('you', you, ym, []))
    # the car driving along the sidewalk (left -> right), the man wearing a traffic cone as a hat (right -> left)
    scar = load_car('wagon', 'CAR_SIDEWALK', color=(0.25, 0.55, 0.3), heading=math.radians(-90))
    for f in range(S, E + 1):
        t = (f - S) / FPS + 8.20
        scar.location = (-16.0 + 6.0 * (t - 8.2), -12.75, 0.035); scar.keyframe_insert('location', frame=f)
    sc.frame_set(S); cl_, ch_ = eval_bbox([scar]); print('SIDEWALK CAR y', round(cl_.y, 2), round(ch_.y, 2), 'kerb -14.5, hydrant edge -11.44')
    c_arm, c_ms, _, _ = cast('driver_blue', seq(('walk', 0.3, 0.3 + (E - S) / FPS + 0.1)), S, (2.0, -10.85), (-1, 0, 0), gz)
    cone, cparts = make_cone('CONE_HAT', 0.46); props += cparts
    HB_ = bone(c_arm, 'Head')
    cone.parent = c_arm; cone.parent_type = 'BONE'; cone.parent_bone = HB_
    sc.frame_set(S); hc = wpos(c_arm, 'Head'); ht_ = wpos(c_arm, 'Head', True)
    cone.matrix_world = Matrix.Translation((hc.x, hc.y, ht_.z)); fit_cone_on_head(cone, c_ms, 0.46, S)
    mw = cone.matrix_world.copy(); cone.matrix_world = mw
    chars.append(('cone_man', c_arm, c_ms, cparts))
    # his eyes follow the street gags (eyes lead: head turns, clamped to 45 deg), then on "weird" a slow unsure look back over his shoulder
    sc.frame_set(S); H4c = wpos(you, 'Head').copy()
    def look_tgt(f):
        t = (f - S) / FPS + 8.20
        sc.frame_set(f); cm = wpos(c_arm, 'Head'); car = scar.location + Vector((0, 0, 1.0))
        g = car if 9.3 < t < 10.6 else cm
        cam_pt = H4c + Vector((-3.0, -1.2, 0.0))     # his right-front: the face turns toward the camera (behind his right shoulder)
        return g.lerp(cam_pt, ss((t - 11.40) / 0.5))
    # (a head-turn layer here broke during the shrug's last frames -> removed; the unsure beat is the real mocap shrug on "weird")
    sc.frame_set(S); H4 = wpos(you, 'Head').copy()
    # camera: over his right shoulder, a slow push toward the street that keeps creeping to the last frame
    for f in range(S, E + 1):
        sc.frame_set(f); h = H4; u = (f - S) / (E - S); e = ease(u) * 0.6 + u * 0.4
        loc = Vector((-1.45, h.y + 1.3, h.z + 0.14)).lerp(Vector((-1.8, h.y + 1.0, h.z + 0.06)), e)
        look = Vector((0.2, -12.5, 0.9)).lerp(Vector((-0.35, -6.5, 1.3)), e)
        put(f, loc, look, 20 + 4 * e)
    daylight()
    area((-0.9, -0.6, 2.7), (0, 0, 0), 2.0, 60, (1.0, 0.93, 0.85))
    ps1_sets = city; extra_ps1 = props + [car_h, scar]

smooth_cam(2.5 if SHOT != '1' else 3.0)
sc.frame_set(S)
json.dump(info, open(f'{OUT}/info_{SHOT}.json', 'w'))
if '--qa' in sys.argv:
    import numpy as np
    from scipy.ndimage import gaussian_filter1d
    rep = {'shot': SHOT, 'frames': [S, E], 'chars': {}, 'camera': {}, 'contacts': {}}
    frames = list(range(S, E + 1))
    obst = [o for o in props if o.type == 'MESH' and o.name not in ('TB',)]
    for label, arm, ms, attached in chars:
        r = {}
        sc.frame_set(S); lo_, hi_ = eval_bbox(ms); r['height_m'] = round(hi_.z - lo_.z, 3)
        res, fz = RES[arm.name]
        # jitter: residual of every bone's world position vs a 2-frame gaussian smooth (mm), rotation residual (deg)
        bones = [b.name for b in arm.pose.bones]
        P = np.zeros((len(frames), len(bones), 3)); Q = np.zeros((len(frames), len(bones), 3))
        for i, f in enumerate(frames):
            sc.frame_set(f)
            for j, n in enumerate(bones):
                m = arm.matrix_world @ arm.pose.bones[n].matrix; P[i, j] = m.translation; Q[i, j] = m.to_3x3().col[1]
        from scipy.signal import savgol_filter
        res_p = np.linalg.norm(P - savgol_filter(P, 7, 3, axis=0, mode='interp'), axis=2) * 1000          # shake = deviation from a smooth 7-frame cubic, mm
        Qs = savgol_filter(Q, 7, 3, axis=0, mode='interp')
        res_r = np.degrees(np.arccos(np.clip((Q * Qs).sum(2) / (np.linalg.norm(Q, axis=2) * np.linalg.norm(Qs, axis=2) + 1e-9), -1, 1)))
        key = [j for j, n in enumerate(bones) if any(k in mocap.canonical(n) for k in ('Head', 'Neck', 'Spine', 'Shoulder', 'Hand', 'Arm'))]
        r['jitter_pos_mm_max'] = round(float(res_p[:, key].max()), 2); r['jitter_rot_deg_max'] = round(float(res_r[:, key].max()), 2)
        kk = np.array(key); wb = res_p[:, kk].max(0); r['jitter_worst_bones'] = [(bones[kk[j]], round(float(wb[j]), 1)) for j in np.argsort(-wb)[:4]]
        r['jitter_hist'] = [int(x) for x in np.histogram(res_p[:, kk].max(1), bins=[0, 1, 2, 3, 4, 6, 10, 100])[0]]
        r['jitter_frames'] = int(((res_p[:, key] > 2.0) | (res_r[:, key] > 2.0)).any(1).sum())
        # mocap.check: joints, self-intersection, floor penetration, props, slide
        ck = mocap.check(arm, res, obstacles=obst, every=1, verbose=False)
        r['joint_limit_frames'] = {k: len(v) for k, v in ck['joints'].items()}
        r['self_intersection'] = {k: v[0] for k, v in ck['self'].items()}
        r['floor_penetration_frames'] = len(ck['floor'])
        r['inside_props'] = {k: len(v) for k, v in ck['props'].items()}
        r['foot_slide_cm'] = ck['slide_cm']
        # feet floating: lowest vertex above the floor by > 1 cm on frames where a foot should be planted (standing clips)
        fl = []
        for f in frames:
            sc.frame_set(f); lo_, hi_ = eval_bbox(ms); fl.append(lo_.z - fz)
        r['lowest_point_above_floor_cm'] = [round(min(fl) * 100, 1), round(max(fl) * 100, 1)]
        rep['chars'][label] = r
    # exact clearance to the lamp post (pole = surface of revolution, radius by height), cm; negative = inside
    lpo = bpy.data.objects.get('LAMPPOST')
    if lpo is not None:
        prof = [(0.0, 0.11), (0.05, 0.11), (0.08, 0.095), (0.3, 0.09), (0.4, 0.075), (0.5, 0.07), (0.7, 0.065), (5.2 * 0.9, 0.06), (5.2, 0.05)]
        def rad(z): 
            zs = [a for a, _ in prof]; rs = [b for _, b in prof]; return float(np.interp(z, zs, rs))
        ax = lpo.matrix_world.translation
        for label, arm, ms, attached in chars:
            mn = 9.0; mf = None
            for f in frames:
                sc.frame_set(f); d_ = dg()
                for o in ms:
                    e = o.evaluated_get(d_); me = e.to_mesh(); n = len(me.vertices)
                    co = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
                    M = np.array(o.matrix_world); P_ = co @ M[:3, :3].T + M[:3, 3]; e.to_mesh_clear()
                    z = P_[:, 2] - ax.z; dxy = np.hypot(P_[:, 0] - ax.x, P_[:, 1] - ax.y); r = np.interp(z, [a for a, _ in prof], [b for _, b in prof])
                    ok = (z > 0) & (z < 5.2); c = (dxy - r)[ok]
                    if len(c) and c.min() < mn: mn = float(c.min()); mf = (f, o.name, [round(float(x), 2) for x in P_[ok][int(np.argmin(c))]])
            rep['chars'][label]['lamppost_clearance_cm'] = (round(mn * 100, 1), mf)
    # exact mesh test: do the left-leg faces overlap the right-leg faces? (the capsule test above is only an approximation)
    from mathutils.bvhtree import BVHTree
    for label, arm, ms, attached in chars:
        big = max(ms, key=lambda o: len(o.data.vertices))
        def side_of(gname):
            g = gname.lower()
            if not any(k in g for k in ('leg', 'thigh', 'shin', 'foot', 'toe', 'knee', 'upleg', 'calf')): return None
            if g.endswith('_l') or 'left' in g or '.l' in g: return 'L'
            if g.endswith('_r') or 'right' in g or '.r' in g: return 'R'
            return None
        gs = {g.index: side_of(g.name) for g in big.vertex_groups}
        vside = {}
        for v in big.data.vertices:
            best = max(v.groups, key=lambda g: g.weight, default=None)
            if best is not None and best.weight > 0.5 and gs.get(best.group): vside[v.index] = gs[best.group]
        polysL = [p.index for p in big.data.polygons if all(vside.get(i) == 'L' for i in p.vertices)]
        polysR = [p.index for p in big.data.polygons if all(vside.get(i) == 'R' for i in p.vertices)]
        hits = []
        for f in frames:
            sc.frame_set(f); d_ = dg(); e = big.evaluated_get(d_); me = e.to_mesh()
            V = [big.matrix_world @ v.co for v in me.vertices]
            tl = BVHTree.FromPolygons(V, [tuple(me.polygons[i].vertices) for i in polysL]) if polysL else None
            tr = BVHTree.FromPolygons(V, [tuple(me.polygons[i].vertices) for i in polysR]) if polysR else None
            e.to_mesh_clear()
            if tl and tr and tl.overlap(tr): hits.append(f)
        rep['chars'][label]['mesh_leg_overlap_frames'] = [len(polysL), len(polysR), len(hits), hits[:10]]
    # body-to-body clearance (characters' meshes, m)
    cl = 9.9
    for i in range(len(chars)):
        for j in range(i + 1, len(chars)):
            for f in frames[::4]:
                sc.frame_set(f); a0, a1 = eval_bbox(chars[i][2]); b0, b1 = eval_bbox(chars[j][2])
                d = max(max(a0.x - b1.x, b0.x - a1.x), max(a0.y - b1.y, b0.y - a1.y), 0); cl = min(cl, d)
    rep['min_bbox_gap_between_characters_m'] = round(cl, 3)
    for label, fn in CONTACT:
        ds = [fn(f) for f in frames]; ds = [d for d in ds if d is not None]
        rep['contacts'][label] = {'frames': len(ds), 'max_gap_mm': round(max(ds) * 1000, 1) if ds else None, 'min_gap_mm': round(min(ds) * 1000, 1) if ds else None}
    # camera jitter
    C = []
    for f in frames: sc.frame_set(f); C.append(np.array(cam.matrix_world.translation))
    from scipy.signal import savgol_filter
    C = np.array(C); rep['camera']['jitter_mm_max'] = round(float(np.linalg.norm(C - savgol_filter(C, 7, 3, axis=0, mode='interp'), axis=1).max() * 1000), 2) if len(C) > 7 else 0
    rep['camera']['still_frames'] = int((np.linalg.norm(np.diff(C, axis=0), axis=1) < 1e-4).sum())
    json.dump(rep, open(f'{OUT}/qa_{SHOT}.json', 'w'), indent=1); print(json.dumps(rep, indent=1))
    os._exit(0)
if '--check' in sys.argv:
    fs = [int(x) for x in sys.argv[sys.argv.index('--check') + 1].split(',')]
    if '--ps1' in sys.argv:
        if ps1_sets: city_ps1(ps1_sets)
        if SHOT in ('1', '2', '3'): ps1.textures(bath['set'], 128)   # no decimation/wobble indoors: they shred the plants
    if '--cam' in sys.argv:
        v = [float(x) for x in sys.argv[sys.argv.index('--cam') + 1].split(',')]
        cam.animation_data_clear(); cam.data.animation_data_clear(); put(1, v[:3], v[3:6], v[6] if len(v) > 6 else 35)
    for f in fs:
        sc.frame_set(f); render(f'{OUT}/chk{SHOT}_{f:03d}.png', 480, 270, 8)
    os._exit(0)
if MODE == 'ps1':
    if ps1_sets: city_ps1(ps1_sets)
    if SHOT in ('1', '2', '3'): ps1.textures(bath['set'], 128)   # no decimation/wobble indoors: they shred the plants
    ps1.textures([o for o in extra_ps1 if o.name != 'Cube_001_screen_0'], 32 if SHOT != '2' else 128)
for f in range(max(F0, S), min(F1, E) + 1):
    if os.path.exists(f'{OUT}/ps1_{f:04d}.png') or os.path.exists(f'{OUT}/raw_{f:04d}.png'): continue
    sc.frame_set(f)
    if MODE == 'raw': render(f'{OUT}/raw_{f:04d}.png', 960, 540, 16)
    else:
        render(f'{OUT}/lo_{f:04d}.png', 480, 270, int(os.environ.get('SAMPLES', 2))); ps1.post(f'{OUT}/lo_{f:04d}.png', f'{OUT}/ps1_{f:04d}.png', (960, 540))
os._exit(0)
