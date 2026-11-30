"""Segment A - bathroom, beats 1-2 (frames 1-95): he holds the phone out over the open toilet, lets go,
it splashes into the water; he bends, fishes it out and lifts it, dripping.
    python segA.py [--save out.blend]"""
from common import *
import bath, cast, grip, motion

F_END = 96                       # last frame of the segment (dissolve to B over 90-95)
REL = 24                         # release frame
PICK = 67                        # frame the left hand closes on the phone in the bowl


def build(res_xy=(720, 1280), samples=24):
    su.clear(); render_setup(res_xy, samples)
    scn = bpy.context.scene; scn.frame_start, scn.frame_end = 1, F_END
    bath.load_bathroom()
    water = bpy.data.objects['ToiletWater']
    # ---- light: warm ceiling light, soft fill, rim from behind him (night, warm interior)
    scn.world.node_tree.nodes['Background'].inputs[0].default_value = (0.02, 0.025, 0.04, 1)
    area('BathCeil', (3.5, 3.6, 2.75), (0, 0, 0), 1.0, 260, (1.0, 0.82, 0.62))
    area('BathFill', (4.6, 2.6, 1.8), (math.radians(70), 0, math.radians(55)), 1.0, 60, (0.9, 0.92, 1.0))
    area('BathRim', (3.9, 4.9, 2.1), (math.radians(-60), 0, math.radians(200)), 0.6, 120, (1.0, 0.85, 0.7))

    # ---- character + mocap
    rig = cast.load('idiot_home')
    body = bpy.data.objects['Idiot']
    seq = mocap.Sequence(30)
    seq.add('pass_object', start=1.9, end=3.2, speed=0.7)
    seq.add('place_object', start=2.45, end=4.3, blend=0.4)
    res = cast.mocap_apply(rig, seq, start_frame=1, at=(3.45, 3.85), heading=-90, floor_z=0.01)
    # hold the feet: no step toward the toilet during the pick (legs would hit the bowl)
    n = len(res.hips)
    h0 = res.hips[48, :2].copy()
    motion.warp(res, [(48, tuple(h0)), (58, (3.60, 3.68)), (F_END, (3.60, 3.68))])
    # shallower bend (the toilet bowl is high): blend the bend frames 45% toward the standing frame 48
    T = res.T
    ref = res.M[47].copy(); refz = res.hips[47, 2]
    for i in range(48, n):
        wb = 0.45 * ease((i - 48) / 8)
        res.M[i] = mocap.slerp_mats(res.M[i], ref[None].repeat(res.M.shape[1], 0) if ref.ndim == 2 else ref, wb)
        res.hips[i, 2] = res.hips[i, 2] + (refz - res.hips[i, 2]) * wb
    P = mocap.target_fk(T, res.M, res.hips)
    wz = bath.WATER_Z
    target_ph = Vector((bath.BOWL_C.x + 0.09, bath.BOWL_C.y, wz - 0.004))
    tg = np.zeros((n, 3)); w = np.zeros(n)
    Lh = P[:, T.map['LeftHand']]
    keys = [(50, Lh[49]), (58, (3.07, 3.47, 0.70)), (PICK, (3.07, 3.47, wz + 0.15)), (PICK + 7, (3.07, 3.47, 0.70)),
            (PICK + 17, (3.12, 3.58, 0.88))]
    for i in range(n):
        fr = i + 1
        if fr <= keys[0][0]:
            tg[i] = keys[0][1]
        elif fr >= keys[-1][0]:
            tg[i] = keys[-1][1]
        else:
            for (fa, pa), (fb, pb_) in zip(keys[:-1], keys[1:]):
                if fa <= fr <= fb:
                    tg[i] = np.array(pa) + (np.array(pb_) - np.array(pa)) * ease((fr - fa) / (fb - fa))
        w[i] = ease((fr - 44) / 8) * (1 - ease((fr - (PICK + 17)) / 10))
    motion.reach(res, 'Left', tg, w)
    cast.rewrite(rig, res)
    print('floor lift', mocap.fix_floor(rig, res))
    cast.rewrite(rig, res)
    cast.smooth_action(rig, sigma=2.0)
    print('wrist max before', fix_wrists(rig, 'Left', 1, F_END))
    scn.frame_set(REL)

    # ---- phone in the left hand: back on the palm, long axis along the fingers
    phone = build_phone('Phone')
    def held_matrix(f):
        scn.frame_set(f)
        p, x, y = palm_point(rig, 'Left', body, along=0.072)
        z = -x                                   # screen faces away from the palm
        X = y.cross(z).normalized()
        R = Matrix((X, y, z)).transposed().to_4x4()
        R.translation = p + x * 0.0015 - y * 0.01
        return R
    # grip at a reference frame, keyed over the hold
    phone.matrix_world = held_matrix(12); scn.frame_set(12)
    bpy.context.view_layer.update()
    pobjs = [c for c in phone.children if c.type == 'MESH']
    grip.autogrip(rig, 'Left', pobjs, frame=12)
    grip.key_hand_pose(rig, 'Left', [1, REL - 2], 12)
    # fingers open at the release (2 frames) and stay relaxed-open
    for f in (REL + 1,):
        for pb in rig.pose.bones:
            if pb.name.startswith('LeftHand') and pb.name[-1] in '123':
                pb.rotation_quaternion = Quaternion((1, 0, 0), math.radians(6))
                pb.keyframe_insert('rotation_quaternion', frame=f, group='grip')
    # bake the phone: held 1..REL-1, ballistic fall, floats/sinks in the water
    held = {}
    for f in range(1, REL):
        held[f] = held_matrix(f)
        key_world(phone, f, held[f])
    v = (held[REL - 1].translation - held[REL - 3].translation) * (FPS / 2)
    p0 = held[REL - 1].translation.copy()
    r0 = held[REL - 1].to_euler()
    wz = bath.WATER_Z
    f = REL; hit = None
    while True:
        t = (f - REL + 1) / FPS
        p = p0 + v * t + Vector((0, 0, -4.9 * t * t))
        e = r0.copy(); e.x += 2.2 * t; e.y += 1.0 * t
        if p.z <= wz + 0.004:
            hit = f; break
        M = e.to_matrix().to_4x4(); M.translation = p; key_world(phone, f, M); f += 1
    # in the water: lies tilted, half under, slowly settles a little
    rest = Euler((math.radians(12), math.radians(-8), r0.z + 0.6))
    for f in range(hit, PICK):
        u = ease((f - hit) / 10)
        pz = wz + 0.004 - 0.008 * u
        M = rest.to_matrix().to_4x4(); M.translation = Vector((bath.BOWL_C.x + 0.01 + 0.08 * u, bath.BOWL_C.y, pz))   # drifts to the front of the bowl
        key_world(phone, f, M)
    print('SPLASH frame', hit)

    # ---- the pick: left wrist reaches the phone (contact IK), then the phone rides in the hand
    scn.frame_set(PICK)
    scn.frame_set(PICK)
    # the phone pose at the pick, re-seated onto the palm (phone turns into the hand over 4 frames)
    Hp = held_matrix(PICK)
    Mw = rest.to_matrix().to_4x4(); Mw.translation = target_ph
    for f in range(PICK, F_END + 1):
        Hf = held_matrix(f)
        u = ease((f - PICK) / 4)
        key_world(phone, f, Hf if u >= 1 else Matrix.LocRotScale(Mw.translation.lerp(Hf.translation, u),
                                                                  Mw.to_quaternion().slerp(Hf.to_quaternion(), u), None))
    scn.frame_set(PICK + 6)
    grip.autogrip(rig, 'Left', pobjs, frame=PICK + 6)
    grip.key_hand_pose(rig, 'Left', [PICK + 6, F_END], PICK + 6)
    for fc in rig.animation_data.action.fcurves:
        fc.update()

    # ---- water: splash at the hit, ripple, drips while lifting
    sp = Vector((bath.BOWL_C.x + 0.01, bath.BOWL_C.y, wz + 0.01))
    rng = np.random.default_rng(3)
    births = []
    for i in range(26):
        a = rng.uniform(0, 2 * math.pi); s = rng.uniform(0.4, 1.1)
        births.append((hit, sp, (math.cos(a) * 0.35 * s, math.sin(a) * 0.35 * s, rng.uniform(1.2, 2.0)),
                       rng.uniform(0.003, 0.006), wz, 30))
    droplets('Splash', births)
    rip = cyl('Ripple', 0.03, 0.002, sp, pmat('ripple', (0.9, 0.95, 1.0), 0.02, trans=1.0, ior=1.33), None, 48)
    rip.scale = (0.2, 0.2, 1); rip.keyframe_insert('scale', frame=hit)
    rip.scale = (5.0, 5.0, 0.3); rip.keyframe_insert('scale', frame=hit + 18)
    key_vis([rip], [(hit, hit + 18)], 1, F_END)
    # drips off the phone while he lifts it
    births = []
    for k, f in enumerate(range(PICK + 2, F_END, 3)):
        scn.frame_set(f)
        bpy.context.view_layer.update()
        c = phone.matrix_world.translation
        births.append((f, c + Vector((rng.uniform(-0.03, 0.03), rng.uniform(-0.03, 0.03), -0.06)),
                       (0, 0, -0.2), rng.uniform(0.0025, 0.004), wz if f < PICK + 20 else 0.01, 40))
    droplets('Drip', births, 5)
    return dict(rig=rig, res=res, phone=phone, hit=hit, body=body)


def faces(rig, hit):
    cast.expr(rig, 'neutral', 1)
    cast.expr(rig, 'grin', 6)
    cast.expr(rig, 'grin', hit - 2)
    cast.expr(rig, 'shock', hit + 4)
    cast.expr(rig, 'shock', hit + 18)
    cast.expr(rig, 'disappointed', hit + 26)
    cast.blink(rig, 60)


def camera(S):
    cam = make_cam('CamA')
    rig, phone, hit = S['rig'], S['phone'], S['hit']
    scn = bpy.context.scene
    def ph(f):
        scn.frame_set(f); return phone.matrix_world.translation.copy()
    def head(f):
        scn.frame_set(f); return bone_matrix(rig, 'Head').translation.copy()
    P = {f: ph(f) for f in range(1, F_END + 1)}
    Hd = {f: head(f) for f in (1, 20)}
    C = CamPath(cam)
    # 1: tight on the phone + his grinning face (front-left, a bit low), pulling back and tilting down after
    #    the falling phone until the bowl is seen from above
    t0 = P[1] * 0.55 + Hd[1] * 0.45
    C.add(1, hit + 6, (2.72, 3.05, 1.38), (3.05, 2.62, 1.62), t0, Vector((2.95, 3.55, 0.45)), 26, 24)
    # 2: push in on the wet phone as he lifts it (from in front of him, following it up to his chest)
    Hd2 = {f: head(f) for f in range(hit + 7, F_END + 1)}
    end = lambda f: P[min(f, F_END)] + Vector((-0.42, -0.78, 0.30))
    tg = lambda f: P[min(f, F_END)] * 0.7 + Hd2[f] * 0.3
    C.add(hit + 7, F_END, (3.05, 2.62, 1.62), end, Vector((2.95, 3.55, 0.45)), tg, 24, 32, fn=ease)
    C.bake()
    return cam


if __name__ == '__main__':
    S = build()
    faces(S['rig'], S['hit'])
    camera(S)
    out = sys.argv[sys.argv.index('--save') + 1] if '--save' in sys.argv else VID + '/build/segA.blend'
    bpy.ops.wm.save_as_mainfile(filepath=out)
    print('SAVED', out)
