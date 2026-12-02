"""SCENE 6 "10 AM - the toenail strike" - shots 1-2 (0.00-7.70 s). 30 fps, 16:9, PS1 look.
Shot 1 (f1-132): close on a guy's head on the sidewalk, slow pull-back; dream bubble with a bare foot +
            big toenail grows at 2.30 s ("weird"), holds, pops by 4.40.   FOCUS: his head / the idea.
Shot 2 (f133-231): HARD CUT. Five protesters march toward camera with blank signs; the leader carries the
            giant inflatable foot. Low-angle push toward the foot; on the toenail at 6.42 s.  FOCUS: the foot.
Body motion = CMU mocap only (idle_still; walk legs + look_at_device arms, hands IK'd onto the sticks)."""
import sys, os, math
sys.path.insert(0, '/home/user/My-videos/iq30_video/scripts68')
sys.path.insert(0, '/home/user/My-videos/mocap')
import bpy, numpy as np
from mathutils import Vector, Matrix
from common import *
import mocap, sets as S, props68 as P, cast as C, toeprops as T

FPS = 30
SH1 = (1, 132)
SH2 = (133, 231)
STILLS = REPO + '/iq30_video/stills68'


def sec(t):
    return int(round(t * FPS)) + 1


# ---------------------------------------------------------------- mocap helpers
def upright(T_, M, hips, bones=('Spine', 'Spine1', 'Spine2', 'Neck', 'Head')):
    """Owner rule: no sideways lean of spine/neck/head (forward/back lean kept)."""
    Pp = mocap.target_fk(T_, M, hips)
    l = Pp[:, T_.map['LeftUpLeg']] - Pp[:, T_.map['RightUpLeg']]
    l[:, 2] = 0
    l /= np.linalg.norm(l, axis=1, keepdims=True)
    fwd = np.cross(l, [0, 0, 1.0])
    M = M.copy()
    for b in bones:
        i = T_.j(b)
        if i is None:
            continue
        up = np.einsum('fij,j->fi', M[:, i] @ T_.R[i], [0, 1.0, 0])
        tilt = np.arcsin(np.clip((up * l).sum(1), -1, 1))
        tilt = mocap.smooth(tilt, 2.0)
        for f in range(len(M)):
            M[f, i] = mocap.rot_axis_vec(fwd[f], tilt[f]) @ M[f, i] if hasattr(mocap, 'rot_axis_vec') else _rot(fwd[f], tilt[f]) @ M[f, i]
    return M


def _rot(axis, ang):
    a = axis / np.linalg.norm(axis)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + math.sin(ang) * K + (1 - math.cos(ang)) * K @ K


ARM_BONES = ('Shoulder', 'Arm', 'ForeArm', 'Hand')


def smooth_M(M, sigma=1.6):
    """Gaussian filter every bone's world rotation (quaternions, sign-aligned) - no frame-to-frame jitter."""
    q = mocap.mat_to_quat(M)
    for t in range(1, len(q)):
        flip = (q[t] * q[t - 1]).sum(-1) < 0
        q[t, flip] *= -1
    q = mocap.smooth(q, sigma)
    q /= np.linalg.norm(q, axis=-1, keepdims=True)
    return mocap.quat_to_mat(q)


def fix_knees(T_, M, hips, limit=-2.0):
    """Knees never bend backwards: where a knee is straighter than `limit` deg (backwards), lower the hips a
    little (eased) and re-solve both legs to the same ankle positions with the knee pole pointing forward."""
    for _ in range(3):
        Pp = mocap.target_fk(T_, M, hips)
        flags = mocap.joint_limits(T_, Pp, M)
        bad = np.zeros(len(M), bool)
        for s in ('Left', 'Right'):
            hp, kn, an = Pp[:, T_.map[s + 'UpLeg']], Pp[:, T_.map[s + 'Leg']], Pp[:, T_.map[s + 'Foot']]
            fwd = np.cross(Pp[:, T_.map['LeftUpLeg']] - Pp[:, T_.map['RightUpLeg']], [0, 0, 1.0])
            fwd[:, 2] = 0
            fwd /= np.linalg.norm(fwd, axis=-1, keepdims=True) + 1e-9
            sd = np.cross(fwd, [0, 0, 1.0])
            u, v = kn - hp, an - kn
            cr = -(np.cross(u, v) * sd).sum(-1)
            ang = np.degrees(np.arcsin(np.clip(cr / (np.linalg.norm(u, axis=-1) * np.linalg.norm(v, axis=-1) + 1e-9), -1, 1)))
            bad |= ang < limit
        if not bad.any():
            break
        drop = mocap.smooth(bad.astype(float), 3.0) * 0.025
        drop = np.maximum(drop, bad * 0.02)
        hips = hips - np.stack([0 * drop, 0 * drop, drop], 1)
        Pn = mocap.target_fk(T_, M, hips)
        for s in ('Left', 'Right'):
            iu, il, ia = T_.map[s + 'UpLeg'], T_.map[s + 'Leg'], T_.map[s + 'Foot']
            hp, kn, an = Pn[:, iu], Pn[:, il], Pn[:, ia]
            target = Pp[:, ia]
            fwd = np.cross(Pn[:, T_.map['LeftUpLeg']] - Pn[:, T_.map['RightUpLeg']], [0, 0, 1.0])
            fwd[:, 2] = 0
            fwd /= np.linalg.norm(fwd, axis=-1, keepdims=True) + 1e-9
            pole = (hp + an) / 2 + fwd * 0.5
            nk, na = mocap.two_bone_ik(hp, kn, an, target, pole)
            R1 = mocap.swing(kn - hp, nk - hp)
            kn1 = hp + np.einsum('fij,fj->fi', R1, kn - hp)
            an1 = kn1 + np.einsum('fij,fj->fi', R1, an - kn)
            R2 = mocap.swing(an1 - kn1, na - kn1)
            M = M.copy()
            M[:, iu] = R1 @ M[:, iu]
            M[:, il] = R2 @ R1 @ M[:, il]
    return M, hips


class _Res:
    pass


def finish(arm, T_, M, hips, f0, name, floor_z=0.0, floor_fix=True):
    """Smooth, knee fix, write the action, then lift the hips where the skinned mesh would sink into the floor."""
    M = smooth_M(M, 2.5)
    hips = mocap.smooth(hips, 1.5)
    M, hips = fix_knees(T_, M, hips)
    M = smooth_M(M, 3.2)
    act = mocap.write_action(T_, M, hips, f0, name)
    r = _Res()
    r.T, r.M, r.hips, r.action, r.frames, r.floor_z = T_, M, hips, act, (f0, f0 + len(M) - 1), floor_z
    if floor_fix:
        ground(arm, r)
        mocap.fix_floor(arm, r, tol=0.002, every=2)
    return r


def ground(arm, r, every=3):
    """Some rigs (psx_man) come out of the retarget floating: lower the whole motion so the feet meet the floor
    (10th-percentile of the per-frame lowest mesh point = floor)."""
    sc = bpy.context.scene
    meshes = mocap.body_meshes(arm)
    lows = []
    for f in range(r.frames[0], r.frames[1] + 1, every):
        sc.frame_set(f)
        pts = mocap._eval_points(meshes, bpy.context.evaluated_depsgraph_get(), step=2)
        lows.append(pts[:, 2].min())
    off = float(np.percentile(lows, 10)) - r.floor_z
    if off > 0.008:
        r.hips = r.hips - np.array([0, 0, off])
        r.action = mocap.write_action(r.T, r.M, r.hips, r.frames[0], r.action.name)
    return off


def merge_arms(T_, Mw, Md):
    """Legs/hips/spine from the walk, arms (and fingers) from the second clip, re-expressed relative to
    the walking chest so the arms ride along with the walking body."""
    ch = T_.j('Spine2') if T_.j('Spine2') is not None else T_.j('Spine1')
    rel = Mw[:, ch] @ np.swapaxes(Md[:, ch], -1, -2)
    M = Mw.copy()
    for n, i in T_.map.items():
        if any(n == s + b for s in ('Left', 'Right') for b in ARM_BONES) or 'Hand' in n:
            M[:, i] = rel @ Md[:, i]
    for i, bn in enumerate(T_.bnames):  # finger bones not in the canonical map
        if 'Hand' in bn and any(k in bn for k in ('Thumb', 'Index', 'Middle', 'Ring', 'Pinky')):
            M[:, i] = rel @ Md[:, i]
    return M


def carry_stick(arm, f0, nfr, at, heading, stick_len=1.3, grip=(-0.10, 0.14), fwd=0.37, side=0.04, name='carry'):
    """Walk while carrying a vertical stick in both hands at chest height (blank sign / foot pole).
    Returns (res, stick_frames[F,4,4]) - the stick's world matrix per frame (bottom end at origin)."""
    sw = mocap.Sequence(FPS).add('walk', start=0.5, end=0.5 + nfr / FPS + 0.2)
    sd = mocap.Sequence(FPS).add('look_at_device', start=2.0, end=min(7.0, 2.0 + nfr / FPS + 0.2), hold=max(0.0, nfr / FPS + 0.2 - 5.0))
    rw = mocap.apply(arm, sw, start_frame=f0, at=at, heading=heading, name=name + '_w')
    rd = mocap.apply(arm, sd, start_frame=f0, at=at, heading=heading, plant_feet=False, name=name + '_d')
    T_ = rw.T
    n = min(len(rw.M), len(rd.M))
    M = merge_arms(T_, rw.M[:n], rd.M[:n])
    hips = rw.hips[:n]
    M = upright(T_, M, hips)
    M = mocap.fix_arms(T_, M, hips, mocap.capsule_radii(T_), max_deg=45)   # elbows out of the torso before the IK
    Pp = mocap.target_fk(T_, M, hips)
    chest = Pp[:, T_.j('Spine2') if T_.j('Spine2') is not None else T_.j('Spine1')]
    l = Pp[:, T_.map['LeftUpLeg']] - Pp[:, T_.map['RightUpLeg']]
    l[:, 2] = 0
    l /= np.linalg.norm(l, axis=1, keepdims=True)
    f = np.cross(l, [0, 0, 1.0])
    f = mocap.smooth(f, 10.0)
    f /= np.linalg.norm(f, axis=1, keepdims=True)
    l = np.cross([0, 0, 1.0], f)
    base = mocap.smooth(chest + f * fwd - l * side, 3.0)   # stick axis point at chest height, slightly to the right
    hand_off = 0.065                                       # wrist sits this far behind the stick (palm wraps it)
    rt = base + np.array([0, 0, grip[0]]) - f * hand_off
    lt = base + np.array([0, 0, grip[1]]) - f * hand_off
    M = mocap.arm_ik(T_, M, hips, 'Right', rt, Pp)
    Pp = mocap.target_fk(T_, M, hips)
    M = mocap.arm_ik(T_, M, hips, 'Left', lt, Pp)
    r_ = finish(arm, T_, M, hips, f0, name)
    rw.M, rw.hips, rw.action = r_.M, r_.hips, r_.action
    # the stick goes where the FINAL (smoothed, grounded) right hand is: palm wraps it, never apart
    Pf = mocap.target_fk(T_, r_.M, r_.hips)
    n = len(Pf)
    l, f = l[:n], f[:n]
    rh = Pf[:, T_.map['RightHand']]
    base = mocap.smooth(rh + f * hand_off - np.array([0, 0, grip[0]]), 1.0)
    # second pass: the upper (left) hand onto the same final stick
    Mf = smooth_M(mocap.arm_ik(T_, r_.M, r_.hips, 'Left', mocap.smooth(rh, 2.0) + np.array([0, 0, grip[1] - grip[0]]), Pf), 2.0)
    rw.M = Mf
    rw.action = mocap.write_action(T_, Mf, r_.hips, f0, name)
    mats = []
    lm = l.mean(0)
    lm /= np.linalg.norm(lm)          # a carried sign/pole faces the march direction, it doesn't twist with the hips
    for k in range(n):
        R = np.stack([lm, np.cross([0, 0, 1.0], lm), [0, 0, 1.0]], 1)
        m = np.eye(4)
        m[:3, :3] = R
        m[:3, 3] = base[k] + np.array([0, 0, grip[0] - 0.45])
        mats.append(m)
    return rw, np.array(mats)


def key_matrix_track(obj, f0, mats):
    for k, m in enumerate(mats):
        obj.matrix_world = Matrix(m.tolist())
        obj.keyframe_insert('location', frame=f0 + k)
        obj.keyframe_insert('rotation_euler', frame=f0 + k)


def hand_grip(arm, curl=70):
    """Fingers wrapped round a ~2.5 cm stick (hs rig has finger bones). Thumb closes opposite."""
    for s in ('Left', 'Right'):
        for fn in ('Index', 'Middle', 'Ring', 'Pinky'):
            for k in (1, 2, 3):
                pb = arm.pose.bones.get('mixamorig:%sHand%s%d' % (s, fn, k))
                if pb:
                    pb.rotation_mode = 'XYZ'
                    pb.rotation_euler = (math.radians(curl if k == 1 else curl * 0.9), 0, 0)
        for k in (1, 2, 3):
            pb = arm.pose.bones.get('mixamorig:%sHandThumb%d' % (s, k))
            if pb:
                pb.rotation_mode = 'XYZ'
                pb.rotation_euler = (math.radians(25), 0, math.radians(-30 if s == 'Left' else 30))


# ---------------------------------------------------------------- faces (texture swap blink)
def blink_texture(src, out_name, eye_box):
    """Close the eyes in the character's own face texture: upper-lid skin over the eye + lash line."""
    from PIL import Image, ImageDraw
    im = Image.open(src).convert('RGB')
    W, H = im.size
    x0, y0, x1, y1 = [int(v * s) for v, s in zip(eye_box, (W, H, W, H))]
    lid = im.getpixel(((x0 + x1) // 2, max(0, y0 - (y1 - y0))))
    d = ImageDraw.Draw(im)
    d.ellipse([x0, y0, x1, y1], fill=lid)
    ym = int(y0 + (y1 - y0) * 0.62)
    d.line([(x0 + 1, ym), (x1 - 1, ym + 1)], fill=tuple(int(c * 0.35) for c in lid), width=max(1, (y1 - y0) // 6))
    out = os.path.join(TEXCACHE, out_name + '.png')
    im.save(out)
    return out


def add_blinks(mesh, blink_tex, frames):
    m = mesh.data.materials[0]
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    base = next(n for n in nt.nodes if n.type == 'TEX_IMAGE')
    bt = nt.nodes.new('ShaderNodeTexImage')
    bt.image = bpy.data.images.load(blink_tex)
    bt.interpolation = 'Closest'
    uv = base.inputs['Vector'].links[0].from_node if base.inputs['Vector'].links else None
    if uv:
        nt.links.new(uv.outputs[0], bt.inputs['Vector'])
    mix = nt.nodes.new('ShaderNodeMix')
    mix.data_type = 'RGBA'
    mix.name = 'BlinkMix'
    nt.links.new(base.outputs['Color'], mix.inputs[6])
    nt.links.new(bt.outputs['Color'], mix.inputs[7])
    nt.links.new(mix.outputs[2], bsdf.inputs['Base Color'])
    fac = mix.inputs[0]
    fac.default_value = 0
    fac.keyframe_insert('default_value', frame=1)
    for b in frames:  # each blink: 4 frames closed-ish (texture swap, PS1 style)
        fac.default_value = 0
        fac.keyframe_insert('default_value', frame=b - 1)
        fac.default_value = 1
        fac.keyframe_insert('default_value', frame=b)
        fac.keyframe_insert('default_value', frame=b + 2)
        fac.default_value = 0
        fac.keyframe_insert('default_value', frame=b + 3)
    for fc in nt.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = 'CONSTANT'


# ---------------------------------------------------------------- dream bubble
def dream_bubble(img_path, head_bone_world, cam, f_grow, f_pop, radius=0.26, offset=(0.38, 0.0, 0.22)):
    """Round vignette (picture on a disc, white rim) + 2 small puffs trailing to the head; faces the camera.
    Grows in 5 frames (eased overshoot), holds, pops in 4 frames."""
    root = bpy.data.objects.new('Bubble', None)
    bpy.context.scene.collection.objects.link(root)
    root.location = Vector(head_bone_world) + Vector(offset)
    tr = root.constraints.new('TRACK_TO')
    tr.target = cam
    tr.track_axis = 'TRACK_Z'
    tr.up_axis = 'UP_Y'
    m = bpy.data.materials.new('BubblePic')
    m.use_nodes = True
    nt = m.node_tree
    t = nt.nodes.new('ShaderNodeTexImage')
    t.image = bpy.data.images.load(img_path)
    t.extension = 'CLIP'
    e = nt.nodes.new('ShaderNodeEmission')
    e.inputs['Strength'].default_value = 1.0
    nt.links.new(t.outputs['Color'], e.inputs['Color'])
    nt.links.new(e.outputs[0], nt.nodes['Material Output'].inputs[0])
    bpy.ops.mesh.primitive_circle_add(vertices=64, radius=radius, fill_type='NGON')
    disc = bpy.context.object
    disc.name = 'BubbleDisc'
    # UV: centre crop of the 16:9 picture into the circle
    me = disc.data
    uvl = me.uv_layers.new()
    for loop in me.loops:
        co = me.vertices[loop.vertex_index].co
        uvl.data[loop.index].uv = (0.5 + co.x / radius * 0.5 * 0.5625, 0.5 + co.y / radius * 0.5)
    me.materials.append(m)
    white = mat('BubbleRim', (1, 1, 1), emit=((1, 1, 1), 1.2))
    bpy.ops.mesh.primitive_torus_add(major_radius=radius, minor_radius=radius * 0.06, major_segments=64, minor_segments=8)
    rim = bpy.context.object
    rim.data.materials.append(white)
    parts = [disc, rim]
    for k, (r, d) in enumerate(((0.035, 0.55), (0.06, 0.3))):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=16, ring_count=8)
        p = bpy.context.object
        p.data.materials.append(white)
        p.location = (offset[0] * d * 1.25 + radius * 0.4, -radius * (0.9 + d * 1.2), 0)  # trail down toward the head
        for pl in p.data.polygons:
            pl.use_smooth = True
        parts.append(p)
    for p in parts:
        p.parent = root
    # scale animation
    for f, s in ((f_grow - 1, 0.0), (f_grow + 3, 1.08), (f_grow + 5, 1.0), (f_pop - 4, 1.0), (f_pop - 2, 1.12), (f_pop, 0.0)):
        root.scale = (max(s, 1e-4),) * 3
        root.keyframe_insert('scale', frame=f)
    return root


# ---------------------------------------------------------------- camera
def cam_path(cam, keys):
    """keys: [(frame, loc, target, lens)] - eased (Bezier) moves, constant aim via a target empty."""
    tgt = bpy.data.objects.new(cam.name + '_tgt', None)
    bpy.context.scene.collection.objects.link(tgt)
    c = cam.constraints.new('TRACK_TO')
    c.target = tgt
    c.track_axis = 'TRACK_NEGATIVE_Z'
    c.up_axis = 'UP_Y'
    for f, loc, tg, lens in keys:
        cam.location = loc
        cam.keyframe_insert('location', frame=f)
        tgt.location = tg
        tgt.keyframe_insert('location', frame=f)
        cam.data.lens = lens
        cam.data.keyframe_insert('lens', frame=f)
    return tgt


def build():
    sc = reset()
    sc.render.fps = FPS
    sc.frame_start, sc.frame_end = 1, SH2[1]
    sun = daylight(1.0, sun_rot=(math.radians(48), 0, math.radians(-30)), sky_str=0.7)
    S.street()

    # ---------- shot 1: a guy on the sidewalk (protest leader body), idle, faces the road (+Y)
    gx, gy = -30.0, -6.3
    ga, gm = C.make(C.CAST[0], loc=(gx, gy, 0.15), rot_z=math.pi)
    seq = mocap.Sequence(FPS).add('idle_still', start=1.0, end=1.0 + SH1[1] / FPS + 0.3)
    r1 = mocap.apply(ga, seq, start_frame=1, at=(gx, gy), heading=180, floor_z=0.15, name='guy_idle')
    r1.M = upright(r1.T, r1.M, r1.hips)
    finish(ga, r1.T, r1.M, r1.hips, 1, 'guy_idle', floor_z=0.15)
    tex = gm.data.materials[0].node_tree.nodes['Image Texture'].image.filepath if 'Image Texture' in gm.data.materials[0].node_tree.nodes else None
    src_tex = next(n.image.filepath for n in gm.data.materials[0].node_tree.nodes if n.type == 'TEX_IMAGE')
    add_blinks(gm, blink_texture(src_tex, 'leader_blink', (0.39, 0.728, 0.475, 0.77)), [sec(0.9), sec(3.5)])
    bpy.context.view_layer.update()
    sc.frame_set(1)
    hb = ga.pose.bones['mixamorig:Head']
    head = ga.matrix_world @ hb.head
    eye = head + Vector((0, 0.0, 0.08))
    cam1 = camera((gx, gy + 0.55, eye.z + 0.02), eye, lens=35, name='Cam1')
    # slow pull-back from the face to head+shoulders with room for the bubble (focus: head -> idea)
    cam_path(cam1, [(1, (gx - 0.05, gy + 0.62, eye.z + 0.03), (gx, gy, eye.z), 32),
                    (60, (gx - 0.25, gy + 1.15, eye.z + 0.08), (gx + 0.12, gy, eye.z + 0.08), 32),
                    (132, (gx - 0.45, gy + 1.65, eye.z + 0.12), (gx + 0.22, gy, eye.z + 0.12), 32)])
    dream_bubble(STILLS + '/s6_toenail_foot.png', head, cam1, sec(2.30), sec(4.40) - 1,
                 radius=0.26, offset=(0.42, 0.10, 0.20))

    # ---------- shot 2: the march. Street runs along X; they walk toward -X.
    walkers = []
    nfr = SH2[1] - SH2[0] + 1
    lead_at = (12.0, 0.0)
    la, lm = C.make(C.CAST[0], loc=(lead_at[0], lead_at[1], 0), rot_z=math.radians(90))
    rl, mats = carry_stick(la, SH2[0], nfr, lead_at, -90, grip=(-0.12, 0.16), name='leader_walk')
    hand_grip(la)
    foot = P.inflatable_foot('GiantFoot', loc=(0, 0, 0), tilt=118)  # top of the foot tipped toward the street
    pole_track = bpy.data.objects.new('PoleTrack', None)
    sc.collection.objects.link(pole_track)
    foot.parent = pole_track
    foot.location = (0, 0, -0.55)       # pole bottom ~0.5 m under the lower hand
    key_matrix_track(pole_track, SH2[0], mats)
    walkers.append(la)
    others = [(C.CAST[1], (13.6, -1.4)), (C.CAST[2], (13.4, 1.5)), (C.CAST[3], (15.2, -0.4)), (C.CAST[4], (15.0, 2.2))]
    for k, (ent, at) in enumerate(others):
        a, m = C.make(ent, loc=(at[0], at[1], 0), rot_z=math.radians(90))
        r, mts = carry_stick(a, SH2[0], nfr, at, -90, name='prot%d_walk' % k)
        hand_grip(a)
        sign = P.protest_sign('Sign%d' % k, loc=(0, 0, 0))
        tr = bpy.data.objects.new('SignTrack%d' % k, None)
        sc.collection.objects.link(tr)
        sign_root = bpy.data.objects.new('SignRoot%d' % k, None)
        sc.collection.objects.link(sign_root)
        for o in [sign] + list(sign.children):
            pass
        sign.parent = tr
        sign.location = (0, 0, 1.25 - 0.45 / 2 + 0.05)  # board centre above the stick bottom
        key_matrix_track(tr, SH2[0], mts)
        walkers.append(a)
    # camera 2: low, ahead of the leader, retreating slower than he walks -> slow push toward the foot;
    # aim at the giant foot's toenails (focus of 'toenail' at 6.42 s)
    f0, f1 = SH2
    cam2 = camera((4.0, -1.0, 0.55), (11, 0, 3.0), lens=30, name='Cam2')
    keys = []
    for f in (f0, f0 + 33, f0 + 61, f1):
        k = f - f0
        hx, hy = rl.hips[min(k, len(rl.hips) - 1)][:2]
        tt = k / (f1 - f0)
        dist = 7.5 - 3.3 * (1 - (1 - tt) ** 2)   # eased push-in 7.5 m -> 4.2 m
        top = Vector(mats[min(k, len(mats) - 1)][:3, 3]) + Vector((0, 0, 2.6))
        aim = Vector((hx, hy, 1.6)).lerp(top + Vector((0, 0, 0.35)), min(1.0, 0.45 + tt))   # toes+nails stay in frame   # leader+foot -> the toenails
        keys.append((f, (hx - dist, hy - 1.3 + 0.4 * tt, 0.6 + 0.3 * tt), tuple(aim), 30 + 6 * tt))
    cam_path(cam2, keys)
    # hard cut: camera switch markers
    m1 = sc.timeline_markers.new('sh1', frame=SH1[0])
    m1.camera = cam1
    m2 = sc.timeline_markers.new('sh2', frame=SH2[0])
    m2.camera = cam2
    sc.camera = cam1
    return sc


if __name__ == '__main__':
    build()
    bpy.ops.wm.save_as_mainfile(filepath=REPO + '/iq30_video/scripts68/_src/scene6.blend')
    print('SAVED')
