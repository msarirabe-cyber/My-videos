"""Panther short - builds the whole animated scene (24 fps, voice starts at frame 1, LAST = 488).
Words (panther_words.json): panthers 0.92 | don't run 1.82-2.3 | rather 2.78 | look huge 3.9-4.4 | raise your arms 5.1-5.8 |
open your jacket 6.06-6.9 (no jacket: arms spread wide) | yell as loud as you can 7.06-8.5 | back away slowly 9.1-10.3 |
never taking your eyes off them 10.66-12.1 | twist 12.58-13.3 | hunt alone 13.9-15.7 | surrounded by them 16.3-17.3 | at the zoo 17.84-18.96
usage: import pt_scene; S = pt_scene.build(W, H, SAMPLES)"""
import bpy, sys, os, math
sys.path[:0] = ['/home/user/My-videos/mocap', '/home/user/My-videos/assets/characters/cc_cast',
                '/home/user/My-videos/seagull_short/scripts', '/home/user/My-videos/panther_short/scripts']
import numpy as np
import mocap, load_cc, sg_set as SG, pt_set as P
from mathutils import Vector, Quaternion, Euler

FPS = 24; LAST = 488
def fr(t): return int(round(t * FPS)) + 1
CC = '/home/user/My-videos/assets/characters/cc_cast'

# panthers: (angle from -Y in degrees, radius, idle phase, idle speed). P0 = the one in front of Jake, P1 = the lone hunter
PANTHERS = [(0, 3.9), (52, 3.5), (-52, 3.5), (104, 3.3), (-104, 3.3)]

def outfit(ms, top=None, bottom=None):
    """recolour clothes (multiply the base colour) - a visibly different visitor"""
    for o in ms:
        n = o.name.lower()
        col = top if any(k in n for k in ('shirt', 'top', 'hoodie', 'jacket', 'sweater', 'tshirt', 'blouse')) else \
              bottom if any(k in n for k in ('pant', 'jean', 'short', 'skirt', 'trouser')) else None
        if col is None: continue
        for s in o.material_slots:
            m = s.material.copy(); s.material = m; nt = m.node_tree
            b = next(nd for nd in nt.nodes if nd.type == 'BSDF_PRINCIPLED')
            mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'COLOR'; mix.inputs['Factor'].default_value = 0.85
            if b.inputs['Base Color'].is_linked:
                nt.links.new(b.inputs['Base Color'].links[0].from_socket, mix.inputs[6])
            else:
                mix.inputs[6].default_value = b.inputs['Base Color'].default_value
            mix.inputs[7].default_value = (*col, 1); nt.links.new(mix.outputs[2], b.inputs['Base Color'])

def smooth_action(arm, win=5):
    K = np.ones(win) / win; h = win // 2
    for fc in arm.animation_data.action.fcurves:
        kp = fc.keyframe_points
        if len(kp) < win * 2 or 'location' in fc.data_path and 'Hip' in fc.data_path: continue
        v = np.array([k.co[1] for k in kp]); sm = np.convolve(np.pad(v, h, mode='edge'), K, mode='valid')
        for k, x in zip(kp, sm): k.co[1] = x; k.handle_left[1] = x; k.handle_right[1] = x
        fc.update()

def upright(arm):
    """no sideways lean on the spine/neck/head keys (CLAUDE: upright posture)"""
    pass

def eye_track(arm, target, infl=1.0):
    for e in ('CC_Base_L_Eye', 'CC_Base_R_Eye'):
        pb = arm.pose.bones[e]; c = pb.constraints.new('DAMPED_TRACK'); c.target = target; c.track_axis = 'TRACK_NEGATIVE_Y'; c.influence = infl

def head_track(arm, target, keys, fwd):
    """small head turn toward a target (allowed by hand): DAMPED_TRACK on the head bone, axis = the one facing fwd at frame 1"""
    bpy.context.scene.frame_set(1)
    hb = arm.pose.bones['CC_Base_Head']; Mh = (arm.matrix_world @ hb.matrix).to_3x3().normalized()
    pb = arm.pose.bones   # the face direction = eyes minus head (not the body heading: the head may be turned)
    eyes = (arm.matrix_world @ pb['CC_Base_L_Eye'].head + arm.matrix_world @ pb['CC_Base_R_Eye'].head) / 2
    d = eyes - arm.matrix_world @ hb.head; d.z = 0; d.normalize()
    hax = {'TRACK_X': Mh.col[0], 'TRACK_NEGATIVE_X': -Mh.col[0], 'TRACK_Y': Mh.col[1], 'TRACK_NEGATIVE_Y': -Mh.col[1], 'TRACK_Z': Mh.col[2], 'TRACK_NEGATIVE_Z': -Mh.col[2]}
    hk = max(hax, key=lambda k: hax[k].dot(d))
    print('HEAD_TRACK', arm.name, hk, round(hax[hk].dot(d), 2))
    c = hb.constraints.new('DAMPED_TRACK'); c.target = target; c.track_axis = hk
    for t, v in keys:
        c.influence = v; c.keyframe_insert('influence', frame=fr(t))
    return c

def build(W=720, H=1280, SAMP=24, light=False):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
    cam, sun = SG.render_setup(W, H, SAMP)
    sc.frame_start, sc.frame_end = 1, LAST
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SAMP
    sc.cycles.use_denoising = True; sc.cycles.denoiser = 'OPENIMAGEDENOISE'; sc.cycles.use_adaptive_sampling = True
    sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2; sc.cycles.transparent_max_bounces = 8
    sc.cycles.transmission_bounces = 2; sc.cycles.volume_bounces = 0; sc.render.use_persistent_data = True
    sc.cycles.blur_glossy = 1.0; sc.cycles.caustics_reflective = False; sc.cycles.caustics_refractive = False
    sc.render.film_transparent = False; sc.render.threads_mode = 'AUTO'
    P.night_world(0.05); P.ground(); P.path(); P.fence(); P.sign()
    if not light:
        P.jungle()
        for e in P.CORRIDOR:      # the plants between the gate and the clearing vanish while the camera is high (17.4 s), for the gate shot
            for o in [e] + list(e.children):
                for f, h in ((fr(17.35), False), (fr(17.4), True)):
                    o.hide_render = h; o.keyframe_insert('hide_render', frame=f)
    lamps = P.lamps(); rim, key = P.lights(sun)
    warm = SG.link(bpy.data.objects.new('warm_rim', bpy.data.lights.new('warm_rim', 'AREA')))   # zoo lamps glow on his back
    warm.data.energy = 450; warm.data.size = 5; warm.data.color = (1.0, 0.7, 0.4)
    warm.location = (0, -7.5, 3.5); warm.rotation_euler = (Vector((0, -1.0, 0.8)) - warm.location).to_track_quat('-Z', 'Y').to_euler()
    out = dict(sc=sc, cam=cam, sun=sun)

    # ---------------- Jake ----------------
    _, arm, ms = load_cc.load(f'{CC}/jake/source/Jake.fbx', 1.78, (0, 0, 0), name='Jake')
    seq = mocap.Sequence(fps=FPS)
    seq.add('scared', start=2.0, end=3.8)                                   # 0.0-1.8  crouched, hands up, looking around
    seq.add('run_start', start=1.1, end=1.75, blend=0.25, speed=0.8)        # 1.6-2.4  bolts ("don't run")
    seq.add('idle_still', start=0.0, end=1.6, blend=0.35)                   # 2.0-3.6  stops, stands tall
    seq.add('wave', start=3.1, end=3.33, blend=0.4, speed=0.45)             # 3.2-3.8  arms go up ("look bigger" - owner: arms already up)
    seq.add('wave', start=3.33, end=3.45, blend=0.1, speed=0.055)           # 3.7-5.8  arms up, slow drift ("raise your arms")
    seq.add('wave', start=3.45, end=4.4, blend=0.25, speed=0.7, hold=1.6)   # 5.6-8.5  spread wide ("open your jacket") -> up (yell)
    seq.add('walk_backwards', start=0.6, end=4.6, blend=0.5, speed=0.85)    # 8.1-12.8 backs away slowly
    seq.add('idle_still', start=0.5, end=9.0, blend=0.5)                    # 12.3-     stands, eyes on them
    res = mocap.apply(arm, seq, start_frame=1, at=(0, 0), heading=0)   # faces -Y, toward the panthers and (far, hidden) the fence
    mocap.fix_floor(arm, res, tol=0.008)          # the bolting step dipped a toe 3-4 cm into the ground (rewrites the action)
    mocap.fix_floor(arm, res, tol=0.008)
    smooth_action(arm, 7)
    out.update(arm=arm, ms=ms, res=res)
    # face
    keys = sorted({k.name for o in ms if o.data.shape_keys for k in o.data.shape_keys.key_blocks[1:]})
    out['face_keys'] = keys
    SCARED = {'Brow_Raise_Inner_L': 0.6, 'Brow_Raise_Inner_R': 0.6, 'Eye_Wide_L': 0.4, 'Eye_Wide_R': 0.4, 'Mouth_Frown_L': 0.3, 'Mouth_Frown_R': 0.3, 'Mouth_Open': 0.15}
    FOCUS = {'Brow_Drop_L': 0.5, 'Brow_Drop_R': 0.5, 'Mouth_Lips_Tight': 0.4}
    YELL = {'Brow_Drop_L': 0.75, 'Brow_Drop_R': 0.75, 'Mouth_Open': 0.3, 'Mouth_Widen': 0.25, 'Nose_Scrunch': 0.3, 'Eye_Squint_L': 0.2, 'Eye_Squint_R': 0.2}
    STARE = {'Brow_Drop_L': 0.6, 'Brow_Drop_R': 0.6, 'Eye_Squint_L': 0.35, 'Eye_Squint_R': 0.35, 'Mouth_Lips_Tight': 0.5}
    CALM = {'Brow_Raise_Inner_L': 0.25, 'Brow_Raise_Inner_R': 0.25}
    def face_at(t, vals): load_cc.face(ms, {k: vals.get(k, 0.0) for k in keys}, frame=fr(t))
    for t, v in ((0, SCARED), (1.75, SCARED), (2.3, SCARED), (3.2, FOCUS), (6.85, FOCUS), (7.1, YELL), (8.45, YELL), (8.85, STARE),
                 (12.3, STARE), (13.0, CALM), (LAST / FPS, CALM)):
        face_at(t, v)
    for t in (1.25, 3.5, 5.4, 9.0, 13.6, 16.2, 18.8):        # blinks (4 frames)
        for dt, v in ((0, 0.0), (2, 1.0), (4, 0.0)):
            load_cc.face(ms, {'Eye_Blink': v}, frame=fr(t) + dt)

    # jaw (face bone, by hand - allowed): slightly open when scared, wide open on the yell (~2 cm), eased
    jb = arm.pose.bones['CC_Base_JawRoot']; jb.rotation_mode = 'QUATERNION'
    for fc in list(arm.animation_data.action.fcurves):          # the retarget keys the jaw every frame: drop those keys
        if 'CC_Base_JawRoot' in fc.data_path: arm.animation_data.action.fcurves.remove(fc)
    for t, deg in ((0, 4), (1.75, 4), (2.4, 0), (6.9, 0), (7.15, 16), (8.4, 15), (8.75, 0), (LAST / FPS, 0)):
        jb.rotation_quaternion = Euler((0, 0, math.radians(deg))).to_quaternion(); jb.keyframe_insert('rotation_quaternion', frame=fr(t))
    # eyes: on the front panther (a look-at empty), free while he looks around at the start
    look = SG.link(bpy.data.objects.new('jake_look', None))
    for t, p in ((0, (0, -3.0, 1.5)), (10.1, (0, -3.0, 1.5)), (10.55, (-0.05, -2.75, 0.55)), (12.4, (-0.05, -2.75, 0.55)),
                 (13.0, (0, -3.0, 1.5)), (LAST / FPS, (0, -3.0, 1.5))):   # eyes onto the front panther's eyes for the eyeline beat
        look.location = p; look.keyframe_insert('location', frame=fr(t))
    for e in ('CC_Base_L_Eye', 'CC_Base_R_Eye'):
        c = arm.pose.bones[e].constraints.new('DAMPED_TRACK'); c.target = look; c.track_axis = 'TRACK_NEGATIVE_Y'
        for t, v in ((0, 0.0), (2.9, 0.0), (3.4, 0.5), (12.6, 0.5), (13.4, 0.0)):   # partial: the head does most of the looking
            c.influence = v; c.keyframe_insert('influence', frame=fr(t))
    out['look'] = look
    head_track(arm, look, ((0, 0.0), (2.7, 0.0), (3.1, 0.55), (12.5, 0.55), (13.3, 0.0)), Vector((0, -1, 0)))

    # ---------------- panthers ----------------
    pans = []
    for i, (ang, r) in enumerate(PANTHERS):
        a = math.radians(ang); pos = Vector((r * math.sin(a), -r * math.cos(a), 0))   # crescent on the -Y side
        d = -pos.normalized(); th = math.atan2(d.x, -d.y)
        ctrl, parm, pms = SG.panther(at=pos, heading=0)
        ctrl.rotation_euler[2] = th; ctrl.name = f'panther{i}'
        P.panther_eyes(pms, 5.0)
        act = parm.animation_data.action
        parm.animation_data.action = None
        tr = parm.animation_data.nla_tracks.new()
        def strip(track, name, f0, a0, a1, scale):
            st = track.strips.new(name, f0, act); st.action_frame_start = a0; st.action_frame_end = a1
            st.scale = scale; st.extrapolation = 'HOLD'; st.use_auto_blend = False; return st
        if i == 0:     # stalks forward: crouch onto "don't run", holds low, rises after the yell
            strip(tr, 'stalk', fr(1.5), 150, 300, 1.6)
        elif i == 1:   # the lone hunter: slowed idle, then (top track) the stalk for "hunt alone"
            strip(tr, 'idle', 1, 20, 140, (fr(12.0) + 12) / 120.0)
            st = strip(parm.animation_data.nla_tracks.new(), 'stalk', fr(12.0), 140, 300, 0.85); st.blend_in = 12
        else:          # slowed idle (calm breathing, small head moves), different phase each
            strip(tr, 'idle', 1, 1 + 18 * i, 140, (LAST + 5) / (139 - 18 * i))
        # eye mesh / body shape keys (breath) stay with the mesh actions
        pans.append(dict(ctrl=ctrl, arm=parm, ms=pms, pos=pos))
    out['pans'] = pans
    # paws on the ground every frame: the clip's root sits a few cm low in the crouch -> key each panther's height
    # (computed once from the lowest vertex near the pelvis, cached)
    import json
    zf = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'outputs', 'panther_z.json')
    if os.path.exists(zf):
        Z = json.load(open(zf))
    else:
        Z = {}; dg = bpy.context.evaluated_depsgraph_get()
        for f in range(1, LAST + 1):
            sc.frame_set(f)
            for i, p in enumerate(pans):
                pc = p['arm'].matrix_world @ p['arm'].pose.bones['Bip001 Pelvis'].head; z = 1e9
                for o in p['ms']:
                    oe = o.evaluated_get(dg); me = oe.to_mesh(); mw = oe.matrix_world
                    z = min([z] + [w.z for w in (mw @ v.co for v in me.vertices) if (w - pc).length < 3.0]); oe.to_mesh_clear()
                Z.setdefault(str(i), []).append(z - p['ctrl'].location.z)
        os.makedirs(os.path.dirname(zf), exist_ok=True); json.dump(Z, open(zf, 'w'))
    for i, p in enumerate(pans):
        zs = np.array(Z[str(i)]); zs = np.convolve(np.pad(zs, 2, mode='edge'), np.ones(5) / 5, mode='valid')
        for f in range(1, LAST + 1):
            p['ctrl'].location.z = -zs[f - 1]; p['ctrl'].keyframe_insert('location', index=2, frame=f)

    # ---------------- visitors (behind the fence) ----------------
    vis = []
    V = [('jake', -0.15, (0.08, 0.16, 0.45), (0.25, 0.22, 0.18), 'idle_standing', 1.0),
         ('jake', 1.45, (0.2, 0.45, 0.25), (0.1, 0.1, 0.1), 'idle_standing', 4.5)]   # owner: the women (MJ) removed
    vlook = SG.link(bpy.data.objects.new('visitor_look', None)); vlook.location = (0.3, -2.0, 1.0)
    for i, (who, x, top, bot, clip, st0) in enumerate(V):
        h = 1.66 if who == 'mj' else 1.80
        fbx = f'{CC}/{who}/source/{"MJ" if who == "mj" else "Jake"}.fbx'
        y = P.FENCE_Y - 0.75
        _, va, vms = load_cc.load(fbx, h, (x, y, 0), name=f'visitor{i}')
        outfit(vms, top, bot)
        s = mocap.Sequence(fps=FPS); s.add(clip, start=st0, end=st0 + 11.3, speed=1.0)
        vres = mocap.apply(va, s, start_frame=fr(9.0), at=(x, y), heading=0)
        # mocap.apply's heading turns the path twice (library bug): turn the rig object instead -> faces +Y, into the enclosure
        from mathutils import Matrix
        piv = Matrix.Translation((x, y, 0)); va.matrix_world = piv @ Matrix.Rotation(math.radians(180 - x * 4), 4, 'Z') @ piv.inverted() @ va.matrix_world
        smooth_action(va, 5)
        head_track(va, vlook, ((0, 0.5), (LAST / FPS, 0.5)), Vector((0, 1, 0)))
        vis.append(dict(arm=va, ms=vms, res=vres))
    out['vis'] = vis
    return out
