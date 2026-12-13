"""face controls for the Rocketbox woman on her ARKit shape keys (AK_xx_Name).
Same control names as the cast-woman expressions module, so acting code stays the same.
Weights are kept human (CLAUDE.md / UPDATES 2026-11-28: ~30-60 % of the range; jaw opens about 2 cm max)."""
import bpy

C = {   # control -> [(shape key suffix, weight per 1.0 of the control)]
    'brows_inner_up': [('BrowInnerUp', 1.0)],
    'brows_up': [('BrowOuterUpLeft', 1.0), ('BrowOuterUpRight', 1.0), ('BrowInnerUp', 0.5)],
    'brows_down': [('BrowDownLeft', 1.0), ('BrowDownRight', 1.0)],
    'eyes_wide': [('EyeWideLeft', 1.0), ('EyeWideRight', 1.0)],
    'squint': [('EyeSquintLeft', 0.8), ('EyeSquintRight', 0.8)],
    'cheeks_up': [('CheekSquintLeft', 0.8), ('CheekSquintRight', 0.8)],
    'jaw_open': [('JawOpen', 0.45)],
    'lips_press': [('MouthPressLeft', 1.0), ('MouthPressRight', 1.0)],
    'frown': [('MouthFrownLeft', 1.0), ('MouthFrownRight', 1.0)],
    'sneer': [('NoseSneerLeft', 0.8), ('NoseSneerRight', 0.8)],
    'smile': [('MouthSmileLeft', 1.0), ('MouthSmileRight', 1.0)],
    'viseme_O': [('MouthFunnel', 0.5)],
    'blink': [('EyeBlinkLeft', 1.0), ('EyeBlinkRight', 1.0)],
}
_ALL = sorted({s for v in C.values() for s, _ in v})


def _keys(mesh):
    kb = mesh.data.shape_keys.key_blocks
    m = {}
    for k in kb:
        if k.name.startswith('AK_'):
            m[k.name.split('_', 2)[2]] = k
    return m


def weights(expr):
    out = {s: 0.0 for s in _ALL}
    for c, v in expr.items():
        for s, w in C.get(c, []):
            out[s] = out.get(s, 0.0) + v * w
    return {s: max(0.0, min(1.0, v)) for s, v in out.items()}


def key(mesh, expr, frame, skip=('EyeBlinkLeft', 'EyeBlinkRight')):
    K = _keys(mesh)
    for s, v in weights(expr).items():
        if s in skip or s not in K: continue
        K[s].value = v; K[s].keyframe_insert('value', frame=frame)


def blink(mesh, frame):
    """about 2 frames closing, 3 opening (research note)"""
    K = _keys(mesh)
    for s in ('EyeBlinkLeft', 'EyeBlinkRight'):
        for f, v in ((frame - 2, 0.0), (frame, 1.0), (frame + 3, 0.0)):
            K[s].value = v; K[s].keyframe_insert('value', frame=f)
