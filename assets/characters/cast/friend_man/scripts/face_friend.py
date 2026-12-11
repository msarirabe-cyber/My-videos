"""Face controls for friend_man - smooth 0..1 sliders on top of the MPFB face (all CC0):
  * ARKit face units (52 shape keys on body, brows, lashes, eyes, teeth, tongue, hair cap)
  * Meta visemes (viseme_aa ... viseme_U shape keys)
  * MakeHuman face pose units on the face bones (used for the blink: UpperLidClosed - smooth, no lumps)
Every control is calibrated so 1.0 = the natural human maximum (UPDATES 2026-11-28: subtle, ~30-60 % of the raw
shape-key range, mouth opening <= ~2 cm). Values in between blend linearly, so keyed controls ease smoothly.

    import face_friend as ff
    ff.set_controls(rig, {"smile": 0.6, "blink": 0.0})
    ff.key_controls(rig, {"smile": 0.6}, frame=40)        # keys every face channel at that frame
    ff.set_expression(rig, "shock")                       # named presets (EXPRESSIONS)
    ff.key_expression(rig, "smile", frame=10, scale=0.8)
"""
import bpy
from mathutils import Quaternion
import face

# control -> (bone pose-unit weights at 1.0, ARKit / viseme shape-key weights at 1.0)
C = {
    # eyes
    "blink": ({"LeftUpperLidClosed": 1.0, "RightUpperLidClosed": 1.0}, {}),
    "blink_L": ({"LeftUpperLidClosed": 1.0}, {}),
    "blink_R": ({"RightUpperLidClosed": 1.0}, {}),
    "eyes_wide": ({"LeftUpperLidOpen": 0.4, "RightUpperLidOpen": 0.4}, {"eyeWideLeft": 0.45, "eyeWideRight": 0.45}),
    "squint": ({}, {"eyeSquintLeft": 0.35, "eyeSquintRight": 0.35}),
    "look_left": ({}, {"eyeLookOutLeft": 0.8, "eyeLookInRight": 0.8}),      # his left
    "look_right": ({}, {"eyeLookInLeft": 0.8, "eyeLookOutRight": 0.8}),
    "look_up": ({}, {"eyeLookUpLeft": 0.6, "eyeLookUpRight": 0.6}),
    "look_down": ({}, {"eyeLookDownLeft": 0.6, "eyeLookDownRight": 0.6}),
    # brows
    "brows_up": ({"LeftInnerBrowUp": 0.5, "RightInnerBrowUp": 0.5, "LeftOuterBrowUp": 0.45, "RightOuterBrowUp": 0.45},
                 {"browInnerUp": 0.55, "browOuterUpLeft": 0.5, "browOuterUpRight": 0.5}),
    "brows_inner_up": ({"LeftInnerBrowUp": 0.55, "RightInnerBrowUp": 0.55}, {"browInnerUp": 0.65}),
    "brows_down": ({"LeftBrowDown": 0.45, "RightBrowDown": 0.45}, {"browDownLeft": 0.5, "browDownRight": 0.5}),
    # mouth
    # mostly ARKit (the MakeHuman mouth-corner bone units pinch the lips on this face - tested, see README)
    "smile": ({"MouthLeftPullUp": 0.2, "MouthRightPullUp": 0.2, "LeftCheekUp": 0.3, "RightCheekUp": 0.3},
              {"mouthSmileLeft": 0.75, "mouthSmileRight": 0.75, "cheekSquintLeft": 0.35, "cheekSquintRight": 0.35,
               "eyeSquintLeft": 0.1, "eyeSquintRight": 0.1, "mouthDimpleLeft": 0.15, "mouthDimpleRight": 0.15,
               "browInnerUp": 0.12, "browDownLeft": 0.0}),
    "frown": ({"MouthLeftPullDown": 0.5, "MouthRightPullDown": 0.5},
              {"mouthFrownLeft": 0.55, "mouthFrownRight": 0.55, "mouthShrugLower": 0.3}),
    "mouth_O": ({}, {"mouthFunnel": 0.45, "mouthPucker": 0.3, "jawOpen": 0.14}),
    "pucker": ({}, {"mouthPucker": 0.55}),
    "jaw_open": ({}, {"jawOpen": 0.3}),
    "lips_press": ({}, {"mouthPressLeft": 0.45, "mouthPressRight": 0.45}),
    "upper_lip_up": ({}, {"mouthUpperUpLeft": 0.4, "mouthUpperUpRight": 0.4}),
    "mouth_stretch": ({}, {"mouthStretchLeft": 0.35, "mouthStretchRight": 0.35}),
    # cheeks / nose
    "cheeks_up": ({"LeftCheekUp": 0.4, "RightCheekUp": 0.4}, {"cheekSquintLeft": 0.3, "cheekSquintRight": 0.3}),
    "cheek_puff": ({}, {"cheekPuff": 0.5}),
    "sneer": ({}, {"noseSneerLeft": 0.5, "noseSneerRight": 0.5}),
}
# visemes (Meta / Oculus set) for talking: 1.0 = normal speech opening
for v in ("aa", "CH", "DD", "E", "FF", "I", "kk", "nn", "O", "PP", "RR", "sil", "SS", "TH", "U"):
    C["v_" + v] = ({}, {"viseme_" + v: 0.65})

OPENERS = {"jaw_open": 1.0, "mouth_O": 0.6, "v_aa": 1.0, "v_O": 0.9, "v_E": 0.6, "v_I": 0.5, "v_U": 0.5,
           "v_CH": 0.5, "v_DD": 0.5, "v_kk": 0.5, "v_nn": 0.4, "v_RR": 0.5, "v_SS": 0.3, "v_TH": 0.5}

# expression presets = control mixes (values 0..1)
EXPRESSIONS = {
    "neutral": {},
    "smile": {"smile": 0.85, "cheeks_up": 0.45, "jaw_open": 0.12, "upper_lip_up": 0.15},
    "big_smile": {"smile": 1.0, "cheeks_up": 0.6, "jaw_open": 0.35, "upper_lip_up": 0.35, "brows_inner_up": 0.15},
    "shock": {"brows_up": 0.9, "eyes_wide": 0.45, "jaw_open": 0.6, "mouth_O": 0.25},
    "surprise": {"brows_up": 0.8, "eyes_wide": 0.6, "jaw_open": 0.35},
    "sad": {"brows_inner_up": 1.0, "frown": 0.8, "look_down": 0.35, "lips_press": 0.3},
    "angry": {"brows_down": 1.0, "squint": 0.6, "lips_press": 0.8, "frown": 0.2, "jaw_open": 0.0},
    "disgusted": {"sneer": 1.0, "upper_lip_up": 1.0, "brows_down": 0.3, "squint": 0.3, "frown": 0.7, "jaw_open": 0.1},
    "frown": {"frown": 1.0, "brows_down": 0.3},
    "blink": {"blink": 1.0},
    "talk": {"v_aa": 0.7, "lips_press": 0.0},
    "talk_O": {"v_O": 0.9},
    "talk_E": {"v_E": 0.9},
    "O": {"mouth_O": 1.0},
    "look_left": {"look_left": 1.0},
    "look_right": {"look_right": 1.0},
    "look_up": {"look_up": 1.0},
    "look_down": {"look_down": 1.0},
    "cheeky": {"smile": 0.4, "cheek_puff": 0.0, "brows_up": 0.3},
}


def mix(controls):
    """controls {name: 0..1} -> (unit weights, shape weights) incl. the closed-lips baseline"""
    uw, aw = {}, {}
    opening = 0.0
    for name, v in controls.items():
        v = max(0.0, min(1.0, float(v)))
        u, a = C[name]
        for k, w in u.items():
            uw[k] = min(1.0, uw.get(k, 0.0) + w * v)
        for k, w in a.items():
            aw[k] = min(1.0, aw.get(k, 0.0) + w * v)
        opening = max(opening, OPENERS.get(name, 0.0) * v)
    # MakeHuman's rest mouth is slightly parted: close the lips gently unless the mouth is opening
    # (mouthClose alone pushes the lips forward into a pout: use a little close + press + lower-lip roll instead)
    shut = max(0.0, 1.0 - opening * 4.0)
    aw["mouthClose"] = aw.get("mouthClose", 0.0) + 0.12 * shut
    aw["mouthPressLeft"] = min(1.0, aw.get("mouthPressLeft", 0.0) + 0.18 * shut)
    aw["mouthPressRight"] = min(1.0, aw.get("mouthPressRight", 0.0) + 0.18 * shut)
    aw["mouthRollLower"] = min(1.0, aw.get("mouthRollLower", 0.0) + 0.10 * shut)
    # this face's rest mouth corners turn down a little (reads sullen): lift them slightly unless frowning
    if not any(k in controls for k in ("frown",)):
        for k in ("mouthSmileLeft", "mouthSmileRight"):
            aw[k] = min(1.0, aw.get(k, 0.0) + 0.12)
    return uw, aw


def set_controls(rig, controls, units=None):
    return face.set_expression(rig, mix(controls), units)


def key_controls(rig, controls, frame, units=None):
    return face.key_expression(rig, mix(controls), frame, units)


def set_expression(rig, name, scale=1.0, units=None):
    return set_controls(rig, {k: v * scale for k, v in EXPRESSIONS[name].items()}, units)


def key_expression(rig, name, frame, scale=1.0, units=None):
    return key_controls(rig, {k: v * scale for k, v in EXPRESSIONS[name].items()}, frame, units)
