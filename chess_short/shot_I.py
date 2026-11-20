"""Scene I (36.4 - 40.2 s):
I1 "The trick isn't being rich": the king counts his treasure impatiently;
I2 "it's being patient": the inventor sits cross-legged ON the rice mountain, hands on knees, breathing,
   blinking, an hourglass beside him with sand running; the camera rises and pulls back to the end.
python shot_I.py -- <quality> [frames] I1|I2"""
from lib_c_scene import *
import lib_anim as LA

quality, only = args()
F, wn = SH.F, SH.wn
part = [a for a in sys.argv if a in ('I1', 'I2')]
part = part[0] if part else 'I1'
Z = Vector((0, 0, 1))
f0, f1 = SH.SHOTS[part]
sc, coll = new_scene(quality, f0 - 8, f1)

if part == 'I1':
    R, cs = room(sc, coll, treasure=True, pieces=True)
    king = CP.make_king(coll); karm = king['arm']
    seq = mocap.Sequence(30); seq.add('two_hand_work', start=1.0, end=3.0)
    AN.apply_at(king, seq, at=(0.55, 10.0), heading=-120, floor_z=0.687, start_frame=f0 - 8)   # beside the right heap, facing it
    ground_fix(king, f0 - 8, f1)
    # a coin passes from hand to hand while he counts
    c = PR.coin(coll, 'Counting', (0, 0, 0))
    for f in range(f0 - 8, f1 + 1):
        sc.frame_set(f)
        side = 'Left' if (f // 6) % 2 == 0 else 'Right'
        pc, _, nrm = P.palm_center(karm, side)
        c.location = pc + Z * 0.012; c.keyframe_insert('location', frame=f)
    def cupped(f):
        for s in ('Left', 'Right'):
            for fi in ('Index', 'Middle', 'Ring', 'Pinky'): P.curl_finger(karm, s, fi, [SGN[s] * x for x in (25, 30, 15)])
    AN.overlay(karm, list(range(f0 - 8, f1 + 1)), lambda f: 1.0, cupped, AN.FINGERS)
    CP.blink_track(king, f0 - 8, f1, seed=14, every=(30, 50))
    sc.frame_set(f0 + 10); kh = head(king)
    cam = LA.Cam(sc)
    cam.key(f0, kh + Vector((-1.25, -0.95, -0.15)), kh + Vector((0.25, 0.25, -0.35)), 32)    # fast arc around him
    cam.key(f1 - 1, kh + Vector((-0.65, -1.4, -0.1)), kh + Vector((0.25, 0.25, -0.33)), 34)
    cam.finish()

else:
    S.world(sc, 0.9, sun_dir=(0.95, 0.0, 2.3), sun_energy=4.5); Cs = S.castle(coll)
    HT = 2.6
    mount = PR.heap_mesh('RiceMount', coll, Vector((0, 0, 0.03)), 5.5, HT, seed=5, flat_top=0.12, noise_amp=0.03)
    PR.scatter_grains_on(mount, 40000, seed=5)
    TOPZ = 0.03 + HT
    inv = CP.make_inventor(coll); arm = inv['arm']
    seq = mocap.Sequence(30); seq.add('idle_still', start=1.0, end=5.0)
    AN.apply_at(inv, seq, at=(0, 0), heading=0, floor_z=0.0, start_frame=f0 - 8)
    L0, F0 = Vector((1, 0, 0)), Vector((0, -1, 0))
    # the cross-legged legs below are aimed along each knee's hinge axis, so they can't bend the wrong way; the
    # local-space knee Limit Rotation constraint fights that explicit pose and shears the foot, so mute it here
    for b in arm.pose.bones:
        for c in b.constraints:
            if c.name == 'KneeLimit': c.mute = True
    # cross-legged legs + hands on knees, on top of the idle upper body
    BREATH = {}

    def cross_legged(f):
        L, Fw = P.body_frame(arm)
        # thighs out and forward, knees bent, shins crossed (left over right)
        for side, s, dz in (('Left', 1, 0.0), ('Right', -1, -0.04)):
            up, lo, ft = C.pb(arm, f'{side}UpLeg'), C.pb(arm, f'{side}Leg'), C.pb(arm, f'{side}Foot')
            t_ = (Fw * 0.62 + L * (0.75 * s) - Z * 0.12).normalized(); s_ = (-L * (0.95 * s) + Fw * 0.22 + Z * dz).normalized()
            h_ = s_.cross(t_).normalized()                       # knee hinge axis (bone local X), so the knee only bends its natural way
            P.aim(arm, up, t_, up=h_.cross(t_))
            P.aim(arm, lo, s_, up=h_.cross(s_))
            P.aim(arm, ft, -L * (0.85 * s) + Fw * 0.30 - Z * 0.12)      # foot lies on its outer edge under the other shin
        # breathing: tiny spine pitch
        sp = C.pb(arm, 'Spine1'); P._roll(arm, sp, sp.matrix.copy(), L, math.radians(1.2 * math.sin(2 * math.pi * f / 120.0)))
        # hands resting on the knees
        for side, s in (('Left', 1), ('Right', -1)):
            kn = P.wpos(arm, C.pb(arm, f'{side}Leg'))
            P.flat_hand_on(arm, side, kn + Z * 0.06 + Fw * 0.02, Fw * 0.9 - Z * 0.3 + L * 0.2 * s, kn + L * (0.3 * s) - Fw * 0.25 + Z * 0.2, SGN[side],
                           palm_dir=-Z, lift=0.015, iters=4, fixed_roll=BREATH.get(side), out=BREATH.setdefault('o' + side, {}))
            BREATH.setdefault(side, BREATH['o' + side].get('roll'))
    bones = [f'{s}{b}' for s in ('Left', 'Right') for b in ('UpLeg', 'Leg', 'Foot')] + ['Spine1'] + AN.ARM_BONES + AN.FINGERS
    AN.overlay(arm, list(range(f0 - 8, f1 + 1)), lambda f: 1.0, cross_legged, bones)
    # lower him so the pelvis/thighs rest on the rice surface (lowest seat point = surface + 3 mm)
    top = AN.top_of(arm)
    pts = AN.part_points(arm, {'hips', 'thigh', 'shin', 'foot'}, f0)
    top.location.z += TOPZ + 0.003 - pts[:, 2].min(); bpy.context.view_layer.update()
    CP.blink_track(inv, f0 - 8, f1, seed=15)
    hg, htop, hbot, stream = PR.hourglass(coll); hg.location = (0.55, -0.15, TOPZ - 0.002)
    for f in range(f0 - 8, f1 + 1):
        k = (f - (f0 - 8)) / (f1 - f0 + 8)
        htop.scale = (1, 1, max(0.05, 0.75 - 0.3 * k)); htop.keyframe_insert('scale', frame=f)
        hbot.scale = (1, 1, 0.35 + 0.3 * k); hbot.keyframe_insert('scale', frame=f)
    sc.frame_set(f0 + 10); ih = head(inv)
    cam = LA.Cam(sc)
    cam.key(f0, ih + Vector((0.55, -1.6, -0.35)), ih + Vector((0.12, 0, -0.45)), 35)        # inventor + hourglass
    cam.key(F(wn('patient', 38.08)) + 6, ih + Vector((0.8, -2.6, 0.2)), ih + Vector((0.1, 0, -0.5)), 32)
    cam.key(f1 - 1, ih + Vector((2.0, -7.5, 11.5)), ih + Vector((0, 0, -1.2)), 28)          # slowly rises and pulls back
    cam.finish()

render_shots(sc, [part], quality, only)
