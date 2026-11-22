"""The Shower Burglar - takes T5 .. T10 (front door, hallway, bathroom call, two calls, police, arrest, ending).
usage: same as film.py (film2.py <take> stills|check|render)"""
import sys
sys.path.insert(0, "/home/user/My-videos/shower_short/scripts")
from film import *          # noqa
import film

PORCH_DZ = 1.37 - s2.HOUSE_SINK       # porch deck height above the lawn (the porch takes put the deck at z = 0)


def load_home(variant='homeowner', name=None):
    root, arm, meshes, by = cast.load_mrman(variant, name)
    return root, arm, meshes, by


def add_dog(variant, a, n, setup, seed=0, name=None):
    darm, dm, ex = cast.load_dog(variant, name)
    tr = dog.Track(n, FPS); setup(tr)
    d = dog.Dog(darm, seed=seed); d.animate(tr, a)
    return (variant, darm, dm, d, a, n)


def point_at(arm, res, side, target, w):
    """arm straight toward a world point, index finger pointing, other fingers curled (IK layer on the mocap)"""
    T = res.T; P = mocap.target_fk(T, res.M, res.hips)
    sh = P[:, T.map[side + 'Arm']]
    L = np.linalg.norm(T.H[T.map[side + 'ForeArm']] - T.H[T.map[side + 'Arm']]) + np.linalg.norm(T.H[T.map[side + 'Hand']] - T.H[T.map[side + 'ForeArm']])
    d = acting._unit(np.asarray(target) - sh)
    res.M = acting.reach(T, res.M, res.hips, side, sh + d * L * 0.93, w, pole=(0.3, -0.9, 0.0))
    f0, n0 = acting.hand_frame(T, side)
    res.M = acting.curl_fingers(T, res.M, side, {'Index': (2, 3, 2), 'Middle': (70, 85, 45), 'Ring': (72, 88, 45), 'Pinky': (75, 88, 45), 'Thumb': (20, 30, 20)}, w)
    mocap.write_action(T, res.M, res.hips, res.frames[0], res.action.name)


def hands_to(arm, res, side, target, w, grip=True, pole=(0.8, -0.6, 0.0)):
    res.M = acting.reach(res.T, res.M, res.hips, side, target, w, pole=pole)
    if grip:
        res.M = acting.curl_fingers(res.T, res.M, side, {'Index': (45, 50, 28), 'Middle': (48, 52, 30), 'Ring': (50, 52, 30), 'Pinky': (52, 52, 30), 'Thumb': (20, 15, 10)}, w)
    mocap.write_action(res.T, res.M, res.hips, res.frames[0], res.action.name)


def shift_scene(dz, keep=()):
    for o in bpy.data.objects:
        if o.parent is None and o.name not in keep and o.type != 'CAMERA':
            o.location.z += dz


def door_handle_world(door, local):
    return np.array(door.matrix_world @ Vector(local))


# =====================================================================================================
# T5  (15.0 - 20.0 s)  D: the front door opens, the homeowner comes home; low angle as two shepherds trot in
# =====================================================================================================
def take_T5(a, b):
    ctx = s2.build(RES, 16); s = ctx['scene']; fast_settings(s, interior=False); s.frame_start = a; s.frame_end = b
    house = ctx['house']
    for L in bpy.data.lights:
        if L.name.startswith('porch'): L.energy *= 0.15
    shift_scene(-PORCH_DZ)                                   # porch deck at z = 0
    bpy.context.view_layer.update()
    door = bpy.data.objects[house['door']]; rz_closed = house['door_closed_rz']; rz_open = rz_closed + math.radians(70)
    hinge = Vector(door.matrix_world.translation)
    f_open0, f_open1 = fr(15.55), fr(16.25)
    for f, rz in ((a, rz_closed), (f_open0, rz_closed), (f_open1, rz_open), (b, rz_open + 0.03)):
        door.rotation_euler.z = rz; door.keyframe_insert('rotation_euler', index=2, frame=f)
    # warm light from inside the open door
    s1.light("hall_glow", 'AREA', (2.6, 0.2, 2.0), 160, (1.0, 0.72, 0.42), 1.2, rot=(0, -60, 0))
    s1.light("porch_fill", 'POINT', (5.0, 0.4, 2.2), 45, (1.0, 0.8, 0.55), 0.3)
    s1.light("rim_back", 'SPOT', (6.6, 2.4, 2.4), 260, (0.65, 0.75, 1.0), 0.2, rot=(60, 0, 120), spot=70)
    # homeowner: stands at the door, pulls it open (hand on the handle), walks in
    root, home, hm, by = load_home('homeowner')
    bag = props.messenger_bag();
    seq = mocap.Sequence(fps=FPS)
    seq.add('idle_still', start=3.0, end=3.0 + (f_open1 + 6 - a) / FPS)
    seq.add('walk', start=0.6, end=0.6 + (b - f_open1 + 2) / FPS, blend=0.45, turn=13)
    r = acting.apply_at(home, seq, (4.45, 0.95), -60, start_frame=a)
    print("KNEEFIX", acting.fix_knees(home, r))
    F = len(r.M)
    # handle: near the free edge of the leaf, 0.95 m up (door leaf 0.98 wide, hinge at -Y edge)
    hl = []
    for f in range(a, a + F):
        s.frame_set(f); hl.append(np.array(door.matrix_world @ (door.matrix_world.inverted() @ Vector((hinge.x, hinge.y + 0.86, 0.95)))))
    s.frame_set(a)
    loc0 = door.matrix_world.inverted() @ Vector((hinge.x + 0.06, hinge.y + 0.86, 0.95))
    hl = []
    for f in range(a, a + F):
        s.frame_set(f); hl.append(np.array(door.matrix_world @ loc0))
    hl = np.array(hl)
    wd = acting.weight_curve(F, f_open0 - a - 8, f_open0 - a, f_open1 - a + 2, f_open1 - a + 10)
    hands_to(home, r, 'Left', hl, wd, pole=(1.0, -0.4, 0.2))
    # two shepherds trot in beside him
    n = b - a + 2
    def d1(tr):
        tr.yaw0 = math.radians(-100); tr.path([(0, 5.75, 0.75), (fr(16.6) - a, 5.75, 0.70), (fr(17.8) - a, 3.95, 0.40), (fr(19.2) - a, 2.3, 0.38), (n - 1, 1.9, 0.45)])
        tr.key('sniff', [(0, 0.0), (fr(17.0) - a, 0.0), (fr(17.6) - a, 0.5), (fr(18.6) - a, 0.0)]); tr.key('pant', [(0, 0.9), (n - 1, 0.9)]); tr.key('wag', [(0, 0.4), (n - 1, 0.6)]); tr.alert[:] = 1.0
    def d2(tr):
        tr.yaw0 = math.radians(-85); tr.path([(0, 6.30, 0.05), (fr(17.1) - a, 6.30, 0.05), (fr(18.5) - a, 4.25, 0.38), (fr(19.75) - a, 2.8, 0.40), (n - 1, 2.55, 0.42)])
        tr.key('sniff', [(0, 0.0), (fr(18.0) - a, 0.0), (fr(18.5) - a, 0.7), (fr(19.4) - a, 0.0)]); tr.key('pant', [(0, 1.0), (n - 1, 1.0)]); tr.key('wag', [(0, 0.3), (n - 1, 0.3)]); tr.alert[:] = 1.0
    dogs = [add_dog('a', a, n, d1, seed=3), add_dog('b', a, n, d2, seed=4)]
    def at(f, key):
        s.frame_set(f); return Vector(bone_world(home, key))
    c = Cam()
    c.key(a, (5.75, 2.45, 1.65), (3.75, 0.40, 1.15), 26)                       # swing onto the front door
    c.key(f_open0, (5.35, 1.85, 1.55), (3.70, 0.30, 1.10), 30)
    c.key(f_open1 + 6, (5.70, 2.10, 1.55), (3.70, 0.35, 1.10), 27, ease=1.0)   # door opens, he steps in (pull back)
    c.key(fr(16.95), (4.25, -0.85, 0.24), (6.0, 0.80, 0.45), 20)              # drop to the floor: low angle on the porch
    c.key(fr(18.3), (4.35, -0.80, 0.25), (5.0, 0.55, 0.42), 22, ease=1.0)     # the dogs trot toward / past the lens
    c.key(b, (4.55, -0.65, 0.32), (2.8, 0.40, 0.55), 22)                      # whip-follow them in through the door
    cam = c.bake(a, b)
    return dict(scene=s, cam=cam, chars=[('home', home, r, [])], dogs=dogs, dog_floor=0.0)


# =====================================================================================================
# T5b (19.8 - 22.7 s)  E: he follows the shower sound down the hallway; the bathroom door opens a crack; stare; he points
# =====================================================================================================
BATH_LOCK = (1.003, -0.42, 1.10)


def take_T5b(a, b):
    s, bath, apt = bath_hall(a, b, door_rz=0.0)
    door = obj(bath, 'door')
    f_crack0, f_crack1 = fr(20.75), fr(21.15)
    for f, rz in ((a, 0.0), (f_crack0, 0.0), (f_crack1, 0.55), (b, 0.58)):
        door.rotation_euler.z = rz; door.keyframe_insert('rotation_euler', index=2, frame=f)
    add_steam((0.0, 0.6, 0.9), (1.9, 2.6, 1.8), a, b, 0.20, 0.25, seed=7)
    root, home, hm, by = load_home('homeowner')
    seq = mocap.Sequence(fps=FPS)
    seq.add('walk', start=0.5, end=0.5 + (fr(21.0) - a) / FPS)
    seq.add('idle_still', start=4.0, end=4.0 + (b - fr(21.0) + 4) / FPS, blend=0.4, turn=69)
    r = acting.apply_at(home, seq, (2.85, -2.45), -159, start_frame=a)
    print("KNEEFIX", acting.fix_knees(home, r))
    F = len(r.M)
    tim, parts = cast.load_timothy('towel', 'Timothy')
    seq = mocap.Sequence(fps=FPS); seq.add('idle_still', start=6.0, end=6.0 + (b - a + 4) / FPS)
    rt = acting.apply_at(tim, seq, (0.78, -0.45), 90, start_frame=a)
    # Timothy's hand on the inner door edge as he holds it ajar
    edge0 = door.matrix_world.inverted() @ Vector((1.02, -0.47, 1.05))
    he = []
    for f in range(a, a + len(rt.M)):
        s.frame_set(f); he.append(np.array(door.matrix_world @ edge0) + np.array([-0.03, 0, 0]))
    hands_to(tim, rt, 'Right', np.array(he), acting.weight_curve(len(rt.M), f_crack0 - a - 10, f_crack0 - a))
    acting.head_turn(tim, rt, -8 * acting.weight_curve(len(rt.M), f_crack1 - a, f_crack1 - a + 8), 0)
    # homeowner points at him
    s.frame_set(a); tgt = np.array(bone_world(tim, 'Head'))
    point_at(home, r, 'Right', tgt, acting.weight_curve(F, fr(21.55) - a, fr(21.85) - a))
    n = b - a + 2
    def d1(tr):
        tr.yaw0 = math.radians(-170); tr.path([(0, 2.55, -3.1), (fr(21.0) - a, 1.75, -0.95), (n - 1, 1.55, -0.70)])
        tr.key('sniff', [(0, 0.4), (n - 1, 0.55)]); tr.key('pant', [(0, 0.5), (n - 1, 0.5)]); tr.alert[:] = 1.0
    def d2(tr):
        tr.yaw0 = math.radians(-165); tr.path([(0, 3.05, -3.0), (fr(21.2) - a, 2.55, -1.05), (n - 1, 2.45, -0.85)])
        tr.key('pant', [(0, 1.0), (n - 1, 1.0)]); tr.key('wag', [(0, 0.3), (n - 1, 0.1)]); tr.alert[:] = 1.0
    dogs = [add_dog('a', a, n, d1, seed=5), add_dog('b', a, n, d2, seed=6)]
    def at(f, key, arm=home):
        s.frame_set(f); return Vector(bone_world(arm, key))
    acting.head_turn(home, r, 0, 12 * np.ones(F))                     # keep his eyes level (the clip looks upward)
    c = Cam()
    for f in (a, a + 20, fr(20.9)):                          # follow him into the hallway (behind his shoulder)
        h = at(f, 'Head')
        c.key(f, (min(h.x + 0.25, 2.72), h.y - 1.30, h.z + 0.15), (h.x - 0.30, h.y + 1.2, h.z - 0.20), 28, ease=2.4 if f == a else 1.0)
    c.key(fr(21.3), (2.74, -0.98, 1.78), (1.05, -0.40, 1.45), 28)          # over his shoulder: the door opens a crack, Timothy peeks out
    c.key(b, (2.66, -0.80, 1.74), (1.02, -0.42, 1.45), 33, ease=1.0)
    cam = c.bake(a, b)
    return dict(scene=s, cam=cam, chars=[('home', home, r, []), ('tim', tim, rt, [])], dogs=dogs)


# =====================================================================================================
# T6  (22.4 - 31.1 s)  F/G: slams the door, turns the lock; taps 911; whispers into the phone; thought bubble: a gun
# =====================================================================================================
def lock_knob():
    steel = cast.principled("lock_steel", (0.75, 0.75, 0.77), 0.25, metal=1.0)
    base = props._box("lockbase", (0.012, 0.055, 0.055), steel, bevel=0.006, seg=4)
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.024, depth=0.012, location=(-0.012, 0, 0), rotation=(0, math.pi / 2, 0)); rose = bpy.context.object; rose.data.materials.append(steel)
    tab = props._box("locktab", (0.016, 0.009, 0.032), steel, bevel=0.003, seg=3, loc=(-0.024, 0, 0))
    k = props.join([base, rose, tab], "LockKnob")
    return k


def take_T6(a, b):
    s, bath, apt = bath_hall(a, b, door_rz=0.45)
    door = obj(bath, 'door')
    f_s0, f_s1 = fr(23.35), fr(23.62)                          # slam
    for f, rz in ((a, 0.45), (fr(22.9), 0.45), (f_s0, 0.40), (f_s1, 0.0), (b, 0.0)):
        door.rotation_euler.z = rz; door.keyframe_insert('rotation_euler', index=2, frame=f)
    fc = door.animation_data.action.fcurves[0]
    for k in fc.keyframe_points: k.interpolation = 'BEZIER'
    s.frame_set(b); bpy.context.view_layer.update()                     # door closed: fix the lock onto its inner face
    knob = lock_knob(); knob.location = BATH_LOCK; knob.parent = door; knob.matrix_parent_inverse = door.matrix_world.inverted()
    s.frame_set(a)
    f_l0, f_l1 = fr(24.30), fr(24.55)
    for f, ang in ((a, 0.0), (f_l0, 0.0), (f_l1, math.radians(90))):
        knob.rotation_euler.x = ang; knob.keyframe_insert('rotation_euler', index=0, frame=f)
    add_steam((0.0, 0.6, 0.9), (1.9, 2.6, 1.8), a, b, 0.25, 0.3, seed=8)
    tim, parts = cast.load_timothy('towel', 'Timothy')
    seq = mocap.Sequence(fps=FPS)
    seq.add('idle_still', start=6.0, end=6.0 + (fr(24.75) - a) / FPS)
    seq.add('look_at_device', start=2.0, end=2.0 + (fr(26.1) - fr(24.75)) / FPS, blend=0.4, turn=180)    # turns his back to the door
    seq.add('argue', start=5.0, end=5.0 + (b - fr(26.1) + 4) / FPS, blend=0.5)
    rt = acting.apply_at(tim, seq, (0.62, -0.38), 90, start_frame=a)
    print("KNEEFIX", acting.fix_knees(tim, rt))
    F = len(rt.M)
    # slam: right hand on the door edge pushing it shut; then fingers on the lock
    edge0 = door.matrix_world.inverted() @ Vector((1.02, -0.47, 1.05))
    he = []
    for f in range(a, a + F):
        s.frame_set(f); he.append(np.array(door.matrix_world @ edge0) + np.array([-0.035, 0, 0]))
    he = np.array(he)
    w_s = acting.weight_curve(F, 0, 1, f_s1 - a + 2, f_s1 - a + 6)
    s.frame_set(f_l0); kn = np.array(knob.matrix_world.translation) + np.array([-0.035, 0.0, 0.0])
    w_l = acting.weight_curve(F, f_s1 - a + 2, f_l0 - a, f_l1 - a + 6, f_l1 - a + 14)
    tgt = he * (1 - acting.weight_curve(F, f_s1 - a, f_l0 - a)[:, None]) + kn * acting.weight_curve(F, f_s1 - a, f_l0 - a)[:, None]
    hands_to(tim, rt, 'Right', tgt, np.maximum(w_s, w_l), grip=False)
    rt.M = acting.curl_fingers(rt.T, rt.M, 'Right', {'Index': (35, 30, 15), 'Middle': (60, 70, 40), 'Ring': (65, 75, 40), 'Pinky': (68, 75, 40), 'Thumb': (5, 5, 5)}, w_l)
    mocap.write_action(rt.T, rt.M, rt.hips, rt.frames[0], rt.action.name)
    # 911: phone in his left hand, right index taps three times; then phone to his ear (whispering)
    ph = props.phone("PhoneTim", screen='dial')
    w_p = acting.weight_curve(F, fr(24.75) - a, fr(25.0) - a, fr(25.95) - a, fr(26.15) - a)
    phone_c, Dhand = hold_in_front(tim, rt, 'Left', w_p, None)
    T = rt.T; f_l, n_l = acting.hand_frame(T, 'Left')
    up_s = np.einsum('fij,j->fi', Dhand, f_l); nrm = np.einsum('fij,j->fi', Dhand, n_l); side = np.cross(up_s, nrm)
    fi = np.arange(F) + a; tap = np.zeros(F)
    for k, tt in enumerate((25.15, 25.33, 25.50)):
        tap += np.exp(-((fi - fr(tt)) / 1.6) ** 2)
    tip = phone_c - up_s * 0.008 + side * 0.004 + nrm * (0.03 - 0.022 * tap)[:, None]
    thumb_over(tim, rt, 'Right', acting.weight_curve(F, fr(24.85) - a, fr(25.05) - a, fr(25.8) - a, fr(26.0) - a), tip)
    w_e = acting.weight_curve(F, fr(26.0) - a, fr(26.35) - a)
    acting.phone_to_ear(tim, rt, 'Left', w_e, phone=None)
    # the phone object: in the left palm (same attachment for both holds)
    ih = T.map['LeftHand']; m1 = T.map['LeftHandMiddle1']; palm_rest = (T.H[m1] - T.H[ih]) * 0.80 + n_l * 0.030
    acting.attach_to_hand(tim, T, 'Left', ph, palm_rest, f_l, n_l)
    key_vis(ph, [(fr(24.8), b)])
    for c_ in ph.children: key_vis(c_, [(fr(24.8), b)])
    # dripping: water drops falling from his hair/chin
    drop_m = bpy.data.materials.new("drop"); drop_m.use_nodes = True; db = drop_m.node_tree.nodes['Principled BSDF']
    db.inputs['Base Color'].default_value = (0.9, 0.95, 1, 1); db.inputs['Roughness'].default_value = 0.02; db.inputs['Transmission Weight'].default_value = 1.0
    rng = np.random.RandomState(3)
    for k in range(7):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=6, radius=0.0035); dr = bpy.context.object; dr.data.materials.append(drop_m); dr.scale = (1, 1, 1.5)
        t0 = fr(26.4) + int(rng.uniform(0, 110)); ox = rng.uniform(-0.04, 0.04)
        for f in range(t0 - 1, t0 + 14):
            s.frame_set(min(f, t0)); hdp = Vector(bone_world(tim, 'Head')) + Vector((ox + 0.06, rng.uniform(-0.03, 0.03) * 0, -0.10))
            if f == t0 - 1: base = hdp
            tt = max(0, f - t0) / FPS
            dr.location = base + Vector((0, 0, -4.9 * tt * tt)); dr.keyframe_insert('location', frame=f)
        key_vis(dr, [(t0, t0 + 13)])
    # thought bubble over his head: the homeowner as a black silhouette holding a gun (no shooting)
    f_b0, f_b1 = fr(28.45), b
    bub = props.thought_bubble("Bubble", radius=0.26)
    sil_root, sil, sm, sby = load_home('homeowner', 'Silhouette')
    seq = mocap.Sequence(fps=FPS); seq.add('idle_still', start=2.0, end=2.0 + (f_b1 - f_b0 + 6) / FPS)
    rs = acting.apply_at(sil, seq, (0.0, 0.0), 0, start_frame=f_b0)
    Ts = rs.T; Ps = mocap.target_fk(Ts, rs.M, rs.hips); shs = Ps[:, Ts.map['RightArm']]
    hands_to(sil, rs, 'Right', shs + np.array([-0.56, -0.08, 0.02]), np.ones(len(rs.M)), pole=(0.2, -0.9, 0.3))
    gun = props.pistol(); gun.scale = (1.7, 1.7, 1.7); bpy.context.view_layer.update(); bpy.ops.object.select_all(action='DESELECT'); gun.select_set(True); bpy.context.view_layer.objects.active = gun; bpy.ops.object.transform_apply(scale=True)
    f_r, n_r = acting.hand_frame(Ts, 'Right')
    acting.attach_to_hand(sil, Ts, 'Right', gun, (Ts.H[Ts.map['RightHandMiddle1']] - Ts.H[Ts.map['RightHand']]) * 0.5 + n_r * 0.03, f_r, n_r)
    black = cast.principled("silhouette", (0.0, 0.0, 0.0), 1.0, spec=0.0)
    for o in sm + [gun]:
        o.data.materials.clear() if o.type == 'MESH' else None
        if o.type == 'MESH': o.data.materials.append(black)
    for o in sby.get('extras', []) or []:
        pass
    # bubble + silhouette ride above his head, facing the camera (positions keyed per frame below)
    sil_root.scale = sil_root.scale * 0.24
    holder = bpy.data.objects.new("BubbleHolder", None); s.collection.objects.link(holder)
    bub.parent = holder; bub.location = (0, 0, 0)
    mw_r = sil_root.matrix_world.copy(); sil_root.parent = holder; sil_root.matrix_parent_inverse = Matrix.Identity(4)
    sil_root.location = (-0.03, -0.08, -0.20); sil_root.rotation_euler = (0, 0, 0)
    key_vis(bub, [(f_b0, f_b1)])
    for o in [sil_root] + list(sil_root.children_recursive): key_vis(o, [(f_b0, f_b1)]) if o.type in ('MESH',) else None
    key_vis(gun, [(f_b0, f_b1)])
    # ---------------- camera
    def at(f, key, arm=tim):
        s.frame_set(f); return Vector(bone_world(arm, key))
    c = Cam()
    c.key(a, (1.75, -1.15, 1.60), (0.95, -0.35, 1.30), 26)                    # inside the bathroom: on Timothy at the door crack
    c.key(fr(23.0), (0.05, -0.95, 1.55), (0.95, -0.25, 1.30), 26)             # whip round inside as he slams it
    c.key(fr(23.9), (0.25, -0.85, 1.35), (0.99, -0.40, 1.05), 34)            # push onto the lock
    c.key(fr(24.7), (0.62, -0.70, 1.20), (1.0, -0.42, 1.10), 46, ease=1.0)  # macro: fingers on the lock
    c.key(fr(24.92), (0.28, -0.98, 1.50), (0.50, -0.30, 1.05), 34)          # swing round him (not through him)
    s.frame_set(fr(25.3)); pc = Vector(ph.matrix_world.translation)
    c.key(fr(25.05), (pc.x - 0.16, pc.y - 0.04, pc.z + 0.33), (pc.x, pc.y, pc.z), 42)      # macro on the phone: three taps
    c.key(fr(25.95), (pc.x - 0.13, pc.y - 0.03, pc.z + 0.28), (pc.x, pc.y, pc.z), 50, ease=1.0)
    h = at(fr(27.0), 'Head')
    c.key(fr(26.6), (h.x - 0.95, h.y - 0.30, h.z + 0.02), (h.x, h.y, h.z - 0.03), 38)      # push in on him whispering
    c.key(fr(28.3), (h.x - 0.62, h.y - 0.20, h.z + 0.02), (h.x, h.y, h.z - 0.03), 46, ease=1.0)
    h = at(fr(29.3), 'Head')
    c.key(fr(28.85), (h.x - 1.35, h.y - 0.35, h.z + 0.22), (h.x, h.y, h.z + 0.28), 30)   # tilt up to the thought bubble
    c.key(b, (h.x - 1.15, h.y - 0.30, h.z + 0.26), (h.x, h.y, h.z + 0.30), 32, ease=1.0)
    cam = c.bake(a, b)
    for f in range(f_b0, f_b1 + 1):                          # the bubble floats above his head, turned to the lens
        s.frame_set(f); hp = Vector(bone_world(tim, 'Head'))
        holder.location = hp + Vector((0.05, -0.05, 0.42)); d = cam.matrix_world.translation - holder.location; d.z = 0
        holder.rotation_euler = (0, 0, math.atan2(d.x, -d.y))
        sc = 1 - (1 - min(1, (f - f_b0) / 6)) ** 3
        holder.scale = (sc, sc, sc)
        holder.keyframe_insert('location', frame=f); holder.keyframe_insert('rotation_euler', frame=f); holder.keyframe_insert('scale', frame=f)
    return dict(scene=s, cam=cam, chars=[('tim', tim, rt, [])], dogs=[])


# =====================================================================================================
# T7  (30.8 - 38.9 s)  H/I: slide along the locked door to the hallway: homeowner holds the dogs by the collars,
#      dials 911; split screen (both on the phone); pull up to a top-down view of the house with both inside
# =====================================================================================================
def take_T7(a, b):
    s, bath, apt = bath_hall(a, b, door_rz=0.0)
    door = obj(bath, 'door')
    knob = lock_knob(); knob.location = BATH_LOCK; knob.rotation_euler.x = math.radians(90)
    add_steam((0.0, 0.6, 0.9), (1.9, 2.6, 1.8), a, b, 0.3, 0.3, seed=9)
    # Timothy: inside, phone to the ear
    tim, parts = cast.load_timothy('towel', 'Timothy')
    seq = mocap.Sequence(fps=FPS); seq.add('argue', start=1.0, end=1.0 + (b - a + 4) / FPS)
    rt = acting.apply_at(tim, seq, (0.62, -0.40), 270, start_frame=a)      # same spot / facing as the end of the previous shot
    print("KNEEFIX", acting.fix_knees(tim, rt))
    pt = props.phone("PhoneTim", screen='call'); acting.phone_to_ear(tim, rt, 'Left', np.ones(len(rt.M)), phone=pt)
    # homeowner: kneels between the dogs, a hand on each collar; then stands, dials and calls
    root, home, hm, by = load_home('homeowner')
    seq = mocap.Sequence(fps=FPS)
    seq.add('kneel', start=1.75, end=4.95)
    seq.add('phone_answer', start=0.5, end=0.5 + (b - a + 4) / FPS - 3.2, blend=0.45)
    r = acting.apply_at(home, seq, (2.05, -0.25), -90, start_frame=a)
    print("KNEEFIX", acting.fix_knees(home, r))
    F = len(r.M); n = b - a + 2
    def d1(tr):
        tr.yaw0 = math.radians(-90); tr.xy[:] = (1.72, -0.68); tr.key('sit', [(0, 0.0), (fr(31.5) - a, 0.0), (fr(32.4) - a, 1.0), (n - 1, 1.0)])
        tr.key('pant', [(0, 0.8), (n - 1, 0.8)]); tr.alert[:] = 1.0; tr.key('head_pitch', [(0, -0.1), (n - 1, -0.1)])
    def d2(tr):
        tr.yaw0 = math.radians(-95); tr.xy[:] = (1.70, 0.22); tr.key('sit', [(0, 0.0), (fr(31.8) - a, 0.0), (fr(32.7) - a, 1.0), (n - 1, 1.0)])
        tr.key('pant', [(0, 1.0), (n - 1, 1.0)]); tr.alert[:] = 1.0; tr.key('head_pitch', [(0, -0.1), (n - 1, -0.1)])
    dogs = [add_dog('a', a, n, d1, seed=7), add_dog('b', a, n, d2, seed=8)]
    # hands on the collars while kneeling
    w_c = acting.weight_curve(F, 0, 6, fr(32.75) - a, fr(33.05) - a)
    for side, (darm, idx) in (('Left', (dogs[0][1], 0)), ('Right', (dogs[1][1], 1))):
        tg = []
        for f in range(a, a + F):
            s.frame_set(min(f, a + n - 1)); nk = darm.matrix_world @ darm.pose.bones['neck2'].head
            tg.append(np.array(nk) + np.array([0.06, 0.0, 0.03]))
        hands_to(home, r, side, np.array(tg), w_c)
    ph = props.phone("PhoneHome", (0.6, 0.6, 0.63), screen='dial')
    w_d = acting.weight_curve(F, fr(32.95) - a, fr(33.25) - a, fr(33.75) - a, fr(34.0) - a)
    phone_c, Dh = hold_in_front(home, r, 'Left', w_d, None)
    acting.phone_to_ear(home, r, 'Left', acting.weight_curve(F, fr(33.8) - a, fr(34.15) - a), phone=ph)
    key_vis(ph, [(fr(32.9), b)])
    for c_ in ph.children: key_vis(c_, [(fr(32.9), b)])
    # ---------------- cameras
    def at(f, key, arm):
        s.frame_set(f); return Vector(bone_world(arm, key))
    c = Cam()
    th = at(a, 'Head', tim)
    c.key(a, (th.x - 1.00, th.y - 0.30, th.z + 0.08), (th.x, th.y, th.z - 0.02), 34)          # Timothy on the phone (continues the last shot)
    c.key(fr(31.4), (0.30, -1.12, 1.30), (1.0, -0.42, 1.10), 26)                          # slide along to the locked door ...
    c.key(fr(32.2), (2.85, -1.20, 1.05), (1.65, -0.20, 0.62), 24, clip=0.05)             # ... through it to the hallway side: dogs held by the collars
    c.key(fr(33.0), (2.90, -1.15, 1.25), (1.95, -0.25, 0.95), 28, ease=1.0)
    hh = at(fr(34.0), 'Head', home)
    for f in (fr(33.3), fr(33.6), fr(33.9)):                  # round his side as he stands up, keeping his head in frame
        hf = at(f, 'Head', home)
        c.key(f, (max(hf.x - 0.42, 1.30), max(hf.y - 0.66, -1.05), hf.z + 0.12), (hf.x, hf.y, hf.z - 0.10), 24, ease=2.2 if f == fr(33.3) else 1.2)
    c.key(fr(35.1), (hh.x - 0.55, hh.y - 0.52, hh.z + 0.02), (hh.x, hh.y + 0.02, hh.z - 0.06), 38, ease=1.0)
    c.key(fr(36.4), (hh.x - 0.50, hh.y - 0.46, hh.z + 0.04), (hh.x, hh.y + 0.02, hh.z - 0.06), 40, ease=1.0)
    c.key(fr(37.35), (1.05, -0.35, 6.2), (1.05, -0.12, 0.0), 22, clip=4.0)             # pull up: top-down, both inside the house
    c.key(b, (1.05, -0.30, 7.4), (1.05, -0.10, 0.0), 22, ease=1.0, clip=5.2)
    cam = c.bake(a, b)
    for f in range(fr(31.4), fr(32.2) + 1):                  # while the lens is inside the bathroom wall, clip it away
        s.frame_set(f); x = cam.matrix_world.translation.x
        if 0.90 < x < 1.65:
            d = cam.matrix_world.to_3x3() @ Vector((0, 0, -1)); cam.data.clip_start = max(0.05, (1.65 - x) / max(d.x, 0.2) + 0.05)
            cam.data.keyframe_insert('clip_start', frame=f)
    # split-screen camera (left half): Timothy in the bathroom
    c2 = Cam("cam_split")
    tt = at(SPLIT[0], 'Head', tim)
    c2.key(SPLIT[0] - 2, (tt.x - 0.85, tt.y - 0.30, tt.z + 0.05), (tt.x, tt.y, tt.z - 0.03), 40)
    c2.key(SPLIT[1] + 2, (tt.x - 0.72, tt.y - 0.25, tt.z + 0.05), (tt.x, tt.y, tt.z - 0.03), 44, ease=1.0)
    cam2 = c2.bake(SPLIT[0] - 2, SPLIT[1] + 2)
    s.camera = cam
    return dict(scene=s, cam=cam, cam2=cam2, chars=[('tim', tim, rt, []), ('home', home, r, [])], dogs=dogs)


# =====================================================================================================
# T8  (38.6 - 40.5 s)  J: a police car pulls up with its lights flashing; the officers walk in with their own police dog
# =====================================================================================================
def police_car():
    car = sets.load_police_car(); bpy.context.view_layer.update()
    red = bpy.data.materials.new("bar_red"); red.use_nodes = True; rb = red.node_tree.nodes['Principled BSDF']
    rb.inputs['Base Color'].default_value = (1, 0.05, 0.04, 1); rb.inputs['Emission Color'].default_value = (1, 0.05, 0.04, 1)
    blue = bpy.data.materials.new("bar_blue"); blue.use_nodes = True; bb = blue.node_tree.nodes['Principled BSDF']
    bb.inputs['Base Color'].default_value = (0.05, 0.2, 1, 1); bb.inputs['Emission Color'].default_value = (0.05, 0.2, 1, 1)
    lights = [o for o in sets.meshes(car) if 'light' in o.name.lower()]
    for o in lights:
        bm = bmesh.new(); bm.from_mesh(o.data); mw = o.matrix_world
        if len(o.data.materials) < 2: o.data.materials.append(red); o.data.materials.append(blue)
        for f in bm.faces:
            c = car.matrix_world.inverted() @ (mw @ f.calc_center_median())
            f.material_index = len(o.data.materials) - 2 if c.x > 0 else len(o.data.materials) - 1
        bm.to_mesh(o.data); bm.free()
    return car, red, blue


def flash(red, blue, a, b, lamps=()):
    for f in range(a, b + 1):
        t = (f - a) / FPS; on_r = 1.0 if (t * 3.0) % 1.0 < 0.5 else 0.0; on_b = 1.0 - on_r
        red.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 0.6 + 14 * on_r
        blue.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 0.6 + 14 * on_b
        red.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].keyframe_insert('default_value', frame=f)
        blue.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].keyframe_insert('default_value', frame=f)
        for L, col in lamps:
            L.data.energy = 60 * (on_r if col == 'r' else on_b) + 2; L.data.keyframe_insert('energy', frame=f)


def officer_walk(variant, a, n, at, heading, clip='walk', start=0.3):
    root, arm, meshes, by = load_home(variant)
    seq = mocap.Sequence(fps=FPS); seq.add(clip, start=start, end=start + (n + 4) / FPS)
    r = acting.apply_at(arm, seq, at, heading, start_frame=a)
    acting.fix_knees(arm, r)
    return arm, r


def take_T8(a, b):
    ctx = s2.build(RES, 16); s = ctx['scene']; fast_settings(s, interior=False); s.frame_start = a; s.frame_end = b
    car, red, blue = police_car()
    # drives in along the street, brakes, stops by the house (nose toward -Y)
    f_stop = fr(39.35)
    for f in range(a, b + 1):
        u = min(1.0, (f - a) / (f_stop - a)); y = 1.0 + 11.0 * (1 - u) ** 2.0
        car.location = (15.6, y, 0); car.keyframe_insert('location', frame=f)
    lr = s1.light("bar_r", 'POINT', (15.9, 0, 1.75), 60, (1, 0.05, 0.04), 0.1); lr.parent = car; lr.location = (0.35, 0, 1.75)
    lb = s1.light("bar_b", 'POINT', (15.3, 0, 1.75), 60, (0.05, 0.2, 1), 0.1); lb.parent = car; lb.location = (-0.35, 0, 1.75)
    flash(red, blue, a, b, [(lr, 'r'), (lb, 'b')])
    o1, r1 = officer_walk('officer1', a, b - a, (12.4, -0.35), -100)
    o2, r2 = officer_walk('officer2', a, b - a, (12.9, 0.75), -100, start=1.2)
    n = b - a + 2
    def k9(tr):
        tr.yaw0 = math.radians(-100); tr.path([(0, 12.0, 0.25), (n - 1, 9.4, 0.05)]); tr.key('sniff', [(0, 0.0), (n - 1, 0.3)]); tr.key('pant', [(0, 0.8), (n - 1, 0.8)]); tr.alert[:] = 1.0
    dogs = [add_dog('police', a, n, k9, seed=11, name='K9')]
    s1.light("street_rim", 'SPOT', (8.0, 3.0, 4.0), 500, (0.75, 0.85, 1.0), 0.3, rot=(55, 0, -120), spot=80)
    c = Cam()
    c.key(a, (11.2, 6.5, 1.3), (15.6, 4.0, 1.0), 24)                          # police car pulls up, lights flashing
    c.key(f_stop, (10.6, 4.2, 1.1), (15.4, 1.2, 1.0), 26)
    c.key(fr(39.85), (8.4, -1.3, 0.35), (11.2, 0.3, 0.55), 22, ease=1.8)    # drop down: officers + their dog walking in (low angle)
    c.key(b, (8.1, -1.1, 0.32), (10.6, 0.2, 0.62), 24, ease=1.0)
    cam = c.bake(a, b)
    return dict(scene=s, cam=cam, chars=[('off1', o1, r1, []), ('off2', o2, r2, [])], dogs=dogs)


# =====================================================================================================
# T9  (40.2 - 42.7 s)  J: over an officer's shoulder as he handcuffs Timothy (towel, hair dripping); all three dogs watch;
#      "they were like, bruh": the officers look at each other, one shrugs
# =====================================================================================================
def take_T9(a, b):
    s, bath, apt = bath_hall(a, b, door_rz=-1.3)
    tim, parts = cast.load_timothy('towel', 'Timothy')
    seq = mocap.Sequence(fps=FPS); seq.add('idle_still', start=8.0, end=8.0 + (b - a + 4) / FPS)
    rt = acting.apply_at(tim, seq, (2.10, 0.85), 180, start_frame=a)           # facing the hallway's end wall
    F = len(rt.M); T = rt.T
    P = mocap.target_fk(T, rt.M, rt.hips); hipsP = P[:, T.map['Hips']]
    back = np.array([0.0, -1.0, 0.0]); left = np.array([1.0, 0.0, 0.0])          # facing +Y: back = -Y, his left = -X ... (sign below)
    left = np.array([-1.0, 0.0, 0.0])
    for side, sg in (('Left', 1), ('Right', -1)):
        tgt = hipsP + back * 0.24 + left * sg * 0.05 + np.array([0, 0, 0.0])
        hands_to(tim, rt, side, tgt, np.ones(F), grip=False, pole=(0.6, -0.5, -0.6))
    cuffs = props.handcuffs()
    for f in range(a, b + 1):                                  # one cuff round each wrist, chain between them
        s.frame_set(f); L = Vector(bone_world(tim, 'LeftHand')); R = Vector(bone_world(tim, 'RightHand')); d = R - L
        cuffs.location = (L + R) / 2 + Vector((0, 0, -0.01)); cuffs.rotation_euler = (0, 0, math.atan2(d.y, d.x))
        k = max(0.6, d.length / 0.124); cuffs.scale = (k, 0.9, 0.9)
        cuffs.keyframe_insert('location', frame=f); cuffs.keyframe_insert('rotation_euler', frame=f); cuffs.keyframe_insert('scale', frame=f)
    key_vis(cuffs, [(fr(40.55), b)])
    o1, r1 = officer_walk('officer1', a, b - a, (2.10, 0.33), 180, clip='idle_still', start=2.6)
    wl = []
    for f in range(a, a + len(r1.M)):
        s.frame_set(f); wl.append((np.array(bone_world(tim, 'LeftHand')), np.array(bone_world(tim, 'RightHand'))))
    wl = np.array(wl)
    w_o = acting.weight_curve(len(r1.M), 0, 4)
    hands_to(o1, r1, 'Left', wl[:, 0] + np.array([0.03, -0.05, 0.02]), w_o)
    hands_to(o1, r1, 'Right', wl[:, 1] + np.array([-0.03, -0.05, 0.02]), w_o)
    o2, r2 = officer_walk('officer2', a, b - a, (1.58, -0.30), 140, clip='shrug', start=0.0)
    root, home, hm, by = load_home('homeowner'); seq = mocap.Sequence(fps=FPS); seq.add('idle_still', start=5.0, end=5.0 + (b - a + 4) / FPS)
    rh = acting.apply_at(home, seq, (2.72, -0.95), 200, start_frame=a)
    acting.head_turn(o1, r1, -35 * acting.weight_curve(len(r1.M), fr(41.15) - a, fr(41.45) - a), 0)     # he looks round at his partner
    n = b - a + 2
    def da(tr): tr.yaw0 = math.radians(160); tr.xy[:] = (1.62, -0.95); tr.key('sit', [(0, 1), (n - 1, 1)]); tr.key('pant', [(0, 0.8), (n - 1, 0.8)]); tr.alert[:] = 1.0
    def db(tr): tr.yaw0 = math.radians(195); tr.xy[:] = (2.30, -1.15); tr.key('sit', [(0, 1), (n - 1, 1)]); tr.key('pant', [(0, 1.0), (n - 1, 1.0)]); tr.alert[:] = 1.0
    def dk(tr): tr.yaw0 = math.radians(175); tr.xy[:] = (2.62, -0.45); tr.key('sit', [(0, 1), (n - 1, 1)]); tr.key('pant', [(0, 0.6), (n - 1, 0.6)]); tr.alert[:] = 1.0
    dogs = [add_dog('a', a, n, da, seed=12), add_dog('b', a, n, db, seed=13), add_dog('police', a, n, dk, seed=14, name='K9')]
    c = Cam()
    c.key(a, (2.52, -0.25, 1.85), (2.08, 0.80, 1.02), 30)                     # over the officer's shoulder: the cuffs click on
    c.key(fr(40.95), (2.45, -0.12, 1.80), (2.08, 0.82, 1.00), 36, ease=1.0)
    c.key(fr(41.55), (2.15, -2.75, 1.55), (2.05, 0.15, 1.10), 24)             # pull back: the officers, all three dogs watching
    c.key(b, (2.12, -2.95, 1.58), (2.05, 0.15, 1.10), 24, ease=1.0)
    cam = c.bake(a, b)
    return dict(scene=s, cam=cam, chars=[('tim', tim, rt, []), ('off1', o1, r1, []), ('off2', o2, r2, []), ('home', home, rh, [])], dogs=dogs)


# =====================================================================================================
# T10 (42.4 - 49.0 s)  K: the officers walk Timothy (towel + borrowed robe) out to the police car; track alongside,
#      then rise past the house's lit windows into the evening sky (moving until the last frame)
# =====================================================================================================
def take_T10(a, b):
    ctx = s2.build(RES, 16); s = ctx['scene']; fast_settings(s, interior=False); s.frame_start = a; s.frame_end = b
    car, red, blue = police_car(); car.location = (14.7, 1.6, 0)
    lr = s1.light("bar_r", 'POINT', (0, 0, 0), 60, (1, 0.05, 0.04), 0.1); lr.parent = car; lr.location = (0.35, 0, 1.75)
    lb = s1.light("bar_b", 'POINT', (0, 0, 0), 60, (0.05, 0.2, 1), 0.1); lb.parent = car; lb.location = (-0.35, 0, 1.75)
    flash(red, blue, a, b, [(lr, 'r'), (lb, 'b')])
    n = b - a
    tim, parts = cast.load_timothy('robe', 'Timothy')
    seq = mocap.Sequence(fps=FPS); seq.add('walk', start=0.3, end=0.3 + (n + 4) / FPS)
    rt = acting.apply_at(tim, seq, (7.35, 0.25), 90, start_frame=a)            # down the path toward the street (+X)
    F = len(rt.M); T = rt.T
    P = mocap.target_fk(T, rt.M, rt.hips); hipsP = P[:, T.map['Hips']]
    back = np.array([-1.0, 0, 0]); left = np.array([0, 1.0, 0])
    for side, sg in (('Left', 1), ('Right', -1)):
        hands_to(tim, rt, side, hipsP + back * 0.25 + left * sg * 0.05 + np.array([0, 0, 0.0]), np.ones(F), grip=False, pole=(0.7, -0.5, -0.5))
    cuffs = props.handcuffs(); ih = T.map['LeftHand']; f_l, n_l = acting.hand_frame(T, 'Left')
    acting.attach_to_hand(tim, T, 'Left', cuffs, f_l * -0.01, f_l, n_l, thickness=0.0)
    o1, r1 = officer_walk('officer1', a, n, (7.25, 0.72), 90)
    # officer's right hand on Timothy's upper arm
    ua = []
    for f in range(a, a + len(r1.M)):
        s.frame_set(f); ua.append(np.array(bone_world(tim, 'LeftArm')) * 0.55 + np.array(bone_world(tim, 'LeftForeArm')) * 0.45 + np.array([0, 0.05, 0]))
    hands_to(o1, r1, 'Right', np.array(ua), acting.weight_curve(len(r1.M), 0, 3))
    o2, r2 = officer_walk('officer2', a, n, (6.45, -0.35), 90, start=1.0)
    def dk(tr): tr.yaw0 = math.radians(90); tr.path([(0, 6.75, -0.80), (n - 1, 6.75 + 1.25 * n / FPS, -0.80)]); tr.key('pant', [(0, 0.8), (n - 1, 0.8)]); tr.alert[:] = 1.0
    def dh(tr): tr.yaw0 = math.radians(80); tr.path([(0, 5.6, 1.0), (n - 1, 5.6 + 0.4 * n / FPS, 1.1)]); tr.key('pant', [(0, 0.8), (n - 1, 0.8)]); tr.alert[:] = 1.0
    dogs = [add_dog('police', a, n + 2, dk, seed=15, name='K9')]
    s1.light("path_rim", 'SPOT', (5.5, 3.5, 3.5), 450, (1.0, 0.8, 0.55), 0.3, rot=(55, 0, -140), spot=80)
    s1.light("path_key", 'AREA', (11.0, -5.0, 3.0), 260, (0.7, 0.8, 1.0), 2.0, rot=(60, 0, 50))
    def at(f, key, arm=tim):
        s.frame_set(f); return Vector(bone_world(arm, key))
    c = Cam()
    f_track = fr(45.4)
    for f in range(a, f_track + 1, 10):                                        # side tracking: alongside, slightly ahead
        h = at(f, 'Hips'); u = (f - a) / (f_track - a)
        c.key(f, (h.x + 1.5 - 0.3 * u, h.y - 3.0, 1.35), (h.x + 0.9, h.y + 0.3, 1.15), 28, ease=2.4 if f == a else 1.0)
    c.key(fr(46.8), (12.5, -4.5, 4.5), (3.7, 0.4, 3.4), 26)                 # rise up past the lit windows ...
    c.key(b, (11.0, -3.8, 10.5), (2.5, 2.0, 15.5), 24, ease=1.4)             # ... into the evening sky
    cam = c.bake(a, b)
    return dict(scene=s, cam=cam, chars=[('tim', tim, rt, []), ('off1', o1, r1, []), ('off2', o2, r2, [])], dogs=dogs)


def run():
    take = sys.argv[1]; mode = sys.argv[2]; a, b = TAKES[take]
    ctx = globals()['take_' + take](a, b); s = ctx['scene']
    s.render.resolution_x, s.render.resolution_y = RES
    if mode == 'stills':
        for f in [int(x) for x in sys.argv[3].split(',')]: rutil.render(SCR + f"{take}_{f:04d}.png", f)
    elif mode == 'check':
        for tag, arm, r, obs in ctx['chars']: check_char(tag, arm, r, obs)
        for tag, darm, dm, d, f0, n in ctx['dogs']: print("DOG", tag, dog.check(darm, dm, f0, f0 + n - 1, contact=d.contact))
    elif mode == 'render':
        if len(sys.argv) > 4: a, b = int(sys.argv[3]), int(sys.argv[4])
        out = S + f"render/{os.environ.get('OUT', 'low')}/"; os.makedirs(out, exist_ok=True)
        s.frame_start = a; s.frame_end = b; s.render.filepath = out + f"{take}_"; s.render.image_settings.file_format = 'PNG'
        bpy.ops.render.render(animation=True)
        if 'cam2' in ctx:
            s.camera = ctx['cam2']; s.frame_start, s.frame_end = SPLIT; s.render.filepath = out + f"{take}split_"
            bpy.ops.render.render(animation=True)


if __name__ == "__main__":
    run()
