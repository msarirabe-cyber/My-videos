"""Gorilla short - builds the animated scene (24 fps, voice starts at frame 1, LAST = 372 = 15.5 s).
Word times: gorilla_words.json (align_words.py). Beats:
 gorilla charges 0.0-1.49 | don't run 1.65-2.44 | rather 2.80 | crouch down low 3.43-4.33 | look at the ground 4.52-5.33 |
 stay still 5.44-6.35 | then make a deep burp sound 6.81-8.68 | in gorilla, that means I'm calm, I'm no threat 9.18-10.99 |
 and if it burps back 11.35-12.22 | congratulations, you're friends now 12.39-13.78
usage: import g_scene; S = g_scene.build(W, H, SAMPLES)"""
import bpy, sys, os, math
sys.path[:0] = ['/home/user/My-videos/mocap', '/home/user/My-videos/assets/characters/cc_cast',
                '/home/user/My-videos/seagull_short/scripts', '/home/user/My-videos/panther_short/scripts',
                '/home/user/My-videos/gorilla_short/scripts']
import numpy as np
import mocap, load_cc, sg_set as SG, g_set as G
from mathutils import Vector, Euler

FPS = 24; LAST = 372
def fr(t): return int(round(t * FPS)) + 1
CC = '/home/user/My-videos/assets/characters/cc_cast'
TURN = (25.0, 12.0, 0.0)           # heading corrections (deg, + = left) so he keeps facing the gorilla
GOR_STOP = Vector((0.0, -2.3, 0.0))     # where the gorilla skids to a stop, facing +Y (toward Jake)

def smooth_action(arm, win=5):
    K = np.ones(win) / win; h = win // 2
    for fc in arm.animation_data.action.fcurves:
        kp = fc.keyframe_points
        if len(kp) < win * 2 or 'location' in fc.data_path and 'Hip' in fc.data_path: continue
        v = np.array([k.co[1] for k in kp]); sm = np.convolve(np.pad(v, h, mode='edge'), K, mode='valid')
        for k, x in zip(kp, sm): k.co[1] = x; k.handle_left[1] = x; k.handle_right[1] = x
        fc.update()

def head_track(arm, target, keys):
    """small head turn / nod toward a target (allowed by hand): DAMPED_TRACK on the head bone"""
    bpy.context.scene.frame_set(1)
    hb = arm.pose.bones['CC_Base_Head']; Mh = (arm.matrix_world @ hb.matrix).to_3x3().normalized()
    pb = arm.pose.bones
    eyes = (arm.matrix_world @ pb['CC_Base_L_Eye'].head + arm.matrix_world @ pb['CC_Base_R_Eye'].head) / 2
    d = eyes - arm.matrix_world @ hb.head; d.z = 0; d.normalize()
    hax = {'TRACK_X': Mh.col[0], 'TRACK_NEGATIVE_X': -Mh.col[0], 'TRACK_Y': Mh.col[1], 'TRACK_NEGATIVE_Y': -Mh.col[1],
           'TRACK_Z': Mh.col[2], 'TRACK_NEGATIVE_Z': -Mh.col[2]}
    hk = max(hax, key=lambda k: hax[k].dot(d))
    c = hb.constraints.new('DAMPED_TRACK'); c.target = target; c.track_axis = hk
    for t, v in keys:
        c.influence = v; c.keyframe_insert('influence', frame=fr(t))
    return c

def build_jake(out):
    """Jake (Canino3d, CC BY) - all body motion from CMU mocap (ACTIONS.md)"""
    _, arm, ms = load_cc.load(f'{CC}/jake/source/Jake.fbx', 1.78, (0, 0, 0), name='Jake')
    seq = mocap.Sequence(fps=FPS)
    seq.add('idle_still', start=0.0, end=0.35)                                # 0.00-0.35 standing, already facing the charge
    seq.add('surprised', start=3.45, end=4.0, blend=0.2, speed=0.9)           # 0.15-0.8  startled flinch, shoulders up, head back
    seq.add('scared', start=2.0, end=3.39, blend=0.3, turn=TURN[0])           # 0.5-1.85  crouched, hands up, frozen by the roar
    seq.add('run_start', start=1.05, end=1.45, blend=0.25, speed=0.75)         # 1.6-2.1   starts to bolt ("don't run")
    seq.add('idle_still', start=1.0, end=2.77, blend=0.35)                     # 1.8-3.55  catches himself, stops
    seq.add('duck', start=5.0, end=5.55, blend=0.3, speed=0.85, turn=TURN[1])  # 3.25-3.9  crouches down low ("crouch down low" 3.43)
    seq.add('duck', start=5.55, end=6.1, blend=0.2, speed=0.15)                # 3.7-7.2   stays low and still, hands by his face (the clip's real low hold, slowed)
    seq.add('ape_squat', start=1.0, end=4.0, blend=0.5, speed=0.73)              # 6.9-11.0  sits low on his heels, hands down off his face so the burp shows (CMU 55_24)
    seq.add('duck', start=6.75, end=7.65, blend=0.25, speed=0.85)              # 11.1-12.2 rises ("burps back")
    seq.add('wave_hello', start=0.0, end=2.2, blend=0.35, turn=TURN[2])        # 11.8-14.0 one-hand wave back at the gorilla (hand up 12.1-13.4)
    seq.add('idle_still', start=2.0, end=4.0, blend=0.4)                       # 13.6-     stands, smiling
    res = mocap.apply(arm, seq, start_frame=1, at=(0, 0), heading=0)           # faces -Y, toward the gorilla
    mocap.fix_floor(arm, res, tol=0.008); mocap.fix_floor(arm, res, tol=0.008)
    settle(arm, res, 1, LAST)   # some CMU takes (the duck hold, the squat) float above the floor on Jake: lower him onto it
    smooth_action(arm, 7)
    out.update(arm=arm, ms=ms, res=res, seq_marks=getattr(res, 'marks', None))

    keys = sorted({k.name for o in ms if o.data.shape_keys for k in o.data.shape_keys.key_blocks[1:]})
    out['face_keys'] = keys
    SCARED = {'Brow_Raise_Inner_L': 0.6, 'Brow_Raise_Inner_R': 0.6, 'Eye_Wide_L': 0.45, 'Eye_Wide_R': 0.45, 'Mouth_Frown_L': 0.3, 'Mouth_Frown_R': 0.3, 'Mouth_Open': 0.15}
    FOCUS = {'Brow_Raise_Inner_L': 0.3, 'Brow_Raise_Inner_R': 0.3, 'Mouth_Lips_Tight': 0.35}
    BURP = {'Mouth_Open': 0.35, 'Brow_Drop_L': 0.25, 'Brow_Drop_R': 0.25, 'Eye_Squint_L': 0.15, 'Eye_Squint_R': 0.15}
    UNSURE = {'Brow_Raise_Inner_L': 0.45, 'Brow_Raise_Inner_R': 0.45, 'Mouth_Lips_Tight': 0.2}
    BROWS_UP = {'Brow_Raise_Inner_L': 0.95, 'Brow_Raise_Inner_R': 0.95, 'Brow_Raise_Outer_L': 0.95, 'Brow_Raise_Outer_R': 0.95, 'Eye_Wide_L': 0.55, 'Eye_Wide_R': 0.55, 'Mouth_Open': 0.12, 'Mouth_Smile_L': 0.15, 'Mouth_Smile_R': 0.15}
    HAPPY = {'Mouth_Smile_L': 0.55, 'Mouth_Smile_R': 0.55, 'Cheek_Raise_L': 0.3, 'Cheek_Raise_R': 0.3, 'Brow_Raise_Inner_L': 0.2, 'Brow_Raise_Inner_R': 0.2}
    def face_at(t, vals): load_cc.face(ms, {k: vals.get(k, 0.0) for k in keys}, frame=fr(t))
    for t, v in ((0, SCARED), (2.6, SCARED), (3.1, FOCUS), (6.75, FOCUS), (6.95, BURP), (8.6, BURP), (8.85, UNSURE),
                 (11.3, UNSURE), (11.6, BROWS_UP), (12.3, BROWS_UP), (12.7, HAPPY), (LAST / FPS, HAPPY)):
        face_at(t, v)
    for t in (2.95, 6.4, 9.0, 13.4):        # blinks (4 frames)
        for dt, v in ((0, 0.0), (2, 1.0), (4, 0.0)):
            load_cc.face(ms, {'Eye_Blink': v}, frame=fr(t) + dt)
    # jaw (face bone, by hand - allowed): mouth OPEN on his burp (owner), ~2 cm, eased; small open when scared
    jb = arm.pose.bones['CC_Base_JawRoot']; jb.rotation_mode = 'QUATERNION'
    for fc in list(arm.animation_data.action.fcurves):
        if 'CC_Base_JawRoot' in fc.data_path: arm.animation_data.action.fcurves.remove(fc)
    for t, deg in ((0, 5), (1.6, 5), (2.2, 0), (6.8, 0), (7.0, 15), (7.75, 16), (8.55, 14), (8.8, 0), (LAST / FPS, 0)):
        jb.rotation_quaternion = Euler((0, 0, math.radians(deg))).to_quaternion(); jb.keyframe_insert('rotation_quaternion', frame=fr(t))
    # eyes/head: on the gorilla's face; DOWN at the ground for "look at the ground" (4.5-9.2); peeks up at it from 9.3
    look = SG.link(bpy.data.objects.new('jake_look', None))
    for t, p in ((0, (0, -6.0, 1.3)), (1.5, (0, -2.8, 1.2)), (4.4, (0, -2.6, 1.0)), (4.8, (0, -1.0, 0.0)), (6.6, (0, -1.0, 0.0)), (6.95, (0, -2.4, 0.1)), (8.7, (0, -2.4, 0.1)),
                 (9.7, (0, -2.4, 0.9)), (LAST / FPS, (0, -2.3, 1.2))):
        look.location = p; look.keyframe_insert('location', frame=fr(t))
    out['look'] = look
    for e in ('CC_Base_L_Eye', 'CC_Base_R_Eye'):
        c = arm.pose.bones[e].constraints.new('DAMPED_TRACK'); c.target = look; c.track_axis = 'TRACK_NEGATIVE_Y'
        c.influence = 0.6; c.keyframe_insert('influence', frame=1)
    head_track(arm, look, ((0, 0.0), (3.0, 0.0), (3.5, 0.6), (LAST / FPS, 0.6)))

def settle(arm, res, f0, f1, tol=0.006):
    """lower the hips on frames f0..f1 where the whole body floats above the floor (never below it)"""
    import numpy as np
    scn = bpy.context.scene; meshes = mocap.body_meshes(arm); a0, a1 = res.frames
    drop = np.zeros(a1 - a0 + 1)
    for f in range(max(f0, a0), min(f1, a1) + 1):
        scn.frame_set(f); pts = mocap._eval_points(meshes, bpy.context.evaluated_depsgraph_get(), step=2)
        drop[f - a0] = max(0.0, pts[:, 2].min() - res.floor_z - tol)
    if drop.max() <= 0: return 0.0
    kk = 6; pad = np.concatenate([np.zeros(kk), drop, np.zeros(kk)])
    drop = mocap.smooth(np.min([pad[i:i + len(drop)] for i in range(2 * kk + 1)], axis=0), 2.0)
    res.hips = res.hips - np.stack([0 * drop, 0 * drop, drop], 1)
    mocap.write_action(res.T, res.M, res.hips, a0, res.action.name)
    print('SETTLE jake max drop', round(float(drop.max()), 3)); return float(drop.max())


def build(W=540, H=960, SAMP=16, light=False, gorilla=True):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
    cam, sun = SG.render_setup(W, H, SAMP)
    sc.frame_start, sc.frame_end = 1, LAST
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SAMP
    sc.cycles.use_denoising = True; sc.cycles.denoiser = 'OPENIMAGEDENOISE'; sc.cycles.use_adaptive_sampling = True
    sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2; sc.cycles.transparent_max_bounces = 8
    sc.cycles.transmission_bounces = 2; sc.cycles.volume_bounces = 0; sc.render.use_persistent_data = True
    sc.cycles.blur_glossy = 1.0; sc.cycles.caustics_reflective = False; sc.cycles.caustics_refractive = False
    out = dict(sc=sc, cam=cam, sun=sun)
    out.update(G.build_set(sun, light))
    build_jake(out)
    out['gorilla'] = None
    if gorilla:
        try:
            import g_gorilla
            out['gorilla'] = g_gorilla.build(out)
        except ImportError:
            print('GORILLA not built yet (model not uploaded)')
    return out
