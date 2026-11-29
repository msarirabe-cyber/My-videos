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
    for role in ('idiot', 'wife', 'grandma', 'kid'):
        ch = A.load(role, outfit=os.environ.get('OUTFIT_' + role.upper()))
        ch['h0'] = scale_to(ch, A.HEIGHT[role])
        chars[role] = ch
    s = A.F(2.34)
    # idiot
    res = mocap.apply(chars['idiot']['rig'], A.seq_idiot_B(), start_frame=s, at=A.IDIOT_B_AT, heading=A.IDIOT_B_HEADING)
    A.finish(res, s)
    chars['idiot']['res'] = res
    end_xy = res.hips[-1, :2]
    # family: loose line facing the idiot, grandma - wife - kid (left to right as they face him)
    fc = A.FAMILY_C
    d = end_xy - fc; d /= np.linalg.norm(d)
    hd = math.degrees(math.atan2(d[0], -d[1]))
    right = np.array([-d[1], d[0]]) * -1           # the family's right-hand side
    pos = {'grandma': fc - right * 0.72, 'wife': fc, 'kid': fc + right * 0.58}
    n = END - s + 1
    seqs = {'wife': ('sad', 0.0, 1.95, 1.95 / (n / FPS)),
            'grandma': ('idle_still', 1.0, 1.0 + n / FPS, 1.0),
            'kid': ('idle_still', 5.0, 5.0 + min(n / FPS, 6.3), min(1.0, 6.3 / (n / FPS)))}
    arrive = A.F(15.2)
    for role, (clip, a, b, sp) in seqs.items():
        q = mocap.Sequence(FPS)
        if clip == 'idle_still' and b > 11.0:                   # clip is 11.4 s: chain a second take
            q.add(clip, start=a, end=11.0); q.add(clip, start=2.0, end=2.0 + (b - 11.0) + 0.6, blend=0.6)
        else:
            q.add(clip, start=a, end=b, speed=sp)
        r = mocap.apply(chars[role]['rig'], q, start_frame=s, at=tuple(pos[role]), heading=hd + {'grandma': 6, 'wife': 0, 'kid': -6}[role])
        def extra(rr, role=role):
            f0 = arrive - s + 6
            if role == 'wife':
                A.head_turn(rr, f0, f0 + 45, shake=7)
            elif role == 'grandma':
                A.head_turn(rr, f0 + 4, f0 + 52, shake=6)
            else:
                A.head_turn(rr, A.F(12.4) - s, A.F(12.9) - s, pitch=14)            # looks up at the smoke
        A.finish(r, s, extra)
        if role == 'kid':                                                         # then at his dad
            A.head_turn(r, arrive - s + 4, arrive - s + 20, pitch=-14, yaw=-10); HP.write_exact(r, s)
        chars[role]['res'] = r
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
        ch = chars[role]
        face = A.face_module(ch)
        units = drop_face_curves(ch, face)
        key_face(ch, face, keys, blink_frames(s, END, i + 3), units)


# ------------------------------------------------------------------ lights / look
def rim_lights(chars, cam, frames):
    """per character an area light BEHIND them (opposite the camera), 2.5x the key, re-placed every frame"""
    out = []
    for role, ch in chars.items():
        L = bpy.data.lights.new('Rim_' + role, 'AREA'); L.energy = 260; L.size = 1.2; L.color = (1.0, 0.95, 0.88)
        o = bpy.data.objects.new('Rim_' + role, L); bpy.context.scene.collection.objects.link(o)
        hb = ch['rig'].pose.bones[ch['res'].T.bnames[ch['res'].T.map['Head']]]
        for f in frames:
            bpy.context.scene.frame_set(f)
            head = ch['rig'].matrix_world @ hb.head
            c = cam.matrix_world.translation
            d = (head - c); d.z = 0; d.normalize()
            o.location = head + d * 2.2 + Vector((0, 0, 0.9))
            o.rotation_euler = (head - o.location).to_track_quat('-Z', 'Y').to_euler()
            o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_euler', frame=f)
        out.append(o)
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
    render_settings()
    return info, chars, cam


if __name__ == '__main__':
    part = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else sys.argv[1]
    info, chars, cam = build(part)
    out = sys.argv[-1] if sys.argv[-1].endswith('.blend') else None
    for role, ch in chars.items():
        print(role, 'height before scale %.3f' % ch['h0'], 'frames', ch['res'].frames)
    if out:
        bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
