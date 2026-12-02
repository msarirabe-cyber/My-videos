"""SCENE 6 shots 3-6 (7.70-16.50 s), added onto scene6.build(). The standing protest: x -9..-3 on the road.
3a 7.70-9.70 (f232-292): macro slide along the bowl of clippings in his hand, tilt up as he picks one and eats
             it (mouth at 9.3), chewing.                                  FOCUS: the clippings -> eating
3b 9.70-10.70 (f293-322): HARD CUT macro: fingers hold one big curved clipping up in front of the lens. FOCUS: the clipping
4  10.70-12.70 (f323-382): passerby with shopping bags looks at the crowd, confused, shrugs at 11.9; reveal pan to
             the crowd behind him.                                          FOCUS: the passerby
5  12.70-14.00 (f383-421): close on the leader: looks at his blank sign, flips it (blank too), sheepish shrug. FOCUS: leader
6  14.00-16.50 (f422-496): crowd chants, fists/signs up, chewing; one holds a clipping up; crane up to the end. FOCUS: crowd"""
import sys, math, os
sys.path.insert(0, '/home/user/My-videos/iq30_video/scripts68')
sys.path.insert(0, '/home/user/My-videos/mocap')
import bpy, numpy as np
from mathutils import Vector, Matrix
from common import *
import mocap, sets as S, props68 as P, cast as C, toeprops as T, hand as H
import scene6 as S6
from scene6 import sec, FPS, upright, cam_path, add_blinks, blink_texture, hand_grip

SH3A, SH3B, SH4, SH5, SH6 = (232, 292), (293, 322), (323, 382), (383, 421), (422, 496)
END = 496

# face boxes (0..1 of the atlas, y down) per body
FACE = {
    'hs': dict(eye=(0.39, 0.728, 0.475, 0.77), brow=(0.392, 0.712, 0.47, 0.728), mouth=(0.448, 0.872, 0.502, 0.896)),
    'm02': dict(eye=(0.025, 0.146, 0.075, 0.163), brow=(0.025, 0.133, 0.078, 0.143), mouth=(0.0, 0.224, 0.053, 0.24)),
}


# ---------------------------------------------------------------- face texture variants (own texture, PS1 style)
def face_variant(src, name, body, mouth_open=0.0, brows_up=0):
    from PIL import Image, ImageDraw
    im = Image.open(src).convert('RGB')
    W, H = im.size
    fb = FACE[body]
    if brows_up:
        x0, y0, x1, y1 = [int(v * s) for v, s in zip(fb['brow'], (W, H, W, H))]
        brow = im.crop((x0, y0, x1, y1))
        skin = im.getpixel((x0 + (x1 - x0) // 2, max(0, y0 - (y1 - y0) - 2)))
        ImageDraw.Draw(im).rectangle([x0, y0, x1 - 1, y1 - 1], fill=skin)
        im.paste(brow, (x0, y0 - brows_up))
    if mouth_open > 0:
        x0, y0, x1, y1 = [int(v * s) for v, s in zip(fb['mouth'], (W, H, W, H))]
        cy = (y0 + y1) / 2
        h = (y1 - y0) * (0.4 + 0.9 * mouth_open)
        d = ImageDraw.Draw(im)
        lip = im.getpixel(((x0 + x1) // 2, int(y0 + (y1 - y0) * 0.2)))
        d.ellipse([x0 - (x1 - x0), cy - h / 2, x1 + (x1 - x0) * 0.6, cy + h / 2], fill=lip)
        d.ellipse([x0 - (x1 - x0) * 0.8, cy - h / 3, x1 + (x1 - x0) * 0.4, cy + h / 3], fill=(60, 20, 22))
    out = os.path.join(TEXCACHE, name + '.png')
    im.save(out)
    return out


def face_track(mesh, body, keys, blinks=()):
    """keys: [(frame, variant_name)] with variant in {'neutral','chew','confused','sheepish'}; constant swaps.
    Blinks are an extra swap (eyes closed)."""
    m = mesh.data.materials[0]
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    base = next(n for n in nt.nodes if n.type == 'TEX_IMAGE')
    src = base.image.filepath
    var = {'neutral': src,
           'chew': face_variant(src, mesh.name + '_chew', body, mouth_open=0.6),
           'confused': face_variant(src, mesh.name + '_conf', body, mouth_open=0.25, brows_up=3),
           'sheepish': face_variant(src, mesh.name + '_sheep', body, brows_up=3)}
    if blinks:
        var['blink'] = blink_texture(src, mesh.name + '_blink', FACE[body]['eye'])
    names = list(var)
    uvsrc = base.inputs['Vector'].links[0].from_node if base.inputs['Vector'].links else None
    prev = None
    nodes = []
    for i, n in enumerate(names):
        t = nt.nodes.new('ShaderNodeTexImage')
        t.image = bpy.data.images.load(var[n], check_existing=True)
        t.interpolation = 'Closest'
        if uvsrc:
            nt.links.new(uvsrc.outputs[0], t.inputs['Vector'])
        nodes.append(t)
    # chain of mixes driven by one integer-like value 'face' (0..n-1)
    val = nt.nodes.new('ShaderNodeValue')
    val.name = 'FaceIdx'
    cur = nodes[0].outputs['Color']
    for i in range(1, len(nodes)):
        cmp_ = nt.nodes.new('ShaderNodeMath')
        cmp_.operation = 'COMPARE'
        cmp_.inputs[1].default_value = float(i)
        cmp_.inputs[2].default_value = 0.1
        nt.links.new(val.outputs[0], cmp_.inputs[0])
        mx = nt.nodes.new('ShaderNodeMix')
        mx.data_type = 'RGBA'
        nt.links.new(cmp_.outputs[0], mx.inputs[0])
        nt.links.new(cur, mx.inputs[6])
        nt.links.new(nodes[i].outputs['Color'], mx.inputs[7])
        cur = mx.outputs[2]
    nt.links.new(cur, bsdf.inputs['Base Color'])
    o = val.outputs[0]
    seq = [(f, names.index(n)) for f, n in keys]
    for b in blinks:
        seq += [(b, names.index('blink')), (b + 4, None)]
    seq.sort()
    cur_face = 0
    o.default_value = 0
    o.keyframe_insert('default_value', frame=1)
    for f, idx in seq:
        if idx is None:   # end of blink -> back to the last non-blink face
            idx = cur_face
        elif names[idx] != 'blink':
            cur_face = idx
        o.default_value = idx
        o.keyframe_insert('default_value', frame=f)
    for fc in nt.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = 'CONSTANT'


# ---------------------------------------------------------------- mocap composition
SIDE_BONES = {s: tuple(s + b for b in ('Shoulder', 'Arm', 'ForeArm', 'Hand')) for s in ('Left', 'Right')}


def compose(arm, f0, nfr, at, heading, base_items, overrides=(), floor_z=0.0, name='act'):
    """base_items: [(clip, start, end, blend, speed)] for the whole body. overrides: [(side, [(clip,start,end,blend,speed)])]
    -> that arm comes from the other sequence, re-expressed on the base chest. Returns (res, T, M, hips)."""
    def seq(items):
        s = mocap.Sequence(FPS)
        for it in items:
            c, a, b_, bl, sp = it[:5]
            hold = it[5] if len(it) > 5 else 0.0
            if c == 'look_at_device' and b_ > 7.0:   # the actor lowers his hands after 7.0 s: stop there and hold
                hold += b_ - 7.0
                b_ = 7.0
            s.add(c, start=a, end=b_, blend=bl, speed=sp, hold=hold)
        return s
    rb = mocap.apply(arm, seq(base_items), start_frame=f0, at=at, heading=heading, floor_z=floor_z, name=name + '_b')
    T_ = rb.T
    M, hips = rb.M, rb.hips
    ch = T_.j('Spine2') if T_.j('Spine2') is not None else T_.j('Spine1')
    for side, items in overrides:
        ro = mocap.apply(arm, seq(items), start_frame=f0, at=at, heading=heading, floor_z=floor_z, plant_feet=False, name=name + '_o')
        n = min(len(M), len(ro.M))
        M, hips = M[:n], hips[:n]
        rel = M[:, ch] @ np.swapaxes(ro.M[:n, ch], -1, -2)
        for bn in SIDE_BONES[side]:
            i = T_.j(bn)
            if i is not None:
                M[:, i] = rel @ ro.M[:n, i]
        for i, bname in enumerate(T_.bnames):
            if (side + 'Hand') in bname and bname not in SIDE_BONES[side]:
                M[:, i] = rel @ ro.M[:n, i]
    M = M[:nfr] if len(M) >= nfr else np.concatenate([M, np.repeat(M[-1:], nfr - len(M), 0)])
    hips = hips[:nfr] if len(hips) >= nfr else np.concatenate([hips, np.repeat(hips[-1:], nfr - len(hips), 0)])
    M = upright(T_, M, hips)
    rb.M, rb.hips = M, hips
    return rb, T_


def palm_up(T_, rb, side, k0, k1, sign=1.0):
    """Twist the forearm (hand + fingers, world rotations) so the palm faces up, clamped to 85 deg."""
    Pp = mocap.target_fk(T_, rb.M, rb.hips)
    H = Pp[:, T_.map[side + 'Hand']]
    el = Pp[:, T_.map[side + 'ForeArm']]
    ix = [i for i, n in enumerate(T_.bnames) if (side + 'Hand') in n and any(k in n for k in ('Thumb', 'Index', 'Middle', 'Ring', 'Pinky'))]
    gi = lambda key: next(i for i, n in enumerate(T_.bnames) if n.endswith(side + 'Hand' + key + '1'))
    d = Pp[:, gi('Middle')] - H
    a = Pp[:, gi('Index')] - Pp[:, gi('Pinky')]
    n = np.cross(d, a) * sign
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    ax = H - el
    ax /= np.linalg.norm(ax, axis=1, keepdims=True)
    hi = T_.map[side + 'Hand']
    for k in range(k0, min(k1, len(rb.M))):
        # angle about the forearm axis that turns n toward +Z
        z = np.array([0, 0, 1.0])
        np_ = n[k] - ax[k] * n[k].dot(ax[k])
        zp = z - ax[k] * z.dot(ax[k])
        if np.linalg.norm(np_) < 1e-6 or np.linalg.norm(zp) < 1e-6:
            continue
        np_ /= np.linalg.norm(np_)
        zp /= np.linalg.norm(zp)
        ang = math.atan2(np.cross(np_, zp).dot(ax[k]), np_.dot(zp))
        ang = max(-math.radians(85), min(math.radians(85), ang))
        R = S6._rot(ax[k], ang)
        for i in [hi] + ix:
            rb.M[k, i] = R @ rb.M[k, i]


def write(rb, T_, f0, name, floor_z=0.0):
    r_ = S6.finish(rb.T.arm, T_, rb.M, rb.hips, f0, name, floor_z=floor_z)
    rb.M, rb.hips, rb.action = r_.M, r_.hips, r_.action


def chest_frame(T_, M, hips):
    Pp = mocap.target_fk(T_, M, hips)
    ch = Pp[:, T_.j('Spine2') if T_.j('Spine2') is not None else T_.j('Spine1')]
    l = Pp[:, T_.map['LeftUpLeg']] - Pp[:, T_.map['RightUpLeg']]
    l[:, 2] = 0
    l /= np.linalg.norm(l, axis=1, keepdims=True)
    l = mocap.smooth(l, 8.0)
    l /= np.linalg.norm(l, axis=1, keepdims=True)
    f = np.cross(l, [0, 0, 1.0])
    return Pp, mocap.smooth(ch, 3.0), f, l


def stick_ik(T_, rb, side='Right', fwd=0.37, lat=-0.04, dz=-0.10, both=True, active=None):
    """Put the wrist(s) on a vertical stick in front of the chest; returns stick base world points [F,3]
    (stick axis point at the right-hand grip height). active: optional [F] 0..1 weight for blending the IK in/out."""
    rb.M = mocap.fix_arms(T_, rb.M, rb.hips, mocap.capsule_radii(T_), max_deg=45)   # elbows out of the torso first
    Pp, ch, f, l = chest_frame(T_, rb.M, rb.hips)
    axis = ch + f * fwd + l * lat
    F = len(axis)
    w = np.ones(F) if active is None else np.asarray(active)
    rt = axis + np.array([0, 0, dz]) - f * 0.065
    P0 = Pp[:, T_.map['RightHand']]
    rb.M = mocap.arm_ik(T_, rb.M, rb.hips, 'Right', P0 + (rt - P0) * w[:, None], Pp)
    if both:
        Pp = mocap.target_fk(T_, rb.M, rb.hips)
        lt = axis + np.array([0, 0, dz + 0.26]) - f * 0.065
        P1 = Pp[:, T_.map['LeftHand']]
        rb.M = mocap.arm_ik(T_, rb.M, rb.hips, 'Left', P1 + (lt - P1) * w[:, None], Pp)
    return axis + np.array([0, 0, dz]), f, l


def key_stick(obj, f0, base, f, l, spin=None, drop=0.45):
    lm = l.mean(0)
    lm /= np.linalg.norm(lm)
    for k in range(len(base)):
        ang = 0.0 if spin is None else spin[k]
        Rz = Matrix.Rotation(ang, 3, 'Z')
        R = Matrix((tuple(lm), tuple(np.cross([0, 0, 1.0], lm)), (0, 0, 1))).transposed() @ Rz
        m = R.to_4x4()
        m.translation = Vector(base[k]) - Vector((0, 0, drop))
        obj.matrix_world = m
        obj.keyframe_insert('location', frame=f0 + k)
        obj.keyframe_insert('rotation_euler', frame=f0 + k)


def attach(obj, arm, bone, frame):
    """Child Of the hand bone, keeping obj's current world transform at `frame`."""
    sc = bpy.context.scene
    sc.frame_set(frame)
    mw = obj.matrix_world.copy()
    pb = arm.pose.bones[bone]
    c = obj.constraints.new('CHILD_OF')
    c.target = arm
    c.subtarget = bone
    c.inverse_matrix = (arm.matrix_world @ pb.matrix).inverted()
    obj.matrix_world = mw
    return c


def hand_point(arm, side, frame, along=0.55):
    """Palm centre of a hand (world) at frame - between the wrist and the finger roots."""
    sc = bpy.context.scene
    sc.frame_set(frame)
    pre = 'mixamorig:%sHand' % side
    pb = arm.pose.bones.get(pre)
    if pb is None:
        pb = next(p for p in arm.pose.bones if p.name.lower().endswith(side.lower() + 'hand'))
    mid = arm.pose.bones.get(pre + 'Middle1')
    head = arm.matrix_world @ pb.head
    tip = arm.matrix_world @ (mid.head if mid else pb.tail)
    return head.lerp(tip, along), pb.name


# ---------------------------------------------------------------- props
def shopping_bag(name, color=(0.62, 0.45, 0.28)):
    """Paper shopping bag 32x18x40 cm with two rope handles (blank, no print)."""
    m = mat(name + 'Paper', color, rough=0.85)
    body = P._box(name, (0.32, 0.18, 0.40), (0, 0, -0.42), m, bevel=0.006)
    for sx in (-1, 1):
        bpy.ops.curve.primitive_bezier_circle_add(radius=0.06)
        h = bpy.context.object
        h.data.bevel_depth = 0.004
        h.rotation_euler = (math.radians(90), 0, 0)
        h.scale = (1, 1.4, 1)
        h.location = (0, sx * 0.0, -0.18)
        h.data.materials.append(mat(name + 'Rope', (0.12, 0.10, 0.08), rough=0.7))
        h.parent = body
        h.matrix_parent_inverse = body.matrix_world.inverted()
        break
    return body


def pole_stand(loc):
    """Heavy round base (rubber tyre-type) that the giant-foot pole stands in while they protest."""
    base = P._cyl('PoleBase', 0.32, 0.14, (loc[0], loc[1], 0.07), mat('BaseRubber', (0.05, 0.05, 0.05), rough=0.8), verts=32, bevel=0.02)
    return base


def build():
    sc = S6.build()
    sc.frame_end = END
    px = -6.0   # standing protest centre (on the road)

    # ---------- the standing crowd (5) facing -Y (toward the camera side of the street)
    crowd = []
    spots = [(C.CAST[0], (px, -0.6)), (C.CAST[1], (px - 2.7, 1.9)), (C.CAST[2], (px + 1.5, 1.6)),
             (C.CAST[3], (px + 0.95, 0.45)), (C.CAST[4], (px - 2.0, 0.1))]
    for k, (ent, at) in enumerate(spots):
        a, m = C.make(ent, loc=(at[0], at[1], 0))
        crowd.append((ent, a, m, at))
    nfr_all = END - SH3A[0] + 1
    f0 = SH3A[0]

    # leader (crowd[0]): idle with sign (look_at_device both hands) -> shot 5 flip + sheepish shrug -> shot 6 cheer
    ent, la, lm, at = crowd[0]
    t5 = (SH5[0] - f0) / FPS
    t6 = (SH6[0] - f0) / FPS
    rl, Tl = compose(la, f0, nfr_all, at, 0,
                     [('idle_still', 1.5, 1.5 + t5 + 0.5, 0.3, 1.0), ('shrug', 0.3, 1.7, 0.3, 1.0), ('cheer', 3.0, 4.5, 0.5, 0.65)],
                     overrides=[('Right', [('look_at_device', 2.0, 2.0 + t6 + 0.4, 0.3, 1.0), ('cheer', 3.0, 4.5, 0.5, 0.65)]),
                                ('Left', [('look_at_device', 2.0, 2.0 + t5 + 0.5, 0.3, 1.0), ('shrug', 0.3, 1.7, 0.3, 1.0), ('cheer', 3.0, 4.5, 0.5, 0.65)])],
                     name='lead_stand')
    F = len(rl.M)
    w = np.ones(F)
    k6 = int(t6 * FPS)
    w[k6:] = 0.5 + 0.5 * np.cos(np.clip(np.arange(F - k6) / 20.0, 0, 1) * np.pi)            # the sign is lifted with the cheer: IK eases out
    w_left = w.copy()
    k5 = int(t5 * FPS) + 9
    w_left[k5:] = 0                                                  # left hand lets go for the shrug
    w_left[k5 - 9:k5] = np.linspace(1, 0, 9)
    base, ff, ll = stick_ik(Tl, rl, both=False, active=w, lat=-0.30, fwd=0.34)
    Pp = mocap.target_fk(Tl, rl.M, rl.hips)
    Pp2, ch, f_, l_ = chest_frame(Tl, rl.M, rl.hips)
    lt = base + np.array([0, 0, 0.26]) - f_ * 0.065
    P1 = Pp[:, Tl.map['LeftHand']]
    rl.M = mocap.arm_ik(Tl, rl.M, rl.hips, 'Left', P1 + (lt - P1) * w_left[:, None], Pp)
    # he looks at his sign (to his right) 12.70-13.40: small head/neck turn on top of the mocap
    look = np.zeros(F)
    a_, b_, c_ = sec(12.6) - f0, sec(12.85) - f0, sec(13.45) - f0
    look[a_:b_] = np.linspace(0, 1, b_ - a_)
    look[b_:c_] = 1
    look[c_:c_ + 8] = np.linspace(1, 0, 8)
    for bn, deg in (('Neck', -10), ('Head', -22)):
        i = Tl.j(bn)
        for k in range(F):
            if look[k] > 0:
                rl.M[k, i] = S6._rot(np.array([0, 0, 1.0]), math.radians(deg) * look[k]) @ rl.M[k, i]
    write(rl, Tl, f0, 'lead_stand')
    hand_grip(la)
    Pf = mocap.target_fk(Tl, rl.M, rl.hips)
    _, _, ff, ll = chest_frame(Tl, rl.M, rl.hips)
    base = mocap.smooth(Pf[:, Tl.map['RightHand']] + ff * 0.065 + np.array([0, 0, 0.10]), 1.0)
    rhl = Pf[:, Tl.map['RightHand']]
    P1 = Pf[:, Tl.map['LeftHand']]
    nL = min(len(P1), len(w_left))
    tgtL = P1.copy()
    tgtL[:nL] = P1[:nL] + (rhl[:nL] + np.array([0, 0, 0.26]) - P1[:nL]) * w_left[:nL, None]
    rl.M = S6.smooth_M(mocap.arm_ik(Tl, rl.M, rl.hips, 'Left', mocap.smooth(tgtL, 3.0), Pf), 3.0)
    rl.action = mocap.write_action(Tl, rl.M, rl.hips, f0, 'lead_stand')
    sign = P.protest_sign('LeadSign', loc=(0, 0, 0))
    tr = bpy.data.objects.new('LeadSignTrack', None)
    sc.collection.objects.link(tr)
    sign.parent = tr
    sign.location = (0, 0, 1.075)
    spin = np.zeros(F)
    kf0, kf1 = int((sec(12.95) - f0)), int((sec(13.25) - f0))
    spin[kf0:kf1] = np.pi * (0.5 - 0.5 * np.cos(np.linspace(0, np.pi, kf1 - kf0)))
    spin[kf1:] = np.pi
    # after the cheer starts the sign rides in the right fist (follow the wrist)
    Pp = mocap.target_fk(Tl, rl.M, rl.hips)
    rw = Pp[:, Tl.map['RightHand']]
    base_follow = base.copy()
    off = base[k6] - rw[k6]
    base_follow[k6:] = rw[k6:] + off
    key_stick(tr, f0, base_follow, ff, ll, spin=spin, drop=0.85)
    face_track(lm, 'hs', [(f0, 'neutral'), (sec(13.45), 'sheepish'), (sec(14.0), 'chew'), (sec(14.25), 'neutral'),
                          (sec(14.5), 'chew'), (sec(14.75), 'neutral'), (sec(15.0), 'chew'), (sec(15.25), 'neutral')],
               blinks=[sec(8.6), sec(12.75), sec(15.9)])
    # the giant foot now stands in a heavy base beside the leader
    stand = pole_stand((px + 0.3, 2.7))
    gf = P.inflatable_foot('GiantFoot2', loc=(px + 0.3, 2.7, 0.12), tilt=100)

    # eater (crowd[3], hs blue): left hand holds the bowl at chest, right hand picks a clipping and eats (drink_coffee)
    ent, ea, em, at = crowd[3]
    rq, Tq = compose(ea, f0, nfr_all, at, 0,
                     [('idle_still', 1.0, 1.0 + t6 + 0.4, 0.3, 1.0), ('cheer', 3.0, 4.5, 0.5, 0.65)],
                     overrides=[('Left', [('look_at_device', 1.6, 8.2, 0.3, 1.0), ('idle_still', 1.0, 1.5, 0.3, 1.0), ('cheer', 3.0, 4.5, 0.5, 0.65)]),
                                ('Right', [('drink_coffee', 0.4, 0.4 + t6 + 0.4, 0.3, 1.0), ('cheer', 3.0, 4.5, 0.5, 0.65)])],
                     name='eater')
    # head a little down toward his bowl/hand (small head turn on top of the mocap) 7.7-10.0
    for k in range(min(len(rq.M), sec(10.0) - f0)):
        for bn, deg in (('Neck', 8), ('Head', 14)):
            i = Tq.j(bn)
            _, _, fq0, lq0 = chest_frame(Tq, rq.M[k:k + 1], rq.hips[k:k + 1]) if False else (None, None, None, None)
            rq.M[k, i] = S6._rot(np.array([1.0, 0, 0]), math.radians(deg)) @ rq.M[k, i]
    # palm up under the bowl (forearm twist, within the 85 deg limit) while he holds it (to 14.0)
    palm_up(Tq, rq, 'Left', 0, int(t6 * FPS))
    # the bite: fingers reach the mouth 9.1-9.35 (wrist IK on top of drink_coffee, eased)
    Pq = mocap.target_fk(Tq, rq.M, rq.hips)
    hdq = Pq[:, Tq.map['Head']]
    _, _, fq, _ = chest_frame(Tq, rq.M, rq.hips)
    mouth = hdq + fq * 0.11 + np.array([0, 0, 0.065])   # Head bone head = top of the neck; mouth is ~7 cm above
    wr = Pq[:, Tq.map['RightHand']]
    tgt = mouth + (wr - mouth) / (np.linalg.norm(wr - mouth, axis=1, keepdims=True) + 1e-9) * 0.14
    wgt = np.zeros(len(wr))
    a_, b_ = sec(8.85) - f0, sec(9.55) - f0
    wgt[a_:b_] = np.sin(np.linspace(0, np.pi, b_ - a_)) ** 0.6
    rq.M = mocap.arm_ik(Tq, rq.M, rq.hips, 'Right', wr + (tgt - wr) * wgt[:, None], Pq)
    write(rq, Tq, f0, 'eater')
    hand_grip(ea, curl=22)
    for fn in ('Index', 'Middle', 'Ring', 'Pinky', 'Thumb'):   # left hand flat under the bowl (fingers stay below the rim)
        for k in (1, 2, 3):
            pb = ea.pose.bones.get('mixamorig:LeftHand%s%d' % (fn, k))
            if pb:
                pb.rotation_euler = (math.radians(-4), 0, 0)
    # bowl in the left palm (palm up), clippings inside
    sc.frame_set(f0)
    pnt, lbone = hand_point(ea, 'Left', f0)
    bowl = P.clipping_bowl(loc=(0, 0, 0), n=60)
    bowl.location = pnt + Vector((0, 0, 0.018))
    bpy.context.view_layer.update()
    attach(bowl, ea, lbone, f0)
    # the clipping he eats: in the right fingers from the pick (8.2) until it reaches the mouth (9.3)
    clip_eat = T.clipping('EatClip', width=0.02, band=0.003, thick=0.0008)
    pr, rbone = hand_point(ea, 'Right', sec(8.25), along=1.05)
    clip_eat.location = pr
    bpy.context.view_layer.update()
    attach(clip_eat, ea, rbone, sec(8.25))
    for f, s in ((f0, 0.0), (sec(8.2), 0.0), (sec(8.25), 1.0), (sec(9.25), 1.0), (sec(9.3), 0.0)):
        clip_eat.scale = (max(s, 1e-4),) * 3
        clip_eat.keyframe_insert('scale', frame=f)
    for fc in clip_eat.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = 'CONSTANT'
    face_track(em, 'hs', [(f0, 'neutral')] + [(sec(9.3 + 0.22 * i), 'chew' if i % 2 == 0 else 'neutral') for i in range(6)]
               + [(sec(14.1 + 0.25 * i), 'chew' if i % 2 == 0 else 'neutral') for i in range(8)], blinks=[sec(10.2), sec(15.4)])
    # proud raised clipping in shot 6 (right fist up from the cheer)
    clip_up = T.clipping('ProudClip', width=0.022, band=0.0035, thick=0.0009)
    pr6, rb6 = hand_point(ea, 'Right', sec(14.9), along=1.1)
    clip_up.location = pr6 + Vector((0, 0, 0.01))
    bpy.context.view_layer.update()
    attach(clip_up, ea, rb6, sec(14.9))
    for f, s in ((f0, 0.0), (sec(14.0), 0.0), (sec(14.05), 1.0)):
        clip_up.scale = (max(s, 1e-4),) * 3
        clip_up.keyframe_insert('scale', frame=f)
    for fc in clip_up.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = 'CONSTANT'

    # other three: hold signs (idle + both hands on stick), then cheer with the sign in the fist
    for k in (1, 2, 4):
        ent, a, m, at = crowd[k]
        r, T_ = compose(a, f0, nfr_all, at, 0,
                        [('idle_still', 2.0 + k, 2.0 + k + t6 + 0.4, 0.3, 1.0), ('cheer', 2.9 + 0.1 * k, 4.5, 0.5, 0.65)],
                        overrides=[('Right', [('look_at_device', 2.0, 2.0 + t6 + 0.4, 0.3, 1.0), ('cheer', 2.9 + 0.1 * k, 4.5, 0.5, 0.65)]),
                                   ('Left', [('look_at_device', 2.0, 2.0 + t6 + 0.4, 0.3, 1.0), ('cheer', 2.9 + 0.1 * k, 4.5, 0.5, 0.65)])],
                        name='crowd%d' % k)
        Fk = len(r.M)
        wk = np.ones(Fk)
        wk[k6:] = 0.5 + 0.5 * np.cos(np.clip(np.arange(Fk - k6) / 20.0, 0, 1) * np.pi)
        base, ff, ll = stick_ik(T_, r, active=wk)
        write(r, T_, f0, 'crowd%d' % k)
        hand_grip(a)
        Pf = mocap.target_fk(T_, r.M, r.hips)
        _, _, ff, ll = chest_frame(T_, r.M, r.hips)
        base = mocap.smooth(Pf[:, T_.map['RightHand']] + ff * 0.065 + np.array([0, 0, 0.10]), 1.0)
        rhk = Pf[:, T_.map['RightHand']]
        P1 = Pf[:, T_.map['LeftHand']]
        nk = min(len(P1), len(wk))
        tgtk = P1.copy()
        tgtk[:nk] = P1[:nk] + (rhk[:nk] + np.array([0, 0, 0.26]) - P1[:nk]) * wk[:nk, None]
        r.M = S6.smooth_M(mocap.arm_ik(T_, r.M, r.hips, 'Left', mocap.smooth(tgtk, 3.0), Pf), 3.0)
        r.action = mocap.write_action(T_, r.M, r.hips, f0, 'crowd%d' % k)
        s_ = P.protest_sign('CSign%d' % k, loc=(0, 0, 0))
        tr = bpy.data.objects.new('CSignTrack%d' % k, None)
        sc.collection.objects.link(tr)
        s_.parent = tr
        s_.location = (0, 0, 1.075)
        Pp = mocap.target_fk(T_, r.M, r.hips)
        rw = Pp[:, T_.map['RightHand']]
        bf = base.copy()
        bf[k6:] = rw[k6:] + (base[k6] - rw[k6])
        key_stick(tr, f0, bf, ff, ll)

    # ---------- passerby with shopping bags on the near sidewalk, looking at the crowd
    pa_at = (px - 2.5, -3.6)
    pa, pm = C.make(C.CAST[5], loc=(pa_at[0], pa_at[1], 0.0))
    f4 = SH4[0]
    rp, Tp = compose(pa, f4, SH4[1] - f4 + 1, pa_at, 148,
                     [('idle_still', 1.0, 1.6, 0.3, 1.0), ('shrug_2', 0.0, 2.4, 0.3, 1.0), ('idle_still', 2.0, 3.0, 0.3, 1.0)],
                     floor_z=0.0, name='passerby')
    write(rp, Tp, f4, 'passerby', floor_z=0.0)
    for side, col in (('Left', (0.62, 0.45, 0.28)), ('Right', (0.85, 0.85, 0.82))):
        bag = shopping_bag('Bag' + side, col)
        pnt, bone = hand_point(pa, side, f4, along=0.9)
        bag.location = pnt
        bag.rotation_euler = (0, 0, math.radians(148 - 180))
        bpy.context.view_layer.update()
        c = bag.constraints.new('CHILD_OF')
        c.target, c.subtarget = pa, bone
        c.use_rotation_x = c.use_rotation_y = c.use_rotation_z = False
        c.use_scale_x = c.use_scale_y = c.use_scale_z = False
        sc.frame_set(f4)
        pb_ = pa.pose.bones[bone]
        c.inverse_matrix = Matrix.Translation(pa.matrix_world @ pb_.head).inverted()
        bag.location = pnt - (pa.matrix_world @ pb_.head) + (pa.matrix_world @ pb_.head)
    face_track(pm, 'm02', [(f4, 'neutral'), (sec(11.3), 'confused')], blinks=[sec(11.0), sec(12.4)])

    # ---------- cameras
    cams = {}
    # 3a: macro on the bowl in his left hand, slide along it, then tilt up to his mouth as he eats
    sc.frame_set(sec(7.8))
    bw = bowl.matrix_world.translation.copy()
    sc.frame_set(sec(9.3))
    hd = ea.matrix_world @ ea.pose.bones['mixamorig:Head'].head
    c3 = camera((0, 0, 0), (0, 0, 0), lens=40, name='Cam3a')
    cam_path(c3, [(SH3A[0], (bw.x - 0.22, bw.y - 0.26, bw.z + 0.30), (bw.x - 0.01, bw.y, bw.z + 0.02), 40),
                  (sec(8.5), (bw.x + 0.06, bw.y - 0.28, bw.z + 0.28), (bw.x + 0.02, bw.y, bw.z + 0.02), 40),
                  (sec(9.2), (hd.x + 0.10, hd.y - 0.75, hd.z - 0.10), (hd.x, hd.y, hd.z + 0.02), 38),
                  (SH3A[1], (hd.x + 0.12, hd.y - 0.65, hd.z - 0.08), (hd.x, hd.y, hd.z + 0.03), 40)])
    cams[SH3A[0]] = c3
    # 3b: macro, a hand holds one big clipping up in front of the lens (PSX rigged hand), crowd behind
    ha, hmsh = H.load_hand('MacroHand', 0.19)
    H.pinch(ha)
    bpy.context.view_layer.update()
    ti, tt = H.tip(ha, 'index'), H.tip(ha, 'thumb')
    mid = (ti + tt) / 2
    dv = (ti - tt).normalized()
    hb_ = ha.matrix_world @ ha.pose.bones['hand.L'].head
    fv = (mid - hb_)
    fv = (fv - dv * fv.dot(dv)).normalized()
    yv = dv.cross(fv)
    Wc = 0.024
    cl = T.clipping('BigClip', width=Wc, band=0.004, thick=0.0008)
    cl.matrix_world = Matrix.Translation(mid) @ Matrix((fv, yv, dv)).transposed().to_4x4() @ Matrix.Translation((Wc * 0.42, -0.003, -0.00035))
    grp = bpy.data.objects.new('MacroGrp', None)
    sc.collection.objects.link(grp)
    grp.location = mid
    bpy.context.view_layer.update()
    for o in (ha, cl):
        o.parent = grp
        o.matrix_parent_inverse = grp.matrix_world.inverted()
    grp.location = (px + 0.2, -2.2, 1.45)
    grp.rotation_euler = (0, 0, 0)
    bpy.context.view_layer.update()
    cdir = (dv * 1 + fv * 0.6 + yv * -0.5).normalized()
    gm = grp.matrix_world.to_3x3()
    cdir_w = (gm @ cdir).normalized()
    tgt = Vector(grp.location) + gm @ (fv * 0.006)
    c3b = camera((0, 0, 0), (0, 0, 0), lens=50, name='Cam3b')
    cam_path(c3b, [(SH3B[0], tuple(tgt + cdir_w * 0.17), tuple(tgt), 50), (SH3B[1], tuple(tgt + cdir_w * 0.135), tuple(tgt + gm @ (fv * 0.002)), 50)])
    cams[SH3B[0]] = c3b
    for o in (ha, hmsh, cl):   # the macro hand exists only in its own shot
        for f, h in ((1, True), (SH3B[0], False), (SH3B[1] + 1, True)):
            o.hide_render = h
            o.keyframe_insert('hide_render', frame=f)
    # 4: start on the passerby (medium), reveal-pan to the crowd behind him
    sc.frame_set(f4)
    ph = pa.matrix_world @ pa.pose.bones['mixamorig:Head'].head
    c4 = camera((0, 0, 0), (0, 0, 0), lens=35, name='Cam4')
    cam_path(c4, [(SH4[0], (ph.x + 2.3, ph.y + 0.2, 1.6), (ph.x, ph.y, ph.z - 0.2), 38),
                  (sec(12.0), (ph.x + 2.35, ph.y + 0.05, 1.62), (ph.x + 0.1, ph.y + 0.2, ph.z - 0.2), 36),
                  (SH4[1], (ph.x + 2.4, ph.y - 0.1, 1.65), (px, 0.8, 1.45), 32)])
    cams[SH4[0]] = c4
    # 5: close on the leader and his sign, slow creeping drift
    sc.frame_set(SH5[0])
    lh = la.matrix_world @ la.pose.bones['mixamorig:Head'].head
    c5 = camera((0, 0, 0), (0, 0, 0), lens=45, name='Cam5')
    cam_path(c5, [(SH5[0], (lh.x + 1.05, lh.y - 2.05, lh.z + 0.05), (lh.x + 0.05, lh.y, lh.z - 0.08), 38),
                  (SH5[1], (lh.x + 0.92, lh.y - 1.9, lh.z + 0.07), (lh.x + 0.05, lh.y, lh.z - 0.06), 38)])
    cams[SH5[0]] = c5
    # 6: crane up from crowd level, keeps rising to the last frame
    c6 = camera((0, 0, 0), (0, 0, 0), lens=30, name='Cam6')
    cam_path(c6, [(SH6[0], (px, -5.0, 1.5), (px, 0.6, 1.7), 30),
                  (sec(15.3), (px, -5.6, 2.6), (px, 0.7, 1.5), 30),
                  (END, (px, -6.0, 3.6), (px, 0.8, 1.3), 30)])
    cams[SH6[0]] = c6
    for f, c in cams.items():
        mk = sc.timeline_markers.new('c%d' % f, frame=f)
        mk.camera = c
    return sc


if __name__ == '__main__':
    build()
    bpy.ops.wm.save_as_mainfile(filepath=REPO + '/iq30_video/scripts68/_src/scene6.blend')
    print('SAVED')
