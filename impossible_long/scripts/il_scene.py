"""impossible_long - who stands where and what they do (VOICE time, il_words.json). ONE bright living room; eleven
people, each trying one "easy" thing as the voice names it; at the end everyone tries to kiss their elbow.
Spots (x, y, heading; heading 0 faces -Y, 90 faces +X): front row on the rug faces the couch (+Y), back row faces the
room (-Y), the balcony people face into the room (+X) except the elbows girl (her back to the room) and the mirror
woman (facing her mirror)."""
import bpy, os, sys, math, json
import numpy as np
from mathutils import Vector, Matrix, Quaternion
REPO = '/home/user/My-videos/'
sys.path[:0] = [REPO + 'impossible_long/scripts', REPO + 'ring_finger_short/scripts', REPO + 'rare_eyes_short/scripts',
                REPO + 'hazel_eyes_short/scripts', REPO + 'six_million_short/scripts', REPO + 'blue_eyes_short/scripts',
                REPO + 'one_in_a_million_short/scripts', REPO + 'mocap', REPO + 'assets/characters/cc_cast', REPO + 'walmart_short/scripts']
import om_common as C, mocap, mixseq
import be_scene as BS
import hz_scene as HZ

FPS = 24
WORDS = json.load(open(REPO + 'impossible_long/il_words.json'))


def word(w, n=1):
    k = 0
    for a, b, x in WORDS:
        if x.strip('.,!?').lower() == w:
            k += 1
            if k == n: return a, b
    raise KeyError((w, n))


AN = dict(here=word('here'), impossible=word('impossible'), palm=word('palm'), flat=word('flat'), shoulder=word('shoulder'),
          elbow=word('elbow'), you1=word('you', 1), pinch=word('pinch'), nose1=word('nose', 1), hum=word('hum'), cant1=word("can't", 1),
          humming=word('humming'), nose2=word('nose', 2), index=word('index'), nose3=word('nose', 3), move1=word('move', 1),
          down=word('down'), subscribe=word('subscribe'), button=word('button'), phone=word('phone'), many=word('many'),
          difficult=word('difficult'), fold=word('fold'), middle1=word('middle', 1), under=word('under'), palm2=word('palm', 2),
          lift=word('lift'), ring=word('ring'), finger4=word('finger', 4), stuck=word('stuck'), tendon=word('tendon'),
          middle2=word('middle', 2), tickle=word('tickle'), nothing=word('nothing'), brain1=word('brain', 1), ignores=word('ignores'),
          sit=word('sit'), chair1=word('chair', 1), straight=word('straight'), now=word('now'), stand=word('stand'),
          leaning=word('leaning'), cant2=word("can't,", 1) if False else word("can't", 2), balance=word('balance'), chair2=word('chair', 2),
          breathe=word('breathe'), swallow1=word('swallow', 1), cant3=word("can't", 3), flap=word('flap'), throat=word('throat'),
          airway=word('airway'), swallow2=word('swallow', 2), sneeze=word('sneeze'), eyes1=word('eyes', 1), open_=word('open'),
          body=word('body'), shuts=word('shuts'), hands=word('hands'), behind=word('behind'), elbows=word('elbows'),
          together=word('together'), shoulders=word('shoulders'), far=word('far'), look=word('look'), mirror=word('mirror'),
          eyes2=word('eyes', 2), left3=word('left', 3), right=word('right'), never=word('never'), move2=word('move', 2),
          brain2=word('brain', 2), vision=word('vision'), jump=word('jump'), kiss=word('kiss'), elbow2=word('elbow', 2),
          nobody=word('nobody'), can=word('can'), move3=word('move', 3))
VOICE_END = WORDS[-1][1]
END = VOICE_END + 1.7
LAST = int(round(END * FPS)) + 1


def T(t): return int(round(t * FPS)) + 1


def F_(f): return (f - 1) / FPS


BS.T = T
FLOOR, RUG = 0.0, 0.037
def floor_at(x, y): return RUG if (0.10 < x < 3.75 and -3.96 < y < -0.86) else FLOOR


SPOT = dict(host=(1.30, -3.40, 180), palm=(0.22, -3.45, 180), pinch=(0.32, -1.35, 0), sub=(4.05, -2.60, -90),
            ring=(3.95, -0.66, 0), tick=(3.40, -3.40, 180), coat=(2.35, -3.62, 180), swal=(-1.45, -4.45, 90),
            snz=(-1.35, -3.15, 90), elb=(-1.40, -0.85, -90), mir=(-2.40, -2.15, -90))
MIRROR = (-3.25, -2.15)
TAP = AN['button'][1] + 0.05
KISS_IN = AN['kiss'][0] - 0.60                  # my_elbow_kiss: the arm starts up ~0.5 s into the clip


# ------------------------------------------------------------------ timelines (real mocap only; masks via mixseq)
class TL:
    """one mocap.Sequence built on the absolute voice clock: idle(until) fills calm standing idle; clip(...) places a
    clip so its first frame (after the blend) lands at `at`"""
    def __init__(s, k0=0, idle='stand'):
        s.seq = mocap.Sequence(fps=FPS); s.t = 0.0; s.i = k0; s.first = True; s.kind = idle

    def _piece(s):
        if s.kind == 'sit':
            w = [(0.3, 3.0), (3.2, 6.2), (0.8, 3.6), (2.6, 5.9)]; return 'mx_sitting_idle', w[s.i % len(w)]
        return 'idle_standing', HZ.CALM[s.i % len(HZ.CALM)]

    def idle(s, until):
        while s.t < until - 0.02:
            clip, (a, b) = s._piece(); s.i += 1
            bl = 0.0 if s.first else 0.5
            left = until - s.t + bl
            if b - a > left: b = a + max(left, 0.6)
            s.seq.add(clip, start=a, end=b, blend=bl); s.t += (b - a) - bl; s.first = False
        return s

    def clip(s, name, a, b, at, blend=0.45, speed=1.0, hold=0.0):
        s.idle(at + blend)
        s.seq.add(name, start=a, end=b, blend=blend, speed=speed, hold=hold)
        s.t += (b - a) / speed + hold - blend; s.first = False
        return s


class Mix(mixseq.MixSeq):
    """MixSeq that pads/cuts the overlay to the base's length (the two clocks can differ by a few frames)"""
    def build(self):
        ra, la, roa, ma = self.base.build(); rb, lb, _, _ = self.over.build()
        n = len(la)
        if len(lb) < n: lb = np.concatenate([lb, np.repeat(lb[-1:], n - len(lb), 0)])
        la = la.copy()
        for nm in [nm for nm in ra.idx if self.use(nm)]: la[:, ra.idx[nm]] = lb[:n, rb.idx[nm]]
        return ra, la, roa, ma


def run(arm, over, at_key, k0=0, use=mixseq.UPPER, rb=False, idle='stand', jitter=1.0, fix_arms=None):
    x, y, h = SPOT[at_key]
    base = TL(k0, idle).idle(END)
    over.idle(END)
    seq = Mix(base.seq, over.seq, use) if use else over.seq
    fa = (os.environ.get('FIXARMS', '0') == '1') if fix_arms is None else fix_arms
    res = mocap.apply(arm, seq, start_frame=1, at=(x, y), heading=h, floor_z=floor_at(x, y), fix_arm_collisions=fa)
    fix_drift(res)
    put_back(arm, x, y)
    import om_fix
    om_fix.dejitter(res, jitter)
    if idle == 'stand': BS.fix_knees(res)
    if rb: om_fix.ground(arm, res, tol=0.006)
    elif idle == 'stand': mocap.fix_floor(arm, res, tol=0.008)
    return res


def fix_drift(res, sigma_s=2.0):
    """a long chain of idle pieces wanders off its spot (each piece starts where the last ended): take the slow wander
    out of the hips (the sway stays) and plant the feet again on the new path (mocap.foot_plant)"""
    H = res.hips.copy(); xy = H[:, :2].copy()
    low = mocap.smooth(xy, sigma_s * FPS)
    H[:, :2] = xy - (low - xy[:1])
    M, H2, _ = mocap.foot_plant(res.T, res.M, H, FPS, res.floor_z)
    res.M, res.hips = M, H2
    mocap.write_action(res.T, res.M, res.hips, res.frames[0], res.action.name)
    print('DRIFT removed (m)', round(float(np.abs(low - xy[:1]).max()), 3), flush=True)


def put_back(arm, x, y):
    """mocap.apply can land a rig whose rest pose faces +Y on the mirror image of its spot (seen on CC Jake with
    heading 180): move the whole rig so its hips start exactly on the spot"""
    sc = bpy.context.scene; sc.frame_set(1); bpy.context.view_layer.update()
    hb = next(n for n in ('Hips', 'mixamorig:Hips', 'CC_Base_Hip', 'Bip01 Pelvis') if n in arm.pose.bones)
    h = arm.matrix_world @ arm.pose.bones[hb].head
    d = Vector((x - h.x, y - h.y, 0))
    if d.length > 0.05:
        top = arm
        while top.parent is not None: top = top.parent
        top.location += d; bpy.context.view_layer.update(); print('PUT BACK', arm.name, tuple(round(v, 2) for v in d), flush=True)


def kiss_end(tl, at=None):
    """everyone's last line: Solo's own elbow-kiss phone clip, held to the end (nobody gets there)"""
    return tl.clip('my_elbow_kiss', 0.0, 2.9, at if at is not None else KISS_IN, blend=0.5, hold=END - (at or KISS_IN) - 2.4)


# ------------------------------------------------------------------ shape key helpers
def keys_on(objs, name, pts, contains=False):
    n = 0
    for o in objs:
        sk = o.data.shape_keys if o.type == 'MESH' else None
        if not sk: continue
        kbs = [kb for kb in sk.key_blocks if (name.lower() in kb.name.lower() if contains else kb.name == name)]
        for kb in kbs:
            for t, v in pts: kb.value = v; kb.keyframe_insert('value', frame=T(t))
            n += 1
    return n


def blinks(times, dur=0.17):
    p = [(0.0, 0.0)]
    for t in times: p += [(t - dur / 2, 0.0), (t, 1.0), (t + dur / 2, 0.0)]
    return p


def ease_all(objs):
    for o in objs:
        sk = o.data.shape_keys if o.type == 'MESH' else None
        if sk and sk.animation_data and sk.animation_data.action:
            for fc in sk.animation_data.action.fcurves:
                for kp in fc.keyframe_points: kp.interpolation = 'BEZIER'


def bonew(arm, name, tail=False):
    pb = arm.pose.bones[name]; return arm.matrix_world @ (pb.tail if tail else pb.head)


# ------------------------------------------------------------------ 1 HOST: frame 0 already straining to kiss his elbow
def host():
    import il_cast
    arm, ms = il_cast.host()
    BS._under_shirt(ms)
    tl = TL(0)
    tl.seq.add('my_elbow_kiss', start=1.2, end=2.9, blend=0.0, hold=1.3); tl.t = 3.0; tl.first = False   # straining from frame 1
    kiss_end(tl)
    import om_kiss
    res = run(arm, tl, 'host', k0=0, use=om_kiss.KISS_BODY)
    kiss_try(arm, ms, [(0.0, 0.0, 2.5, 3.1), (KISS_IN + 0.35, KISS_IN + 1.0, 99.0, 100.0)])
    s_ = [(0.0, 0.45), (2.6, 0.45), (3.2, 0.0), (KISS_IN + 0.6, 0.0), (KISS_IN + 1.1, 0.45), (END, 0.45)]
    BS.cc_face(ms, {'Eye_Squint_L': s_, 'Eye_Squint_R': s_, 'Brow_Drop_L': s_, 'Brow_Drop_R': s_,
                    'Eye_Blink': blinks([4.4, 9.0, 14.6, 21.0, 28.2, 36.0, 44.4, 52.6, 60.2, 68.0])})
    return dict(arm=arm, ms=ms, res=res, head='CC_Base_Head')


def kiss_try(arm, ms, windows):
    """om_kiss (one_in_a_million_short) re-aimed for a FAILED try: the elbow is pulled up and across toward his mouth
    but stops 6-8 cm short in front of his chin (the forearm folds up beside his head, no impossible twist). windows =
    [(rise, there, start lower, down)] in voice seconds"""
    import om_kiss
    om_kiss.ELBOW_OFF = Vector((0.02, -0.085, -0.075)); om_kiss.TWIST_DEG = 0.0
    w0 = windows[0]
    om_kiss.rig(arm, FPS, 0.0, kiss=w0, meshes=ms)
    pb = arm.pose.bones
    cons = [c for b in pb for c in b.constraints if c.name.startswith('kiss_')]
    share = {'kiss_shrug': 0.55}
    for w in windows[1:]:
        for c in cons:
            sc_ = share.get(c.name, 1.0)
            for t, v in ((w[0], 0.0), (w[1], sc_), (w[2], sc_), (w[3], 0.0)):
                c.influence = v; c.keyframe_insert('influence', frame=T(t))
    body = [m for m in ms if m.data.shape_keys and 'Mouth_Pucker' in m.data.shape_keys.key_blocks]
    for m in body:
        kb = m.data.shape_keys.key_blocks
        for w in windows[1:]:
            for nm, pk in (('Mouth_Pucker', 0.85), ('Eye_Squint_L', 0.5), ('Eye_Squint_R', 0.5)):
                if nm in kb:
                    for t, v in ((w[0] + 0.25, 0.0), (w[1], pk), (w[2], pk), (w[3], 0.0)): kb[nm].value = v; kb[nm].keyframe_insert('value', frame=T(t))
    for fc in arm.animation_data.action.fcurves:
        if 'constraints' in fc.data_path:
            for kp in fc.keyframe_points: kp.interpolation = 'BEZIER'


# ------------------------------------------------------------------ 2 PALM: left palm to the left shoulder, elbow stops it
def palm():
    import il_cast
    rig, body = il_cast.palm_woman()
    tl = TL(2)
    t0 = AN['palm'][0] - 0.35
    tl.clip('my_palm_shoulder_l', 2.0, 3.05, t0, blend=0.5, hold=AN['you1'][1] - t0 - 1.05 + 0.2)
    kiss_end(tl)
    res = run(rig, tl, 'palm', k0=2, rb=True)
    # the phone clip brings her hand up in front of her face; pull the wrist in to just in front of her left shoulder,
    # where a real arm stops (the elbow can't fold any further), fingertips at the shoulder's front
    fwd = Vector((math.sin(math.radians(SPOT['palm'][2])), -math.cos(math.radians(SPOT['palm'][2])), 0))
    lft = Vector((0, 0, 1)).cross(fwd).normalized()
    reach_ik(rig, 'Left', lambda: bonew(rig, 'LeftArm') + fwd * 0.13 + Vector((0, 0, 0.01)) - lft * 0.035,
             AN['palm'][0] + 0.15, AN['you1'][1] + 0.1, ramp=0.45)
    st = [(AN['elbow'][0] - 0.3, 0.0), (AN['elbow'][0], 0.45), (AN['you1'][1], 0.45), (AN['you1'][1] + 0.4, 0.0)]
    keys_on(body, 'BrowDown', st, contains=True); keys_on(body, 'EyeSquint', st, contains=True)
    keys_on(body, 'EyeBlink', blinks([2.2, 4.9, 10.6, 16.0, 23.4, 30.1, 38.4, 45.2, 53.0, 61.8, 69.4]), contains=True)
    ease_all(body)
    return dict(arm=rig, ms=list(body), body=body[0], res=res, head='Head')


# ------------------------------------------------------------------ 3 PINCH: nose clip on, hums, gives up (shrug)
def pinch():
    import il_cast
    root, arm, ms, clip = il_cast.pinch_teen()
    tl = TL(1)
    tl.clip('mx_shrugging', 0.1, 1.9, AN['cant1'][0] - 0.05, blend=0.45)
    kiss_end(tl)
    res = run(arm, tl, 'pinch', k0=1)
    head = [o for o in ms if o.name.startswith('AvatarHead')][0]
    lash = [o for o in ms if o.name.startswith('AvatarEyelashes')]
    hm0, hm1, h_end = AN['hum'][0] - 0.25, AN['hum'][0] + 0.05, AN['cant1'][0]
    for nm, v in (('mouthClose', 0.25), ('mouthPressLeft', 0.35), ('mouthPressRight', 0.35)):
        keys_on([head], nm, [(0.0, 0.0), (hm0, 0.0), (hm1, v), (h_end, v), (h_end + 0.3, 0.0)])
    keys_on([head], 'cheekPuff', [(0.0, 0.0), (hm0, 0.0), (hm1 + 0.15, 0.22), (h_end, 0.22), (h_end + 0.3, 0.0)])
    keys_on([head], 'browInnerUp', [(0.0, 0.0), (hm0, 0.0), (hm1 + 0.2, 0.3), (AN['humming'][1], 0.3), (AN['humming'][1] + 0.4, 0.0)])
    b = blinks([1.4, 4.9, 8.3, 16.8, 24.6, 33.0, 41.6, 50.2, 58.4, 66.9])
    keys_on([head] + lash, 'eyeBlinkLeft', b); keys_on([head] + lash, 'eyeBlinkRight', b)
    ease_all([head] + lash)
    return dict(root=root, arm=arm, ms=ms + [clip] + list(clip.children), res=res, clip=clip, head='mixamorig:Head', headmesh=head)


# ------------------------------------------------------------------ 4 SUB: index finger on her nose, then down to Subscribe
def sub():
    import il_cast, om_phone as P
    arm, meshes = il_cast.sub_man(); root = None
    forearm_to_wrist(arm)
    tl = TL(4)
    tl.clip('look_at_device', 0.0, 8.2, AN['index'][0] - 1.6, blend=0.6, hold=AN['difficult'][1] - (AN['index'][0] - 1.6) - 8.2 + 0.6)
    res = run(arm, tl, 'sub', k0=4)
    P.BUTTON_UV = (0.5, 1 - 800 / 1500)
    phone, scr, mat = P.make_phone('sub_phone')
    tex = REPO + 'blue_eyes_short/textures/'
    imgs = [n for n in mat.node_tree.nodes if n.type == 'TEX_IMAGE']
    imgs[0].image = bpy.data.images.load(tex + 'be_phone_red.png', check_existing=True)
    imgs[1].image = bpy.data.images.load(tex + 'be_phone_grey.png', check_existing=True)
    for n in imgs: n.interpolation = 'Cubic'
    fa = T(TAP - 1.0); sc = bpy.context.scene
    sc.frame_set(fa)
    P.straighten(arm, 'Left'); P.attach(arm, phone, fa)
    BS.thumb_hold(arm, P, os.environ.get('THUMB', '35,1,10,20'))
    P.grip(arm, phone, fa); P.key_fingers(arm, [1, LAST], 'Left')
    sc.frame_set(fa)
    P.point_pose(arm, 'Right', -P.CURL_SIGN); P.key_fingers(arm, [1, LAST], 'Right')
    # one IK target for the right index tip: the tip of her nose, then down and onto the button, then away
    nose = nose_tip(arm, meshes, 'CC_Base_Head')
    btn = C.link(bpy.data.objects.new('sub_btn', None)); btn.parent = phone
    u, v = P.BUTTON_UV; w, h = P.PW / 2 - 0.0035, P.PH / 2 - 0.006
    btn.location = Vector(((u * 2 - 1) * w, (v * 2 - 1) * h, P.PD / 2))
    tgt = C.link(bpy.data.objects.new('sub_tip', None))
    ik = arm.pose.bones['RightHandIndex3'].constraints.new('IK'); ik.target = tgt; ik.chain_count = 6; ik.use_tail = True
    n0, n1 = AN['nose3'][0] - 0.45, AN['nose3'][1] + 0.30          # tip on the nose
    m1 = AN['button'][0] - 0.10                                    # hovering 3 cm over the button
    ss = lambda u_: (lambda c: c * c * (3 - 2 * c))(min(1.0, max(0.0, u_)))
    for f in range(T(n0 - 0.6), T(TAP + 1.0) + 1):
        t = F_(f); sc.frame_set(f); bpy.context.view_layer.update()
        pn = nose.matrix_world.translation.copy(); pb_ = btn.matrix_world.translation.copy(); nz = phone.matrix_world.to_3x3() @ Vector((0, 0, 1))
        hover = pb_ + nz * 0.03
        if t <= n1: p = pn
        elif t <= m1: p = pn.lerp(hover, ss((t - n1) / (m1 - n1)))
        elif t <= TAP: p = hover.lerp(pb_ + nz * 0.007, ss((t - m1) / (TAP - m1)))
        elif t <= TAP + 0.15: p = pb_ + nz * 0.007
        else: p = (pb_ + nz * 0.007).lerp(pb_ + nz * 0.04, ss((t - TAP - 0.15) / 0.4))
        tgt.location = p; tgt.keyframe_insert('location', frame=f)
    for t, val in ((n0 - 0.6, 0.0), (n0, 1.0), (TAP + 0.4, 1.0), (TAP + 1.0, 0.0)):
        ik.influence = val; ik.keyframe_insert('influence', frame=T(t))
    P.screen_switch(mat, T(TAP) + 1)
    return dict(root=root, arm=arm, ms=list(meshes), res=res, phone=phone, screen=scr, nose=nose, head='CC_Base_Head')


def nose_tip(arm, meshes, head_bone, heading=None):
    """an empty on the tip of the nose (frontmost skin in front of the head, found on the posed mesh at frame 1),
    carried by the head bone"""
    sc = bpy.context.scene; sc.frame_set(1); bpy.context.view_layer.update()
    hb = arm.pose.bones[head_bone]; hm = arm.matrix_world @ hb.matrix
    hp = hm.translation; up = (hm.to_3x3() @ Vector((0, 1, 0))).normalized()
    dg = bpy.context.evaluated_depsgraph_get(); best = None
    for o in meshes:
        e = o.evaluated_get(dg); me = e.to_mesh()
        co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
        mw = np.array(e.matrix_world); co = co @ mw[:3, :3].T + mw[:3, 3]; e.to_mesh_clear()
        rel = co - np.array(hp); h_ = rel @ np.array(up)
        hd_ = SPOT['sub'][2] if heading is None else heading
        fwd_ = np.array([math.sin(math.radians(hd_)) * 1.0, -math.cos(math.radians(hd_)), 0.0])
        side = np.cross(np.array(up), fwd_)
        sel = (h_ > 0.04) & (h_ < 0.12) & (np.abs(rel @ side) < 0.012)
        if sel.any():
            i = np.argmax(np.where(sel, rel @ fwd_, -9)); cand = co[i]
            if best is None or (cand - hp) @ fwd_ > (best - hp) @ fwd_: best = cand
    e_ = C.link(bpy.data.objects.new(arm.name + '_nose', None))
    e_.location = Vector(best) + Vector(fwd_) * 0.004
    e_.parent = arm; e_.parent_type = 'BONE'; e_.parent_bone = head_bone
    bpy.context.view_layer.update(); e_.matrix_world = Matrix.Translation(Vector(best) + Vector(fwd_) * 0.004)
    print('NOSE tip', [round(v, 3) for v in best], flush=True)
    return e_


# ------------------------------------------------------------------ 5 RING: middle folded under, the ring finger won't lift
def ring():
    import rf_scene as RS
    x, y, h = SPOT['ring']
    RS.RNG = (x, y); RS.TABLE = (x - 0.12, y - 0.45); RS.TABLE_Z = 1.04
    RS.T = T; RS.F_ = F_; RS.LAST = LAST; RS.END = END
    nv = (99.0, 99.1)
    RS.AN = dict(RS.AN); RS.AN.update(and_=AN['fold'], lift=nv, ring=nv, finger1=nv, middle=(AN['middle1'][0], AN['middle1'][1] - 0.15),
                                       folded=AN['palm2'], under=AN['lift'], palm=AN['ring'],
                                       probably=(AN['middle2'][1] + 0.3, AN['middle2'][1] + 0.5))
    os.environ['RLIFT2'] = os.environ.get('RLIFT2', '14')     # it only twitches up a little: it's stuck
    import rf_set
    _tt = rf_set.tall_table
    def tt(at, top_z=1.02, w=0.72, d=0.62):
        T_ = _tt(at, top_z, w, d)
        for p in T_['parts']:                                   # legs standing on the rug start on its top
            if p.name.startswith('rf_tbl_leg') and floor_at(p.location.x, p.location.y) > 0:
                p.scale.z *= (top_z - 0.032 - RUG) / (top_z - 0.032); p.location.z += RUG / 2
        return T_
    rf_set.tall_table = tt
    _g = RS._ground
    def g2(arm, res, rb=False):
        fix_drift(res); _g(arm, res, rb)
    RS._ground = g2
    import rf_cast
    _lr = rf_cast.load_ring_man
    def lr(*a, **k):
        root, arm, ms = _lr(*a, **k); forearm_to_wrist(arm); return root, arm, ms
    rf_cast.load_ring_man = lr
    try:
        R = RS.ring_cc()
    finally:
        rf_cast.load_ring_man = _lr
    R['head'] = 'CC_Base_Head'
    hand_on_table(R['arm'], R['ms'], RS.TABLE_Z, AN['fold'][0] - 1.6, AN['middle2'][1] + 1.2)
    return R


def forearm_to_wrist(arm):
    """this import's forearm bones end 8 cm past the elbow, so IK on the forearm tail puts the wrist nowhere near its
    target; the tail is moved out to the wrist (the hand bone's head) along the bone's own line, so nothing else changes"""
    import bpy as _b
    _b.context.view_layer.objects.active = arm
    for o in _b.context.selected_objects: o.select_set(False)
    arm.select_set(True); _b.ops.object.mode_set(mode='EDIT')
    eb = arm.data.edit_bones
    for s_ in ('R', 'L'):
        fa = eb.get(f'CC_Base_{s_}_Forearm'); hd = eb.get({'R': 'RightHand', 'L': 'LeftHand'}[s_]) or eb.get(f'CC_Base_{s_}_Hand')
        if not fa or not hd: continue
        d = (fa.tail - fa.head).normalized(); w = hd.head - fa.head
        ang = math.degrees(d.angle(w.normalized()))
        if ang < 8: fa.tail = fa.head + d * w.length
        print('FOREARM', s_, 'angle to wrist', round(ang, 1), 'length', round((fa.tail - fa.head).length, 3), flush=True)
    _b.ops.object.mode_set(mode='OBJECT')


def hand_on_table(arm, ms, tz, t0, t1):
    """his body sways a little in the 80 s idle, which lifts the hand off the wood (the wrist target is fixed but the
    forearm turns): every frame of the beat the wrist target is nudged so the hand stays where it was at t0 and its
    lowest skin (heel, index, middle, little finger; not the ring finger, which lifts, nor the thumb) sits 1.5 mm on
    the wood"""
    sc = bpy.context.scene; tgt = bpy.data.objects['rng_wrist']
    body = [o for o in ms if o.name.startswith('CC_Base_Body')][0]
    gn = {g.index: g.name for g in body.vertex_groups}
    dom = [gn.get(max(v.groups, key=lambda g: g.weight).group, '') if v.groups else '' for v in body.data.vertices]
    sel = np.array([n == 'RightHand' or n.startswith(('RightHandIndex', 'RightHandMiddle', 'RightHandPinky')) for n in dom])
    hb = arm.pose.bones['RightHand']

    def low():
        dg = bpy.context.evaluated_depsgraph_get(); e = body.evaluated_get(dg); me = e.to_mesh()
        co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); mw = np.array(e.matrix_world)
        co = co.reshape(-1, 3)[sel] @ mw[:3, :3].T + mw[:3, 3]; e.to_mesh_clear(); return float(co[:, 2].min())
    sc.frame_set(T(t0)); bpy.context.view_layer.update()
    ref = (arm.matrix_world @ hb.head).copy(); worst = 0.0
    for f in range(T(t0), T(t1) + 1):
        sc.frame_set(f); bpy.context.view_layer.update()
        for it in range(4):
            hd = arm.matrix_world @ hb.head; dz = tz + 0.0015 - low()
            d = Vector((ref.x - hd.x, ref.y - hd.y, dz))
            if d.length < 0.0008: break
            tgt.location = tgt.location + d; bpy.context.view_layer.update()
        worst = max(worst, abs(tz + 0.0015 - low()))
        tgt.keyframe_insert('location', frame=f)
    for fc in tgt.animation_data.action.fcurves:
        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
    print('RING hand on table: worst miss mm', round(worst * 1000, 1), flush=True)


# ------------------------------------------------------------------ 6 TICK: tickles his own ribs, nothing happens; brain X-ray
def tick():
    import il_cast
    root, arm, ms = il_cast.tickle_teen()
    tl = TL(3); kiss_end(tl)
    res = run(arm, tl, 'tick', k0=3)
    t0, t1 = AN['tickle'][0] - 0.3, AN['ignores'][1] + 0.2
    hands_on_ribs(arm, ms, t0, t1, 'mixamorig:')
    head = [o for o in ms if o.name.startswith('AvatarHead')][0]
    lash = [o for o in ms if o.name.startswith('AvatarEyelashes')]
    b = blinks([2.6, 7.2, 12.0, 19.6, 26.4, 31.2, 34.6, 39.8, 47.0, 55.4, 63.0, 71.2])
    keys_on([head] + lash, 'eyeBlinkLeft', b); keys_on([head] + lash, 'eyeBlinkRight', b); ease_all([head] + lash)
    hm = [o for o in ms if o.name.startswith(('AvatarHead', 'AvatarEyelashes', 'AvatarEyebrows', 'AvatarHair', 'AvatarTeeth', 'AvatarLeftEye', 'AvatarRightEye', 'haircut'))]
    br = il_cast.brain_xray(arm, 'mixamorig:Head', hm, AN['brain1'][0] - 0.05, AN['ignores'][1] + 0.1, T, size=0.15, off=(0, 0.095, 0.01),
                          clear_keys=('hair', 'lash', 'eye', 'teeth'), pk_rim=0.96)   # face, eyes, hair gone: only the outline and the brain
    # his hair cards made see-through stack up past the light-path limit and render black: hide them for the X-ray
    for o in hm:
        if o.name.startswith(('haircut', 'AvatarEyelashes')):
            for f, v in ((1, False), (T(AN['brain1'][0] - 0.05 - 0.17), True), (T(AN['ignores'][1] + 0.1 + 0.12), False)):
                o.hide_render = v; o.keyframe_insert('hide_render', frame=f)
            for fc in o.animation_data.action.fcurves:
                for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'
    return dict(root=root, arm=arm, ms=ms + [br], res=res, head='mixamorig:Head', brain=br, headmesh=head)


def hands_on_ribs(arm, ms, t0, t1, P_='mixamorig:'):
    """both hands flat on the sides of his ribs (IK to targets on his own chest, carried by the chest bone), fingers
    wiggling in a gentle tickle; eased in and out. The arms otherwise follow the mocap idle."""
    sc = bpy.context.scene; sc.frame_set(T(t0)); bpy.context.view_layer.update()
    chest = P_ + 'Spine2'; spn = arm.pose.bones[chest]
    cm = arm.matrix_world @ spn.matrix
    body = [o for o in ms if 'Body' in o.name or 'body' in o.name or o.name.startswith('outfit_top')]
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    for o in body:
        gn = {g.index: g.name for g in o.vertex_groups}
        torso = [('Spine' in gn.get(max(v.groups, key=lambda g: g.weight).group, '')) if v.groups else False for v in o.data.vertices]
        e = o.evaluated_get(dg); me = e.to_mesh(); mw = e.matrix_world
        pts += [mw @ v.co for v, ok in zip(me.vertices, torso) if ok]; e.to_mesh_clear()      # chest skin only, not the arms
    pts = np.array([tuple(p) for p in pts])
    loc = np.array(cm.translation); R3 = cm.to_3x3().normalized()
    right_ax = np.array((R3 @ Vector((1, 0, 0))).normalized()); up_ax = np.array((R3 @ Vector((0, 1, 0))).normalized())
    tg = {}
    for side, sgn in (('Right', -1.0), ('Left', 1.0)):
        rel = pts - loc; h = rel @ up_ax; s_ = rel @ right_ax * sgn
        # the side of the chest at the chest bone's height: outermost skin point
        sel = (h > -0.05) & (h < 0.03)          # the ribs: level with the chest bone, not the waist
        if not sel.any(): sel = np.ones(len(pts), bool)
        i = np.argmax(np.where(sel, s_, -9)); p = Vector(pts[i])
        out = Vector(right_ax * sgn).normalized()
        print('RIBS', side, 'offset from chest bone (m)', round(float(s_[i]), 3), flush=True)
        e = C.link(bpy.data.objects.new(f'{arm.name}_rib_{side}', None)); e.location = p + out * 0.028
        e.parent = arm; e.parent_type = 'BONE'; e.parent_bone = chest
        bpy.context.view_layer.update(); e.matrix_world = Matrix.Translation(p + out * 0.028)
        fa = arm.pose.bones[P_ + side + 'ForeArm']
        ik = fa.constraints.new('IK'); ik.target = e; ik.chain_count = 2; ik.use_tail = True; ik.name = 'ribs'
        for t, v in ((t0 - 0.05, 0.0), (t0 + 0.45, 1.0), (t1 - 0.4, 1.0), (t1, 0.0)):
            ik.influence = v; ik.keyframe_insert('influence', frame=T(t))
        tg[side] = e
        # fingers: small fast curls (tickling) while the hands are on the ribs
        for k, fn in enumerate(('Index', 'Middle', 'Ring', 'Pinky')):
            for j in (1, 2):
                bn = f'{P_}{side}Hand{fn}{j}'
                if bn not in arm.pose.bones: continue
                b = arm.pose.bones[bn]; b.rotation_mode = 'XYZ'
                t = t0
                b.rotation_euler = (0, 0, 0); b.keyframe_insert('rotation_euler', frame=T(t0 - 0.1))
                while t < t1 - 0.3:
                    ph = (k * 0.07)
                    for dt, a in ((0.0 + ph, 8), (0.12 + ph, 34)):
                        b.rotation_euler = (math.radians(a) * (1 if j == 1 else 0.7), 0, 0); b.keyframe_insert('rotation_euler', frame=T(t + dt))
                    t += 0.24
                b.rotation_euler = (0, 0, 0); b.keyframe_insert('rotation_euler', frame=T(t1))
    return tg


# ------------------------------------------------------------------ 7 COAT: sits straight, tries to stand without leaning
def coat():
    import il_cast, il_set
    arm, ms = il_cast.coat_man(1.80)
    tl = TL(0, idle='sit')
    tl.clip('mx_sit_to_stand', 0.0, 0.55, AN['stand'][0], blend=0.4, hold=0.5)
    tl.idle(AN['cant2'][0])
    tl.clip('mx_shrugging', 0.1, 1.9, AN['cant2'][0], blend=0.45)
    tl.idle(KISS_IN + 0.5)
    tl.clip('my_elbow_kiss', 0.0, 2.9, KISS_IN, blend=0.5, hold=END - KISS_IN - 2.4)
    base = TL(0, idle='sit').idle(END)
    x, y, h = SPOT['coat']
    tl.idle(END)
    seq = Mix(base.seq, tl.seq, mixseq.UPPER)
    res = mocap.apply(arm, seq, start_frame=1, at=(x, y), heading=h, floor_z=floor_at(x, y))
    fix_drift(res)
    put_back(arm, x, y)
    import om_fix; om_fix.dejitter(res, 1.0)
    # the seat: lowest point of his buttocks/thighs over the whole clip, under his hips (he sits the whole video, so
    # mocap.fit_chair can't find standing frames to compare with)
    meshes = mocap.body_meshes(arm); labels = mocap.vertex_parts(meshes, step=1)
    seat_parts = np.array([mocap._part_group(l) in ('hips', 'thigh') for l in labels])
    fwd = Vector((math.sin(math.radians(h)), -math.cos(math.radians(h)), 0))
    sc = bpy.context.scene; tops = []; cs = []
    for f in range(1, LAST + 1, 24):
        sc.frame_set(f); P_ = mocap._eval_points(meshes, bpy.context.evaluated_depsgraph_get(), step=1)
        hp = bonew(arm, 'mixamorig:Hips'); rel = P_ - np.array(hp)
        sel = seat_parts & (np.hypot(rel[:, 0], rel[:, 1]) < 0.22)
        tops.append(P_[sel, 2].min()); cs.append(np.array(hp))
    top = float(min(tops)) - 0.002
    c = Vector(np.mean(cs, 0)) + fwd * 0.10
    print('COAT seat top', round(top, 3), 'centre', tuple(round(v, 2) for v in c), flush=True)
    yaw = math.atan2(fwd.y, fwd.x) + math.pi / 2
    root, cp = il_set.chair((c.x, c.y), yaw, seat_top=top, floor=floor_at(x, y))
    return dict(arm=arm, ms=ms, res=res, chair=root, chair_parts=cp, head='mixamorig:Head')


# ------------------------------------------------------------------ 8 SWAL: sips water and swallows
def swal():
    """no glass (the voice names none): she stands at the railing, breathes in, then swallows: a small chin dip with
    closed, pressed lips at each "swallow"; the swallow is shown by the camera on her neck and the overlay arrows"""
    import il_cast
    rig, body, H = il_cast.swallow_woman()
    tl = TL(5)
    kiss_end(tl)
    res = run(rig, tl, 'swal', k0=5, rb=True)
    for w_ in ('swallow1', 'swallow2'):
        mocap.nod(rig, res, T(AN[w_][0] + 0.02), count=1, deg=7.0, cycle=0.6, fps=FPS)
    sw = []
    for w_ in ('swallow1', 'swallow2'):
        a = AN[w_][0]; sw += [(a - 0.25, 0.0), (a, 0.7), (a + 0.45, 0.7), (a + 0.8, 0.0)]
    keys_on(body, 'MouthPress', sw, contains=True)
    br = AN['breathe'][0]
    keys_on(body, 'NoseSneer', [(br - 0.3, 0.0), (br + 0.1, 0.25), (br + 0.6, 0.0)], contains=True)
    keys_on(body, 'EyeBlink', blinks([3.1, 9.4, 17.0, 25.2, 33.6, 41.0, 46.4, 52.2, 58.8, 66.0, 72.4]), contains=True)
    ease_all(body)
    return dict(arm=rig, ms=list(body) + [H['scalp']] + list(H['hair']), body=body[0], res=res, head='Head')


def attach_glass(rig, g, frame):
    """the glass in whichever hand comes up to the mouth in the drinking clip: held by its body, upright when the hand
    is relaxed, fingers wrapped round it (their curl stops at the glass), Child Of the hand bone"""
    sc = bpy.context.scene; sc.frame_set(frame); bpy.context.view_layer.update()
    names = {s: next(n for n in (s + 'Hand', 'mixamorig:' + s + 'Hand') if n in rig.pose.bones) for s in ('Left', 'Right')}
    head = next(n for n in ('Head', 'mixamorig:Head') if n in rig.pose.bones)
    hz = bonew(rig, head).z
    side = min(names, key=lambda s: abs(bonew(rig, names[s]).z - hz))
    hb = rig.pose.bones[names[side]]
    M = rig.matrix_world @ hb.matrix
    mid = next(n for n in (side + 'HandMiddle1', 'mixamorig:' + side + 'HandMiddle1') if n in rig.pose.bones)
    pm = (M.translation + bonew(rig, mid)) / 2
    palm_n = (M.to_3x3() @ Vector((0, 0, 1))).normalized()
    g.parent = rig; g.parent_type = 'BONE'; g.parent_bone = names[side]
    bpy.context.view_layer.update()
    up = (M.to_3x3() @ Vector((0, 1, 0))).normalized()      # along the hand (fingers)
    Rg = Matrix((palm_n.cross(up).normalized(), palm_n, up)).transposed()  # glass axis ~ across the palm
    g.matrix_world = Matrix.Translation(pm + palm_n * 0.045 - up * 0.02) @ Matrix.Rotation(0, 4, 'Z')
    print('GLASS in', side, 'hand', flush=True)
    return side


def reach_ik(rig, side, goal, t0, t1, ramp=0.4):
    """bring the wrist (hand bone head) to goal() between t0 and t1 (eased in/out over `ramp` s), for rigs whose bone
    tails don't sit on the next joint: IK on the hand's tail (hand, forearm, upper arm), target found per frame by a few
    fixed-point steps on the miss of the hand's head"""
    sc = bpy.context.scene
    hb_n = next(n for n in (side + 'Hand', 'mixamorig:' + side + 'Hand') if n in rig.pose.bones)
    tgt = C.link(bpy.data.objects.new(f'reach_{rig.name}_{side}', None))
    ik = rig.pose.bones[hb_n].constraints.new('IK'); ik.target = tgt; ik.chain_count = 3; ik.use_tail = True
    ik.influence = 0.0
    ss = lambda u_: (lambda c: c * c * (3 - 2 * c))(min(1.0, max(0.0, u_)))
    for f in range(T(t0 - ramp), T(t1 + ramp) + 1):
        t = F_(f); w = ss((t - (t0 - ramp)) / ramp) * (1 - ss((t - t1) / ramp))
        sc.frame_set(f); ik.influence = 0.0; bpy.context.view_layer.update()
        g_ = goal(); hd = rig.matrix_world @ rig.pose.bones[hb_n].head
        tail = rig.matrix_world @ rig.pose.bones[hb_n].tail
        tgt.location = tail + (g_ - hd)
        if w > 0.05:
            ik.influence = w; want = hd.lerp(g_, w)
            for _ in range(8):
                bpy.context.view_layer.update()
                miss = want - rig.matrix_world @ rig.pose.bones[hb_n].head
                if miss.length < 0.002: break
                tgt.location = tgt.location + miss / max(w, 0.3)
        tgt.keyframe_insert('location', frame=f)
        ik.influence = w; ik.keyframe_insert('influence', frame=f)
    ik.influence = 0.0; ik.keyframe_insert('influence', frame=1)
    return tgt


def sip(rig, meshes, g, side, t0, t1):
    """while she drinks, the glass rim sits on her lower lip: IK on her arm (wrist target keyed every frame so the rim
    point nearest the mouth lands 3 mm in front of the lips); the hand keeps the clip's rotation"""
    sc = bpy.context.scene
    head = next(n for n in ('Head', 'mixamorig:Head') if n in rig.pose.bones)
    nose = nose_tip(rig, meshes, head, heading=SPOT['swal'][2])
    fa_n = next(n for n in (side + 'ForeArm', 'mixamorig:' + side + 'ForeArm') if n in rig.pose.bones)
    hb_n = next(n for n in (side + 'Hand', 'mixamorig:' + side + 'Hand') if n in rig.pose.bones)
    tgt = C.link(bpy.data.objects.new('swal_wrist', None))
    # this rig's bone tails don't sit on the next joint: the IK end is the hand's tail, and the target is found by a few
    # fixed-point steps (move the target by the rim's miss) so the rim itself lands on the lip
    ik = rig.pose.bones[hb_n].constraints.new('IK'); ik.target = tgt; ik.chain_count = 3; ik.use_tail = True
    ik.influence = 0.0
    rim = [Vector((0.04 * math.cos(a), 0.04 * math.sin(a), 0.12)) for a in np.linspace(0, 2 * math.pi, 24, endpoint=False)]
    fwd = Vector((math.sin(math.radians(SPOT['swal'][2])), -math.cos(math.radians(SPOT['swal'][2])), 0))
    ss = lambda u_: (lambda c: c * c * (3 - 2 * c))(min(1.0, max(0.0, u_)))
    for f in range(T(t0 - 0.6), T(t1 + 0.6) + 1):
        t = F_(f); w = ss((t - (t0 - 0.6)) / 0.6) * (1 - ss((t - t1) / 0.6))
        sc.frame_set(f); ik.influence = 0.0; bpy.context.view_layer.update()
        tail = rig.matrix_world @ rig.pose.bones[hb_n].tail
        lips = nose.matrix_world.translation + Vector((0, 0, -0.038)) + fwd * -0.004
        rpf = lambda: min((g.matrix_world @ p for p in rim), key=lambda p: (p - lips).length)
        tgt.location = tail + (lips + fwd * 0.003 - rpf())
        if w > 0.01:
            ik.influence = w
            for _ in range(5):
                bpy.context.view_layer.update(); tgt.location = tgt.location + (lips + fwd * 0.003 - rpf()) * w
        tgt.keyframe_insert('location', frame=f)
        ik.influence = w; ik.keyframe_insert('influence', frame=f)
    ik.influence = 0.0; ik.keyframe_insert('influence', frame=1)
    return tgt


# ------------------------------------------------------------------ 9 SNZ: eyes wide open, the sneeze shuts them
def snz():
    import il_cast
    arm, ms = il_cast.sneeze_man()
    BS._under_shirt(ms)
    tl = TL(6); kiss_end(tl)
    import om_kiss
    res = run(arm, tl, 'snz', k0=6, use=om_kiss.KISS_BODY)
    kiss_try(arm, ms, [(KISS_IN + 0.45, KISS_IN + 1.1, 99.0, 100.0)])
    snap = AN['body'][0] + 0.05
    mocap.nod(arm, res, T(snap - 0.05), count=1, deg=16.0, cycle=0.55, fps=FPS)
    BS.cc_face(ms, {'Eye_Wide_L': [(AN['eyes1'][0] - 0.3, 0.0), (AN['eyes1'][0], 0.55), (snap - 0.12, 0.6), (snap, 0.0)],
                    'Eye_Wide_R': [(AN['eyes1'][0] - 0.3, 0.0), (AN['eyes1'][0], 0.55), (snap - 0.12, 0.6), (snap, 0.0)],
                    'Brow_Raise_Inner_L': [(AN['open_'][0], 0.0), (snap - 0.3, 0.5), (snap, 0.0)],
                    'Brow_Raise_Inner_R': [(AN['open_'][0], 0.0), (snap - 0.3, 0.5), (snap, 0.0)],
                    'Mouth_Open': [(snap - 0.65, 0.0), (snap - 0.12, 0.35), (snap + 0.02, 0.05), (snap + 0.5, 0.0)],
                    'Nose_Sneer_L': [(snap - 0.5, 0.0), (snap - 0.05, 0.6), (snap + 0.4, 0.0)],
                    'Nose_Sneer_R': [(snap - 0.5, 0.0), (snap - 0.05, 0.6), (snap + 0.4, 0.0)],
                    'Eye_Blink': [(0.0, 0.0)] + blinks([3.6, 10.2, 18.8, 27.0, 35.4, 43.2, 50.6])[1:] +
                                 [(snap - 0.04, 0.0), (snap + 0.03, 1.0), (AN['shuts'][1] + 0.12, 1.0), (AN['shuts'][1] + 0.42, 0.0)] +
                                 blinks([63.4, 71.0])[1:]})
    return dict(arm=arm, ms=ms, res=res, head='CC_Base_Head', snap=snap)


# ------------------------------------------------------------------ 10 ELB: hands behind her back, the elbows won't meet
def elb():
    import il_cast
    root, arm, ms = il_cast.elbows_girl()
    tl = TL(7)
    tl.clip('my_elbows_back', 4.0, 6.2, AN['hands'][0] - 0.1, blend=0.6, hold=AN['far'][1] - AN['hands'][0] - 2.0)
    kiss_end(tl)
    res = run(arm, tl, 'elb', k0=7, use=mixseq.ARMS)
    # the phone clip tracks arms hidden behind the body badly (hands came out at her sides): the hands are put behind
    # her lower back with IK (targets carried by her hips), the elbows pulled back toward each other as far as the
    # shoulders let them (they stay about a hand apart)
    elbows_back_ik(arm, AN['hands'][0] + 0.1, AN['far'][1] + 0.3)
    return dict(root=root, arm=arm, ms=ms, res=res, head='Head')


def elbows_back_ik(arm, t0, t1):
    sc = bpy.context.scene; sc.frame_set(T(t0 + 0.6)); bpy.context.view_layer.update()
    pb = arm.pose.bones; hips = 'Hips'
    fwd = Vector((math.sin(math.radians(SPOT['elb'][2])), -math.cos(math.radians(SPOT['elb'][2])), 0))
    lft = Vector((0, 0, 1)).cross(fwd).normalized()
    hp = bonew(arm, hips); sp = bonew(arm, 'Spine1')
    for side, sg in (('Left', 1.0), ('Right', -1.0)):
        sh = bonew(arm, side + 'Arm')
        wr = C.link(bpy.data.objects.new(f'elb_wrist_{side}', None))
        wr.parent = arm; wr.parent_type = 'BONE'; wr.parent_bone = hips; bpy.context.view_layer.update()
        wr.matrix_world = Matrix.Translation(hp.lerp(sp, 0.35) - fwd * 0.16 + lft * sg * 0.045)
        po = C.link(bpy.data.objects.new(f'elb_pole_{side}', None))
        po.parent = arm; po.parent_type = 'BONE'; po.parent_bone = hips; bpy.context.view_layer.update()
        po.matrix_world = Matrix.Translation(sh - fwd * 0.55 + lft * sg * 0.10 - Vector((0, 0, 0.20)))
        ik = pb[side + 'ForeArm'].constraints.new('IK'); ik.target = wr; ik.pole_target = po; ik.chain_count = 2; ik.use_tail = True
        ik.pole_angle = math.radians(-90); ik.name = 'elb_back'
        for t, v in ((t0 - 0.1, 0.0), (t0 + 0.7, 1.0), (t1 - 0.5, 1.0), (t1, 0.0)):
            ik.influence = v; ik.keyframe_insert('influence', frame=T(t))
        cr = pb[side + 'Hand'].constraints.new('DAMPED_TRACK') if False else None
    bpy.context.view_layer.update()
    print('ELB elbows apart (m)', round((bonew(arm, 'LeftForeArm') - bonew(arm, 'RightForeArm')).length, 3), flush=True)


# ------------------------------------------------------------------ 11 MIR: in front of the mirror, eyes jump left/right
def mir():
    import il_cast, il_set
    rig, body = il_cast.mirror_woman()
    tl = TL(1); kiss_end(tl)
    res = run(rig, tl, 'mir', k0=1, rb=True)
    root, obs = il_set.mirror(MIRROR, math.pi / 2, height=1.95)     # the glass faces +X, toward her
    # saccades: hold, jump in 3 frames, hold (the eyes never glide)
    js = [AN['left3'][0] - 0.25, AN['right'][0] + 0.02, AN['never'][0] + 0.25, AN['move3'][0] - 0.1,
          AN['vision'][0] + 0.2, AN['jump'][0] - 0.1]
    look = [(0.0, 0)]
    side = -1
    for t in js:
        look += [(t, -side), (t + 0.12, side)]; side = -side
    lo_l, lo_r = [], []
    for t, s in look:
        lo_l.append((t, max(0.0, s) * 0.7)); lo_r.append((t, max(0.0, -s) * 0.7))
    # her eyes to HER left = eyeLookOutLeft + eyeLookInRight; to her right = eyeLookInLeft + eyeLookOutRight
    keys_on(body, 'EyeLookOutLeft', lo_l, contains=True); keys_on(body, 'EyeLookInRight', lo_l, contains=True)
    keys_on(body, 'EyeLookInLeft', lo_r, contains=True); keys_on(body, 'EyeLookOutRight', lo_r, contains=True)
    for o in body:
        sk = o.data.shape_keys
        if sk and sk.animation_data and sk.animation_data.action:
            for fc in sk.animation_data.action.fcurves:
                if 'Look' in fc.data_path:
                    for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
    keys_on(body, 'EyeBlink', blinks([1.8, 8.6, 15.2, 22.6, 30.8, 38.0, 46.2, 54.6, 61.6, 74.6]), contains=True)
    # this rig's head bone points anywhere: the brain goes 8.5 cm straight up from the head joint, 1 cm forward
    fw_ = Vector((math.sin(math.radians(SPOT['mir'][2])), -math.cos(math.radians(SPOT['mir'][2])), 0))
    br = il_cast.brain_xray(rig, 'Head', body, AN['brain2'][0] - 0.05, AN['jump'][1] + 0.2, T, size=0.14, off=(0, 0.10, 0.01),
                            off_world=Vector((0, 0, 0.085)) + fw_ * 0.012,
                            mat_keys=('head', 'hair', 'opacity', 'lash', 'brow'), clear_keys=('hair', 'opacity'))
    return dict(arm=rig, ms=list(body) + [br], body=body[0], res=res, mirror=root, head='Head', brain=br)


CAST = dict(host=host, palm=palm, pinch=pinch, sub=sub, ring=ring, tick=tick, coat=coat, swal=swal, snz=snz, elb=elb, mir=mir)
