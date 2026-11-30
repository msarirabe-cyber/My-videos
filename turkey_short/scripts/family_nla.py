"""Beat 7-8 family: each one plays its OWN cleaned library clip (cast/<name>/<name>_mocap_library_*.blend,
CMU mocap retargeted + smoothed + joint-limited + foot-planted by the cast sessions) as an NLA strip.
On top (COMBINE layer, allowed by UPDATES rule 1): face expressions, blinks, small head turns/shakes.

PROMPT "FAMILY STAGING": wife = `sad` calm section, grandma = `idle_still`, kid = `idle_still`."""
import os, math, glob, importlib.util, sys
import numpy as np
import bpy
from mathutils import Vector, Matrix, Quaternion

FPS = 30
CLIP = {'wife': ('woman', 'sad', 0.0, 1.95), 'grandma': ('old_woman', 'idle_still', 1.0, 11.0),
        'kid': ('kid', 'idle_still', 3.0, 11.0)}
FACE = {
    # per character's own face API: preset dicts (1.0 = subtle human max in these rigs)
    'grandma': dict(mod='face_ow', disappointed={'brow_inner_up': 0.55, 'brow_down': 0.2, 'frown': 0.15, 'talk_M': 0.15, 'smile': 0.05},
                    neutral={'smile': 0.12}),
    'kid': dict(mod='face_kid', wide={'eyes_wide': 0.8, 'brow_up': 0.6, 'mouth_open': 0.3}, neutral={}),
    'wife': dict(mod='expressions', disappointed={'brows_inner_up': 0.5, 'brows_down': 0.3, 'frown': 0.3, 'lips_press': 0.3},
                 neutral={}),
}


def library_action(cast_dir, name, clip):
    act_name = f'{name}__{clip}'
    if act_name in bpy.data.actions:
        return bpy.data.actions[act_name]
    for p in sorted(glob.glob(os.path.join(cast_dir, f'{name}*.blend'))):
        with bpy.data.libraries.load(p) as (src, dst):
            if act_name in src.actions:
                dst.actions = [act_name]
            else:
                continue
        return dst.actions[0]
    raise KeyError(act_name)


def face_mod(ch):
    for cand in (FACE[ch['role']]['mod'], 'face_' + ch['role'], 'face'):
        p = os.path.join(ch['scripts'], cand + '.py')
        if os.path.exists(p):
            if ch['scripts'] not in sys.path:
                sys.path.insert(0, ch['scripts'])
            spec = importlib.util.spec_from_file_location(cand + '_' + ch['role'], p)
            m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
            return m
    raise FileNotFoundError(ch['scripts'])


def key_face(ch, F, frame, ctrl):
    rig = ch['rig']
    if hasattr(F, 'key_face'):
        F.key_face(rig, frame, **ctrl)
    elif hasattr(F, 'key') and hasattr(F, 'blink'):        # woman: expressions.key(rig, expr, frame)
        F.key(rig, dict(ctrl), frame)
    elif hasattr(F, 'key_controls'):
        F.key_controls(rig, frame, ctrl)
    else:
        raise AttributeError('no face API')


def key_blink(ch, F, frame, base):
    if hasattr(F, 'key_blink'):
        F.key_blink(ch['rig'], frame, base)
    elif hasattr(F, 'blink'):
        F.blink(ch['rig'], frame, base)


def place(ch, xy, heading):
    """put the character's top object at xy facing `heading` (0 = -Y, 90 = +X)"""
    rig = ch['rig']
    top = rig
    while top.parent is not None:
        top = top.parent
    top.rotation_mode = 'XYZ'
    top.rotation_euler.z = math.radians(heading)
    bpy.context.view_layer.update()
    hb = rig.pose.bones['Hips']
    cur = rig.matrix_world @ hb.head
    top.location.x += xy[0] - cur.x; top.location.y += xy[1] - cur.y
    bpy.context.view_layer.update()


def ground(ch, f):
    """library idles can hover 1-2 cm (woman README): drop the character so the lowest sole point is on z=0"""
    rig = ch['rig']; top = rig
    while top.parent is not None:
        top = top.parent
    bpy.context.scene.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    zmin = None
    for o in ch['meshes']:
        if o.hide_render or o.type != 'MESH':
            continue
        e = o.evaluated_get(dg); me = e.to_mesh()
        co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co)
        mw = np.array(e.matrix_world); z = (co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3])[:, 2].min()
        e.to_mesh_clear()
        zmin = z if zmin is None else min(zmin, z)
    if zmin is not None and abs(zmin) > 0.002:
        top.location.z -= zmin
        bpy.context.view_layer.update()
    return zmin


def strip(ch, act, f_start, f_end, a0, a1):
    """NLA strip of library action frames a0..a1 (1-based clip seconds -> frames) stretched over f_start..f_end"""
    rig = ch['rig']
    ad = rig.animation_data or rig.animation_data_create()
    tr = ad.nla_tracks.new(); tr.name = 'body_mocap'
    s = tr.strips.new(act.name, f_start, act)
    s.action_frame_start = 1 + a0 * FPS
    s.action_frame_end = 1 + a1 * FPS
    s.scale = (f_end - f_start) / max(1.0, (s.action_frame_end - s.action_frame_start))
    s.blend_in = 0; s.blend_out = 0
    s.extrapolation = 'HOLD'
    return s


def head_delta(ch, keys):
    """keys: [(frame, yaw_deg, pitch_deg)] - neck 40 % / head 60 %, about the WORLD up axis and the body's side axis,
    keyed as COMBINE deltas on the overlay action (Bezier = eased)"""
    rig = ch['rig']
    Rw = rig.matrix_world.to_3x3().normalized()
    for f, yaw, pitch in keys:
        for bn, share in (('Neck', 0.4), ('Head', 0.6)):
            if bn not in rig.pose.bones:
                continue
            b = rig.data.bones[bn]
            Bw = Rw @ b.matrix_local.to_3x3()            # rest bone frame in world
            up_l = Bw.inverted() @ Vector((0, 0, 1))
            side_l = Bw.inverted() @ (Rw @ Vector((1, 0, 0)))
            q = Quaternion(up_l, math.radians(yaw * share)) @ Quaternion(side_l, math.radians(-pitch * share))
            pb = rig.pose.bones[bn]; pb.rotation_mode = 'QUATERNION'
            pb.rotation_quaternion = q
            pb.keyframe_insert('rotation_quaternion', frame=f, group='headturn')


def head_dense(ch, f0, f1, wants):
    """every frame f0..f1: key Neck/Head COMBINE deltas that (a) remove any SIDEWAYS lean (owner rule: head level)
    and (b) add the wanted eased yaw/pitch (degrees, from `wants(f)` -> (yaw, pitch)). Body stays pure mocap."""
    rig = ch['rig']; scn = bpy.context.scene
    lu = 'LeftUpLeg' if 'LeftUpLeg' in rig.pose.bones else None
    W = rig.matrix_world.to_3x3().normalized()
    for f in range(f0, f1 + 1):
        scn.frame_set(f)
        for bn in ('Neck', 'Head'):
            pb = rig.pose.bones.get(bn)
            if pb is None:
                continue
            pb.rotation_mode = 'QUATERNION'
            pb.rotation_quaternion = Quaternion(); bpy.context.view_layer.update()
            B = pb.matrix.to_3x3().normalized()                      # armature space
            y = (W @ B).col[1].normalized()
            sd = (rig.matrix_world @ rig.pose.bones['LeftUpLeg'].head) - (rig.matrix_world @ rig.pose.bones['RightUpLeg'].head)
            sd.z = 0; sd.normalize()
            fw = sd.cross(Vector((0, 0, 1)))
            ang = math.atan2(y.dot(sd), y.dot(Vector((0, 0, 1))))
            Rc = Matrix.Rotation(-ang, 3, fw)
            if abs((Rc @ y).dot(sd)) > abs(y.dot(sd)):
                Rc = Matrix.Rotation(ang, 3, fw)
            yaw, pitch = wants(f)
            share = 0.4 if bn == 'Neck' else 0.6
            Rw = Matrix.Rotation(math.radians(yaw * share), 3, 'Z') @ Matrix.Rotation(math.radians(-pitch * share), 3, sd) @ Rc
            Ra = W.inverted() @ Rw @ W                                 # world delta -> armature space
            L = B.inverted() @ Ra @ B
            pb.rotation_quaternion = L.to_quaternion()
            pb.keyframe_insert('rotation_quaternion', frame=f, group='headturn')
            bpy.context.view_layer.update()


def interp_keys(keys):
    """[(frame, yaw, pitch)] -> eased function f -> (yaw, pitch)"""
    def fn(f):
        if f <= keys[0][0]:
            return keys[0][1:]
        for (a, ya, pa), (b, yb, pb_) in zip(keys, keys[1:]):
            if a <= f <= b:
                u = (f - a) / max(b - a, 1); u = u * u * (3 - 2 * u)
                return ya + (yb - ya) * u, pa + (pb_ - pa) * u
        return keys[-1][1:]
    return fn


def shake_keys(f0, dur, deg):
    """one slow small head shake: 0, -deg, +deg, -deg/2, 0 (eased)"""
    n = dur
    return [(f0, 0, 0), (f0 + int(n * 0.25), -deg, 0), (f0 + int(n * 0.55), deg, 0), (f0 + int(n * 0.8), -deg * 0.4, 0),
            (f0 + n, 0, 0)]


def build(chars, idiot_end_xy, fam_c, f_start, f_end, arrive):
    """chars: role -> dict(rig, scripts, dir, role); returns per-role info"""
    d = np.array(idiot_end_xy) - fam_c; d /= np.linalg.norm(d)
    hd = math.degrees(math.atan2(d[0], -d[1]))
    right = -np.array([-d[1], d[0]])
    pos = {'grandma': fam_c - right * 0.72, 'wife': fam_c, 'kid': fam_c + right * 0.58}
    turn = {'grandma': 6, 'wife': 0, 'kid': -8}
    out = {}
    for role in ('grandma', 'wife', 'kid'):
        if role not in chars:
            continue
        ch = chars[role]
        name, clip, a0, a1 = CLIP[role]
        act = library_action(ch['dir'], name, clip)
        place(ch, pos[role], hd + turn[role])
        strip(ch, act, f_start, f_end, a0, a1)
        ground(ch, f_start + 30)
        ov = bpy.data.actions.new(f'{role}_face_head')
        ch['rig'].animation_data.action = ov
        ch['rig'].animation_data.action_blend_type = 'COMBINE'
        F = face_mod(ch)
        P = FACE[role]
        rng = np.random.default_rng(len(role))
        # faces: neutral, then the reaction a beat (~0.2 s) after he arrives
        tl = [(f_start, P['neutral'])]
        if role == 'kid':
            tl += [(arrive - 30, P['neutral']), (arrive - 18, P['wide'])]
            hk = [(f_start, 0, 0), (arrive - 34, 0, 0), (arrive - 22, 0, 14), (arrive + 6, 0, 14),   # up at the smoke
                  (arrive + 20, -12, -4)]                                                         # then at his dad
        else:
            fr = arrive + 6 + (4 if role == 'grandma' else 0)
            tl += [(fr, P['neutral']), (fr + 12, P['disappointed'])]
            hk = [(f_start, 0, 0)] + shake_keys(fr + 10, 48, 7 if role == 'wife' else 6)
        for fk, c in tl:
            key_face(ch, F, fk, c)
        f = f_start + int(rng.uniform(20, 50))
        while f < f_end - 6:
            if all(abs(f - fk) > 8 and abs(f + 5 - fk) > 8 for fk, _ in tl):
                base = [c for fk, c in tl if fk <= f][-1]
                key_blink(ch, F, f, base)
            f += int(rng.uniform(70, 150))
        import anim as _A
        with _A.rigs_only():
            head_dense(ch, f_start, f_end, interp_keys(hk))
        if hasattr(F, 'ease_all'):
            F.ease_all(ch['rig'])
        out[role] = dict(pos=pos[role], heading=hd + turn[role])
    return out
