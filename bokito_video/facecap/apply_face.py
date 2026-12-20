"""Drive a cast member's face from capture.py output (ARKit 52 weights per frame). Import inside Blender (bpy).
  apply_face.apply(c, 'cap.json', frame0, src_t0=0.0, src_t1=None, gain=1.0, smooth=1.0, neutral=None, eyes=False)
c = bk_cast loader dict (kind 'rb' Rocketbox: AK_NN_ names; 'teen': camelCase ARKit names; 'cc' Jake: ARKit -> his own
CC shapes + jaw bone). neutral = (t0, t1) of a still, relaxed stretch in the clip: its average is subtracted (Solo's
resting face reads as 0). Eye-look shapes are skipped unless eyes=True (eye direction is aimed at story targets)."""
import bpy, json, math, os
import numpy as np
ARKIT = ['browDownLeft', 'browDownRight', 'browInnerUp', 'browOuterUpLeft', 'browOuterUpRight', 'cheekPuff', 'cheekSquintLeft',
         'cheekSquintRight', 'eyeBlinkLeft', 'eyeBlinkRight', 'eyeLookDownLeft', 'eyeLookDownRight', 'eyeLookInLeft', 'eyeLookInRight',
         'eyeLookOutLeft', 'eyeLookOutRight', 'eyeLookUpLeft', 'eyeLookUpRight', 'eyeSquintLeft', 'eyeSquintRight', 'eyeWideLeft',
         'eyeWideRight', 'jawForward', 'jawLeft', 'jawOpen', 'jawRight', 'mouthClose', 'mouthDimpleLeft', 'mouthDimpleRight',
         'mouthFrownLeft', 'mouthFrownRight', 'mouthFunnel', 'mouthLeft', 'mouthLowerDownLeft', 'mouthLowerDownRight', 'mouthPressLeft',
         'mouthPressRight', 'mouthPucker', 'mouthRight', 'mouthRollLower', 'mouthRollUpper', 'mouthShrugLower', 'mouthShrugUpper',
         'mouthSmileLeft', 'mouthSmileRight', 'mouthStretchLeft', 'mouthStretchRight', 'mouthUpperUpLeft', 'mouthUpperUpRight',
         'noseSneerLeft', 'noseSneerRight', 'tongueOut']
# Jake (Reallusion CC): ARKit -> [(cc shape, factor)]; 'JAW' = the CC_Base_JawRoot bone (deg per 1.0)
CC_MAP = {
    'browDownLeft': [('Brow_Drop_L', 1)], 'browDownRight': [('Brow_Drop_R', 1)],
    'browInnerUp': [('Brow_Raise_Inner_L', 1), ('Brow_Raise_Inner_R', 1)],
    'browOuterUpLeft': [('Brow_Raise_Outer_L', 1)], 'browOuterUpRight': [('Brow_Raise_Outer_R', 1)],
    'cheekPuff': [('Cheek_Blow_L', 1), ('Cheek_Blow_R', 1)],
    'cheekSquintLeft': [('Cheek_Raise_L', 1)], 'cheekSquintRight': [('Cheek_Raise_R', 1)],
    'eyeBlinkLeft': [('Eye_Blink_L', 1)], 'eyeBlinkRight': [('Eye_Blink_R', 1)],
    'eyeSquintLeft': [('Eye_Squint_L', 1)], 'eyeSquintRight': [('Eye_Squint_R', 1)],
    'eyeWideLeft': [('Eye_Wide_L', 1)], 'eyeWideRight': [('Eye_Wide_R', 1)],
    'jawOpen': [('JAW', 30.0), ('Mouth_Open', 0.35)], 'jawLeft': [('Mouth_L', 0.5)], 'jawRight': [('Mouth_R', 0.5)],
    'jawForward': [('Mouth_Bottom_Lip_Trans', 0.5)],
    'mouthClose': [('Mouth_Lips_Jaw_Adjust', 1)],
    'mouthDimpleLeft': [('Mouth_Dimple_L', 1)], 'mouthDimpleRight': [('Mouth_Dimple_R', 1)],
    'mouthFrownLeft': [('Mouth_Frown_L', 1)], 'mouthFrownRight': [('Mouth_Frown_R', 1)],
    'mouthFunnel': [('Mouth_Pucker_Open', 1)], 'mouthPucker': [('Mouth_Pucker', 1)],
    'mouthLeft': [('Mouth_L', 1)], 'mouthRight': [('Mouth_R', 1)],
    'mouthLowerDownLeft': [('Mouth_Bottom_Lip_Down', 0.5)], 'mouthLowerDownRight': [('Mouth_Bottom_Lip_Down', 0.5)],
    'mouthPressLeft': [('Mouth_Lips_Tight', 0.5)], 'mouthPressRight': [('Mouth_Lips_Tight', 0.5)],
    'mouthRollLower': [('Mouth_Bottom_Lip_Under', 1)], 'mouthRollUpper': [('Mouth_Top_Lip_Under', 1)],
    'mouthShrugLower': [('Mouth_Down', 0.5)], 'mouthShrugUpper': [('Mouth_Up', 0.5)],
    'mouthSmileLeft': [('Mouth_Smile_L', 1)], 'mouthSmileRight': [('Mouth_Smile_R', 1)],
    'mouthStretchLeft': [('Mouth_Widen_Sides', 0.5)], 'mouthStretchRight': [('Mouth_Widen_Sides', 0.5)],
    'mouthUpperUpLeft': [('Mouth_Snarl_Upper_L', 0.6), ('Mouth_Top_Lip_Up', 0.4)], 'mouthUpperUpRight': [('Mouth_Snarl_Upper_R', 0.6), ('Mouth_Top_Lip_Up', 0.4)],
    'noseSneerLeft': [('Nose_Flank_Raise_L', 1)], 'noseSneerRight': [('Nose_Flank_Raise_R', 1)],
    'tongueOut': [('Tongue_Out', 1)],
}
EYE = {n for n in ARKIT if n.startswith('eyeLook')}


def targets(c):
    """ARKit name -> list of (mesh, key name, factor) / ('JAW', deg) for this character; also returns the missing names"""
    out = {n: [] for n in ARKIT}
    meshes = [o for o in c['ms'] if o.type == 'MESH' and o.data.shape_keys]
    for o in meshes:
        kb = o.data.shape_keys.key_blocks
        for i, n in enumerate(ARKIT):
            if c['kind'] == 'cc':
                for k, f in CC_MAP.get(n, []):
                    if k == 'JAW' or k not in kb: continue
                    out[n].append((o, k, f))
            else:
                for k in (f'AK_{i + 1:02d}_{n[0].upper() + n[1:]}', n):
                    if k in kb: out[n].append((o, k, 1.0))
    if c['kind'] == 'cc':
        for n, lst in CC_MAP.items():
            for k, f in lst:
                if k == 'JAW': out[n].append(('JAW', None, f))
    missing = [n for n in ARKIT if not out[n]]
    return out, missing


BROWS = ('browDownLeft', 'browDownRight', 'browInnerUp', 'browOuterUpLeft', 'browOuterUpRight')
DEFAULT_GAIN = {'rb': {**{n: 1.8 for n in BROWS}, **{n: float(os.environ.get('RB_UU', 0.6)) for n in ('mouthUpperUpLeft', 'mouthUpperUpRight')}, **{n: float(os.environ.get('RB_LD', 1.6)) for n in ('mouthLowerDownLeft', 'mouthLowerDownRight')}}, 'teen': {n: 3.0 for n in BROWS}, 'cc': {n: 1.6 for n in BROWS}}


def apply(c, cap_json, frame0, src_t0=0.0, src_t1=None, gain=1.0, smooth=1.0, neutral=None, eyes=False, fps=None,
          per_shape_gain=None):
    psg = dict(DEFAULT_GAIN.get(c['kind'], {})); psg.update(per_shape_gain or {}); per_shape_gain = psg
    d = json.load(open(cap_json)); F = [f for f in d['frames']]
    sfps = d.get('fps', 30.0); fps = fps or bpy.context.scene.render.fps
    t = np.array([f['t'] for f in F]); ok = np.array([f['ok'] for f in F])
    W = np.array([[f['bs'].get(n, 0.0) if f['ok'] else np.nan for n in ARKIT] for f in F], float)
    # fill frames where no face was found
    for j in range(W.shape[1]):
        col = W[:, j]; good = ~np.isnan(col)
        W[:, j] = np.interp(np.arange(len(col)), np.flatnonzero(good), col[good]) if good.any() else 0.0
    if neutral:
        m = (t >= neutral[0]) & (t <= neutral[1]); base = W[m].mean(0)
        blink = [ARKIT.index(n) for n in ('eyeBlinkLeft', 'eyeBlinkRight')]
        W = np.clip((W - base) / np.maximum(1e-3, 1 - base), 0, 1)
    if smooth > 0:
        from scipy.ndimage import gaussian_filter1d
        W = gaussian_filter1d(W, smooth, axis=0, mode='nearest')
    t1 = t[-1] if src_t1 is None else src_t1
    n_out = int(round((t1 - src_t0) * fps)) + 1; tt = src_t0 + np.arange(n_out) / fps
    Wf = np.stack([np.interp(tt, t, W[:, j]) for j in range(W.shape[1])], 1)
    tg, missing = targets(c)
    jaw = None; jaw_deg_per = 0.0
    if c['kind'] == 'rb' and 'Bip01 MJaw' in c['arm'].pose.bones:
        jaw = c['arm'].pose.bones['Bip01 MJaw']; jaw.rotation_mode = 'XYZ'; import bk_cast; jaw_deg_per = bk_cast.RB_JAW_DEG
    if c['kind'] == 'cc':
        arm = c['arm']; jaw = arm.pose.bones.get('CC_Base_JawRoot')
        if jaw: jaw.rotation_mode = 'XYZ'
        if arm.animation_data and arm.animation_data.action:
            for fc in list(arm.animation_data.action.fcurves):
                if 'JawRoot' in fc.data_path: arm.animation_data.action.fcurves.remove(fc)
    for k, row in enumerate(Wf):
        fr = frame0 + k
        acc = {}; jdeg = 0.0
        for j, n in enumerate(ARKIT):
            if n in EYE and not eyes: continue
            g = gain * (per_shape_gain or {}).get(n, 1.0)
            cap = 1.9 if (c['kind'] == 'teen' and n in BROWS) else 1.0      # teen-boy brows are faint: extrapolate past 1
            v = float(min(cap, row[j] * (1.0 if n.startswith('eyeBlink') else g)))
            for o, key, f in tg[n]:
                if o == 'JAW': jdeg += v * f; continue
                acc[(o.name, key)] = acc.get((o.name, key), 0.0) + v * f
        for (on, key), v in acc.items():
            kb = bpy.data.objects[on].data.shape_keys.key_blocks[key]
            if v > 1.0 and kb.slider_max < 2.0: kb.slider_max = 2.0
            kb.value = min(kb.slider_max, v); kb.keyframe_insert('value', frame=fr)
        if c['kind'] == 'rb':
            import bk_cast
            g_ = lambda n: float(min(1.0, Wf[k, ARKIT.index(n)] * gain * (per_shape_gain or {}).get(n, 1.0)))
            bk_cast.rb_brows(c['arm'], g_('browInnerUp'), g_('browOuterUpLeft'), g_('browOuterUpRight'), g_('browDownLeft'), g_('browDownRight'), fr)
            bk_cast.rb_smile(c['arm'], g_('mouthSmileLeft'), g_('mouthSmileRight'), 0.5 * (g_('mouthUpperUpLeft') + g_('mouthUpperUpRight')), fr)
        if jaw and jaw_deg_per:
            jv = float(min(1.0, Wf[k, ARKIT.index('jawOpen')] * gain * (per_shape_gain or {}).get('jawOpen', 1.0)))
            jaw.rotation_euler = (0, 0, math.radians(jaw_deg_per * jv)); jaw.keyframe_insert('rotation_euler', frame=fr)
        elif jaw:
            jaw.rotation_euler = (0, 0, math.radians(min(26.0, jdeg))); jaw.keyframe_insert('rotation_euler', frame=fr)
    print('FACECAP', c['arm'].name, 'frames', len(Wf), 'from', frame0, 'missing targets:', missing, flush=True)
    return missing
