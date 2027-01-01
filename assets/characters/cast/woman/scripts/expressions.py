"""Face controls for cast/woman - every control is a smooth 0..1 slider.
Each control at 1.0 = a SUBTLE, human amount (already ~40-60 % of the raw MakeHuman/ARKit range, UPDATES 2026-11-28);
values blend linearly (bone units via quaternion slerp, shape keys linearly) and add up.

    import expressions as X
    X.set(rig, {"smile": 0.7, "blink": 0.0})          # pose now
    X.set(rig, "shock")                                 # a preset from PRESETS
    X.key(rig, "smile", frame=40)                       # keyframe the whole face (bones + shape keys)
    X.blink(rig, frame=50)                              # 4-frame blink (open -> closed -> open), eased
    X.talk(rig, f0=10, f1=70, seed=1)                   # viseme chatter between frames

Controls: blink, blink_L, blink_R, brows_up, brows_down, brows_inner_up, smile, frown, mouth_open (jaw/talk),
viseme_AA, viseme_EE, viseme_O, viseme_OO, viseme_FV, viseme_MBP, cheeks_up, cheek_puff, jaw_open, sneer,
eyes_wide, squint, look_left, look_right, look_up, look_down, lips_press.
"""
import random, math, builtins, bpy
from mathutils import Quaternion
import face

L, R = "Left", "Right"


def lr(u, w):
    return {f"Left{u}": w, f"Right{u}": w}


# control -> (face pose units, ARKit shape keys)  at value 1.0
CONTROLS = {
    "blink": ({"LeftUpperLidClosed": 1.0, "RightUpperLidClosed": 1.0}, {}),
    "blink_L": ({"LeftUpperLidClosed": 1.0}, {}),
    "blink_R": ({"RightUpperLidClosed": 1.0}, {}),
    "brows_up": ({**lr("InnerBrowUp", 0.6), **lr("OuterBrowUp", 0.6)},
                 {"browInnerUp": 0.55, "browOuterUpLeft": 0.5, "browOuterUpRight": 0.5}),
    "brows_down": ({**lr("BrowDown", 0.5)}, {"browDownLeft": 0.45, "browDownRight": 0.45}),
    "brows_inner_up": ({**lr("InnerBrowUp", 0.6)}, {"browInnerUp": 0.6}),
    "smile": ({"MouthLeftPullUp": 0.85, "MouthRightPullUp": 0.85, **lr("CheekUp", 0.45)},
              {"mouthSmileLeft": 0.7, "mouthSmileRight": 0.7, "cheekSquintLeft": 0.25, "cheekSquintRight": 0.25,
               "mouthDimpleLeft": 0.2, "mouthDimpleRight": 0.2}),
    "frown": ({"MouthLeftPullDown": 0.5, "MouthRightPullDown": 0.5},
              {"mouthFrownLeft": 0.5, "mouthFrownRight": 0.5, "mouthShrugLower": 0.25}),
    "mouth_open": ({"JawDrop": 0.55}, {"jawOpen": 0.25, "mouthLowerDownLeft": 0.15, "mouthLowerDownRight": 0.15}),
    "jaw_open": ({"JawDrop": 0.6}, {"jawOpen": 0.28, "mouthLowerDownLeft": 0.2, "mouthLowerDownRight": 0.2}),
    "viseme_AA": ({"JawDrop": 0.6}, {"jawOpen": 0.28, "mouthLowerDownLeft": 0.3, "mouthLowerDownRight": 0.3,
                                     "mouthUpperUpLeft": 0.1, "mouthUpperUpRight": 0.1}),
    "viseme_EE": ({"JawDrop": 0.12, "MouthLeftPullSide": 0.3, "MouthRightPullSide": 0.3},
                  {"jawOpen": 0.06, "mouthStretchLeft": 0.25, "mouthStretchRight": 0.25}),
    "viseme_O": ({"JawDrop": 0.45, "LipsKiss": 1.0}, {"jawOpen": 0.2, "mouthFunnel": 0.8, "mouthPucker": 0.55}),
    "viseme_OO": ({"JawDrop": 0.08, "LipsKiss": 0.45}, {"mouthPucker": 0.45, "mouthFunnel": 0.15}),
    "viseme_FV": ({"lowerLipUp": 0.5}, {"mouthRollLower": 0.35, "mouthUpperUpLeft": 0.1, "mouthUpperUpRight": 0.1}),
    "viseme_MBP": ({}, {"mouthPressLeft": 0.4, "mouthPressRight": 0.4, "mouthClose": 0.3}),
    "lips_press": ({}, {"mouthPressLeft": 0.35, "mouthPressRight": 0.35}),
    "teeth_show": ({"UpperLipUp": 0.5}, {"mouthUpperUpLeft": 0.45, "mouthUpperUpRight": 0.45}),
    "cheeks_up": ({**lr("CheekUp", 0.5)}, {"cheekSquintLeft": 0.25, "cheekSquintRight": 0.25}),
    "cheek_puff": ({"CheeksPump": 0.5}, {"cheekPuff": 0.4}),
    "sneer": ({"NoseWrinkler": 0.7, "UpperLipUp": 0.45}, {"noseSneerLeft": 0.55, "noseSneerRight": 0.55,
                                                          "mouthUpperUpLeft": 0.35, "mouthUpperUpRight": 0.35}),
    "eyes_wide": ({**lr("UpperLidOpen", 0.45)}, {"eyeWideLeft": 0.4, "eyeWideRight": 0.4}),
    "squint": ({**lr("LowerLidUp", 0.4)}, {"eyeSquintLeft": 0.25, "eyeSquintRight": 0.25}),
    "look_left": ({"LeftEyeturnLeft": 0.9, "RightEyeturnLeft": 0.9}, {}),       # her left
    "look_right": ({"LeftEyeturnRight": 0.9, "RightEyeturnRight": 0.9}, {}),
    "look_up": ({**lr("EyeUp", 0.5)}, {}),
    "look_down": ({**lr("EyeDown", 0.5)}, {}),
}

# presets for the expression sheet and quick use (control weights)
PRESETS = {
    "neutral": {},
    "smile": {"smile": 0.75, "cheeks_up": 0.3},
    "big_smile": {"smile": 1.3, "cheeks_up": 1.1, "squint": 0.45, "brows_inner_up": 0.15},     # broad, lips closed
    "shock": {"brows_up": 1.3, "eyes_wide": 1.2, "jaw_open": 0.9, "viseme_O": 0.35},
    "sad": {"brows_inner_up": 0.9, "frown": 0.9, "look_down": 0.35, "blink": 0.12},
    "angry": {"brows_down": 1.0, "squint": 0.4, "lips_press": 0.8, "frown": 0.35, "sneer": 0.15},
    "disgusted": {"sneer": 1.0, "brows_down": 0.35, "frown": 0.5, "squint": 0.45, "brows_inner_up": 0.2},
    "blink": {"blink": 1.0},
    "talk": {"viseme_AA": 1.0},
    "talk_O": {"viseme_O": 1.0},
    "talk_EE": {"viseme_EE": 1.0},
    "look_left": {"look_left": 1.0},
    "look_right": {"look_right": 1.0},
    "warm_smile": {"smile": 0.6, "cheeks_up": 0.25, "brows_inner_up": 0.1},
    "disappointed": {"brows_down": 0.45, "brows_inner_up": 0.35, "lips_press": 0.6, "frown": 0.3},
}
SHEET = ["neutral", "smile", "big_smile", "shock", "sad", "angry", "disgusted", "blink", "talk", "talk_O",
         "look_left", "look_right"]

_UNITS = None


def units():
    global _UNITS
    if _UNITS is None:
        _UNITS = face.load_units()
    return _UNITS


def resolve(expr):
    """preset name / control dict -> (unit weights, arkit weights)"""
    ctl = PRESETS[expr] if isinstance(expr, str) else expr
    uw, aw = {}, {}
    for c, v in ctl.items():
        u, k = CONTROLS[c]
        for n, w in u.items():
            uw[n] = uw.get(n, 0.0) + w * v
        for n, w in k.items():
            aw[n] = aw.get(n, 0.0) + w * v
    # MakeHuman's rest mouth is slightly parted: gently close the lips when the jaw is not opened
    opening = uw.get("JawDrop", 0.0)
    aw["mouthClose"] = aw.get("mouthClose", 0.0) + 0.25 * max(0.0, 1.0 - opening / 0.15)
    for n in aw:
        aw[n] = min(aw[n], 0.8)
    return uw, aw


def face_bone_names():
    b = builtins.set()
    for u in units().values():
        b |= builtins.set(u)
    return b


def set(rig, expr, _units=None, scale=1.0):
    uw, aw = resolve(expr)
    U = units()
    acc = {}
    for un, w in uw.items():
        for bn, q in U[un].items():
            qq = Quaternion(q)
            acc[bn] = acc.get(bn, Quaternion()) @ Quaternion(qq.axis, qq.angle * w * scale)   # w may exceed 1
    for bn in face_bone_names():
        pb = rig.pose.bones[bn]
        pb.rotation_mode = 'QUATERNION'
        pb.rotation_quaternion = acc.get(bn, Quaternion())
    for o in face._shape_objects(rig):
        for k in o.data.shape_keys.key_blocks:
            if k.name[:1].islower() and not k.name.startswith('$'):
                k.value = aw.get(k.name, 0.0) * scale
    return uw, aw


def key(rig, expr, frame, interp='BEZIER'):
    set(rig, expr)
    for bn in face_bone_names():
        rig.pose.bones[bn].keyframe_insert("rotation_quaternion", frame=frame, group="face")
    for o in face._shape_objects(rig):
        for k in o.data.shape_keys.key_blocks:
            if k.name[:1].islower() and not k.name.startswith('$'):
                k.keyframe_insert("value", frame=frame)


def blink(rig, frame, base=None):
    """4-frame blink on top of `base` (control dict): open at frame, closed at +2, open at +4"""
    base = dict(base or {})
    key(rig, base, frame)
    key(rig, {**base, "blink": 1.0}, frame + 2)
    key(rig, base, frame + 4)


def talk(rig, f0, f1, seed=0, base=None, step=4):
    """natural viseme chatter (mouth opens <= ~1.5 cm) from f0 to f1, ending closed"""
    rnd = random.Random(seed)
    base = dict(base or {})
    vis = ["viseme_AA", "viseme_EE", "viseme_O", "viseme_MBP", "viseme_AA", "viseme_FV", "viseme_OO", "viseme_EE"]
    key(rig, base, f0)
    f = f0 + step
    while f < f1 - step:
        v = rnd.choice(vis)
        key(rig, {**base, v: rnd.uniform(0.55, 0.95)}, f)
        f += step + rnd.choice((0, 1, 2))
    key(rig, base, f1)
