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

# panthers: (angle from +Y in degrees, radius, idle phase, idle speed). P0 = the one in front of Jake, P1 = the lone hunter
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

def build(W=720, H=1280, SAMP=24, light=False):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
    cam, sun = SG.render_setup(W, H, SAMP)
    sc.frame_start, sc.frame_end = 1, LAST
    sc.eevee.use_shadows = True
    P.night_world(0.16); P.ground(); P.path(); P.fence()
    if not light:
        P.jungle(); P.far_trees()
    lamps = P.lamps(); rim, key = P.lights(sun)
    warm = SG.link(bpy.data.objects.new('warm_rim', bpy.data.lights.new('warm_rim', 'AREA')))   # zoo lamps glow on his back
    warm.data.energy = 900; warm.data.size = 5; warm.data.color = (1.0, 0.7, 0.4)
    warm.location = (0, -5.0, 3.2); warm.rotation_euler = (Vector((0, 0.3, 1.1)) - warm.location).to_track_quat('-Z', 'Y').to_euler()
    out = dict(sc=sc, cam=cam, sun=sun)

    # ---------------- Jake ----------------
    _, arm, ms = load_cc.load(f'{CC}/jake/source/Jake.fbx', 1.78, (0, 0, 0), name='Jake')
    seq = mocap.Sequence(fps=FPS)
    seq.add('scared', start=2.0, end=3.8)                                   # 0.0-1.8  crouched, hands up, looking around
    seq.add('run_start', start=1.1, end=1.75, blend=0.25, speed=0.8)        # 1.6-2.4  bolts ("don't run")
    seq.add('idle', start=0.0, end=3.1, blend=0.35)                         # 2.0-5.1  stops, stands tall
    seq.add('wave', start=3.1, end=4.4, blend=0.5, speed=0.45, hold=1.1)    # 4.6-8.6  arms up -> spread wide -> up (yell)
    seq.add('walk_backwards', start=0.6, end=4.6, blend=0.5, speed=0.85)    # 8.1-12.8 backs away slowly
    seq.add('idle_still', start=0.5, end=9.0, blend=0.5)                    # 12.3-     stands, eyes on them
    res = mocap.apply(arm, seq, start_frame=1, at=(0, 0), heading=180)
    smooth_action(arm, 5)
    out.update(arm=arm, ms=ms, res=res)
    # face
    keys = sorted({k.name for o in ms if o.data.shape_keys for k in o.data.shape_keys.key_blocks[1:]})
    out['face_keys'] = keys
    SCARED = {'Brow_Raise_Inner_L': 0.6, 'Brow_Raise_Inner_R': 0.6, 'Eye_Wide_L': 0.4, 'Eye_Wide_R': 0.4, 'Mouth_Frown_L': 0.3, 'Mouth_Frown_R': 0.3, 'Jaw_Open': 0.08}
    FOCUS = {'Brow_Drop_L': 0.5, 'Brow_Drop_R': 0.5, 'Mouth_Lips_Tight': 0.4}
    YELL = {'Brow_Drop_L': 0.8, 'Brow_Drop_R': 0.8, 'Jaw_Open': 0.5, 'Mouth_Widen': 0.4, 'Mouth_Open': 0.4, 'Nose_Scrunch': 0.3, 'Eye_Squint_L': 0.3, 'Eye_Squint_R': 0.3}
    STARE = {'Brow_Drop_L': 0.6, 'Brow_Drop_R': 0.6, 'Eye_Squint_L': 0.35, 'Eye_Squint_R': 0.35, 'Mouth_Lips_Tight': 0.5}
    CALM = {'Brow_Raise_Inner_L': 0.25, 'Brow_Raise_Inner_R': 0.25}
    def face_at(t, vals): load_cc.face(ms, {k: vals.get(k, 0.0) for k in keys}, frame=fr(t))
    for t, v in ((0, SCARED), (1.75, SCARED), (2.3, SCARED), (3.2, FOCUS), (6.85, FOCUS), (7.1, YELL), (8.45, YELL), (8.85, STARE),
                 (12.3, STARE), (13.0, CALM), (LAST / FPS, CALM)):
        face_at(t, v)
    for t in (1.25, 3.5, 5.4, 9.0, 13.6, 16.2, 18.8):        # blinks (4 frames)
        for dt, v in ((0, 0.0), (2, 1.0), (4, 0.0)):
            load_cc.face(ms, {'Eye_Blink': v}, frame=fr(t) + dt)

    # ---------------- panthers ----------------
    pans = []
    for i, (ang, r) in enumerate(PANTHERS):
        a = math.radians(ang); pos = Vector((r * math.sin(a), r * math.cos(a), 0))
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
            strip(tr, 'idle', 1, 20, 140, (fr(11.6) + 12) / 120.0)
            st = strip(parm.animation_data.nla_tracks.new(), 'stalk', fr(11.6), 140, 300, 1.2); st.blend_in = 12
        else:          # slowed idle (calm breathing, small head moves), different phase each
            strip(tr, 'idle', 1, 1 + 18 * i, 140, (LAST + 5) / (139 - 18 * i))
        # eye mesh / body shape keys (breath) stay with the mesh actions
        pans.append(dict(ctrl=ctrl, arm=parm, ms=pms, pos=pos))
    out['pans'] = pans

    # ---------------- visitors (behind the fence) ----------------
    vis = []
    V = [('mj', -2.7, (0.15, 0.35, 0.6), (0.12, 0.12, 0.14), 'idle_standing', 0.0),
         ('jake', -1.0, (0.55, 0.12, 0.1), (0.25, 0.22, 0.18), 'idle_still', 0.0),
         ('mj', 1.1, (0.75, 0.6, 0.2), (0.2, 0.25, 0.35), 'idle_standing', 4.0),
         ('jake', 2.9, (0.2, 0.45, 0.25), (0.1, 0.1, 0.1), 'idle_still', 1.0)]
    for i, (who, x, top, bot, clip, st0) in enumerate(V):
        h = 1.66 if who == 'mj' else 1.80
        fbx = f'{CC}/{who}/source/{"MJ" if who == "mj" else "Jake"}.fbx'
        y = P.FENCE_Y - 0.75
        _, va, vms = load_cc.load(fbx, h, (x, y, 0), name=f'visitor{i}')
        outfit(vms, top, bot)
        s = mocap.Sequence(fps=FPS); s.add(clip, start=st0, end=st0 + 10.5, speed=0.5)
        mocap.apply(va, s, start_frame=1, at=(x, y), heading=180 - x * 4)
        smooth_action(va, 5)
        vis.append(dict(arm=va, ms=vms))
    out['vis'] = vis
    return out
