"""iq30 scene 12 "4:00 PM - ANIMALS" (voice scene12_animals_voice.mp3, 21.00 s). HARD CUTS between shots.
usage: python scene12.py -- OUT SHOT F0 F1 [MODE] [STEP]
Golden late afternoon. Animals are hand-posed (no animal mocap exists) with eased, real-animal timing; every human
body movement is CMU mocap (s10lib Actor), hands only steered by IK onto held props. No text anywhere.
1  (0.00-3.30) FOCUS the dog's eyes: extreme close on the shepherd's face, ears snap up, head lifts; pull back to
   reveal him on the rug; ~1.6 s two crows on the balcony railing and a raccoon on the balcony turn their heads
   the same way (toward the owner, off screen behind the camera).
2a (3.30-5.90) FOCUS the owner + remote: over the dog's shoulder, the owner gnaws the TV remote like a corn cob,
   then holds it up, satisfied. Slow push-in on the owner.
2b (5.90-9.90) FOCUS the dog: low angle, the dog turns his head from the owner to the camera (deadpan stare);
   behind him the owner pushes the remote into the toaster on the TV unit. Slow tilt up the dog's body to his face.
3  (9.90-12.40) FOCUS the crows: a kiosk on the street; crows fly out of the kiosk window carrying a snack bag and
   a sandwich, the shopkeeper waves politely. Camera rises with the crows.
4  (12.40-16.30) FOCUS the raccoon: side-tracking along the sidewalk: he lifts a trash-can lid (~13.4-14.2), pulls
   a fridge door open (~14.7-15.0), pulls a restaurant door open and steps in (~15.6-16.0).
5  (16.30-21.00) FOCUS the animals in charge: wide street - raccoon behind the kiosk counter, crows on the wires,
   a horse standing in the road, a cow strolling over the crosswalk, three people queueing in front of the dog
   sitting on a bench. Crane up and back, moving to the last frame (voice ends 19.95)."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from s12lib import *
import s12lib as L
from build import area as _area
args = sys.argv[sys.argv.index('--') + 1:]; print('BUILD', os.path.getmtime(__file__))
OUT, SHOT, F0, F1 = args[0], args[1], int(args[2]), int(args[3]); MODE = args[4] if len(args) > 4 else 'ps1'; STEP = int(args[5]) if len(args) > 5 else 1
S12 = {'1': (0.00, 3.30), '2a': (3.30, 5.90), '2b': (5.90, 9.90), '3': (9.90, 12.40), '4': (12.40, 16.30), '5': (16.30, 21.00)}
A0, A1 = shot_range(S12, SHOT, '5'); NF = A1 - A0 + 1
sc = new_scene(A0, A1)
others, chars, setm = [], [], []
def heading_to(p, q):
    d = Vector(q) - Vector(p); return math.degrees(math.atan2(d.x, -d.y))
def dog_heading(f):      # load_dog: the dog faces +Y of its holder; holder heading h -> facing (-sin h, cos h)
    return math.degrees(math.atan2(-f[0], f[1]))
def ray_z(x, y, z0=3.0):
    dg = bpy.context.evaluated_depsgraph_get(); r = sc.ray_cast(dg, Vector((x, y, z0)), Vector((0, 0, -1)))
    return r[1].z if r[0] else 0.0

# ---------------------------------------------------------------- living room shots
D = Vector((3.3, -3.3, 0.0))              # dog on the rug, right of the coffee table, by the glass wall
O = Vector((1.3, -3.62, 0.0))             # owner (2a), standing between the table and the TV unit (balcony behind him)
OC = Vector((1.9, -0.77, 0.06))           # owner on the sofa (2a): sofa against the back wall, faces -Y
O2 = Vector((0.40, -4.42, 0.0))           # owner at the toaster (2b): at the unit's left end, facing +X (front to the camera, the TV can't hide the toaster)
TOAST = Vector((0.82, -4.64, 0.0))        # toaster on the left end of the TV unit (top z 0.77)

if SHOT in ('1', '2a', '2b'):
    setm = living(); S.look_golden()
    _area((1.6, -2.4, 2.85), (0, 0, 0), 2.2, 140, (1.0, 0.86, 0.68))     # warm room fill
    _area((-0.5, -2.0, 1.6), (0, -70, 0), 1.5, 60, (1.0, 0.8, 0.6))      # rim from the balcony side
    setm += glass_wall()
    L.lower_couch(0.080)                                                # sofa seat ~0.655 -> 0.575: the seated owner (2a) rests ON the cushion (QA)

if SHOT == '1':
    f = (O - D).normalized(); h, dg_, dms = dog('DOG', D, dog_heading(f))
    base = snap(dg_)
    # drowsy -> alert: ears laid back + head low, ears snap up (f6-13), head lifts and turns a touch to the owner
    def dogfn(fr_):
        a = ramp(fr_, 6, 13); b = ramp(fr_, 8, 20)
        return dog_pose(dg_, base, ears=-28 * (1 - a), pitch=-10 + 13 * b + 1.2 * math.sin((fr_ - A0) / 30.0), yaw=-4 * b)
    key_track(dg_, A0, A1, dogfn, DOG_HEAD, 2)
    chars += dms
    # outside the glass wall: two crows on the ledge, a raccoon standing up on it; ~1.6 s they all turn to the room
    crows = []
    for i, (y, hd, yaw) in enumerate(((-3.62, 180, -48), (-4.02, 0, 48))):
        ch, ca, cms = crow('CROW%d' % i, (LEDGE_X + 0.25, y, 0.0), hd); others += cms
        ch.scale = (1.3, 1.3, 1.3)                          # big crows / ravens (~55 cm): they must read from inside
        b0 = crow_pose(ca, 1.0, head_yaw=-yaw * 0.3); b1 = crow_pose(ca, 1.0, head_yaw=yaw); bx = crow_pose(ca, 1.0, head_yaw=yaw * 0.85, head_pitch=6)
        t0 = fr(1.45) + 3 * i
        key_track(ca, A0, A1, lambda f_, b0=b0, b1=b1, bx=bx, t0=t0: mix(mix(b0, b1, ramp(f_, t0, t0 + 5)), bx, (0.5 - 0.5 * math.cos((f_ - t0 - 12) / 7.0)) if f_ > t0 + 12 else 0.0), None, 1)
    rh, ra, rms, RP = racc('RAC', (LEDGE_X + 0.32, -4.47, 0.0), -90)   # right of the crows, faces the room, clear of the dog in frame
    s0 = racc_head(ra, RP['stand'], yaw=55); s1 = racc_head(ra, RP['stand'], yaw=0, pitch=-3)
    t0 = fr(1.6) + 2
    key_track(ra, A0, A1, lambda f_: mix(s0, s1, ramp(f_, t0, t0 + 7)), None, 1)
    others += rms
    E = dog_eye(dg_)
    def camfn(f_, uu):
        e = ease_out(min(1.0, uu / 0.55)); c = ease(max(0.0, (uu - 0.55) / 0.45))
        p0 = E + f * 0.30 + Vector((0, 0, -0.07)); p1 = E + f * 1.0 + Vector((0, 0, 0.30)) - Vector((f.y, -f.x, 0)) * 0.45   # starts close + a bit low on the eyes
        p = p0.lerp(p1, e) + f * 0.12 * c                      # then a slow creep back
        look = E.lerp(E.lerp(Vector((LEDGE_X + 0.3, -3.2, 0.35)), 0.45), e) + Vector((0, 0, -0.05 * e))
        return p, look, 28 - 4 * e
    make_cam(camfn, A0, A1)

if SHOT in ('2a', '2b'):
    remote_parts = PR.make_remote(bitten=True); rem = remote_parts if not isinstance(remote_parts, tuple) else remote_parts[0]
    rem_objs = [rem] + [c for c in rem.children_recursive]
    others += rem_objs

if SHOT == '2a':
    H0 = OC + Vector((0, -0.33, 1.16))                       # his head when seated (hips are 0.36 m in front of `at`)
    f = (H0 - D); f.z = 0; f.normalize(); h, dg_, dms = dog('DOG', D, dog_heading(f)); base = snap(dg_)
    key_track(dg_, A0, A1, lambda f_: dog_pose(dg_, base, pitch=9 + 1.0 * math.sin((f_ - A0) / 14.0), yaw=-3, ears=-4 * ramp(f_, A0 + 20, A0 + 30)), DOG_HEAD, 2)
    chars += dms
    # seated on the sofa: legs held in the seated frame of get_up_from_chair, upper body = eating_dinner (CMU),
    # both hands grip the remote crosswise at his mouth and slide it sideways like a corn cob (bites), then he
    # holds it up in front of his eyes (looks at the tooth marks), satisfied
    ow = L.SitActor('dog_owner', [dict(clip='eating_dinner', start=2.0, end=2.0 + NF / FPS + 0.4)], A0, OC.xy, 0, OC.z)
    P_ = ow.P(); T_ = ow.res.T
    def hp(k, nm): return Vector(P_[k, T_.map[nm]])
    fwd = Vector((0, -1, 0)); side = Vector((-1, 0, 0))      # facing -Y: his right = -X
    up = Vector((0, 0, 1)); Fd = (up * 0.95 - fwd * 0.3).normalized()
    n = len(ow.res.M); C = []
    G1 = fr(5.05)
    for k in range(n):
        fr_ = A0 + k; hk = hp(min(k, n - 1), 'Head')
        mouth = hk + fwd * 0.13 + Vector((0, 0, -0.03))
        slide = 0.035 * math.sin(2 * math.pi * (fr_ - A0) / 17.0) * (1 - ramp(fr_, G1, G1 + 6))
        at_mouth = mouth + fwd * 0.012 + side * slide
        show_ = hk + fwd * 0.40 + Vector((0, 0, 0.0))
        C.append(at_mouth.lerp(show_, ramp(fr_, G1, G1 + 9)))
    TR = np.array([c + side * 0.06 + fwd * 0.03 - Fd * 0.065 for c in C]); TL = np.array([c - side * 0.06 + fwd * 0.03 - Fd * 0.065 for c in C])
    ow.reach('Right', A0, A1 + 4, TR, tuple(Fd), tuple(-fwd), 1)
    ow.reach('Left', A0, A1 + 4, TL, tuple(Fd), tuple(-fwd), 1)
    ow.tilt(A0, G1 + 1, -14, 4)                              # chin up to the remote while gnawing
    ow.tilt(G1 + 2, A1 + 4, -4, 8)
    ow.solve()
    R0 = Matrix((side.cross(up), side, up)).transposed()     # remote: long axis (Y) along his left-right, buttons up
    attach(rem, ow.a, 'Right', A0, Matrix.LocRotScale(C[0], R0.to_quaternion(), None))
    import grip34
    for sd in ('Right', 'Left'): grip34.autogrip(ow.a, sd, rem_objs, list(range(A0, A1 + 1, 4)) + [A1])
    seat(rem, rem_objs, ow.a, 'Right', A0, A1, sigma=0.6, passes=4)
    set_qa(grips=[[ow.a.name, 'Right', [o.name for o in rem_objs], A0, A1], [ow.a.name, 'Left', [o.name for o in rem_objs], A0, A1]])
    faces.key(ow.ms, A0, 'neutral')
    for k, fr_ in enumerate(range(A0 + 2, G1 - 2, 6)): faces.key(ow.ms, fr_, 'talk half' if k % 2 == 0 else 'neutral')
    faces.key(ow.ms, G1 + 4, 'smile'); faces.blinks(ow.ms, G1 + 6, A1, FPS, base='smile', seed=5)
    chars += ow.ms + ow.ex
    H = Vector(hp(0, 'Head'))
    def camfn(f_, uu):
        e = ease(uu)
        if os.environ.get('S12_CLOSE'): return H + Vector((0.25, -0.9, -0.05)), H + Vector((0, -0.15, -0.12)), 35   # review close-up
        p0 = D - f * 0.62 + Vector((f.y, -f.x, 0)) * -0.34 + Vector((0, 0, 1.0))
        p = p0.lerp(p0 + (H - p0) * 0.24, e)
        return p, H + Vector((0, 0, -0.16)), 32 + 6 * e
    make_cam(camfn, A0, A1)

if SHOT == '2b':
    _d = (D - O2); _d.z = 0; _d.normalize(); _p = Vector((-_d.y, _d.x, 0))
    C0 = D + _d * 1.35 + _p * 1.0 + Vector((0, 0, 0.30))
    cam_dir = (C0 - D); cam_dir.z = 0; cam_dir.normalize()
    to_own = (O2 - D); to_own.z = 0; to_own.normalize()
    body = (cam_dir * 0.6 + to_own * 0.4).normalized()
    h, dg_, dms = dog('DOG', D, dog_heading(body)); base = snap(dg_)
    def ang(a, b): return math.degrees(math.atan2(a.x * b.y - a.y * b.x, a.dot(b)))   # + = b is to the left of a
    y_own = ang(body, to_own); y_cam = ang(body, cam_dir)
    TT = fr(6.55)
    def dogfn(f_):
        w = ramp(f_, TT, TT + 14)
        nodb = -4 * math.sin(math.pi * min(1.0, max(0.0, (f_ - fr(8.4)) / 12.0)))          # slow 'blink': lids can't move, a small slow dip
        return dog_pose(dg_, base, yaw=y_own * (1 - w) + y_cam * w, pitch=2 + nodb + 0.8 * math.sin((f_ - A0) / 16.0))
    key_track(dg_, A0, A1, dogfn, DOG_HEAD, 1)
    chars += dms
    # owner at the toaster: idle standing, right hand brings the remote over the slot and pushes it in (6.4-7.6),
    # wiggles it down again (8.3), looks at it
    tz = 0.77; toaster = PR.make_toaster(); tst = toaster if not isinstance(toaster, tuple) else toaster[0]
    hd = heading_to(O2.xy, TOAST.xy)
    tst.location = TOAST + Vector((0, 0, tz)); tst.rotation_euler.z = math.radians(hd)
    others += [tst] + list(tst.children_recursive)
    ow = Actor('dog_owner', [dict(clip='idle_standing', start=0.6, end=0.6 + NF / FPS + 0.4)], A0, O2.xy, hd, 0.0)
    n = len(ow.res.M); TG = np.zeros((n, 3))
    P_ = ow.P(); T_ = ow.res.T
    slot = TOAST + Vector((0, 0, tz + 0.19))
    fwd = (TOAST - O2); fwd.z = 0; fwd.normalize()
    rest = Vector(P_[0, T_.map['RightHand']])
    hold = Vector(P_[0, T_.map['Spine1']]) + fwd * 0.32 + Vector((0, 0, -0.05))
    for k in range(n):
        fr_ = A0 + k
        a = ramp(fr_, A0, fr(6.4)); b = ramp(fr_, fr(6.5), fr(7.3)); c = ramp(fr_, fr(8.2), fr(8.5)) - ramp(fr_, fr(8.55), fr(8.85))
        above = slot + Vector((0, 0, 0.215)); inn = slot + Vector((0, 0, 0.155))
        p = hold.lerp(above, a).lerp(inn, b) + Vector((0, 0, 0.02 * c))
        TG[k] = np.array(p)
    ow.reach('Right', A0, A1 + 4, TG, (0, 0, -1.0), (-fwd.x, -fwd.y, 0.0), 1)
    ow.tilt(A0, A1 + 4, 16, 6)
    ow.solve()
    attach(rem, ow.a, 'Right', A0, in_hand(ow.a, 'Right', A0, (0.0, 0.125, -0.028), 0, 0))   # long axis along the fingers: it points down into the slot
    import grip34
    grip34.autogrip(ow.a, 'Right', rem_objs, list(range(A0, A1 + 1, 4)) + [A1])
    seat(rem, rem_objs, ow.a, 'Right', A0, A1, sigma=0.6, passes=4)
    set_qa(grips=[[ow.a.name, 'Right', [o.name for o in rem_objs], A0, A1]])
    faces.key(ow.ms, A0, 'neutral'); faces.blinks(ow.ms, A0, A1, FPS, seed=8)
    chars += ow.ms + ow.ex
    E = dog_eye(dg_); CH = D + Vector((0, 0, 0.58)) + body * 0.18      # start high enough that the head is never cut
    def camfn(f_, uu):
        e = ease(uu)
        p = C0.lerp(C0 + Vector((0.05, 0.08, 0.16)), e)
        look = CH.lerp(E + Vector((0, 0, 0.04)), ease(min(1.0, uu * 1.4)))
        look = look.lerp(look + (O2 + Vector((0, 0, 1.1)) - look) * 0.38, 1.0)        # keep the owner in the frame
        return p, look, 22
    make_cam(camfn, A0, A1)


# ---------------------------------------------------------------- street shots
Z = CURB_H
KX, KY = 7.2, 3.0                          # kiosk on the right sidewalk, counter faces the road (-X)
if SHOT in ('3', '4', '5'):
    st, bld = street(); setm = st + bld; S.look_golden()
    _area((2.0, 0.0, 6.0), (0, 0, 0), 8.0, 400, (1.0, 0.85, 0.66))

def kiosk():
    k = PR.make_kiosk(); k.location = (KX, KY, Z); k.rotation_euler.z = math.radians(-90)
    return [k] + list(k.children_recursive)

if SHOT == '3':
    others += kiosk()
    sk = Actor('shopkeeper', [dict(clip='idle_standing', start=0.5, end=1.3), dict(clip='wave', start=1.0, end=3.2, blend=0.35),
                              dict(clip='idle_standing', start=2.0, end=2.0 + NF / FPS, blend=0.4)], A0, (KX + 0.75, KY), -90, Z)
    sk.solve(); faces.key(sk.ms, A0, 'smile'); faces.blinks(sk.ms, A0, A1, FPS, base='smile', seed=12); chars += sk.ms + sk.ex
    # three crows on the counter take off one after another, each with loot in its feet / beak, and fly up and out
    loot = [PR.make_snack_bag('SNACK_A', (0.85, 0.2, 0.15)), PR.make_snack_bag('SNACK_B', (0.2, 0.45, 0.85)), PR.make_sandwich('SANDW')]
    starts = [(KX - 0.1, KY - 0.45), (KX + 0.05, KY + 0.05), (KX - 0.12, KY + 0.5)]
    takeoff = [A0 + 4, A0 + 11, A0 + 18]
    dests = [Vector((3.9, KY - 2.0, Z + 4.0)), Vector((3.5, KY - 1.0, Z + 4.5)), Vector((4.1, KY + 0.1, Z + 3.8))]
    crow_pts = []
    for i in range(3):
        p0 = Vector((starts[i][0], starts[i][1], Z + 1.01)); hd0 = -90 + (i - 1) * 25          # face the road
        ch, ca, cms = crow('CROW%d' % i, p0, hd0); others += cms
        lo = loot[i] if not isinstance(loot[i], tuple) else loot[i][0]
        lp = [lo] + list(lo.children_recursive); others += lp
        # loot hangs under the feet (bag: top seam gripped), sandwich held flat
        bpy.context.view_layer.update()
        lo.rotation_euler = (math.radians(90), 0, math.radians(hd0)) if i < 2 else (0, 0, math.radians(hd0))
        lo.location = p0 + Vector((0, 0, -0.085 if i < 2 else 0.0)) + (Vector((0.0, 0, 0.1)) if i < 2 else Vector((0, 0, 0.0)))
        if i < 2: lo.scale = (0.75, 0.75, 0.75)
        bone_parent(lo, ca, 'legs')
        f_t = takeoff[i]; T_FLY = 40
        def path(f_, p0=p0, d=dests[i], f_t=f_t):
            u = (f_ - f_t) / T_FLY
            if u <= 0: return p0.copy()
            u = min(1.0, u); e = ease_out(u)
            q = p0.lerp(d, e); q.z = p0.z + (d.z - p0.z) * (e ** 1.25) + 0.25 * math.sin(math.pi * min(1, u * 2)) * (1 - u)
            return q
        def body(f_, path=path, f_t=f_t, hd0=hd0):
            v = path(f_ + 1) - path(f_ - 1)
            if v.length < 1e-4: return hd0, 0.0
            return math.degrees(math.atan2(v.x, -v.y)), -math.degrees(math.atan2(v.z, v.xy.length)) * 0.6
        for f_ in range(A0, A1 + 1):
            q = path(f_); hd, pit = body(f_)
            ch.location = q; ch.rotation_euler = (0, 0, math.radians(hd))
            ch.keyframe_insert('location', frame=f_); ch.keyframe_insert('rotation_euler', frame=f_)
        def cfn(f_, ca=ca, f_t=f_t, body=body):
            if f_ < f_t - 4: return crow_pose(ca, 1.0, head_yaw=10 * math.sin((f_ - A0) / 5.0))
            if f_ < f_t: w = (f_ - (f_t - 4)) / 4.0; return crow_pose(ca, 1.0 - 1.6 * w, legs=-20 * w, body_pitch=-8 * w)   # crouch, wings open
            return crow_pose(ca, flap=crow_flap_angle(f_, f_t), legs=35, body_pitch=body(f_)[1])
        key_track(ca, A0, A1, cfn, None, 1)
        crow_pts.append(path)
    # camera: from the road, low on the counter, then rises with the crows (object-follow)
    def camfn(f_, uu):
        e = ease(uu); c = sum((pth(f_) for pth in crow_pts), Vector()) / 3
        look0 = Vector((KX, KY, Z + 1.35)); look = look0.lerp(c, ease(min(1.0, max(0.0, (uu - 0.15) / 0.6))))
        pos = Vector((4.7, KY - 1.0, Z + 1.45)).lerp(Vector((2.1, KY - 2.5, Z + 2.5)), e)     # starts close on the counter: the crows read
        return pos, look, 30 - 5 * e
    make_cam(camfn, A0, A1)

if SHOT == '4':
    PX = 8.35                               # raccoon path (x) along the right sidewalk, walking +Y
    Y0 = -3.0
    can_y, fr_y, door_y = -1.2, 1.55, 4.3
    cb, cparts, ctop = make_trash_can('CAN'); cb.scale = (0.62,) * 3; cb.location = (9.05, can_y, Z); others += cparts
    lid = [p for p in cparts if p.name.endswith('_lid')][0]
    frg, fpiv = PR.make_fridge(); frg.location = (9.15, fr_y, Z); frg.rotation_euler.z = math.radians(-90); others += [frg] + list(frg.children_recursive)
    dr, dpiv = make_back_door('BACKDOOR'); dr.location = (9.47, door_y, Z); dr.rotation_euler.z = math.radians(-90); others += [dr] + list(dr.children_recursive)
    rh, ra, rms, RP = racc('RAC', (PX, Y0, Z), 180); others += rms
    # beats (frames): trot / stand at the can (lid) / trot / stand at the fridge / trot / stand at the door, step in
    T = dict(c0=fr(13.25), c1=fr(13.4), c2=fr(14.2), c3=fr(14.35), f0=fr(14.55), f1=fr(14.7), f2=fr(15.0), f3=fr(15.15),
             d0=fr(15.45), d1=fr(15.6), d2=fr(16.0))
    stops = {'can': can_y - 0.5, 'fridge': fr_y - 0.55, 'door': door_y - 0.6}
    # travel: y(f) piecewise - moving at v between stops, standing still while standing up
    V = 0.030                                # m / frame (0.72 m/s trot)
    keys = [(A0, Y0), (T['c0'], stops['can']), (T['c3'], stops['can']), (T['f0'], stops['fridge']), (T['f3'], stops['fridge']),
            (T['d0'], stops['door']), (T['d2'], stops['door'] + 0.15), (A1, stops['door'] + 0.35)]
    def ypos(f_):
        for (fa, ya), (fb, yb) in zip(keys, keys[1:]):
            if fa <= f_ <= fb: u = (f_ - fa) / max(1, fb - fa); return ya + (yb - ya) * u
        return keys[-1][1]
    def standing(f_):
        w = 0.0
        for a, b, c, d in ((T['c0'], T['c1'], T['c2'], T['c3']), (T['f0'], T['f1'], T['f2'], T['f3']), (T['d0'], T['d1'], T['d2'], A1 + 20)):
            w = max(w, ramp(f_, a, b) * (1 - ramp(f_, c, d)))
        return w
    turn = {}
    clip_t = [1.0]
    def rfn(f_):
        w = standing(f_); up = 0.0
        # paws up while lifting / pulling / pushing
        for a, b in ((T['c1'], T['c2']), (T['f1'], T['f2']), (T['d1'], T['d2'])): up = max(up, ramp(f_, a, a + 4) * (1 - ramp(f_, b - 2, b + 3)))
        moving = abs(ypos(f_ + 1) - ypos(f_)) > 1e-4
        if moving: clip_t[0] += abs(ypos(f_ + 1) - ypos(f_)) / RACC_SPEED
        st_ = mix(RP['stand'], RP['up'], up)
        return mix(mix(RP['rest'], RP['run'](clip_t[0]), 0.55), st_, w)     # damped gallop = a trot
    key_track(ra, A0, A1, rfn, None, 1)
    # the open fridge door sticks out across his path: after the fridge he steps out around its edge
    fpiv.rotation_euler.z = math.radians(-75); bpy.context.view_layer.update()
    _dp = [o.matrix_world @ Vector(c) for o in fpiv.children_recursive if o.type == 'MESH' for c in o.bound_box]
    DX0 = min(p_.x for p_ in _dp); DY0 = min(p_.y for p_ in _dp); DY1 = max(p_.y for p_ in _dp)
    fpiv.rotation_euler.z = 0.0; bpy.context.view_layer.update()
    print('FRIDGE DOOR open bbox x>=%.2f y %.2f..%.2f' % (DX0, DY0, DY1))
    NEED = max(0.0, PX - (DX0 - 0.24))
    def xoff(f_):
        if f_ <= T['f3']: return 0.0
        y = ypos(f_)
        w = min(ramp_v(y, DY0 - 0.75, DY0 - 0.2), 1 - ramp_v(y, DY1 + 0.2, DY1 + 0.75))
        return -NEED * w
    def ramp_v(v, a, b): return 0.0 if v <= a else 1.0 if v >= b else ease((v - a) / (b - a))
    for f_ in range(A0, A1 + 1):
        w = standing(f_); y = ypos(f_); xo = xoff(f_)
        dyaw = math.degrees(math.atan2(xoff(min(A1, f_ + 2)) - xoff(max(A0, f_ - 2)), max(1e-4, ypos(min(A1, f_ + 2)) - ypos(max(A0, f_ - 2))))) if xo or xoff(f_ + 2) else 0.0
        rh.location = (PX + 0.25 * w + xo, y, Z); rh.rotation_euler.z = math.radians(180 - 60 * w - dyaw)     # turns 3/4 toward the object
        rh.keyframe_insert('location', frame=f_); rh.keyframe_insert('rotation_euler', frame=f_)
    # objects follow the paws: lid lifts off and tips back; fridge door swings open; back door swings open
    # the lid rides on his raised front paws (rim held between them), then he lets it drop back
    bpy.context.view_layer.update()
    lv = [cb.matrix_world @ v.co for v in lid.data.vertices]; lid_c = sum(lv, Vector()) / len(lv); lid_bot = min(v.z for v in lv)
    Mi = cb.matrix_world.inverted().to_3x3()
    for f_ in range(A0, A1 + 1):
        a = ramp(f_, T['c1'] + 2, T['c1'] + 7) * (1 - ramp(f_, T['c2'] - 3, T['c2'] + 1))
        sc.frame_set(f_); bpy.context.view_layer.update()
        pw = [ra.matrix_world @ ra.pose.bones['front_foot_' + s_].head for s_ in 'LR']; pm = (pw[0] + pw[1]) / 2
        tgt = Vector((lid_c.x, lid_c.y, max(lid_c.z + 0.1, pm.z + 0.03))) + (Vector((pm.x, pm.y, 0)) - Vector((lid_c.x, lid_c.y, 0))) * 0.35
        off = Mi @ (tgt - lid_c) * a
        lid.location = off; lid.rotation_euler = (0, math.radians(-20 * a), 0)
        lid.keyframe_insert('location', frame=f_); lid.keyframe_insert('rotation_euler', frame=f_)
        fpiv.rotation_euler.z = math.radians(-75 * ramp(f_, T['f1'] + 2, T['f2'] + 2)); fpiv.keyframe_insert('rotation_euler', frame=f_)
        dpiv.rotation_euler.z = math.radians(-80 * ramp(f_, T['d1'] + 2, T['d2'])); dpiv.keyframe_insert('rotation_euler', frame=f_)
    def camfn(f_, uu):
        y = ypos(f_) * 0.85 + ypos(min(A1, f_ + 8)) * 0.15
        return Vector((6.3, y - 0.45, Z + 0.85)), Vector((PX + 0.45, y + 0.3, Z + 0.55)), 26
    make_cam(camfn, A0, A1)

if SHOT == '5':
    others += kiosk()
    cr = make_crate(); cr.location = (KX + 0.55, KY, Z); others += [cr] + list(cr.children_recursive)
    rh, ra, rms, RP = racc('RAC', (KX + 0.55, KY, Z + 0.5), -90); others += rms          # sits on the crate facing the road
    key_track(ra, A0, A1, lambda f_: racc_head(ra, RP['sit'], yaw=12 * math.sin((f_ - A0) / 26.0)), None, 2)
    # power poles + wires along the right sidewalk edge, crows perched on the wire
    for y in (-12.0, 8.0):
        pl = PR.make_pole('POLE%g' % y, 8.0); pl.location = (4.0, y, Z); others += [pl] + list(pl.children_recursive)
    wa, wb = Vector((4.0, -12.0, Z + 7.3)), Vector((4.0, 8.0, Z + 7.3))
    w_ = PR.wire('WIRE', wa, wb, 0.6); others.append(w_)
    for i in range(6):
        t_ = 0.3 + i * 0.07; q = wa.lerp(wb, t_) - Vector((0, 0, 0.6 * 4 * t_ * (1 - t_))) + Vector((0, 0, 0.012))
        ch, ca, cms = crow('WCROW%d' % i, q, -90 + (8 if i % 2 else -8)); others += cms
        b0 = crow_pose(ca, 1.0); b1 = crow_pose(ca, 1.0, head_yaw=30 if i % 2 else -30)
        key_track(ca, A0, A1, lambda f_, b0=b0, b1=b1, i=i: mix(b0, b1, 0.5 - 0.5 * math.cos((f_ - A0 + i * 9) / 11.0)), None, 3)
    # horse standing across the road lane, cow strolling over the crosswalk (y 6)
    hh, har, hms = AN.load_horse('HORSE', (-1.4, 1.0, 0.0), 75); others += hms
    co, carm, cms, tg, LEGS = cow('COW', (2.8, 6.0, 0.0), 90); others += cms
    cow_walk(co, carm, tg, LEGS, A0, A1, (2.6, 6.0, 0.0), (-1, 0), speed=0.5)
    # the dog boss on a bench by the kiosk, three people queueing in front of him
    BX, BY = 7.6, -1.2
    bn = PR.make_bench(); bn.location = (BX, BY, Z); bn.rotation_euler.z = math.radians(-90); others += [bn] + list(bn.children_recursive)
    h_, dg_, dms = dog('DOG', (BX + 0.05, BY, Z + 0.45), 90); chars += dms
    base = snap(dg_); key_track(dg_, A0, A1, lambda f_: dog_pose(dg_, base, yaw=6 * math.sin((f_ - A0) / 30.0), pitch=4), DOG_HEAD, 3)
    for i, role in enumerate(('queue_a', 'queue_b', 'queue_c')):
        at = (BX - 1.3 - 0.85 * i, BY + 0.1 * (i % 2))
        q_ = Actor(role, [dict(clip='idle_standing', start=0.4 + i * 1.3, end=0.4 + i * 1.3 + NF / FPS + 0.3)], A0, at, 90, Z)
        q_.solve(); faces.key(q_.ms, A0, 'neutral'); faces.blinks(q_.ms, A0, A1, FPS, seed=30 + i); chars += q_.ms + q_.ex
    def camfn(f_, uu):
        e = ease(uu)
        pos = Vector((2.2, -6.4, 1.75)).lerp(Vector((-2.6, -12.0, 6.6)), e)
        look = Vector((6.6, -0.4, 1.0)).lerp(Vector((3.2, 1.8, 1.4)), e)
        return pos, look, 24 - 2 * e
    make_cam(camfn, A0, A1)

ps1_set(setm)
finish(OUT, F0, F1, MODE, [], others, chars, STEP)
