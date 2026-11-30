"""turkey_short full scene.

    python scene.py A|B [save.blend]     # A = beat 1 (frames 1-75, garage on fire), B = beats 2-8 (frames 71-609)

TURKEY_DEV=1 lets layout tests run with the mh_cast idiot in every role (never rendered for a final).
"""
import os, sys, math, json
import numpy as np
import bpy
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import set as SET
import anim as A
import mocap
import handpose as HP

FPS = 30
END = 609                      # 20.3 s
FX = os.path.join(HERE, '..', 'fx')


def scale_to(ch, h):
    """scale the character (top object) so its standing rest height is h metres (heights scan)"""
    rig = ch['rig']
    top = rig
    while top.parent is not None:
        top = top.parent
    pp = rig.data.pose_position; rig.data.pose_position = 'REST'; bpy.context.view_layer.update()
    vis = [o for o in ch['meshes'] if not o.hide_render and any(m.type == 'ARMATURE' for m in o.modifiers)]
    zs = []
    dg = bpy.context.evaluated_depsgraph_get()
    for o in vis:
        e = o.evaluated_get(dg); me = e.to_mesh()
        co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co)
        mw = np.array(e.matrix_world); p = co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]
        zs.append((p[:, 2].min(), p[:, 2].max())); e.to_mesh_clear()
    lo = min(z[0] for z in zs); hi = max(z[1] for z in zs)
    cur = hi - lo
    if abs(cur - h) > 0.01:
        s = h / cur
        top.scale = [v * s for v in top.scale]
        bpy.context.view_layer.update()
    rig.data.pose_position = pp
    return cur


def drop_face_curves(ch, face):
    """mocap keys every bone: remove face-bone fcurves before keying expressions"""
    units = face.load_units()
    bones = set()
    for u in units.values():
        bones |= set(u)
    act = ch['rig'].animation_data.action
    for fc in list(act.fcurves):
        if fc.data_path.startswith('pose.bones["'):
            bn = fc.data_path.split('"')[1]
            if bn in bones:
                act.fcurves.remove(fc)
    return units


def key_face(ch, face, keys, blinks=(), units=None):
    """keys: [(frame, expr, scale)] eased by Bezier; blinks: frames (4-frame blinks on top)"""
    rig = ch['rig']
    units = units or face.load_units()
    for f, expr, sc in keys:
        face.key_expression(rig, expr, f, units, sc)
    # blinks: blend the blink expression on the eyelid units only
    if blinks and 'blink' in face.EXPRESSIONS:
        uw, aw = face.EXPRESSIONS['blink']
        lids = set()
        for un in uw:
            lids |= set(units[un])
        for b in blinks:
            for df, w in ((-1, 0.0), (1, 1.0), (2, 1.0), (4, 0.0)):
                f = b + df
                bpy.context.scene.frame_set(f)
                base = {bn: rig.pose.bones[bn].rotation_quaternion.copy() for bn in lids}
                face.set_expression(rig, 'blink', units, w)
                for bn in lids:
                    q = base[bn] @ rig.pose.bones[bn].rotation_quaternion if w > 0 else base[bn]
                    rig.pose.bones[bn].rotation_quaternion = q
                    rig.pose.bones[bn].keyframe_insert('rotation_quaternion', frame=f, group='face')


def blink_frames(f0, f1, seed):
    rng = np.random.default_rng(seed)
    out, f = [], f0 + int(rng.uniform(20, 60))
    while f < f1 - 6:
        out.append(f); f += int(rng.uniform(60, 150))      # every 2-5 s
    return out


# ------------------------------------------------------------------ cast + motion
def cast_B():
    chars = {}
    outfit = {'kid': 'school', 'idiot': 'tee', 'wife': 'work', 'grandma': 'holiday'}
    for role in ('idiot', 'wife', 'grandma', 'kid'):
        try:
            ch = A.load(role, outfit=os.environ.get('OUTFIT_' + role.upper(), outfit.get(role)))
        except FileNotFoundError as e:
            print('SKIP', role, e); continue
        ch['h0'] = scale_to(ch, A.HEIGHT[role]) if role == 'idiot' else None
        chars[role] = ch
    s = A.F(2.34)
    # idiot
    res = mocap.apply(chars['idiot']['rig'], A.seq_idiot_B(), start_frame=s, at=A.IDIOT_B_AT, heading=A.IDIOT_B_HEADING)
    A.finish(res, s)
    lead = A.char_module(chars['idiot'], ['lead'])
    if lead is not None:                         # free face + finger bones, relaxed hands (lead_man API)
        lead.strip_bones(chars['idiot']['rig'], lead.FACE_BONES | lead.FINGER_BONES)
        lead.relax_hands(chars['idiot']['rig'])
    chars['idiot']['lead'] = lead
    chars['idiot']['res'] = res
    end_xy = res.hips[-1, :2]
    # family (beats 7-8): their own cleaned library clips + face/head overlay (family_nla.py)
    import family_nla as FN
    fam = {r: chars[r] for r in ('wife', 'grandma', 'kid') if r in chars}
    f_on = A.F(11.5)
    FN.build(fam, end_xy, A.FAMILY_C, f_on, END, A.F(15.2))
    for r, ch in fam.items():                    # not on the lawn before the fire (earlier that day)
        for o in ch['objs']:
            if o.type == 'MESH' and not o.hide_render:
                o.hide_render = True; o.keyframe_insert('hide_render', frame=f_on - 1)
                o.hide_render = False; o.keyframe_insert('hide_render', frame=f_on)
    return chars


def faces_B(chars):
    s = A.F(2.34)
    plan = {
        'idiot': [(s, 'neutral', 1.0), (A.F(10.05), 'neutral', 1.0), (A.F(10.25), 'shock', 1.0), (A.F(13.6), 'shock', 0.8),
                  (A.F(14.4), 'defeated', 1.0)],
        'wife': [(s, 'neutral', 1.0), (A.F(15.0), 'neutral', 1.0), (A.F(15.5), 'disappointed', 0.9)],
        'grandma': [(s, 'neutral', 1.0), (A.F(15.1), 'neutral', 1.0), (A.F(15.6), 'disappointed', 1.0)],
        'kid': [(s, 'neutral', 1.0), (A.F(12.3), 'neutral', 1.0), (A.F(12.7), 'shock', 0.8)],
    }
    for i, (role, keys) in enumerate(plan.items()):
        if role != 'idiot' or role not in chars:
            continue                              # family faces are keyed in family_nla
        ch = chars[role]
        lead = ch.get('lead')
        if lead is not None:
            names = {'neutral': 'neutral', 'shock': 'shock', 'defeated': 'sad'}
            for f, expr, sc in keys:
                lead.key_expression(ch['rig'], names[expr], f, sc)
            base_at = lambda f: lead.EXPRESSIONS[names[[e for ff, e, _ in keys if ff <= f][-1]]]
            for b in blink_frames(s, END, 7):
                if all(abs(b - ff) > 8 for ff, _, _ in keys):
                    lead.key_blink(ch['rig'], b, base_at(b))
            continue
        face = A.face_module(ch)
        units = drop_face_curves(ch, face)
        key_face(ch, face, keys, blink_frames(s, END, i + 3), units)


# ------------------------------------------------------------------ lights / look
def char_lights(chars, cam, frames, key_w=60.0, rim_w=170.0):
    """LOOK: per character a soft KEY from the camera side (front, 35 deg off) + a strong RIM from behind
    (~2.8x the key), both re-aimed every 2nd frame so they follow the camera move."""
    out = []
    for role, ch in chars.items():
        rig = ch['rig']; hb = rig.pose.bones.get('Head')
        if hb is None:
            continue
        sc = 0.6 if role == 'kid' else 1.0
        made = {}
        for kind, w, size, col in (('Key', key_w * sc, 1.6, (1.0, 0.96, 0.9)), ('Rim', rim_w * sc, 0.9, (1.0, 0.93, 0.82))):
            L = bpy.data.lights.new(f'{kind}_{role}', 'AREA'); L.energy = w; L.size = size; L.color = col
            o = bpy.data.objects.new(f'{kind}_{role}', L); bpy.context.scene.collection.objects.link(o)
            made[kind] = o; out.append(o)
        for f in frames:
            bpy.context.scene.frame_set(f)
            head = rig.matrix_world @ hb.head
            c = cam.matrix_world.translation
            d = head - c; d.z = 0
            d = d.normalized() if d.length > 1e-4 else Vector((0, 1, 0))
            k = Matrix.Rotation(math.radians(35), 3, 'Z') @ (-d)
            made['Key'].location = head + k * 1.8 + Vector((0, 0, 0.5))
            made['Rim'].location = head + d * 1.6 + Vector((0, 0, 0.8))
            for o in made.values():
                o.rotation_euler = (head - o.location).to_track_quat('-Z', 'Y').to_euler()
                o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_euler', frame=f)
    return out


def camera_obj():
    cd = bpy.data.cameras.new('Cam'); cam = bpy.data.objects.new('Cam', cd)
    bpy.context.scene.collection.objects.link(cam); bpy.context.scene.camera = cam
    cd.sensor_fit = 'VERTICAL'; cd.sensor_width = 36
    return cam


def key_cam(cam, keys):
    """keys: [(frame, loc, target, lens, roll_deg)]. The camera TRACKS an animated target empty, so between keys it
    always points at the interpolated subject (no euler swings into the sky). Bezier = eased glides; roll is dropped."""
    tg = bpy.data.objects.get('CamTarget')
    if tg is None:
        tg = bpy.data.objects.new('CamTarget', None); bpy.context.scene.collection.objects.link(tg)
        c = cam.constraints.new('TRACK_TO'); c.target = tg; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
    for f, loc, tgt, lens, roll in keys:
        cam.location = Vector(loc); tg.location = Vector(tgt)
        cam.data.lens = lens
        cam.keyframe_insert('location', frame=f); tg.keyframe_insert('location', frame=f)
        cam.data.keyframe_insert('lens', frame=f)


def anchors(chars):
    """world points the camera and props use, from the idiot's FK (frames are scene frames)"""
    res = chars['idiot']['res']; T = res.T
    P = mocap.target_fk(T, res.M, res.hips)
    s0 = res.frames[0]
    def j(name, f):
        return Vector(P[min(max(f - s0, 0), len(P) - 1), T.map[name]])
    def hands(f):
        return (j('LeftHand', f) + j('RightHand', f)) / 2
    a = dict(j=j, hands=hands)
    pr = chars['idiot'].get('props')
    if pr:
        bpy.context.scene.frame_set(pr['f_down'] + 5)
        a['stand'] = pr['asm'].matrix_world.translation + Vector((0, 0, 0.2))   # the bird's middle on the box
        a['pot'] = pr['pot'].matrix_world.translation + Vector((0, 0, 0.36))    # oil surface level
    else:
        a['stand'] = hands(A.F(4.35)); a['pot'] = hands(A.F(8.6))
    return a


def camera_B(cam, chars):
    a = anchors(chars); j, hands = a['j'], a['hands']
    fam = chars.get('wife') or chars.get('grandma')
    fc = Vector((A.FAMILY_C[0], A.FAMILY_C[1], 1.25))
    pot = Vector((a['pot'].x, a['pot'].y, a['pot'].z if chars['idiot'].get('props') else 0.62)); stand = a['stand']
    def side(f, dist, h, ahead=0.0):
        hp = j('Hips', f); hp2 = j('Hips', f + 10)
        fw = (hp2 - hp); fw.z = 0
        fw = fw.normalized() if fw.length > 1e-3 else Vector((0, 1, 0))
        rt = Vector((fw.y, -fw.x, 0))
        return hp + rt * dist + fw * ahead + Vector((0, 0, h - hp.z))
    idi_end = j('Hips', END)
    def hz(v):
        v = Vector((v.x, v.y, 0)); return v.normalized() if v.length > 1e-4 else Vector((0, -1, 0))
    def rot(v, deg):
        return Matrix.Rotation(math.radians(deg), 3, 'Z') @ v
    away_st = hz(stand - j('Hips', A.F(5.0)))          # from him through the stand: camera on the far side
    away_pot = hz(pot - j('Hips', A.F(8.6)))
    d_fam = hz(idi_end - fc)                           # family -> idiot
    mid = (idi_end + fc) / 2
    def door(x):                                       # stay inside the door opening when outside
        return max(-1.1, min(1.1, x))
    keys = [
        (A.F(2.34), side(A.F(2.34), 1.9, 1.5, 0.6), j('Spine2', A.F(2.34)) + Vector((0, 0, 0.12)), 28, 0),   # side tracking
        (A.F(3.3), side(A.F(3.3), 1.7, 1.45, 0.3), (hands(A.F(3.3)) + j('Head', A.F(3.3))) / 2, 28, 0),       # turkey in his hands
        (A.F(3.9), hands(A.F(3.9)) + rot(Vector((0, -1, 0)), 25) * 2.0 + Vector((0, 0, 0.6)), hands(A.F(3.9)) + Vector((0, 0, 0.1)), 30, 0),
        (A.F(4.6), stand + rot(Vector((0, -1, 0)), 20) * 1.2 + Vector((0, 0, 0.45)), stand, 40, 0),             # the bird on its stand
        (A.F(5.0), stand + rot(Vector((0, -1, 0)), 15) * 1.05 + Vector((0, 0, 0.25)), stand, 50, 0),             # macro: frozen
        (A.F(7.0), stand + rot(Vector((0, -1, 0)), 5) * 0.85 + Vector((0, 0, 0.2)), stand, 50, 0),
        (A.F(7.6), stand + rot(Vector((0, -1, 0)), 35) * 2.0 + Vector((0, 0, 0.9)), (j('Head', A.F(7.6)) + stand) / 2, 30, 0),   # he picks it up
        (A.F(8.0), Vector((door(pot.x + 0.4), min(pot.y - 2.0, 0.6), 1.4)), (j('Head', A.F(8.0)) + hands(A.F(8.0))) / 2, 30, 0),  # him lowering it
        (A.F(8.75), pot + rot(away_pot, 80) * 1.25 + Vector((0, 0, 0.55)), pot + Vector((0, 0, 0.1)), 28, 0),               # hot oil touches the ice
        (A.F(9.8), pot + rot(away_pot, 95) * 1.35 + Vector((0, 0, 0.6)), pot + Vector((0, 0, 0.2)), 26, 0),
        (A.F(10.05), (pot + rot(away_pot, 95) * 1.35 + Vector((door(pot.x + 0.5), -0.4, 0.8))) / 2 + Vector((0, 0, 1.4)),
         pot + Vector((0, 0, 0.4)), 25, 0),                                                    # up and over him (never through him)
        (A.F(10.3), Vector((door(pot.x + 0.5), -0.4, 0.8)), pot + Vector((0, 0, 0.6)), 24, 10),   # fireball: pull back out the door
        (A.F(11.6), Vector((door(pot.x + 0.3), -2.6, 1.0)), j('Head', A.F(11.6)), 24, 6),
        (A.F(12.4), j('Hips', A.F(12.4)) + Vector((0.6, -2.2, 1.3)), j('Head', A.F(12.4)), 26, 0),  # front retreat as he runs out
        (A.F(13.6), j('Hips', A.F(13.6)) + Vector((1.5, -2.5, 5.5)), j('Hips', A.F(13.6)), 26, 0), # crane up
        (A.F(14.4), fc + rot(d_fam, -38) * 2.2 + Vector((0, 0, 0.2)), fc + Vector((0, 0, -0.15)), 40, 0),  # family faces
        (A.F(16.9), fc + rot(d_fam, -16) * 1.9 + Vector((0, 0, 0.3)), mid + Vector((0, 0, 0.2)), 34, 0),     # lateral to him
        (A.F(18.0), mid + rot(-d_fam, 70) * 4.5 + Vector((0, 0, 2.6)), mid, 32, 0),                # high wide pull-back
        (END, mid + rot(-d_fam, 80) * 7.5 + Vector((0, 0, 5.5)), mid + Vector((0, 0, 0.3)), 30, 0),
    ]
    key_cam(cam, keys)
    return a


OIL = os.path.join(HERE, '..', 'fx', 'oil')
HANDLE_ABOVE_PLATE = 0.356 + 0.08 + 0.014       # rack loop + short hook + grip centre
BOX_H = 0.20


def grip_point(rig, f, res=None):
    """midpoint of both palms (60 % from wrist to the middle knuckle) at scene frame f - from the mocap FK (fast)"""
    if res is None:
        res = _RES[rig.name]
    T = res.T
    i = min(max(f - res.frames[0], 0), len(res.M) - 1)
    key = (id(res.M), i)
    P = _FK.get(id(res.M))
    if P is None:
        P = mocap.target_fk(T, res.M, res.hips); _FK.clear(); _FK[id(res.M)] = P
    pts = []
    for sd in ('Left', 'Right'):
        h = P[i, T.map[sd + 'Hand']]; m = P[i, T.j(sd + 'HandMiddle1') or T.map[sd + 'Hand']]
        pts.append(h + (m - h) * 0.6)
    return Vector((pts[0] + pts[1]) / 2)


_RES = {}
_FK = {}


def props_B(chars, info):
    """fryer + frosty turkey on its rack + short lift handle; turkey assembly follows his grip, rests on a box,
    is lowered into the pot. IK reach (grip fitting only) closes the small gaps at set-down / pick-up."""
    if OIL not in sys.path:
        sys.path.insert(0, OIL)
    import common as OC, props as OP, frost as OF, oil as OO
    ch = chars['idiot']; rig = ch['rig']; res = ch['res']; T = res.T; s0 = res.frames[0]
    _RES[rig.name] = res
    marks = res.info['marks']
    def seg(i):
        a, b = marks[i]; return s0 + a, s0 + b
    # contact frames from the motion
    def lowest(f0, f1):
        zs = [(grip_point(rig, f).z, f) for f in range(f0, f1)]
        return min(zs)[1]
    f_down = lowest(*seg(1))                 # set-down (clip 2)
    f_pick = lowest(*seg(3))                 # pick-up (clip 4)
    f_low_end = seg(5)[1]                    # end of the hold
    f_let = A.F(10.0)                        # lets go when the oil erupts
    # IK: bring the grip to the handle height at set-down / pick-up (eased +-8 frames)
    P0 = grip_point(rig, f_down); P1 = grip_point(rig, f_pick)
    want_down = P0.z; want_box_top = want_down - HANDLE_ABOVE_PLATE
    box_top = BOX_H
    dz = {f_down: (box_top + HANDLE_ABOVE_PLATE) - P0.z, f_pick: (box_top + HANDLE_ABOVE_PLATE) - P1.z}
    for fc, d in dz.items():
        w = np.zeros(len(res.M))
        for k in range(-10, 11):
            i = fc - s0 + k
            if 0 <= i < len(w):
                u = 1 - abs(k) / 10.0; w[i] = u * u * (3 - 2 * u)
        for sd in ('Left', 'Right'):
            Ph = mocap.target_fk(T, res.M, res.hips)[:, T.map[sd + 'Hand']]
            tgt = Ph + np.outer(w, [0, 0, d])
            res.M = HP.reach(T, res.M, res.hips, sd, tgt)
    HP.write_exact(res, s0)
    lead = ch.get('lead')
    if lead is not None:
        lead.strip_bones(rig, lead.FACE_BONES | lead.FINGER_BONES); lead.relax_hands(rig)
    # build props
    tk = OP.turkey(frost=True); rack = OP.fryer_rack(); hook = OP.lift_hook(length=0.08)
    OP.mount_on_rack(tk, rack, hook)
    asm = bpy.data.objects.new('TurkeyAssembly', None); bpy.context.scene.collection.objects.link(asm)
    rack.parent = asm
    # the box the bird rests on
    gp_down = grip_point(rig, f_down)
    box = SET.import_gltf('cardboard_box_01', (gp_down.x, gp_down.y, 0.0), 15)
    broot = box[0].parent if box and box[0].parent else None
    if broot is not None:
        bpy.context.view_layer.update()
        zmax = max((o.matrix_world @ Vector(c)).z for o in box for c in o.bound_box)
        broot.scale.z *= BOX_H / zmax; bpy.context.view_layer.update()
    # pot under the end-of-lowering grip
    gp_end = grip_point(rig, f_low_end)
    # the fryer must stand where his body never goes (he leans in and jumps back after lowering):
    # push it away from him along his facing until legs/hips/spine clear the burner ring by >= 12 cm
    PB = mocap.target_fk(T, res.M, res.hips)
    body = [T.map[b] for b in ('Hips', 'Spine', 'Spine1', 'LeftUpLeg', 'RightUpLeg', 'LeftLeg', 'RightLeg',
                               'LeftFoot', 'RightFoot') if b in T.map]
    for b in ('LeftToeBase', 'RightToeBase'):
        if T.j(b) is not None:
            body.append(T.j(b))
    fr = range(max(0, f_pick - s0), min(len(PB), A.F(12.6) - s0))
    pts = np.concatenate([PB[i, body] for i in fr])
    pts = pts[pts[:, 2] < 1.05]                       # only what is low enough to hit the pot/burner
    h_end = PB[min(f_low_end - s0, len(PB) - 1), T.map['Hips']]
    away = np.array([gp_end.x - h_end[0], gp_end.y - h_end[1]]); away /= np.linalg.norm(away) + 1e-9
    c = np.array([gp_end.x, gp_end.y]); need = 0.19 + 0.12 + 0.08   # burner ring radius + clearance + limb radius
    for _ in range(80):
        dmin = np.min(np.linalg.norm(pts[:, :2] - c, axis=1))
        if dmin >= need:
            break
        c = c + away * 0.02
    print('fryer moved %.2f m away from him, body clearance %.2f m' % (np.linalg.norm(c - [gp_end.x, gp_end.y]), dmin))
    S = OP.fryer_setup(origin=(float(c[0]), float(c[1]), 0.0))
    pot, stand = S['pot'], S['stand']
    # assembly keys: follow grip (yaw with the hips) while held, rest otherwise
    PF = mocap.target_fk(T, res.M, res.hips)
    def yaw(f):
        i = min(max(f - s0, 0), len(PF) - 1)
        sd = PF[i, T.map['LeftUpLeg']] - PF[i, T.map['RightUpLeg']]
        return math.atan2(sd[1], sd[0])
    def put(f, loc, yw):
        asm.location = loc; asm.rotation_euler = (0, 0, yw)
        asm.keyframe_insert('location', frame=f); asm.keyframe_insert('rotation_euler', frame=f)
    rest_loc = None; contact = None
    for f in range(s0, END + 1):
        if f <= f_down or f_pick <= f <= f_let:
            g = grip_point(rig, f); loc = g - Vector((0, 0, HANDLE_ABOVE_PLATE)); yw = yaw(f)
            if f == f_down:
                rest_loc = (loc.copy(), yw)
            if f_pick <= f <= f_let:
                loc.x, loc.y = loc.x * 0.0 + loc.x, loc.y
            put(f, loc, yw)
            if contact is None and f > seg(4)[0] and loc.z <= pot.location.z + 0.24:
                contact = f
        elif f_down < f < f_pick:
            put(f, rest_loc[0], rest_loc[1])
        else:
            put(f, asm.location.copy(), asm.rotation_euler.z)
    for fc in asm.animation_data.action.fcurves:
        for k in fc.keyframe_points:
            k.interpolation = 'LINEAR'
    contact = contact or A.F(8.64)
    fx = OO.oil_boil(pot, start_frame=contact, overflow_frame=A.F(9.75), contact_frame=A.F(10.10),
                     fall_h=stand['pot_seat_z'])
    st = OO.steam(fx['steam_pos'], start_frame=contact)
    alarm = OP.smoke_alarm(); alarm.location = (0.0, 1.8, SET.INSIDE['ceil'])
    OP.alarm_blink(alarm, A.F(10.6), A.F(14.0))
    # cold mist only in the macro beat (slow)
    for o in bpy.data.objects:
        if o.name.startswith('ColdMist'):
            o.hide_render = True            # rendered as dark blotches at video sample counts: off
    print('props: set-down', f_down, 'pick', f_pick, 'oil contact', contact, '(voice 8.64 = %d)' % A.F(8.64))
    return dict(pot=pot, stand=stand, asm=asm, fx=fx, contact=contact, box=box, f_down=f_down, f_pick=f_pick)


def cast_A():
    """beat 1: he stands on the driveway staring at his burning garage (scared, calm section -> recoil)"""
    ch = A.load('idiot', outfit='tee')
    ch['h0'] = scale_to(ch, A.HEIGHT['idiot'])
    res = mocap.apply(ch['rig'], A.seq_idiot_A(), start_frame=1, at=(0.35, -4.6), heading=180)
    A.finish(res, 1)
    lead = A.char_module(ch, ['lead']); ch['lead'] = lead
    if lead is not None:
        lead.strip_bones(ch['rig'], lead.FACE_BONES | lead.FINGER_BONES); lead.relax_hands(ch['rig'])
        lead.key_expression(ch['rig'], 'shock', 1, 1.0)
        lead.key_expression(ch['rig'], 'shock', A.F(2.6), 0.9)
        lead.key_blink(ch['rig'], 40, lead.EXPRESSIONS['shock'])
    ch['res'] = res
    return {'idiot': ch}


def camera_A(cam, chars):
    """0-0.6 s tight on his shocked face (wide lens, low), then the pull-back + arc that reveals the burning garage"""
    rig = chars['idiot']['rig']
    def head(f):
        bpy.context.scene.frame_set(f); return rig.matrix_world @ rig.pose.bones['Head'].head + Vector((0, 0, 0.07))
    h1, h19, h75 = head(1), head(19), head(75)
    keys = [(1, h1 + Vector((0.05, 0.42, -0.10)), h1, 22, 0),          # in front of him (garage side), low, close
            (19, h19 + Vector((0.04, 0.36, -0.09)), h19, 22, 0),
            (A.F(1.3), h19 + Vector((1.6, -1.2, 0.2)), Vector((0.0, 0.5, 1.6)), 24, 0),   # arc round to his side
            (75, h75 + Vector((1.2, -3.6, 0.7)), Vector((0.0, 0.0, 2.0)), 24, 0)]         # wide: him + the garage
    key_cam(cam, keys)


def add_fire(part, chars):
    """the fire session's fx_fire.py (turkey_short/fx/fire); skipped with a warning if it isn't usable yet"""
    fdir = os.path.join(HERE, '..', 'fx', 'fire')
    if not os.path.exists(os.path.join(fdir, 'fx_fire.py')):
        print('FIRE MISSING'); return None
    if fdir not in sys.path:
        sys.path.insert(0, fdir)
    try:
        import turkey_fire
    except ImportError:
        print('FIRE: no turkey_fire.py adapter yet'); return None
    return turkey_fire.add(part, chars, SET)


def render_settings(res=(720, 1280), samples=64):
    scn = bpy.context.scene
    scn.render.engine = 'CYCLES'; scn.cycles.device = 'CPU'
    scn.cycles.samples = samples; scn.cycles.use_denoising = True
    scn.render.resolution_x, scn.render.resolution_y = res
    scn.render.fps = FPS
    scn.render.use_motion_blur = False
    scn.view_settings.view_transform = 'AgX'
    try:
        scn.view_settings.look = 'AgX - Punchy'
    except TypeError:
        pass


def build(part):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    info = SET.build()
    if part == 'B':
        chars = cast_B()
        faces_B(chars)
    else:
        chars = cast_A()
    cam = camera_obj()
    if part == 'A':
        camera_A(cam, chars)
        with A.rigs_only():
            char_lights(chars, cam, range(1, A.F(2.6) + 1, 2), key_w=25.0)
    if part == 'B':
        pinfo = props_B(chars, info)
        chars['idiot']['props'] = pinfo
        camera_B(cam, chars)
        with A.rigs_only():
            char_lights(chars, cam, range(A.F(2.34), END + 1, 2))
    fire_info = add_fire(part, chars)
    render_settings()
    return info, chars, cam


if __name__ == '__main__':
    part = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else sys.argv[1]
    info, chars, cam = build(part)
    out = sys.argv[-1] if sys.argv[-1].endswith('.blend') else None
    for role, ch in chars.items():
        print(role, 'height before scale', ch.get('h0'))
    if out:
        bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
