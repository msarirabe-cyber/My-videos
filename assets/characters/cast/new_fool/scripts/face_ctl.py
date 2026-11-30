"""New Fool face rig: smooth 0..1 controls (custom properties on the armature 'NewFool.rig', keyable) wired with drivers to
  - MakeHuman face pose units on the face bones (eyelids, brows, jaw, lips, cheeks, eyes)   [CC0, face/face_units.json]
  - ARKit face-unit shape keys on the body, brows, lashes and other parts                 [CC0, faceunits01 pack]
Every control at 1.0 is already a SUBTLE, human amount (about 30-60 % of the raw range, UPDATES 2026-11-28):
mouth opens <= ~2 cm, no white all round the iris, lips cover the teeth.
Drivers use 'simple expressions' only (no Python), so they run even with auto-run scripts off.

    import face_ctl
    face_ctl.install(rig)                                  # once (done in new_fool.blend already)
    face_ctl.pose(rig, smile=0.6, brow_up=0.2)             # pose now (others -> 0)
    face_ctl.key(rig, 12, 'smile')                         # key a preset at frame 12
    face_ctl.key_track(rig, [(0.0, 'neutral'), (0.4, 'shock'), (1.6, 'shock'), (2.0, 'neutral')], fps=30)
    face_ctl.blink(rig, frame)                             # 4-frame blink (both eyes)
Controls: see CONTROLS. Presets: see PRESETS."""
import json, math, os
import bpy
from mathutils import Quaternion, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
UNITS = json.load(open(os.path.join(HERE, "..", "face", "face_units.json")))

# control -> (face pose unit weights, ARKit shape-key weights)
CONTROLS = {
    "blink_L": ({"LeftUpperLidClosed": 1.0, "LeftLowerLidUp": 0.25}, {}),
    "blink_R": ({"RightUpperLidClosed": 1.0, "RightLowerLidUp": 0.25}, {}),
    "squint": ({"LeftLowerLidUp": 0.5, "RightLowerLidUp": 0.5, "LeftUpperLidClosed": 0.15, "RightUpperLidClosed": 0.15},
               {"eyeSquintLeft": 0.25, "eyeSquintRight": 0.25}),
    "eye_wide": ({"LeftUpperLidOpen": 0.5, "RightUpperLidOpen": 0.5}, {"eyeWideLeft": 0.35, "eyeWideRight": 0.35}),
    "brow_up": ({"LeftInnerBrowUp": 0.6, "RightInnerBrowUp": 0.6, "LeftOuterBrowUp": 0.6, "RightOuterBrowUp": 0.6},
                {"browInnerUp": 0.55, "browOuterUpLeft": 0.5, "browOuterUpRight": 0.5}),
    "brow_down": ({"LeftBrowDown": 0.55, "RightBrowDown": 0.55}, {"browDownLeft": 0.5, "browDownRight": 0.5}),
    "brow_inner_up": ({"LeftInnerBrowUp": 0.8, "RightInnerBrowUp": 0.8}, {"browInnerUp": 0.75}),
    "smile": ({"MouthLeftPullUp": 0.6, "MouthRightPullUp": 0.6, "LeftCheekUp": 0.4, "RightCheekUp": 0.4},
              {"mouthSmileLeft": 0.6, "mouthSmileRight": 0.6, "cheekSquintLeft": 0.25, "cheekSquintRight": 0.25,
               "eyeSquintLeft": 0.15, "eyeSquintRight": 0.15}),
    "frown": ({"MouthLeftPullDown": 0.6, "MouthRightPullDown": 0.6, "lowerLipUp": 0.2},
              {"mouthFrownLeft": 0.6, "mouthFrownRight": 0.6, "mouthShrugLower": 0.3}),
    "jaw_open": ({"JawDrop": 0.3}, {"jawOpen": 0.14}),
    "mouth_O": ({"JawDrop": 0.14, "LipsKiss": 0.12}, {"mouthFunnel": 0.38, "mouthPucker": 0.32, "jawOpen": 0.05}),
    "cheek_up": ({"LeftCheekUp": 0.6, "RightCheekUp": 0.6}, {"cheekSquintLeft": 0.3, "cheekSquintRight": 0.3}),
    "cheek_puff": ({"CheeksPump": 0.5}, {"cheekPuff": 0.45}),
    "sneer": ({"NoseWrinkler": 0.7, "UpperLipUp": 0.35}, {"noseSneerLeft": 0.6, "noseSneerRight": 0.6,
                                                          "mouthUpperUpLeft": 0.35, "mouthUpperUpRight": 0.35}),
    "lips_press": ({}, {"mouthPressLeft": 0.45, "mouthPressRight": 0.45, "mouthRollLower": 0.1}),
    # visemes (talking): AA (ah), EE (ee), OO (oo/w), FV (f/v), MBP (m/b/p - lips together)
    "vis_AA": ({"JawDrop": 0.27}, {"jawOpen": 0.13}),
    "vis_EE": ({"JawDrop": 0.12}, {"mouthStretchLeft": 0.35, "mouthStretchRight": 0.35, "mouthSmileLeft": 0.12,
                                   "mouthSmileRight": 0.12, "jawOpen": 0.05}),
    "vis_OO": ({"LipsKiss": 0.15, "JawDrop": 0.08}, {"mouthPucker": 0.5, "mouthFunnel": 0.35}),
    "vis_FV": ({"lowerLipUp": 0.3}, {"mouthRollLower": 0.45, "mouthUpperUpLeft": 0.12, "mouthUpperUpRight": 0.12}),
    "vis_MBP": ({}, {"mouthPressLeft": 0.4, "mouthPressRight": 0.4, "mouthClose": 0.2}),
    # eye direction (-1..1): + = character looks to HIS left / up
    "look_x": ({"LeftEyeturnLeft": 0.8, "RightEyeturnLeft": 0.8}, {}),
    "look_y": ({"LeftEyeUp": 0.7, "RightEyeUp": 0.7}, {}),
}
SIGNED = {"look_x": ("LeftEyeturnRight", "RightEyeturnRight"), "look_y": ("LeftEyeDown", "RightEyeDown")}
# MakeHuman's rest mouth is slightly parted: lips are closed with mouthClose 0.25 whenever the mouth is not opening
REST_CLOSE = 0.25
OPENERS = {"jaw_open": 1.0, "vis_AA": 1.0, "mouth_O": 0.6, "vis_EE": 0.4, "vis_OO": 0.4}

PRESETS = {
    "neutral": {},
    "smile": {"smile": 0.7, "cheek_up": 0.2},
    "big_smile": {"smile": 1.0, "cheek_up": 0.6, "vis_EE": 0.45, "jaw_open": 0.15, "brow_up": 0.15},
    "grin": {"smile": 0.7, "cheek_up": 0.2, "vis_EE": 0.6, "lips_press": 0.0, "squint": 0.2},        # the Fool's toothy grin, but human-size
    "shock": {"brow_up": 0.9, "eye_wide": 0.8, "jaw_open": 0.55},
    "sad": {"brow_inner_up": 0.8, "frown": 0.7, "blink_L": 0.2, "blink_R": 0.2, "look_y": -0.3},
    "angry": {"brow_down": 0.9, "squint": 0.4, "lips_press": 0.6, "sneer": 0.25, "frown": 0.3},
    "disgusted": {"sneer": 1.0, "brow_down": 0.25, "frown": 0.5, "squint": 0.2},
    "blink": {"blink_L": 1.0, "blink_R": 1.0},
    "talk_open": {"vis_AA": 0.8},
    "talk_mid": {"vis_AA": 0.4},
    "talk_O": {"vis_OO": 0.8},
    "look_left": {"look_x": 1.0},
    "look_right": {"look_x": -1.0},
    "confused": {"brow_inner_up": 0.5, "brow_down": 0.2, "lips_press": 0.3, "look_x": 0.2},
}


def _logvec(q):
    q = Quaternion(q).normalized()
    if q.w < 0:
        q = -q
    ang = 2 * math.acos(min(1.0, q.w))
    if ang < 1e-8:
        return Vector((0, 0, 0))
    ax = Vector((q.x, q.y, q.z)).normalized()
    return ax * math.tan(ang / 2)          # (1, v) normalised == exact rotation


def _bone_terms():
    """bone -> axis(0..2) -> list of (control, coefficient)"""
    terms = {}
    for c, (uw, _) in CONTROLS.items():
        neg = SIGNED.get(c)
        for un, w in uw.items():
            for bn, q in UNITS[un].items():
                v = _logvec(q) * w
                for k in range(3):
                    if abs(v[k]) > 1e-6:
                        terms.setdefault(bn, {}).setdefault(k, []).append((c, v[k], "pos"))
        if neg:
            # negative side of a signed control uses the opposite unit
            w = 0.8 if c == "look_x" else 0.7
            for un in neg:
                for bn, q in UNITS[un].items():
                    v = _logvec(q) * w
                    for k in range(3):
                        if abs(v[k]) > 1e-6:
                            terms.setdefault(bn, {}).setdefault(k, []).append((c, v[k], "neg"))
    return terms


def shape_objects(rig):
    return [o for o in bpy.data.objects if o.type == 'MESH' and o.parent == rig and o.data.shape_keys]


def _add_vars(drv, rig, names):
    for n in names:
        v = drv.variables.new(); v.name = n; v.type = 'SINGLE_PROP'
        v.targets[0].id_type = 'OBJECT'; v.targets[0].id = rig; v.targets[0].data_path = f'["fc_{n}"]'


def install(rig):
    for c in CONTROLS:
        signed = c in SIGNED
        rig[f"fc_{c}"] = 0.0
        ui = rig.id_properties_ui(f"fc_{c}")
        ui.update(min=-1.0 if signed else 0.0, max=1.0, soft_min=-1.0 if signed else 0.0, soft_max=1.0,
                  description=f"face control {c}")
    # bones
    for bn, axes in _bone_terms().items():
        pb = rig.pose.bones.get(bn)
        if pb is None:
            continue
        pb.rotation_mode = 'QUATERNION'
        pb.rotation_quaternion = (1, 0, 0, 0)
        for k in range(3):
            pb.driver_remove("rotation_quaternion", k + 1)
            tl = axes.get(k)
            if not tl:
                continue
            fc = pb.driver_add("rotation_quaternion", k + 1)
            d = fc.driver; d.type = 'SCRIPTED'
            names = sorted({c for c, _, _ in tl})
            _add_vars(d, rig, names)
            parts = []
            for c, coef, side in tl:
                if c in SIGNED:
                    parts.append(f"{coef:.6f}*max({c},0)" if side == "pos" else f"{coef:.6f}*max(-{c},0)")
                else:
                    parts.append(f"{coef:.6f}*{c}")
            d.expression = " + ".join(parts)
    # shape keys
    sk_terms = {}
    for c, (_, aw) in CONTROLS.items():
        for k, w in aw.items():
            sk_terms.setdefault(k, []).append((c, w))
    for o in shape_objects(rig):
        kbs = o.data.shape_keys.key_blocks
        for kname in set(sk_terms) | {"mouthClose"}:
            kb = kbs.get(kname)
            if kb is None:
                continue
            kb.driver_remove("value")
            fc = kb.driver_add("value"); d = fc.driver; d.type = 'SCRIPTED'
            tl = sk_terms.get(kname, [])
            names = sorted({c for c, _ in tl} | (set(OPENERS) if kname == "mouthClose" else set()))
            _add_vars(d, rig, names)
            expr = " + ".join(f"{w:.4f}*{c}" for c, w in tl) or "0"
            if kname == "mouthClose":
                op = " + ".join(f"{w}*{c}" for c, w in OPENERS.items())
                expr = f"{expr} + max(0, {REST_CLOSE} - {REST_CLOSE}*({op}))"
            d.expression = f"min(1, {expr})"
            kb.slider_max = 1.0
    rig["face_ctl"] = 1
    bpy.context.view_layer.update()


def values(*items):
    """values('smile') / values(('shock', 0.5), 'blink') / values({'smile': .3}) -> dict control->value"""
    out = {}
    for it in items:
        if isinstance(it, str):
            it = (it, 1.0)
        if isinstance(it, tuple):
            name, w = it
            for c, v in PRESETS[name].items():
                out[c] = out.get(c, 0.0) + v * w
        else:
            for c, v in it.items():
                out[c] = out.get(c, 0.0) + v
    return out


def pose(rig, *items, **kw):
    v = values(*items, kw)
    for c in CONTROLS:
        lo = -1.0 if c in SIGNED else 0.0
        rig[f"fc_{c}"] = max(lo, min(1.0, v.get(c, 0.0)))
    rig.update_tag()
    bpy.context.view_layer.update()


def key(rig, frame, *items, **kw):
    pose(rig, *items, **kw)
    for c in CONTROLS:
        rig.keyframe_insert(f'["fc_{c}"]', frame=frame, group="face")


def key_track(rig, track, fps=30, start_frame=1):
    """track = [(seconds, preset-or-dict), ...]; keys are Bezier with auto-clamped handles = eased in/out"""
    for t, it in track:
        key(rig, start_frame + round(t * fps), it)


def blink(rig, frame, extra=None):
    """4-frame blink (close 2 frames, open 2 frames) on top of `extra` (the held expression)"""
    base = values(extra) if extra else {}
    for f, w in ((frame, 0.0), (frame + 2, 1.0), (frame + 4, 0.0)):
        v = dict(base); v["blink_L"] = max(v.get("blink_L", 0), w); v["blink_R"] = max(v.get("blink_R", 0), w)
        key(rig, f, v)


def face_bones(rig=None):
    out = []
    for u in UNITS.values():
        out += [b for b in u if b not in out]
    return out
