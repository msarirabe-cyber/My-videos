"""Smooth 0-1 face controls for the officer (custom properties on the rig, drivers on face bones + ARKit shape keys).
    rig["face_smile"] = 0.7 ; rig.keyframe_insert('["face_smile"]', frame=40)
Every control at 1.0 is already the SUBTLE human level (UPDATES 2026-11-28: ~30-60 % of the raw ranges, mouth opens
<= ~2 cm), so any mix 0..1 stays natural. Bone layer = MakeHuman face pose units (CC0), shape layer = ARKit faceunits01.
Blink uses the eyelid bone unit (ARKit eyeBlink is lumpy). mouthClose 0.25 at rest (MakeHuman rest mouth is parted),
released automatically by every mouth-opening control."""
import os, json, bpy
from mathutils import Quaternion
HERE = os.path.dirname(os.path.abspath(__file__))
UNITS_JSON = os.path.join(HERE, "..", "face", "face_units.json")

LR = lambda u, w: {f"Left{u}": w, f"Right{u}": w}
LRa = lambda a, w: {f"{a}Left": w, f"{a}Right": w}


def M(*ds):
    out = {}
    for d in ds:
        out.update(d)
    return out


# control: (face pose units, ARKit shape keys, opens_mouth)
CONTROLS = {
    # expressions
    "smile": (M(LR("CheekUp", 0.45), {"MouthLeftPullUp": 0.6, "MouthRightPullUp": 0.6}, LR("LowerLidUp", 0.25)),
              M(LRa("mouthSmile", 0.6), LRa("cheekSquint", 0.3), LRa("eyeSquint", 0.25), LRa("mouthDimple", 0.2)), 0),
    "big_smile": (M(LR("CheekUp", 0.6), {"MouthLeftPullUp": 0.75, "MouthRightPullUp": 0.75, "JawDrop": 0.25,
                                          "UpperLipUp": 0.2}, LR("LowerLidUp", 0.35)),
                  M(LRa("mouthSmile", 0.75), LRa("cheekSquint", 0.38), LRa("eyeSquint", 0.3), {"jawOpen": 0.12},
                    LRa("mouthUpperUp", 0.2), LRa("mouthDimple", 0.25)), 1),
    "shock": (M(LR("UpperLidOpen", 0.5), LR("InnerBrowUp", 0.7), LR("OuterBrowUp", 0.6), {"JawDrop": 0.45}),
              M(LRa("eyeWide", 0.45), {"browInnerUp": 0.7, "jawOpen": 0.22, "mouthFunnel": 0.12}, LRa("browOuterUp", 0.55)), 1),
    "sad": (M(LR("InnerBrowUp", 0.6), {"MouthLeftPullDown": 0.5, "MouthRightPullDown": 0.5}, LR("UpperLidClosed", 0.12)),
            M({"browInnerUp": 0.6, "mouthShrugLower": 0.3}, LRa("mouthFrown", 0.5), LRa("mouthPress", 0.15)), 0),
    "angry": (M(LR("BrowDown", 0.6), {"MouthLeftPullDown": 0.2, "MouthRightPullDown": 0.2, "NoseWrinkler": 0.2}),
              M(LRa("browDown", 0.55), LRa("eyeSquint", 0.25), LRa("mouthPress", 0.35), LRa("noseSneer", 0.2),
                LRa("mouthFrown", 0.25)), 0),
    "disgust": (M(LR("BrowDown", 0.3), {"NoseWrinkler": 0.45, "UpperLipUp": 0.35, "MouthLeftPullDown": 0.15}),
                M(LRa("noseSneer", 0.45), LRa("mouthUpperUp", 0.3), LRa("browDown", 0.3), LRa("eyeSquint", 0.2),
                  {"mouthShrugLower": 0.2}), 0),
    "frown": (M({"MouthLeftPullDown": 0.45, "MouthRightPullDown": 0.45}), M(LRa("mouthFrown", 0.5), {"mouthShrugLower": 0.2}), 0),
    # parts
    "brows_up": (M(LR("InnerBrowUp", 0.6), LR("OuterBrowUp", 0.6)), M({"browInnerUp": 0.6}, LRa("browOuterUp", 0.5)), 0),
    "brows_down": (LR("BrowDown", 0.55), LRa("browDown", 0.5), 0),
    "brows_inner_up": (LR("InnerBrowUp", 0.6), {"browInnerUp": 0.6}, 0),
    "cheeks_up": (LR("CheekUp", 0.5), LRa("cheekSquint", 0.3), 0),
    "cheek_puff": ({"CheeksPump": 0.4}, {"cheekPuff": 0.4}, 0),
    "squint": (LR("LowerLidUp", 0.35), LRa("eyeSquint", 0.3), 0),
    "jaw_open": ({"JawDrop": 0.45}, {"jawOpen": 0.22}, 1),
    "blink": (LR("UpperLidClosed", 1.0), {}, 0),
    "blink_L": ({"LeftUpperLidClosed": 1.0}, {}, 0),
    "blink_R": ({"RightUpperLidClosed": 1.0}, {}, 0),
    # visemes (talking)
    "v_AA": ({"JawDrop": 0.4}, {"jawOpen": 0.18, "mouthShrugUpper": 0.1}, 1),
    "v_EE": ({"JawDrop": 0.12, "UpperLipStretched": 0.3}, M(LRa("mouthStretch", 0.35), {"jawOpen": 0.06}), 1),
    "v_IH": ({"JawDrop": 0.2}, M(LRa("mouthStretch", 0.2), {"jawOpen": 0.1}), 1),
    "v_OO": ({"LipsKiss": 0.3, "JawDrop": 0.18}, {"mouthFunnel": 0.35, "mouthPucker": 0.4, "jawOpen": 0.06}, 1),
    "v_O": ({"JawDrop": 0.32, "LipsKiss": 0.15}, {"mouthFunnel": 0.45, "jawOpen": 0.15}, 1),
    "v_FV": ({"lowerLipUp": 0.3}, M({"mouthRollLower": 0.4}, LRa("mouthUpperUp", 0.15)), 0),
    "v_MBP": ({}, M(LRa("mouthPress", 0.4), {"mouthClose": 0.25, "mouthRollUpper": 0.12}), 0),
    "v_CH": ({"JawDrop": 0.15, "LipsKiss": 0.1}, M({"mouthFunnel": 0.25}, LRa("mouthStretch", 0.12)), 1),
    # eye direction (character's own left/right); the lids follow a little on up/down
    "look_left": (M({"LeftEyeturnLeft": 1.0, "RightEyeturnLeft": 1.0}), {"eyeLookOutLeft": 0.8, "eyeLookInRight": 0.8}, 0),
    "look_right": (M({"LeftEyeturnRight": 1.0, "RightEyeturnRight": 1.0}), {"eyeLookInLeft": 0.8, "eyeLookOutRight": 0.8}, 0),
    "look_up": (M(LR("EyeUp", 0.7), LR("UpperLidOpen", 0.2)), LRa("eyeLookUp", 0.45), 0),
    "look_down": (M(LR("EyeDown", 0.7), LR("UpperLidClosed", 0.25)), LRa("eyeLookDown", 0.45), 0),
}
REST_CLOSE = 0.25


def shape_objects(rig):
    return [o for o in bpy.data.objects if o.type == 'MESH' and o.parent == rig and o.data.shape_keys
            and len(o.data.shape_keys.key_blocks) > 1]


def install(rig):
    units = json.load(open(UNITS_JSON))
    for c in CONTROLS:
        p = "face_" + c
        rig[p] = 0.0
        ui = rig.id_properties_ui(p)
        ui.update(min=0.0, max=1.0, soft_min=0.0, soft_max=1.0, default=0.0, description=f"face control {c} (0-1)")
    # ---- bones: q = I + sum_c w_c (Q_c - I), Blender normalises pose quaternions
    per_bone = {}
    for c, (uw, aw, _) in CONTROLS.items():
        acc = {}
        for un, w in uw.items():
            for bn, q in units[un].items():
                acc[bn] = acc.get(bn, Quaternion()) @ Quaternion().slerp(Quaternion(q), w)
        for bn, q in acc.items():
            if q.dot(Quaternion()) < 0:
                q = -q
            per_bone.setdefault(bn, {})[c] = q
    for bn, cq in per_bone.items():
        pb = rig.pose.bones[bn]
        pb.rotation_mode = 'QUATERNION'
        for k in range(4):
            terms = [(c, q[k] - (1.0 if k == 0 else 0.0)) for c, q in cq.items()]
            terms = [(c, d) for c, d in terms if abs(d) > 1e-5]
            pb.driver_remove("rotation_quaternion", k)
            fc = pb.driver_add("rotation_quaternion", k)
            dr = fc.driver; dr.type = 'SCRIPTED'
            for c, _ in terms:
                v = dr.variables.new(); v.name = c; v.type = 'SINGLE_PROP'
                v.targets[0].id_type = 'OBJECT'; v.targets[0].id = rig; v.targets[0].data_path = f'["face_{c}"]'
            base = "1.0" if k == 0 else "0.0"
            dr.expression = base + "".join(f"{d:+.5f}*{c}" for c, d in terms)
    # ---- shape keys
    openers = [c for c, (_, _, o) in CONTROLS.items() if o]
    for o in shape_objects(rig):
        kb = o.data.shape_keys.key_blocks
        for k in kb:
            if not k.name[:1].islower() or k.name.startswith('$'):
                continue
            terms = [(c, aw[k.name]) for c, (_, aw, _) in CONTROLS.items() if k.name in aw]
            if k.name == "mouthClose":
                terms = [t for t in terms if t[0] != "v_MBP"]
            if not terms and k.name != "mouthClose":
                k.value = 0.0
                continue
            k.driver_remove("value")
            fc = k.driver_add("value"); dr = fc.driver; dr.type = 'SCRIPTED'
            names = {c for c, _ in terms} | (set(openers) | {"v_MBP"} if k.name == "mouthClose" else set())
            for c in names:
                v = dr.variables.new(); v.name = c; v.type = 'SINGLE_PROP'
                v.targets[0].id_type = 'OBJECT'; v.targets[0].id = rig; v.targets[0].data_path = f'["face_{c}"]'
            e = "+".join(f"{w:.4f}*{c}" for c, w in terms) or "0"
            if k.name == "mouthClose":
                # rest close released by any mouth-opening control (fully gone at 0.4 of one)
                e = f"max(0.0, {REST_CLOSE} - {REST_CLOSE / 0.4:.4f}*({'+'.join(openers)})) + {REST_CLOSE}*v_MBP" + ("+" + e if terms else "")
            dr.expression = e
    print("FACECTL", len(CONTROLS), "controls,", len(per_bone), "bones")


def set_face(rig, frame=None, **vals):
    """set (and optionally key) controls; unspecified controls are left as they are"""
    for c, v in vals.items():
        rig["face_" + c] = float(v)
        if frame is not None:
            rig.keyframe_insert(f'["face_{c}"]', frame=frame, group="face")


def reset(rig, frame=None):
    set_face(rig, frame, **{c: 0.0 for c in CONTROLS})
