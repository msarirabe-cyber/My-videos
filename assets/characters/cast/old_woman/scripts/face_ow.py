"""Old woman face controls: smooth 0-1 sliders, each = MakeHuman face pose units (bones) + ARKit shape keys.
1.0 on a slider is already the SUBTLE human maximum (UPDATES 2026-11-28: ~30-60 % of the raw range, mouth opens
<= ~2 cm), so any mix of sliders in 0..1 stays natural.

    import face_ow as F
    F.set_face(rig, smile=0.8, blink=0.0, look_x=0.3)                 # pose now
    F.key_face(rig, 40, smile=0.8)                                     # keyframe (eased Bezier)
    F.set_face(rig, **F.EXPRESSIONS["shock"])                          # presets
    F.key_blink(rig, frame)                                            # 4-frame blink (close 2, open 2)
Sliders: blink, blink_L, blink_R, brow_up, brow_down, brow_inner_up, smile, smile_L, smile_R, frown, jaw_open,
         talk_A, talk_E, talk_O (O-shape), talk_M (lips pressed), talk_F, cheeks_up, cheek_puff, squint, nose_wrinkle,
         eye_wide, look_x (-1 right .. +1 her left), look_y (-1 down .. +1 up)."""
import json, os, math
import bpy
from mathutils import Quaternion
import face

U, A = 0, 1
CONTROLS = {
    # name: ({pose unit: weight}, {arkit key: weight})
    "blink_L": ({"LeftUpperLidClosed": 1.0}, {}),
    "blink_R": ({"RightUpperLidClosed": 1.0}, {}),
    "brow_up": ({"LeftInnerBrowUp": 0.6, "RightInnerBrowUp": 0.6, "LeftOuterBrowUp": 0.55, "RightOuterBrowUp": 0.55},
                {"browInnerUp": 0.55, "browOuterUpLeft": 0.5, "browOuterUpRight": 0.5}),
    "brow_down": ({"LeftBrowDown": 0.55, "RightBrowDown": 0.55}, {"browDownLeft": 0.5, "browDownRight": 0.5}),
    "brow_inner_up": ({"LeftInnerBrowUp": 0.8, "RightInnerBrowUp": 0.8}, {"browInnerUp": 0.7}),
    "smile_L": ({"MouthLeftPullUp": 0.7, "LeftCheekUp": 0.45}, {"mouthSmileLeft": 0.7, "cheekSquintLeft": 0.25}),
    "smile_R": ({"MouthRightPullUp": 0.7, "RightCheekUp": 0.45}, {"mouthSmileRight": 0.7, "cheekSquintRight": 0.25}),
    "frown": ({"MouthLeftPullDown": 0.55, "MouthRightPullDown": 0.55},
              {"mouthFrownLeft": 0.55, "mouthFrownRight": 0.55, "mouthShrugLower": 0.3}),
    "jaw_open": ({"JawDrop": 0.45}, {"jawOpen": 0.2}),
    "talk_A": ({"JawDrop": 0.35}, {"jawOpen": 0.16, "mouthLowerDownLeft": 0.15, "mouthLowerDownRight": 0.15}),
    "talk_E": ({"JawDrop": 0.15}, {"jawOpen": 0.06, "mouthStretchLeft": 0.35, "mouthStretchRight": 0.35}),
    "talk_O": ({"JawDrop": 0.2}, {"jawOpen": 0.08, "mouthFunnel": 0.45, "mouthPucker": 0.35}),
    "talk_M": ({}, {"mouthClose": 0.35, "mouthPressLeft": 0.35, "mouthPressRight": 0.35}),
    "talk_F": ({"JawDrop": 0.08}, {"mouthRollLower": 0.4, "mouthUpperUpLeft": 0.15, "mouthUpperUpRight": 0.15}),
    "cheeks_up": ({"LeftCheekUp": 0.5, "RightCheekUp": 0.5}, {"cheekSquintLeft": 0.3, "cheekSquintRight": 0.3}),
    "cheek_puff": ({}, {"cheekPuff": 0.5, "mouthClose": 0.2}),
    "squint": ({"LeftLowerLidUp": 0.5, "RightLowerLidUp": 0.5}, {"eyeSquintLeft": 0.3, "eyeSquintRight": 0.3}),
    "nose_wrinkle": ({"NoseWrinkler": 0.6}, {"noseSneerLeft": 0.5, "noseSneerRight": 0.5}),
    "upper_lip_up": ({"UpperLipUp": 0.8}, {"mouthUpperUpLeft": 0.7, "mouthUpperUpRight": 0.7, "mouthShrugUpper": 0.3}),
    "teeth_show": ({"UpperLipUp": 0.35}, {"mouthUpperUpLeft": 0.3, "mouthUpperUpRight": 0.3, "mouthLowerDownLeft": 0.2, "mouthLowerDownRight": 0.2}),
    "eye_wide": ({"LeftUpperLidOpen": 0.5, "RightUpperLidOpen": 0.5}, {"eyeWideLeft": 0.4, "eyeWideRight": 0.4}),
    # gaze: eye bones via pose units (lids follow a little when looking down)
    "look_left": ({"LeftEyeturnLeft": 1.45, "RightEyeturnLeft": 1.45}, {}),       # ~27 deg eye turn
    "look_right": ({"LeftEyeturnRight": 1.45, "RightEyeturnRight": 1.45}, {}),
    "look_up": ({"LeftEyeUp": 0.6, "RightEyeUp": 0.6}, {}),
    "look_down": ({"LeftEyeDown": 0.6, "RightEyeDown": 0.6, "LeftUpperLidClosed": 0.25, "RightUpperLidClosed": 0.25}, {}),
}
ALIASES = {"blink": ("blink_L", "blink_R"), "smile": ("smile_L", "smile_R")}

EXPRESSIONS = {
    "neutral": {"smile": 0.22, "cheeks_up": 0.05},           # tiny lift: the 75-year-old MakeHuman mouth droops at rest
    "smile": {"smile": 0.8, "cheeks_up": 0.6, "squint": 0.2, "talk_A": 0.25},
    "big_smile": {"smile": 1.0, "cheeks_up": 1.0, "squint": 0.4, "talk_A": 0.3, "teeth_show": 0.4, "brow_up": 0.2},
    "shock": {"brow_up": 0.9, "eye_wide": 0.8, "jaw_open": 0.7, "talk_O": 0.2},
    "sad": {"brow_inner_up": 0.9, "frown": 0.6, "look_down": 0.4},
    "angry": {"brow_down": 1.0, "squint": 0.5, "frown": 0.4, "talk_M": 0.6, "nose_wrinkle": 0.2},
    "disgusted": {"nose_wrinkle": 1.0, "upper_lip_up": 0.45, "brow_down": 0.45, "squint": 0.5, "frown": 0.35, "talk_M": 0.2},
    "blink": {"blink": 1.0},
    "talk": {"talk_A": 0.55, "talk_E": 0.35},
    "look_left": {"look_x": 1.0, "look_y": -0.1},
    "look_right": {"look_x": -1.0, "look_y": -0.1},
    "worried": {"brow_inner_up": 1.0, "brow_up": 0.3, "eye_wide": 0.25, "frown": 0.35, "talk_M": 0.4},
    "proud": {"smile": 0.45, "cheeks_up": 0.2, "brow_up": 0.35, "talk_M": 0.5, "look_y": 0.25},
    # disappointed: lips pressed tight and pulled down, inner brows up a little, eyes lowered - no tears, no anger
    "disappointed": {"frown": 0.32, "talk_M": 0.3, "brow_inner_up": 0.5, "brow_down": 0.1, "look_y": -0.3, "squint": 0.1},
}

CLOSED_MOUTH = 0.25     # MakeHuman rest mouth is parted: close the lips gently unless the jaw opens


def _expand(w):
    out = {}
    for k, v in w.items():
        if k == "look_x":
            out["look_left" if v > 0 else "look_right"] = out.get("look_left" if v > 0 else "look_right", 0) + abs(v)
        elif k == "look_y":
            out["look_up" if v > 0 else "look_down"] = out.get("look_up" if v > 0 else "look_down", 0) + abs(v)
        elif k in ALIASES:
            for a in ALIASES[k]:
                out[a] = out.get(a, 0) + v
        else:
            if k not in CONTROLS:
                raise KeyError(k)
            out[k] = out.get(k, 0) + v
    return {k: max(0.0, min(1.0, v)) for k, v in out.items()}


_UNITS = None


def units():
    global _UNITS
    if _UNITS is None:
        _UNITS = face.load_units()
    return _UNITS


def face_bone_names():
    s = set()
    for u in units().values():
        s |= set(u)
    return s


def mix(w):
    """(bone quaternions, shape-key values) for a slider dict"""
    w = _expand(w)
    uw, aw = {}, {}
    for c, v in w.items():
        cu, ca = CONTROLS[c]
        for k, x in cu.items():
            uw[k] = uw.get(k, 0) + x * v
        for k, x in ca.items():
            aw[k] = aw.get(k, 0) + x * v
    opening = uw.get("JawDrop", 0)
    smiling = min(1.0, (w.get("smile_L", 0) + w.get("smile_R", 0)) / 2)
    aw["mouthClose"] = aw.get("mouthClose", 0) + CLOSED_MOUTH * max(0.0, 1 - opening / 0.15) * (1 - 0.8 * smiling)
    U_ = units()
    acc = {}
    for un, x in uw.items():
        x = min(x, 1.5)
        for bn, q in U_[un].items():
            ax, ang = Quaternion(q).to_axis_angle()          # axis-angle scaling (slerp clamps at 1.0)
            acc[bn] = acc.get(bn, Quaternion()) @ Quaternion(ax, ang * x)
    return acc, {k: min(1.0, v) for k, v in aw.items()}


def _shape_objects(rig):
    return [o for o in bpy.data.objects if o.type == 'MESH' and o.parent == rig and o.data.shape_keys]


def set_face(rig, **w):
    acc, aw = mix(w)
    for bn in face_bone_names():
        pb = rig.pose.bones.get(bn)
        if pb is None:
            continue
        pb.rotation_mode = 'QUATERNION'
        pb.rotation_quaternion = acc.get(bn, Quaternion())
    for o in _shape_objects(rig):
        for k in o.data.shape_keys.key_blocks:
            if k.name[:1].islower() and not k.name.startswith('$'):
                k.value = aw.get(k.name, 0.0)
    return acc, aw


def key_face(rig, frame, **w):
    set_face(rig, **w)
    for bn in face_bone_names():
        pb = rig.pose.bones.get(bn)
        if pb is not None:
            pb.keyframe_insert("rotation_quaternion", frame=frame, group="face")
    for o in _shape_objects(rig):
        for k in o.data.shape_keys.key_blocks:
            if k.name[:1].islower() and not k.name.startswith('$'):
                k.keyframe_insert("value", frame=frame)


def key_blink(rig, frame, base=None):
    """4-frame blink on top of `base` sliders: open (frame) -> closed (frame+2) -> open (frame+4)"""
    base = dict(base or {})
    key_face(rig, frame, **base)
    b2 = dict(base); b2["blink"] = 1.0
    key_face(rig, frame + 2, **b2)
    key_face(rig, frame + 4, **base)
