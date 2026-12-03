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
O2 = Vector((0.86, -3.98, 0.0))           # owner at the toaster (2b)
TOAST = Vector((0.82, -4.64, 0.0))        # toaster on the left end of the TV unit (top z 0.77)

if SHOT in ('1', '2a', '2b'):
    setm = living(); S.look_golden()
    _area((1.6, -2.4, 2.85), (0, 0, 0), 2.2, 140, (1.0, 0.86, 0.68))     # warm room fill
    _area((-0.5, -2.0, 1.6), (0, -70, 0), 1.5, 60, (1.0, 0.8, 0.6))      # rim from the balcony side
    setm += glass_wall()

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
    for i, (y, hd, yaw) in enumerate(((-3.85, 180, -70), (-2.55, 0, 70))):
        ch, ca, cms = crow('CROW%d' % i, (LEDGE_X + 0.25, y, 0.0), hd); others += cms
        b0 = crow_pose(ca, 1.0, head_yaw=-yaw * 0.3); b1 = crow_pose(ca, 1.0, head_yaw=yaw); bx = crow_pose(ca, 1.0, head_yaw=yaw * 0.85, head_pitch=6)
        t0 = fr(1.45) + 3 * i
        key_track(ca, A0, A1, lambda f_, b0=b0, b1=b1, bx=bx, t0=t0: mix(mix(b0, b1, ramp(f_, t0, t0 + 5)), bx, (0.5 - 0.5 * math.cos((f_ - t0 - 12) / 7.0)) if f_ > t0 + 12 else 0.0), None, 1)
    rh, ra, rms, RP = racc('RAC', (LEDGE_X + 0.3, -2.95, 0.0), 0)
    s0 = racc_head(ra, RP['stand'], yaw=55); s1 = racc_head(ra, RP['stand'], yaw=0, pitch=-3)
    t0 = fr(1.6) + 2
    key_track(ra, A0, A1, lambda f_: mix(s0, s1, ramp(f_, t0, t0 + 7)), None, 1)
    others += rms
    E = dog_eye(dg_)
    def camfn(f_, uu):
        e = ease_out(min(1.0, uu / 0.55)); c = ease(max(0.0, (uu - 0.55) / 0.45))
        p0 = E + f * 0.5 + Vector((0, 0, 0.01)); p1 = E + f * 1.55 + Vector((0, 0, 0.42)) - Vector((f.y, -f.x, 0)) * 0.35
        p = p0.lerp(p1, e) + f * 0.12 * c                      # then a slow creep back
        look = E.lerp(E.lerp(Vector((LEDGE_X + 0.3, -3.2, 0.35)), 0.45), e) + Vector((0, 0, -0.05 * e))
        return p, look, 26 - 6 * e
    make_cam(camfn, A0, A1)

if SHOT in ('2a', '2b'):
    remote_parts = PR.make_remote(bitten=True); rem = remote_parts if not isinstance(remote_parts, tuple) else remote_parts[0]
    rem_objs = [rem] + [c for c in rem.children_recursive]
    others += rem_objs

if SHOT == '2a':
    f = (O - D).normalized(); h, dg_, dms = dog('DOG', D, dog_heading(f)); base = snap(dg_)
    key_track(dg_, A0, A1, lambda f_: dog_pose(dg_, base, pitch=3 + 1.0 * math.sin((f_ - A0) / 14.0), yaw=-3, ears=-4 * ramp(f_, A0 + 20, A0 + 30)), DOG_HEAD, 2)
    chars += dms
    hd = heading_to(O.xy, D.xy)
    ow = Actor('dog_owner', [dict(clip='eating_dinner', start=2.0, end=2.0 + NF / FPS + 0.4)], A0, O.xy, hd, 0.0)
    # gnaw: right hand holds the remote crosswise at his mouth, sliding sideways like a corn cob (bites), then
    # lowers it and holds it up in front of his eyes (looks at the tooth marks)
    P_ = ow.P(); T_ = ow.res.T
    def hp(k, nm): return Vector(P_[k, T_.map[nm]])
    k0 = 0; head0 = hp(k0, 'Head'); fwd = Vector((-math.sin(math.radians(hd)), math.cos(math.radians(hd)), 0)) * -1
    fwd = (D - O); fwd.z = 0; fwd.normalize(); side = Vector((fwd.y, -fwd.x, 0))       # side = his right
    n = len(ow.res.M); TG = np.zeros((n, 3))
    G1 = fr(5.05)
    for k in range(n):
        fr_ = A0 + k; hk = hp(min(k, n - 1), 'Head')
        mouth = hk + fwd * 0.115 + Vector((0, 0, -0.085))
        slide = 0.035 * math.sin(2 * math.pi * (fr_ - A0) / 17.0)
        at_mouth = mouth + side * (0.075 + slide)
        show_ = hk + fwd * 0.33 + side * 0.10 + Vector((0, 0, -0.02))
        TG[k] = np.array(at_mouth.lerp(show_, ramp(fr_, G1, G1 + 9)))
    ow.reach('Right', A0, A1 + 4, TG, (-side.x, -side.y, 0.25), (-fwd.x, -fwd.y, -0.15), 1)
    ow.tilt(G1 + 2, A1 + 4, 6, 8)
    ow.solve()
    attach(rem, ow.a, 'Right', A0, in_hand(ow.a, 'Right', A0, (0.0, 0.075, -0.03), 0, 0))
    import grip34
    grip34.autogrip(ow.a, 'Right', rem_objs, list(range(A0, A1 + 1, 4)) + [A1])
    seat(rem, rem_objs, ow.a, 'Right', A0, A1, sigma=0.6, passes=4)
    set_qa(grips=[[ow.a.name, 'Right', [o.name for o in rem_objs], A0, A1]])
    faces.key(ow.ms, A0, 'neutral')
    for k, fr_ in enumerate(range(A0 + 2, G1 - 2, 6)): faces.key(ow.ms, fr_, 'talk half' if k % 2 == 0 else 'neutral')
    faces.key(ow.ms, G1 + 4, 'smile'); faces.blinks(ow.ms, G1 + 6, A1, FPS, base='smile', seed=5)
    chars += ow.ms + ow.ex
    H = Vector(hp(0, 'Head'))
    def camfn(f_, uu):
        e = ease(uu); rgt = Vector((-f.y, f.x, 0)) * -1
        p0 = D - f * 0.62 + Vector((f.y, -f.x, 0)) * -0.34 + Vector((0, 0, 1.0))
        p = p0.lerp(p0 + (H - p0) * 0.22, e)
        return p, H + Vector((0, 0, -0.18)), 30 + 6 * e
    make_cam(camfn, A0, A1)

if SHOT == '2b':
    C0 = Vector((3.78, -4.2, 0.30))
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
    attach(rem, ow.a, 'Right', A0, in_hand(ow.a, 'Right', A0, (0.0, 0.07, -0.022), 90, 0))
    import grip34
    grip34.autogrip(ow.a, 'Right', rem_objs, list(range(A0, A1 + 1, 4)) + [A1])
    seat(rem, rem_objs, ow.a, 'Right', A0, A1, sigma=0.6, passes=4)
    set_qa(grips=[[ow.a.name, 'Right', [o.name for o in rem_objs], A0, A1]])
    faces.key(ow.ms, A0, 'neutral'); faces.blinks(ow.ms, A0, A1, FPS, seed=8)
    chars += ow.ms + ow.ex
    E = dog_eye(dg_); CH = D + Vector((0, 0, 0.42)) + body * 0.18
    def camfn(f_, uu):
        e = ease(uu)
        p = C0.lerp(C0 + Vector((0.05, 0.08, 0.16)), e)
        look = CH.lerp(E + Vector((0, 0, 0.04)), ease(min(1.0, uu * 1.4)))
        look = look.lerp(look + (O2 + Vector((0, 0, 1.2)) - look) * 0.18, 1.0)        # keep the owner in the frame
        return p, look, 18
    make_cam(camfn, A0, A1)

ps1_set(setm)
finish(OUT, F0, F1, MODE, [], others, chars, STEP)
