"""Segment C - kitchen island, beats 5-6 (global frames 195-291):
  195-240 "and leave it in rice for two days": camera rises off the laptop screen and glides to the island, then a
          slow lateral slide. Both hands tip the rice bag over the bowl, rice pours in (bowl fills), the bag goes back
          on the counter; the left hand picks the phone off the counter and drops it into the rice (it stands in it).
  241-291 "but he wanted his phone fixed today": slow push-in on his face (longer lens). The left hand pulls the phone
          straight back out and holds it at the chest looking at it (look_at_device); the right hand rests on the
          counter and the index finger taps impatiently; impatient frown, blinks.
Mocap (ACTIONS.md, beat 5 simplified - place_object is a floor-level bend, it would put his head through the island):
  two_hand_work 1.6-2.87 s -> look_at_device 0.7-3.0 s (blend 0.4). Contact IK (motion.reach) only puts the wrists on
  the bag / phone / counter; fingers via grip.autogrip; index taps = finger rotation keys only.
He stands at hips (3.62, 1.27) facing -Y: 13 cm closer than the first HANDOFF (at 1.40 the arms cannot reach
the bowl) and 29 cm to +X (the island sink is at x 2.63-3.34). Bowl (3.49, 0.78), bag ends at (3.81, 0.84).
    python segC.py [--save out.blend]"""
from common import *
import cast, grip, motion, oven as ovm, world_bits as wb
import json as _json

F0, F1 = 195, 291
DX = 0.29                          # work spot right of the island sink (sink x 2.63-3.34)
HIPS = (3.33 + DX, 1.27)
TOP = wb.ISLAND_TOP
BOWL = Vector((3.20 + DX, 0.78, TOP))
BAG_END = Vector((3.52 + DX, 0.84, TOP))
PHONE_CTR = Vector((3.50 + DX, 0.975, TOP + 0.003))      # phone lying on the counter near the edge, screen up
# beat frames
POUR_A, POUR_B = 203, 215          # rice stream
BAG_DOWN = 224                     # bag back on the counter
PICK = 229                         # left hand closes on the phone on the counter
REL = 237                          # left hand lets go above the bowl
LAND = 241                         # phone lands in the rice
GRAB = 247                         # left hand takes it back out
TAP0, TAP1 = 254, 282              # index taps on the counter


def bag_matrix(f):
    """bag (origin = bottom centre) world matrix per frame: held up, tipped over the bowl, poured, set down"""
    th_pour = -105.0
    up = Vector((3.42 + DX, 0.86, 0.97))                                   # held, upright, 12 cm over the counter
    mouth_at = Vector((BOWL.x + 0.035, BOWL.y + 0.02, 1.04))
    def pose(th, mouth=None, base=None):
        R = Matrix.Rotation(math.radians(th), 4, 'Y')
        if mouth is not None:
            d = R.to_3x3() @ Vector((0, 0, 0.215))
            base = mouth - d
        M = R.copy(); M.translation = base
        return M
    if f <= 197:
        return pose(0, base=up)
    if f <= POUR_A:
        u = ease_out((f - 197) / (POUR_A - 197))
        th = th_pour * u
        a = pose(0, base=up); b = pose(th_pour, mouth=mouth_at)
        return pose(th, base=a.translation.lerp(b.translation, u))
    if f <= POUR_B:
        u = (f - POUR_A) / (POUR_B - POUR_A)
        th = th_pour - 15 * ease(u)
        return pose(th, mouth=mouth_at + Vector((0, 0, 0.01 * u)))
    if f <= BAG_DOWN:
        u = ease((f - POUR_B) / (BAG_DOWN - POUR_B))
        a = pose(th_pour - 15, mouth=mouth_at + Vector((0, 0, 0.01)))
        th = (th_pour - 15) * (1 - u)
        mid = a.translation.lerp(BAG_END, u)
        mid.z += 0.06 * math.sin(math.pi * u)                              # carried, not dragged
        return pose(th, base=mid)
    return pose(0, base=BAG_END)


# grip points on the bag (bag local): left hand on the +X narrow side, right hand on the -X side, upper half
GRIP_L = (Vector((0.089, 0.0, 0.165)), Vector((0, -1, -0.25)), Vector((-1, 0, 0)))   # point, finger dir, palm dir
GRIP_R = (Vector((-0.089, 0.0, 0.165)), Vector((0, -1, -0.25)), Vector((1, 0, 0)))


def wrist_from(G, fdir, n, along=0.078, depth=0.018):
    fdir = fdir.normalized(); n = (n - n.project(fdir)).normalized()
    return G - n * depth - fdir * along


def phone_rest_matrix():
    """standing in the rice, screen to -Y, top leaning toward him and his left (20 deg)"""
    y = Vector((0, 0, 1)); z = Vector((0, -1, 0)); x = y.cross(z)
    R = Matrix((x, y, z)).transposed()
    R = Matrix.Rotation(math.radians(20), 3, Vector((-1, 1, 0)).normalized()) @ R
    M = R.to_4x4()
    bottom = Vector((BOWL.x + 0.005, BOWL.y - 0.005, TOP + 0.066 - 0.04))
    M.translation = bottom + R.col[1] * 0.081
    return M


def phone_counter_matrix():
    R = Matrix.Rotation(math.radians(-80), 3, 'Z')        # long axis roughly along X, screen up
    M = R.to_4x4(); M.translation = PHONE_CTR
    return M


def rice_fill(rice, frame_u):
    """animate the rice mound in the bowl: fill 0..1 (mound rises and widens along the bowl wall)"""
    zs = np.array([0.0125, 0.019, 0.037, 0.058]); rs = np.array([0.025, 0.045, 0.061, 0.069])
    r1 = np.interp(0.055, zs, rs)
    for f, u in frame_u:
        ze = 0.011 + 0.046 * u - 0.002
        s = max(np.interp(ze, zs, rs) / r1, 0.05)
        rice.location = (0, 0, -0.046 * (1 - u)); rice.scale = (s, s, 1.0)
        rice.keyframe_insert('location', frame=f); rice.keyframe_insert('scale', frame=f)
        rice.hide_render = u < 0.04; rice.keyframe_insert('hide_render', frame=f)


def build(res_xy=(720, 1280), samples=20):
    su.clear(); render_setup(res_xy, samples)
    scn = bpy.context.scene; scn.frame_start, scn.frame_end = F0, F1
    load_apartment()
    wb.apt_basics('browser_sub')
    ov = ovm.load_oven(); ovm.cut_counter(ov)
    hide_dispenser()
    island = island_top_obj()                       # the island counter top (before he stands there)
    # warm evening interior + rim light behind him (between him and the oven) + soft key from the camera side
    scn.world.node_tree.nodes['Background'].inputs[0].default_value = (0.02, 0.025, 0.045, 1)
    def aimed_area(name, loc, tgt, size, e, col):
        o = area(name, loc, (0, 0, 0), size, e, col)
        o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o
    aimed_area('RimC', (3.05 + DX, 1.95, 2.05), (3.33 + DX, 1.15, 1.45), 0.5, 140, (1.0, 0.80, 0.58))
    aimed_area('RimC2', (3.70 + DX, 1.90, 1.95), (3.33 + DX, 1.15, 1.35), 0.5, 90, (1.0, 0.82, 0.62))
    aimed_area('KeyC', (2.85 + DX, -0.35, 2.0), (3.30 + DX, 1.0, 1.2), 0.8, 110, (1.0, 0.88, 0.74))

    # ---- props
    bowl = build_bowl(BOWL, fill=1.0)
    bag = build_rice_bag(BAG_END, 0.0)
    phone = build_phone('Phone')
    pobjs = [c for c in phone.children if c.type == 'MESH']
    bag_objs = [bag['label'], bag['film']]
    for f in range(F0, F1 + 1):
        key_world(bag['root'], f, bag_matrix(f))
    rice_fill(bowl['rice'], [(f, ease((f - POUR_A - 2) / (POUR_B + 3 - POUR_A - 2))) for f in range(F0, F1 + 1)])

    # ---- character + mocap
    rig = cast.load('idiot_home')
    body = bpy.data.objects['Idiot']
    seq = mocap.Sequence(30)
    seq.add('two_hand_work', start=1.6, end=2.867)
    seq.add('look_at_device', start=0.7, end=3.0, blend=0.4)
    res = cast.mocap_apply(rig, seq, start_frame=F0, at=HIPS, heading=0)
    n = len(res.hips)
    assert F0 + n - 1 == F1, (n, 'frames: the clip must end on look_at_device 3.0 s at frame 291')
    motion.warp(res, [(F0, HIPS), (F1, HIPS)], start_frame=F0)
    fr = np.arange(n) + F0

    # wrist targets
    tl = np.zeros((n, 3)); tr = np.zeros((n, 3)); wl = np.zeros(n); wr = np.zeros(n)
    Mrest = phone_rest_matrix()
    ph_top = Mrest.translation + Mrest.col[1].xyz * 0.045            # where the palm closes on the standing phone
    lhand_dn = Vector((-0.25, -0.35, -1)).normalized()                # fingers down toward the bowl
    l_over = wrist_from(ph_top + Vector((0, 0.0, 0.0)), lhand_dn, Vector((0, -1, 0.3)))
    l_counter = wrist_from(PHONE_CTR + Vector((0, 0, 0.012)), Vector((0, -1, -0.45)), Vector((0, 0, -1)), along=0.07)
    for i, f in enumerate(fr):
        B = bag_matrix(f); R3 = B.to_3x3()
        for (G, fd, nn), tg in ((GRIP_L, tl), (GRIP_R, tr)):
            tg[i] = wrist_from(B @ G, R3 @ fd, R3 @ nn)
        if f > BAG_DOWN + 1:
            # left: down to the phone on the counter, over to the bowl, hover, back down onto the phone, up
            if f <= PICK + 2:
                tl[i] = l_counter
            elif f <= REL:
                u = ease((f - PICK - 2) / (REL - PICK - 2))
                tl[i] = l_counter.lerp(l_over + Vector((0, 0, 0.05)), u)
            elif f <= GRAB:
                u = ease((f - REL) / (GRAB - REL))
                tl[i] = (l_over + Vector((0, 0, 0.05))).lerp(l_over, u)
            else:
                tl[i] = l_over
    wl = motion.ramp(n, F0 - 2, F0, BAG_DOWN + 1, BAG_DOWN + 2, start_frame=F0)
    wl = np.maximum(wl, motion.ramp(n, BAG_DOWN + 1, PICK, GRAB + 2, GRAB + 13, start_frame=F0))
    wr = motion.ramp(n, F0 - 2, F0, BAG_DOWN + 1, BAG_DOWN + 9, start_frame=F0)
    motion.reach(res, 'Left', tl, wl)
    # right hand: palm on the counter, fingertips on it (contact only), lifts off before 291 (hand-off pose)
    tap_c = Vector((3.13 + DX, 0.965, TOP + 0.045))
    for i, f in enumerate(fr):
        if f > BAG_DOWN + 9:
            tr[i] = tap_c
    wr = np.maximum(wr, motion.ramp(n, 246, 253, 283, 291, start_frame=F0))
    motion.reach(res, 'Right', tr, wr)
    cast.rewrite(rig, res)
    cast.smooth_action(rig, 1.2)

    # ---- hand orientations on top (keyed hand bones only where the contact needs it)
    frames = list(range(F0, F1 + 1))
    def lfing(f):
        if f <= BAG_DOWN + 1:
            B = bag_matrix(f).to_3x3(); return B @ GRIP_L[1]
        if f <= PICK + 2:
            return Vector((0, -1, -0.45))
        u = ease((f - PICK - 2) / 5)
        return Vector((0, -1, -0.45)).lerp(lhand_dn, u)
    def lpalm(f):
        if f <= BAG_DOWN + 1:
            B = bag_matrix(f).to_3x3(); return B @ GRIP_L[2]
        if f <= PICK + 2:
            return Vector((0, 0, -1))
        u = ease((f - PICK - 2) / 5)
        return Vector((0, 0, -1)).lerp(Vector((0, -1, 0.3)), u)
    motion.hand_pose(rig, 'Left', frames, lfing, lpalm, list(wl))
    def rfing(f):
        if f <= BAG_DOWN + 1:
            return bag_matrix(f).to_3x3() @ GRIP_R[1]
        return Vector((0.15, -1, -0.12))
    def rpalm(f):
        if f <= BAG_DOWN + 1:
            return bag_matrix(f).to_3x3() @ GRIP_R[2]
        return Vector((0, 0, -1))
    motion.hand_pose(rig, 'Right', frames, rfing, rpalm, list(wr))

    # ---- phone: counter -> hand -> drop into the rice -> hand -> chest
    def held_matrix(f):
        scn.frame_set(f)
        p, x, y = palm_point(rig, 'Left', body, along=0.072)
        z = -x
        X = y.cross(z).normalized()
        R = Matrix((X, y, z)).transposed().to_4x4()
        R.translation = p + x * 0.0015 - y * 0.01
        return R
    Mc = phone_counter_matrix()
    H = {f: held_matrix(f) for f in range(PICK, F1 + 1)}
    def blend(A, Bm, u):
        return Matrix.LocRotScale(A.translation.lerp(Bm.translation, u), A.to_quaternion().slerp(Bm.to_quaternion(), u), None)
    for f in range(F0, F1 + 1):
        if f < PICK:
            M = Mc
        elif f < REL:
            M = blend(Mc, H[f], ease((f - PICK) / 3))
        elif f < LAND:
            u = (f - REL) / (LAND - REL)
            M = blend(H[REL], Mrest, u * u)                         # falls (accelerating) into the rice
        elif f < GRAB:
            M = Mrest
        else:
            M = blend(Mrest, H[f], ease((f - GRAB) / 4))
        key_world(phone, f, M)

    # ---- fingers: relaxed / auto-grip on the bag, the phone; right fingertips on the counter + index taps
    relax = {f"{s}Hand{F_}{k}": a for s in ("Left", "Right") for F_, angs in pose_cast_relax().items()
             for k, a in zip((1, 2, 3), angs)}
    def key_relax(side, f):
        for bn, a in relax.items():
            if bn.startswith(side) and bn in rig.pose.bones:
                pb = rig.pose.bones[bn]; pb.rotation_mode = 'QUATERNION'
                pb.rotation_quaternion = Quaternion((1, 0, 0), math.radians(a)); pb.keyframe_insert('rotation_quaternion', frame=f, group='grip')
    def grip_span(side, objs, ref, f_a, f_b):
        scn.frame_set(ref); bpy.context.view_layer.update()
        g = grip.autogrip(rig, side, objs, frame=ref)
        grip.key_hand_pose(rig, side, range(f_a, f_b + 1), ref)
        return g
    gl = grip_span('Left', bag_objs, 209, F0, BAG_DOWN)
    grip_span('Right', bag_objs, 209, F0, BAG_DOWN)
    key_relax('Left', BAG_DOWN + 3); key_relax('Right', BAG_DOWN + 4)
    grip_span('Left', pobjs, PICK + 1, PICK, REL - 1)
    key_relax('Left', REL + 2); key_relax('Left', GRAB - 3)
    grip_span('Left', pobjs, GRAB + 4, GRAB + 1, F1)
    # right: fingertips onto the counter (counter = the island top under the hand)
    scn.frame_set(258)
    grip_span('Right', [island], 258, 253, 283)
    key_relax('Right', 246); key_relax('Right', 289)
    pb = rig.pose.bones['RightHandIndex1']
    base = pb.rotation_quaternion.copy()
    ang0 = 2 * math.degrees(math.acos(min(1, abs(base.w))))
    t = TAP0
    while t + 8 <= TAP1:
        for df, d in ((0, 0), (3, -26), (6, 0)):
            q = Quaternion((1, 0, 0), math.radians(ang0 + d))
            for bn in ('RightHandIndex1',):
                pbb = rig.pose.bones[bn]; pbb.rotation_quaternion = q
                pbb.keyframe_insert('rotation_quaternion', frame=t + df, group='grip')
        t += 8
    for fc in rig.animation_data.action.fcurves:
        fc.update()

    # ---- grain stream from the bag mouth into the bowl
    g = grain(); rng = np.random.default_rng(5)
    k = 0
    for f in range(POUR_A, POUR_B + 1):
        B = bag_matrix(f)
        mouth = B @ Vector((0, 0, 0.222)); d = (B.to_3x3() @ Vector((0, 0, 1))).normalized()
        for j in range(7):
            o = bpy.data.objects.new(f'Grain{k}', g.data); link(o); k += 1
            p0 = mouth + Vector((rng.uniform(-0.012, 0.012), rng.uniform(-0.02, 0.02), rng.uniform(-0.006, 0.006)))
            v = d * rng.uniform(0.15, 0.35) + Vector((rng.uniform(-0.03, 0.03), rng.uniform(-0.03, 0.03), 0))
            fz = TOP + 0.011 + 0.046 * ease((f - POUR_A - 2) / (POUR_B + 3 - POUR_A - 2)) + 0.006
            o.rotation_euler = (rng.uniform(0, 6.3), rng.uniform(0, 6.3), rng.uniform(0, 6.3))
            o.hide_render = True; o.keyframe_insert('hide_render', frame=F0)
            o.location = p0; o.keyframe_insert('location', frame=f - 1)
            o.hide_render = False; o.keyframe_insert('hide_render', frame=f)
            ff = f; sub = j / 7.0
            while True:
                tt = (ff - f + sub) / FPS
                q = p0 + v * tt + Vector((0, 0, -4.9 * tt * tt))
                o.location = q; o.keyframe_insert('location', frame=ff)
                if q.z <= fz or ff - f > 12:
                    break
                ff += 1
            o.hide_render = True; o.keyframe_insert('hide_render', frame=ff + 1)
            for fc in o.animation_data.action.fcurves:
                for kp in fc.keyframe_points:
                    kp.interpolation = 'CONSTANT' if fc.data_path == 'hide_render' else 'LINEAR'
    # a few grains kick up where the phone lands
    births = []
    for j in range(10):
        a = rng.uniform(0, 2 * math.pi)
        births.append((LAND, Mrest.translation - Mrest.col[1].xyz * 0.04 + Vector((0, 0, 0.004)),
                       (math.cos(a) * 0.25, math.sin(a) * 0.25, rng.uniform(0.5, 0.9))))
    for j, (f, p, v) in enumerate(births):
        o = bpy.data.objects.new(f'Kick{j}', g.data); link(o)
        o.rotation_euler = (rng.uniform(0, 6.3), 0, rng.uniform(0, 6.3))
        o.hide_render = True; o.keyframe_insert('hide_render', frame=F0)
        o.hide_render = False; o.keyframe_insert('hide_render', frame=f)
        ff = f
        while True:
            tt = (ff - f) / FPS
            q = Vector(p) + Vector(v) * tt + Vector((0, 0, -4.9 * tt * tt))
            if q.z < TOP + 0.06 and ff > f + 1:
                q.z = TOP + 0.06
                o.location = q; o.keyframe_insert('location', frame=ff); break
            o.location = q; o.keyframe_insert('location', frame=ff); ff += 1
        o.hide_render = True; o.keyframe_insert('hide_render', frame=ff + 3)
    return dict(rig=rig, res=res, phone=phone, body=body, bag=bag, bowl=bowl, island=island, pobjs=pobjs,
                bag_objs=bag_objs, oven=ov)


def hide_dispenser():
    """the water dispenser standing on the island (x 3.17-3.40, y 0.28-0.51) would block the front view"""
    for o in bpy.data.objects:
        if o.type != 'MESH':
            continue
        w = [o.matrix_world @ Vector(c) for c in o.bound_box]
        lo = [min(v[i] for v in w) for i in range(3)]; hi = [max(v[i] for v in w) for i in range(3)]
        if lo[0] > 3.05 and hi[0] < 3.55 and lo[1] > 0.15 and hi[1] < 0.65 and lo[2] > 0.84 and hi[2] - lo[2] < 0.8:
            o.hide_render = True; o.hide_viewport = True
            print('hidden (dispenser)', o.name, [round(v, 2) for v in lo], [round(v, 2) for v in hi])


def pose_cast_relax():
    import pose_cast
    return pose_cast.RELAX


def island_top_obj():
    dg = bpy.context.evaluated_depsgraph_get()
    hit, loc, nrm, idx, ob, mw = bpy.context.scene.ray_cast(dg, Vector((3.13 + DX, 0.95, 1.3)), Vector((0, 0, -1)))
    print('ISLAND top hit', ob.name if ob else None, loc)
    return ob


def faces(rig):
    cast.expr(rig, 'neutral', F0)
    cast.expr(rig, 'neutral', 240)
    cast.expr(rig, 'disappointed', 250, 0.75)
    cast.expr(rig, 'disappointed', F1, 0.75)
    for b in (211, 262, 281):
        cast.blink(rig, b)


def camera(S):
    from scipy.interpolate import CubicSpline
    cam = make_cam('CamC')
    rig = S['rig']; scn = bpy.context.scene
    keys = [  # frame, loc, target, lens
        (195, (3.55, -1.70, 1.08), (3.315, -1.405, 0.89), 32),
        (203, (3.52, -1.60, 1.50), (3.45, -0.30, 1.05), 33),
        (216, (3.06 + DX, -0.40, 1.62), (3.30 + DX, 0.83, 1.02), 32),
        (240, (3.44 + DX, -0.22, 1.50), (3.34 + DX, 0.84, 1.03), 34),
        (291, (3.22 + DX, 0.30, 1.60), None, 50),
    ]
    fk = [k[0] for k in keys]
    Ls = CubicSpline(fk, [k[1] for k in keys], bc_type='natural')
    Ts = CubicSpline(fk[:4], [k[2] for k in keys[:4]], bc_type='natural')
    Ns = CubicSpline(fk, [k[3] for k in keys], bc_type='natural')
    out = {}
    C = CamPath(cam)
    for f in range(F0, F1 + 1):
        scn.frame_set(f)
        head = bone_matrix(rig, 'Head').translation.copy()
        loc = Vector(Ls(f))
        if f <= 240:
            tgt = Vector(Ts(f))
        else:
            tgt = Vector(Ts(240)).lerp(head, ease((f - 240) / (F1 - 240)))
        lens = float(Ns(f))
        if f == F1:
            loc = Vector((3.22 + DX, 0.30, 1.60)); tgt = head; lens = 50.0
        C.add(f, f, loc, loc, tgt, tgt, lens, lens)
    C.bake()
    for f in range(F0, F1 + 1):
        scn.frame_set(f)
        out[f] = dict(loc=[round(v, 5) for v in cam.location], rot_euler=[round(v, 5) for v in cam.rotation_euler],
                      lens=round(cam.data.lens, 3))
    _json.dump(out, open(VID + '/build/segC_camera.json', 'w'), indent=0)
    return cam


if __name__ == '__main__':
    S = build()
    faces(S['rig'])
    camera(S)
    out = sys.argv[sys.argv.index('--save') + 1] if '--save' in sys.argv else VID + '/build/segC.blend'
    bpy.ops.wm.save_as_mainfile(filepath=out)
    print('SAVED', out)
