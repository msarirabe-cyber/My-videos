"""Guard's facial expressions (MakeHuman face pose units on the face bones + ARKit shape keys),
built on assets/characters/makehuman_man/scripts/face.py."""
import face

EXPR = dict(face.EXPRESSIONS)
EXPR['proud'] = ({"MouthLeftPullUp": 0.45, "MouthRightPullUp": 0.45, "LeftOuterBrowUp": 0.35, "RightOuterBrowUp": 0.35,
                  "LeftLowerLidUp": 0.25, "RightLowerLidUp": 0.25},
                 {"mouthSmileLeft": 0.55, "mouthSmileRight": 0.55, "mouthPressLeft": 0.35, "mouthPressRight": 0.35,
                  "cheekSquintLeft": 0.25, "cheekSquintRight": 0.25, "browOuterUpLeft": 0.25, "browOuterUpRight": 0.25})
EXPR['yawn'] = ({"JawDrop": 1.0, "JawDropStretched": 0.6, "LeftUpperLidClosed": 0.85, "RightUpperLidClosed": 0.85,
                 "LeftInnerBrowUp": 0.7, "RightInnerBrowUp": 0.7, "NoseWrinkler": 0.25, "UpperLipUp": 0.3},
                {"jawOpen": 0.85, "mouthStretchLeft": 0.4, "mouthStretchRight": 0.4, "eyeSquintLeft": 0.7, "eyeSquintRight": 0.7,
                 "eyeBlinkLeft": 0.55, "eyeBlinkRight": 0.55, "browInnerUp": 0.6, "noseSneerLeft": 0.2, "noseSneerRight": 0.2})
EXPR['bored'] = ({"LeftUpperLidClosed": 0.35, "RightUpperLidClosed": 0.35, "MouthLeftPullDown": 0.3, "MouthRightPullDown": 0.3},
                 {"eyeBlinkLeft": 0.25, "eyeBlinkRight": 0.25, "mouthShrugLower": 0.2, "mouthFrownLeft": 0.2, "mouthFrownRight": 0.2})
EXPR['think'] = ({"LeftBrowDown": 0.7, "RightOuterBrowUp": 0.5, "LeftLowerLidUp": 0.7, "RightLowerLidUp": 0.5,
                  "MouthMoveLeft": 0.5, "lowerLipUp": 0.3},
                 {"eyeSquintLeft": 0.7, "eyeSquintRight": 0.5, "browDownLeft": 0.6, "browOuterUpRight": 0.4,
                  "mouthPressLeft": 0.5, "mouthPressRight": 0.5, "mouthLeft": 0.35, "mouthShrugLower": 0.3})
EXPR['grin'] = ({"MouthLeftPullUp": 1.0, "MouthRightPullUp": 1.0, "LeftCheekUp": 0.8, "RightCheekUp": 0.8,
                 "LeftLowerLidUp": 0.5, "RightLowerLidUp": 0.5, "JawDrop": 0.18, "UpperLipUp": 0.35},
                {"mouthSmileLeft": 1.0, "mouthSmileRight": 1.0, "cheekSquintLeft": 0.7, "cheekSquintRight": 0.7,
                 "eyeSquintLeft": 0.35, "eyeSquintRight": 0.35, "jawOpen": 0.1, "mouthUpperUpLeft": 0.35, "mouthUpperUpRight": 0.35})
EXPR['blink'] = ({"LeftUpperLidClosed": 1.0, "RightUpperLidClosed": 1.0}, {"eyeBlinkLeft": 1.0, "eyeBlinkRight": 1.0})


def mix(*pairs):
    """mix((name_or_tuple, weight), ...) -> expression tuple"""
    uw, aw = {}, {}
    for e, w in pairs:
        u, a = EXPR[e] if isinstance(e, str) else e
        for k, v in u.items(): uw[k] = uw.get(k, 0) + v * w
        for k, v in a.items(): aw[k] = aw.get(k, 0) + v * w
    return uw, aw


def set(rig, e, units=None):
    return face.set_expression(rig, EXPR[e] if isinstance(e, str) else e, units)


def key(rig, e, frame, units=None):
    return face.key_expression(rig, EXPR[e] if isinstance(e, str) else e, frame, units)
