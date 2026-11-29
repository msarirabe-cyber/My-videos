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
    outfit = {'kid': 'school', 'idiot': 'tee', 'wife': 'work'}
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
    """keys: [(frame, loc, target, lens, roll_deg)]; Bezier auto-clamped = eased glides"""
    for f, loc, tgt, lens, roll in keys:
        cam.location = Vector(loc)
        q = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y')
        e = q.to_euler();
        cam.rotation_euler = (Matrix.Rotation(math.radians(roll), 4, (Vector(tgt) - Vector(loc)).normalized()) @ q.to_matrix().to_4x4()).to_euler('XYZ', e)
        cam.data.lens = lens
        cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_euler', frame=f)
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
    a['stand'] = hands(A.F(4.35))             # where he sets the turkey down (top of the stand)
    a['pot'] = hands(A.F(8.6))                # hands over the pot at the end of the lowering
    return a


def camera_B(cam, chars):
    a = anchors(chars); j, hands = a['j'], a['hands']
    fam = chars.get('wife') or chars.get('grandma')
    fc = Vector((A.FAMILY_C[0], A.FAMILY_C[1], 1.25))
    pot = Vector((a['pot'].x, a['pot'].y, 0.62)); stand = a['stand']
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
        (A.F(2.34), side(A.F(2.34), 1.7, 1.45, 0.6), j('Spine2', A.F(2.34)), 30, 0),            # side tracking
        (A.F(3.3), side(A.F(3.3), 1.5, 1.4, 0.3), hands(A.F(3.3)), 32, 0),                        # turkey in his hands
        (A.F(4.3), stand + rot(away_st, 35) * 1.3 + Vector((0, 0, 0.9)), (stand + pot) / 2, 32, 0),  # over to the fryer
        (A.F(5.0), stand + rot(away_st, 75) * 0.5 + Vector((0, 0, 0.30)), stand + Vector((0, 0, 0.12)), 55, 0),  # macro turkey
        (A.F(7.3), stand + rot(away_st, 65) * 0.36 + Vector((0, 0, 0.22)), stand + Vector((0, 0, 0.12)), 55, 0),
        (A.F(8.2), Vector((door(pot.x + 0.6), max(0.3, pot.y - 1.8), 1.3)), (pot + j('Head', A.F(8.2))) / 2, 30, 0),  # him lowering it
        (A.F(8.75), pot + rot(away_pot, 25) * 0.55 + Vector((0, 0, 0.28)), pot + Vector((0, 0, -0.05)), 32, 0),                    # top-down on the oil
        (A.F(9.8), pot + rot(away_pot, 35) * 0.45 + Vector((0, 0, 0.22)), pot + Vector((0, 0, -0.05)), 32, 0),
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
        raise NotImplementedError('A is built in scene_a.py once the fire cache exists')
    cam = camera_obj()
    if part == 'B':
        camera_B(cam, chars)
        char_lights(chars, cam, range(A.F(2.34), END + 1, 2))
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
