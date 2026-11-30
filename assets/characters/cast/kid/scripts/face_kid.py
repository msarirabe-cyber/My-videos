"""Kid face controls: smooth 0-1 sliders on top of MakeHuman face pose units (bones) + ARKit shape keys (CC0).

Each CONTROL at 1.0 is already a natural, human-sized maximum (about 30-60 % of the raw rig range, mouth opening
<= ~1.5 cm on the child), so any value 0..1 looks normal (UPDATES 2026-11-28 "faces must look normal").
Controls blend: bone rotations are slerped per unit and multiplied, shape keys add and are clamped to 0..1.

    import face_kid as F
    F.set_controls(rig, {"smile": 0.8, "blink": 0.0, "look_x": -0.5})
    F.key_controls(rig, frame, {"smile": 1.0})           # keys every face bone + face shape key on that frame
    F.set_expression(rig, "shock")                         # presets below (dicts of controls)
    F.key_blink(rig, frame)                                # 4-frame blink (open-close-open), eased
    F.key_talk(rig, f0, f1, seed=1)                        # natural viseme chatter between two frames
Controls: blink, blink_L, blink_R, brow_up, brow_down, brow_inner_up, smile, smile_open, frown, mouth_open, O,
          AA, EE, OO, FV, MBP, cheeks_up, squint, sneer, press, look_x (-1 right .. +1 left), look_y (-1 down .. +1 up)
"""
import os, sys, json, math, bpy
from mathutils import Quaternion
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import face as _face   # bake_units / load_units (MakeHuman face-poseunits.bvh -> face/face_units.json)

U, A = 0, 1
CONTROLS = {
    # eyes
    "blink":   ({"LeftUpperLidClosed": 1.0, "RightUpperLidClosed": 1.0, "LeftLowerLidUp": 0.35, "RightLowerLidUp": 0.35}, {}),
    "blink_L": ({"LeftUpperLidClosed": 1.0, "LeftLowerLidUp": 0.35}, {}),
    "blink_R": ({"RightUpperLidClosed": 1.0, "RightLowerLidUp": 0.35}, {}),
    "squint":  ({"LeftLowerLidUp": 0.5, "RightLowerLidUp": 0.5, "LeftUpperLidClosed": 0.15, "RightUpperLidClosed": 0.15},
                {"eyeSquintLeft": 0.25, "eyeSquintRight": 0.25}),
    "eyes_wide": ({"LeftUpperLidOpen": 0.5, "RightUpperLidOpen": 0.5}, {"eyeWideLeft": 0.4, "eyeWideRight": 0.4}),
    # brows
    "brow_up": ({"LeftOuterBrowUp": 0.6, "RightOuterBrowUp": 0.6, "LeftInnerBrowUp": 0.6, "RightInnerBrowUp": 0.6},
                {"browOuterUpLeft": 0.5, "browOuterUpRight": 0.5, "browInnerUp": 0.55}),
    "brow_down": ({"LeftBrowDown": 0.55, "RightBrowDown": 0.55}, {"browDownLeft": 0.5, "browDownRight": 0.5}),
    "brow_inner_up": ({"LeftInnerBrowUp": 0.65, "RightInnerBrowUp": 0.65}, {"browInnerUp": 0.6}),
    # mouth
    "smile": ({"MouthLeftPullUp": 0.75, "MouthRightPullUp": 0.75},
              {"mouthSmileLeft": 0.35, "mouthSmileRight": 0.35, "cheekSquintLeft": 0.15, "cheekSquintRight": 0.15}),
    "smile_open": ({"JawDrop": 0.25}, {"jawOpen": 0.1, "mouthSmileLeft": 0.2, "mouthSmileRight": 0.2}),
    "frown": ({"MouthLeftPullDown": 0.6, "MouthRightPullDown": 0.6}, {"mouthFrownLeft": 0.55, "mouthFrownRight": 0.55,
                                                                        "mouthShrugLower": 0.08}),
    "press": ({}, {"mouthPressLeft": 0.4, "mouthPressRight": 0.4, "mouthClose": 0.25}),
    "mouth_open": ({"JawDrop": 0.5}, {"jawOpen": 0.22}),
    "O": ({"JawDrop": 0.3, "LipsKiss": 0.35}, {"jawOpen": 0.12, "mouthFunnel": 0.45, "mouthPucker": 0.2}),
    "cheeks_up": ({"LeftLowerLidUp": 0.3, "RightLowerLidUp": 0.3}, {"cheekSquintLeft": 0.25, "cheekSquintRight": 0.25}),
    "sneer": ({"NoseWrinkler": 0.5, "UpperLipUp": 0.35}, {"noseSneerLeft": 0.4, "noseSneerRight": 0.4,
                                                          "mouthUpperUpLeft": 0.3, "mouthUpperUpRight": 0.3}),
    # test-only splits
    "smile_u": ({"MouthLeftPullUp": 0.6, "MouthRightPullUp": 0.6}, {}),
    "smile_a": ({}, {"mouthSmileLeft": 0.6, "mouthSmileRight": 0.6}),
    "cheek_u": ({"LeftCheekUp": 0.5, "RightCheekUp": 0.5}, {}),
    # visemes (talking)
    "AA": ({"JawDrop": 0.38}, {"jawOpen": 0.17, "mouthLowerDownLeft": 0.15, "mouthLowerDownRight": 0.15}),
    "EE": ({"JawDrop": 0.15, "MouthLeftPullSide": 0.3, "MouthRightPullSide": 0.3},
           {"jawOpen": 0.07, "mouthStretchLeft": 0.3, "mouthStretchRight": 0.3}),
    "OO": ({"JawDrop": 0.15, "LipsKiss": 0.45}, {"jawOpen": 0.06, "mouthPucker": 0.5, "mouthFunnel": 0.2}),
    "FV": ({"lowerLipUp": 0.4}, {"mouthRollLower": 0.4, "mouthUpperUpLeft": 0.1, "mouthUpperUpRight": 0.1}),
    "MBP": ({}, {"mouthClose": 0.35, "mouthPressLeft": 0.3, "mouthPressRight": 0.3}),
    # eye direction (eyeballs turn via the eye bones; lids/brows follow via ARKit look keys)
    # eye direction: both eyeballs turn by the SAME angle about the head's own axes (exact vergence, see _look);
    # the ARKit look keys only let lids/brows follow
    "look_left": ({}, {"eyeLookOutLeft": 0.2, "eyeLookInRight": 0.2}),
    "look_right": ({}, {"eyeLookInLeft": 0.2, "eyeLookOutRight": 0.2}),
    "look_up": ({}, {"eyeLookUpLeft": 0.25, "eyeLookUpRight": 0.25}),
    "look_down": ({}, {"eyeLookDownLeft": 0.3, "eyeLookDownRight": 0.3}),
}
REST_CLOSE = 0.15          # MakeHuman's rest mouth is slightly parted: close the lips gently when the jaw is not open

EXPRESSIONS = {
    "neutral": {},
    "smile": {"smile": 0.85},
    "big_smile": {"smile": 1.0, "smile_open": 0.9, "cheeks_up": 1.0, "squint": 0.5},
    "shock": {"brow_up": 1.0, "eyes_wide": 1.0, "mouth_open": 0.35, "O": 0.45},
    "sad": {"brow_inner_up": 1.0, "frown": 0.7, "blink": 0.15, "look_down": 0.4},
    "angry": {"brow_down": 1.0, "squint": 0.6, "press": 0.8, "frown": 0.3, "sneer": 0.25},
    "disgusted": {"sneer": 1.0, "brow_down": 0.5, "frown": 0.5, "squint": 0.4},
    "blink": {"blink": 1.0},
    "talk_open": {"AA": 0.6, "EE": 0.2},
    "look_left": {"look_left": 1.0},
    "look_right": {"look_right": 1.0},
}


def _expand(ctrl):
    """controls dict -> (unit weights, arkit weights)"""
    if isinstance(ctrl, str):
        ctrl = EXPRESSIONS[ctrl]
    uw, aw = {}, {}
    for name, v in ctrl.items():
        if name == "look_x":
            name, v = ("look_left", v) if v >= 0 else ("look_right", -v)
        elif name == "look_y":
            name, v = ("look_up", v) if v >= 0 else ("look_down", -v)
        v = max(0.0, min(1.0, float(v)))
        u, a = CONTROLS[name]
        for k, w in u.items():
            uw[k] = uw.get(k, 0.0) + w * v
        for k, w in a.items():
            aw[k] = aw.get(k, 0.0) + w * v
    jaw = uw.get("JawDrop", 0.0)
    smile = uw.get("MouthLeftPullUp", 0.0)
    aw["mouthClose"] = aw.get("mouthClose", 0.0) + REST_CLOSE * max(0.0, 1.0 - jaw / 0.2) * max(0.0, 1.0 - smile / 0.5)
    aw = {k: max(0.0, min(1.0, v)) for k, v in aw.items()}
    uw = {k: max(0.0, min(1.0, v)) for k, v in uw.items()}
    return uw, aw


_UNITS = None


def units():
    global _UNITS
    if _UNITS is None:
        _UNITS = _face.load_units()
    return _UNITS


def face_bones():
    b = set(("eye.L", "eye.R"))
    for u in units().values():
        b |= set(u)
    return b


def shape_objects(rig):
    return [o for o in bpy.data.objects if o.type == 'MESH' and o.parent == rig and o.data.shape_keys]


LOOK_YAW, LOOK_PITCH = 24.0, 14.0        # degrees at control 1.0


def _look_angles(ctrl):
    if isinstance(ctrl, str):
        ctrl = EXPRESSIONS[ctrl]
    yaw = pitch = 0.0
    for name, v in ctrl.items():
        v = max(-1.0, min(1.0, float(v)))
        if name == "look_x": yaw += v
        elif name == "look_left": yaw += abs(v)
        elif name == "look_right": yaw -= abs(v)
        elif name == "look_y": pitch += v
        elif name == "look_up": pitch += abs(v)
        elif name == "look_down": pitch -= abs(v)
    return math.radians(yaw * LOOK_YAW), math.radians(pitch * LOOK_PITCH)


def _look(rig, yaw, pitch):
    """turn both eye bones by the same yaw (about the head's up axis, + = character's left) and pitch"""
    head = rig.data.bones["Head"].matrix_local.to_3x3()
    up_w = head.col[1].normalized()                     # head bone Y = up
    side_w = head.col[0].normalized()                   # head bone X = character's left
    for bn in ("eye.L", "eye.R"):
        pb = rig.pose.bones.get(bn)
        if pb is None:
            continue
        inv = pb.bone.matrix_local.to_3x3().inverted()
        q = Quaternion(inv @ up_w, yaw) @ Quaternion(inv @ side_w, -pitch)
        pb.rotation_mode = 'QUATERNION'
        pb.rotation_quaternion = pb.rotation_quaternion @ q


def set_controls(rig, ctrl):
    uw, aw = _expand(ctrl)
    U_ = units()
    acc = {}
    for un, w in uw.items():
        for bn, q in U_[un].items():
            acc[bn] = acc.get(bn, Quaternion()) @ Quaternion().slerp(Quaternion(q), w)
    for bn in face_bones():
        pb = rig.pose.bones.get(bn)
        if pb is None:
            continue
        pb.rotation_mode = 'QUATERNION'
        pb.rotation_quaternion = acc.get(bn, Quaternion())
    for o in shape_objects(rig):
        for k in o.data.shape_keys.key_blocks:
            if k.name[:1].islower() and not k.name.startswith('$'):
                k.value = aw.get(k.name, 0.0)
    y, p = _look_angles(ctrl)
    if y or p:
        _look(rig, y, p)
    return uw, aw


set_expression = set_controls


def key_controls(rig, frame, ctrl):
    set_controls(rig, ctrl)
    for bn in face_bones():
        pb = rig.pose.bones.get(bn)
        if pb is not None:
            pb.keyframe_insert("rotation_quaternion", frame=frame, group="face")
    for o in shape_objects(rig):
        for k in o.data.shape_keys.key_blocks:
            if k.name[:1].islower() and not k.name.startswith('$'):
                k.keyframe_insert("value", frame=frame)


def ease_all(rig):
    """bezier auto-clamped easing on every face key (no linear snaps)"""
    acts = []
    if rig.animation_data and rig.animation_data.action:
        acts.append((rig.animation_data.action, lambda p: any(f'"{b}"' in p for b in face_bones())))
    for o in shape_objects(rig):
        sk = o.data.shape_keys
        if sk.animation_data and sk.animation_data.action:
            acts.append((sk.animation_data.action, lambda p: True))
    for act, ok in acts:
        for fc in act.fcurves:
            if ok(fc.data_path):
                for kp in fc.keyframe_points:
                    kp.interpolation = 'BEZIER'; kp.handle_left_type = kp.handle_right_type = 'AUTO_CLAMPED'
                fc.update()


def key_blink(rig, frame, base=None):
    """natural blink: 2 frames closing, 1 closed, 2 opening (about 4-5 frames at 30 fps)"""
    base = dict(base or {})
    key_controls(rig, frame, base)
    key_controls(rig, frame + 2, {**base, "blink": 1.0})
    key_controls(rig, frame + 3, {**base, "blink": 1.0})
    key_controls(rig, frame + 5, base)


def key_talk(rig, f0, f1, seed=1, base=None, step=4):
    """viseme chatter between f0 and f1 (a new mouth shape every ~4 frames, closed at both ends)"""
    import random
    rnd = random.Random(seed)
    base = dict(base or {})
    key_controls(rig, f0, base)
    f = f0 + step
    while f < f1 - step:
        v = rnd.choice(["AA", "EE", "OO", "MBP", "AA", "FV", "EE"])
        key_controls(rig, f, {**base, v: rnd.uniform(0.55, 1.0)})
        f += step + rnd.choice([0, 0, 1, 2])
    key_controls(rig, f1, base)
