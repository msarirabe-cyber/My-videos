"""Jake for the gorilla burp Short (how-to). Body = CMU mocap (bz_jake_seq); face, jaw, eyes, head look by hand
(allowed). The fall's drop height is a ballistic offset of the whole body (gravity), the body pose is the mocap.
build_jake(out, P) -> out gets arm, ms, res, phone, look."""
import bpy, sys, math, os
sys.path[:0] = ['/home/user/My-videos/mocap', '/home/user/My-videos/assets/characters/cc_cast',
                '/home/user/My-videos/gorilla_short/scripts', '/tmp/work/burp/scripts']
import numpy as np, mocap, load_cc, mixseq, bz_jake_seq, bz_layout as L
from mathutils import Vector, Euler, Matrix, Quaternion
CC = '/home/user/My-videos/assets/characters/cc_cast'
fr = L.fr
DEF_P = {"at": [-0.6, 0.3], "rt": 34, "r0": 1.3, "hold": 0.119, "wt": -76, "wt2": -92}
PHONE_OFF = 11.92        # v2: put away while he stands up, when the camera is on the gorilla/door (off him)
PHONE_ON = 3.95          # phone appears in his right hand (out of the pocket) - hand is at the hip there
PHONE_SEQ = '/mnt/project-files/gorilla_burp_short/build/phone_seq_v2'   # v2: this very video (frames of the final) plays on the screen
PHONE_SEQ_START = 0.0    # video second when the phone's clip starts playing

def _link(o):
    bpy.context.scene.collection.objects.link(o); return o

def smooth_action(arm, win=5):
    K = np.ones(win) / win; h = win // 2
    for fc in arm.animation_data.action.fcurves:
        kp = fc.keyframe_points
        if len(kp) < win * 2 or ('location' in fc.data_path and 'Hip' in fc.data_path): continue
        v = np.array([k.co[1] for k in kp]); sm = np.convolve(np.pad(v, h, mode='edge'), K, mode='valid')
        for k, x in zip(kp, sm): k.co[1] = x; k.handle_left[1] = x; k.handle_right[1] = x
        fc.update()

def drop(arm, t_land, h0):
    """already falling at frame 1: the body is lifted by the fall still to come, going to 0 at t_land (gravity)."""
    v0 = (h0 - 4.9 * t_land ** 2) / t_land
    z0 = arm.location.z
    for f in range(1, fr(t_land) + 3):
        t = (f - 1) / L.FPS
        arm.location.z = z0 + max(0.0, h0 - v0 * t - 4.9 * t * t)
        arm.keyframe_insert('location', index=2, frame=f)
    for fc in arm.animation_data.action.fcurves:
        if fc.data_path == 'location' and fc.array_index == 2:
            for k in fc.keyframe_points: k.interpolation = 'LINEAR'
    return v0

GRIP = dict(tw=90.0, px=-3.4, py=8.8, pz=7.0, t1=25.0, t2=25.0, tx=15.0, c1=10.0, c2=70.0)   # v2 firm grip: fingertips 2-8 mm from the phone, palm 6 mm, no overlap   # tuned: no hand/phone overlap, tips on the edges
def phone_grip(arm, t_up0=3.7, t_up1=4.2, t_dn0=7.0, t_dn1=7.35, t_g0=3.75, t_g1=3.95):
    """v2: one-handed grip. The right forearm turns (supination, 90 deg about its own axis) so the palm faces his eyes
    while he watches; the fingers curl round the phone's left edge and the thumb lies along its right edge."""
    sc = bpy.context.scene; pb = arm.pose.bones
    fa = pb['CC_Base_R_Forearm']; fa.rotation_mode = 'QUATERNION'
    # forearm turn (deg) over time: palm to his face while he watches, then back to the clip's own hand for the crouch
    TW = [(t_up0, 0.0), (t_up1, GRIP['tw']), (t_dn0, GRIP['tw']), (t_dn1, 0.0)]
    def tw(t):
        if t <= TW[0][0] or t >= TW[-1][0]: return 0.0
        for (a0, v0), (a1, v1) in zip(TW, TW[1:]):
            if a0 <= t <= a1:
                x = (t - a0) / (a1 - a0); x = x * x * (3 - 2 * x); return v0 + (v1 - v0) * x
        return 0.0
    fs = list(range(fr(t_up0) - 1, fr(t_dn1) + 2)); qs = {}
    for f in fs: sc.frame_set(f); qs[f] = fa.rotation_quaternion.copy()
    for f in fs:
        fa.rotation_quaternion = qs[f] @ Quaternion((0, 1, 0), math.radians(tw((f - 1) / L.FPS)))
        fa.keyframe_insert('rotation_quaternion', frame=f)
    def setq(nm, e, f):
        b = pb[nm]; b.rotation_mode = 'QUATERNION'; b.rotation_quaternion = Euler([math.radians(v) for v in e]).to_quaternion()
        b.keyframe_insert('rotation_quaternion', frame=f)
    # grip from when the phone comes out until he pockets it while standing up (off camera, 11.9 s), then relaxed.
    #   The mocap keys every finger bone on every frame, so every frame in the window is keyed.
    g0, g1, g2, g3 = fr(t_g0), fr(t_g1), fr(PHONE_OFF), fr(PHONE_OFF) + 5
    for k in range(g0, g3 + 1):
        g = (k - g0) / (g1 - g0) if k < g1 else (1.0 if k <= g2 else 1.0 - (k - g2) / (g3 - g2))
        g = max(0.0, min(1.0, g)); g = g * g * (3 - 2 * g)
        for fn, e1, e2 in (('Index', 0, -6), ('Mid', 0, 5), ('Ring', 0, 0), ('Pinky', 8, 5)):
            setq(f'CC_Base_R_{fn}1', (0, 0, g * (GRIP['c1'] + e1)), k); setq(f'CC_Base_R_{fn}2', (0, 0, g * (GRIP['c2'] + e2)), k)
        setq('CC_Base_R_Thumb1', (g * GRIP['tx'], 0, g * GRIP['t1']), k); setq('CC_Base_R_Thumb2', (0, 0, g * GRIP['t2']), k)

def make_phone(arm, ms):
    """a real-size smartphone (71 x 147 x 8 mm), rounded, black glass, aluminium edge; screen plays PHONE_SEQ"""
    bpy.ops.mesh.primitive_cube_add(size=1); body = bpy.context.object; body.name = 'Phone'
    body.scale = (0.071, 0.147, 0.008); bpy.ops.object.transform_apply(scale=True)
    bv = body.modifiers.new('bev', 'BEVEL'); bv.width = 0.0035; bv.segments = 6
    mb = bpy.data.materials.new('phone_body'); mb.use_nodes = True
    b = mb.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (0.02, 0.02, 0.025, 1)
    b.inputs['Metallic'].default_value = 0.8; b.inputs['Roughness'].default_value = 0.3
    body.data.materials.append(mb)
    bpy.ops.mesh.primitive_plane_add(size=1); scr = bpy.context.object; scr.name = 'PhoneScreen'
    scr.scale = (0.066, 0.142, 1); bpy.ops.object.transform_apply(scale=True)
    scr.location = (0, 0, 0.00405); scr.parent = body
    ms_ = bpy.data.materials.new('phone_screen'); ms_.use_nodes = True; nt = ms_.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    o = nt.nodes.new('ShaderNodeOutputMaterial'); mix = nt.nodes.new('ShaderNodeMixShader')
    em = nt.nodes.new('ShaderNodeEmission'); gl = nt.nodes.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = 0.05
    gl.inputs['Color'].default_value = (1, 1, 1, 1)
    lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.08
    tex = nt.nodes.new('ShaderNodeTexImage')
    files = sorted(os.listdir(PHONE_SEQ)) if os.path.isdir(PHONE_SEQ) else []
    if files:
        img = bpy.data.images.load(os.path.join(PHONE_SEQ, files[0])); img.source = 'SEQUENCE'
        tex.image = img; iu = tex.image_user
        iu.frame_duration = len(files); iu.frame_start = fr(PHONE_SEQ_START); iu.frame_offset = 0; iu.use_auto_refresh = True
        iu.use_cyclic = False
        nt.links.new(tex.outputs['Color'], em.inputs['Color'])
    em.inputs['Strength'].default_value = 1.6
    nt.links.new(lw.outputs['Fresnel'], mix.inputs[0]); nt.links.new(em.outputs[0], mix.inputs[1]); nt.links.new(gl.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], o.inputs['Surface'])
    scr.data.materials.append(ms_)
    # hold it in the right hand: placed in world space at a frame where he looks at it (screen toward his eyes,
    # centre ~6 cm along the fingers from the hand bone), then follows the hand with a Child Of constraint
    # v2: lies in the palm of his right hand (see phone_grip): back on the palm, screen toward his eyes, top away from him
    sc = bpy.context.scene; f = fr(5.0); sc.frame_set(f); bpy.context.view_layer.update()
    pb = arm.pose.bones; Hm = arm.matrix_world @ pb['CC_Base_R_Hand'].matrix
    # screen normal = palm side (hand -X), long axis = thumb direction (hand +Z); built as a proper rotation (the hand
    #   matrix may be mirrored, which would mirror the phone and flip the camera locked to it)
    R3 = Hm.to_3x3(); n = -(R3.col[0]).normalized(); up = R3.col[2].normalized(); up = (up - n * up.dot(n)).normalized()
    x = up.cross(n)
    C = Hm @ Vector((GRIP['px'], GRIP['py'], GRIP['pz']))
    body.matrix_world = Matrix.Translation(C) @ Matrix((x, up, n)).transposed().to_4x4()
    cons = body.constraints.new('CHILD_OF'); cons.target = arm; cons.subtarget = 'CC_Base_R_Hand'
    cons.inverse_matrix = Hm.inverted()
    sc.frame_set(1)
    return body, scr

def build_jake(out, P=None, face=True):
    P = dict(DEF_P, **(P or {}))
    _, arm, ms = load_cc.load(f'{CC}/jake/source/Jake.fbx', 1.78, (0, 0, 0), name='Jake')
    try:
        import g_scene; g_scene.hide_under_clothes(ms)
    except Exception as e: print('hide_under_clothes skipped', e)
    A, B, C, D = bz_jake_seq.seqs(P)
    LEFT_ARM = lambda n: mixseq.ARMS(n) and (n.startswith('Left') or n.startswith('L'))
    LEGS = lambda n: any(k in n for k in ('UpLeg', 'Leg', 'Foot', 'Toe', 'HipJoint')) and 'Arm' not in n
    seq = mixseq.MixSeq(mixseq.MixSeq(mixseq.MixSeq(A, B, mixseq.ARMS), D, LEFT_ARM), C, LEGS)
    res = mocap.apply(arm, seq, start_frame=1, at=tuple(P['at']), heading=0.0)
    mocap.fix_floor(arm, res, tol=0.008); mocap.fix_floor(arm, res, tol=0.008)
    smooth_action(arm, 5)
    mocap.fix_floor(arm, res, tol=0.008)
    drop(arm, P.get('t_land', 0.5), P.get('h0', 2.0))
    out.update(arm=arm, ms=ms, res=res)
    if not face: return out
    keys = sorted({k.name for o in ms if o.data.shape_keys for k in o.data.shape_keys.key_blocks[1:]})
    SCARED = {'Brow_Raise_Inner_L': 0.8, 'Brow_Raise_Inner_R': 0.8, 'Brow_Raise_Outer_L': 0.5, 'Brow_Raise_Outer_R': 0.5, 'Eye_Wide_L': 0.6, 'Eye_Wide_R': 0.6, 'Mouth_Open': 0.3}
    FOCUS = {'Brow_Raise_Inner_L': 0.35, 'Brow_Raise_Inner_R': 0.35, 'Mouth_Lips_Tight': 0.3}
    BURP = {'Mouth_Open': 0.6, 'Brow_Drop_L': 0.25, 'Brow_Drop_R': 0.25, 'Eye_Squint_L': 0.15, 'Eye_Squint_R': 0.15}
    BROWS_UP = {'Brow_Raise_Inner_L': 0.9, 'Brow_Raise_Inner_R': 0.9, 'Brow_Raise_Outer_L': 0.9, 'Brow_Raise_Outer_R': 0.9, 'Eye_Wide_L': 0.5, 'Eye_Wide_R': 0.5, 'Mouth_Smile_L': 0.15, 'Mouth_Smile_R': 0.15}
    CALM = {'Mouth_Smile_L': 0.35, 'Mouth_Smile_R': 0.35, 'Cheek_Raise_L': 0.15, 'Cheek_Raise_R': 0.15}
    def face_at(t, vals): load_cc.face(ms, {k: vals.get(k, 0.0) for k in keys}, frame=fr(t))
    for t, v in ((0, SCARED), (3.3, SCARED), (3.8, FOCUS), (7.7, FOCUS), (7.85, BURP), (8.6, BURP), (8.8, FOCUS), (9.4, FOCUS),
                 (9.55, BURP), (10.3, BURP), (10.5, FOCUS), (10.95, FOCUS), (11.15, BROWS_UP), (11.7, BROWS_UP), (12.1, CALM), (L.LAST / L.FPS, CALM)):
        face_at(t, v)
    for t in (3.6, 6.3, 9.0, 12.0, 13.8):
        for dt, v in ((0, 0.0), (2, 1.0), (4, 0.0)): load_cc.face(ms, {'Eye_Blink': v}, frame=fr(t) + dt)
    jb = arm.pose.bones['CC_Base_JawRoot']; jb.rotation_mode = 'QUATERNION'
    for fc in list(arm.animation_data.action.fcurves):
        if 'CC_Base_JawRoot' in fc.data_path: arm.animation_data.action.fcurves.remove(fc)
    for t, deg in ((0, 9), (2.2, 9), (3.3, 6), (3.7, 0), (7.75, 0), (7.95, 22), (8.5, 21), (8.7, 0), (9.45, 0), (9.65, 22), (10.2, 20), (10.4, 0),
                   (11.1, 3), (11.6, 3), (11.9, 0), (L.LAST / L.FPS, 0)):
        jb.rotation_quaternion = Euler((0, 0, math.radians(deg))).to_quaternion(); jb.keyframe_insert('rotation_quaternion', frame=fr(t))
    phone_grip(arm)
    phone, scr = make_phone(arm, ms)
    for t, v in ((0, False), (PHONE_ON - 0.01, False), (PHONE_ON, True), (PHONE_OFF - 0.01, True), (PHONE_OFF, False)):
        phone.hide_render = not v; scr.hide_render = not v; phone.hide_viewport = not v
        phone.keyframe_insert('hide_render', frame=fr(t)); scr.keyframe_insert('hide_render', frame=fr(t))
    out.update(phone=phone, screen=scr)
    # eyes: up at the sky while falling, at the gorillas once down, ahead while running, on the phone, then the door
    look = _link(bpy.data.objects.new('jake_look', None))
    out['look'] = look
    for t, p in ((0, (-0.6, -2.0, 4.0)), (0.5, (-0.6, -2.5, 2.5)), (0.95, (-1.0, -8.0, 0.8)), (2.3, (-1.0, -8.0, 0.8)), (2.6, (-0.8, 9.0, 1.4)), (3.6, (-0.8, 9.0, 1.4))):
        look.location = p; look.keyframe_insert('location', frame=fr(t))
    c = look.constraints.new('COPY_LOCATION'); c.target = phone
    for t, v in ((0, 0), (3.85, 0), (4.3, 1), (11.5, 1), (11.9, 0)):
        c.influence = v; c.keyframe_insert('influence', frame=fr(t))
    for t, p in ((11.9, (1.6, 6.0, 1.5)), (L.LAST / L.FPS, (1.6, 6.0, 1.5))):
        look.location = p; look.keyframe_insert('location', frame=fr(t))
    for e in ('CC_Base_L_Eye', 'CC_Base_R_Eye'):
        cc = arm.pose.bones[e].constraints.new('DAMPED_TRACK'); cc.target = look; cc.track_axis = 'TRACK_NEGATIVE_Y'
        cc.influence = 0.0; cc.keyframe_insert('influence', frame=1); cc.keyframe_insert('influence', frame=fr(2.2))
        cc.influence = 0.6; cc.keyframe_insert('influence', frame=fr(2.6))
    return out
