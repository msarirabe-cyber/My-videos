"""lead_man - the regular-video idiot / main man (MakeHuman/MPFB2, Cool Man look-alike).

    import lead
    rig = lead.rig()                         # LeadMan.rig in the open file
    lead.set_outfit(rig, "hoodie")           # "hoodie" | "jacket" | "tee"
    lead.set_controls(rig, {"smile": 0.5})   # face controls, 0..1 (see CONTROLS)
    lead.set_expression(rig, "smile")        # preset (EXPRESSIONS), 30-60 % of the range
    lead.key_expression(rig, "shock", frame) # keys every face control on a frame (Bezier, eased)
    lead.key_blink(rig, frame)               # 4-frame blink starting at frame
    lead.relax_hands(rig)                    # natural relaxed fingers (CLAUDE 10.3)
    lead.strip_bones(rig, lead.FACE_BONES | lead.FINGER_BONES)   # after mocap.apply

Face rig = custom properties on the armature driving (1) the MakeHuman face pose units on the face bones
(eyelids, brows, lips, jaw, cheeks, eyes) and (2) the ARKit shape keys (faceunits01, CC0) on body/brows/lashes/hair.
All drivers are simple sums (no Python needed), so they work with auto-run scripts OFF."""
import os, sys, json, math
import bpy
from mathutils import Quaternion, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
FACE = os.path.join(HERE, "..", "face")
NAME = "LeadMan"

# ------------------------------------------------------------------ outfits
OUTFITS = {
    "hoodie": {"objs": ["elvs_hooded_sweat_jacket1", "jeans"], "masks": ["Delete.male_casualsuit04", "Delete.hoodie"]},
    "jacket": {"objs": ["male_casualsuit05"], "masks": ["Delete.male_casualsuit05"]},
    "tee": {"objs": ["male_casualsuit04"], "masks": ["Delete.male_casualsuit04"]},
}
ALL_OUTFIT_OBJS = {o for v in OUTFITS.values() for o in v["objs"]}
ALL_MASKS = {m for v in OUTFITS.values() for m in v["masks"]}


def rig():
    return bpy.data.objects[NAME + ".rig"]


def body():
    return bpy.data.objects[NAME]


def part(r, key):
    for o in bpy.data.objects:
        if o.parent == r and o.type == 'MESH' and o.name.endswith(key):
            return o
    return None


def set_outfit(r, name):
    """show one outfit (its meshes + the body masks that hide the skin under it)"""
    assert name in OUTFITS, name
    for key in ALL_OUTFIT_OBJS:
        o = part(r, key)
        if o is not None:
            vis = key in OUTFITS[name]["objs"]
            o.hide_render = not vis; o.hide_viewport = not vis
    for md in body().modifiers:
        if md.type == 'MASK' and md.name in ALL_MASKS:
            on = md.name in OUTFITS[name]["masks"]
            md.show_viewport = on; md.show_render = on
    r["outfit"] = name


# ------------------------------------------------------------------ face controls
# control -> (pose-unit weights, ARKit shape-key weights) at control = 1.0
# Presets use these at 30-60 % (UPDATES 2026-11-28 faces must look normal).
CONTROLS = {
    "blink_L": ({"LeftUpperLidClosed": 1.0, "LeftLowerLidUp": 0.25}, {}),
    "blink_R": ({"RightUpperLidClosed": 1.0, "RightLowerLidUp": 0.25}, {}),
    "lids_wide": ({"LeftUpperLidOpen": 0.6, "RightUpperLidOpen": 0.6}, {"eyeWideLeft": 0.5, "eyeWideRight": 0.5}),
    "brow_up_L": ({"LeftOuterBrowUp": 1.0, "LeftInnerBrowUp": 0.6}, {"browOuterUpLeft": 0.8, "browInnerUp": 0.35}),
    "brow_up_R": ({"RightOuterBrowUp": 1.0, "RightInnerBrowUp": 0.6}, {"browOuterUpRight": 0.8, "browInnerUp": 0.35}),
    "brow_inner_up": ({"LeftInnerBrowUp": 1.0, "RightInnerBrowUp": 1.0}, {"browInnerUp": 0.9}),
    "brow_down_L": ({"LeftBrowDown": 1.0}, {"browDownLeft": 0.8}),
    "brow_down_R": ({"RightBrowDown": 1.0}, {"browDownRight": 0.8}),
    "smile_L": ({"MouthLeftPullUp": 1.0, "LeftCheekUp": 0.6}, {"mouthSmileLeft": 1.0, "cheekSquintLeft": 0.3}),
    "smile_R": ({"MouthRightPullUp": 1.0, "RightCheekUp": 0.6}, {"mouthSmileRight": 1.0, "cheekSquintRight": 0.3}),
    "frown": ({"MouthLeftPullDown": 1.0, "MouthRightPullDown": 1.0}, {"mouthFrownLeft": 1.0, "mouthFrownRight": 1.0,
                                                                     "mouthShrugLower": 0.4}),
    "cheeks_up": ({"LeftCheekUp": 1.0, "RightCheekUp": 1.0, "LeftLowerLidUp": 0.4, "RightLowerLidUp": 0.4},
                  {"cheekSquintLeft": 0.4, "cheekSquintRight": 0.4}),
    "cheek_puff": ({"CheeksPump": 1.0}, {"cheekPuff": 0.8}),
    "jaw_open": ({"JawDrop": 1.0, "UpperLipUp": 0.3}, {"jawOpen": 0.5, "mouthUpperUpLeft": 0.2, "mouthUpperUpRight": 0.2}),
    "mouth_O": ({"LipsKiss": 0.85, "JawDrop": 0.12}, {"mouthFunnel": 0.8, "mouthPucker": 0.5, "jawOpen": 0.04}),
    "mouth_press": ({}, {"mouthPressLeft": 0.8, "mouthPressRight": 0.8, "mouthClose": 0.3}),
    "mouth_close": ({}, {"mouthClose": 1.0}),
    "sneer": ({"NoseWrinkler": 1.0, "UpperLipUp": 0.5}, {"noseSneerLeft": 0.8, "noseSneerRight": 0.8,
                                                         "mouthUpperUpLeft": 0.3, "mouthUpperUpRight": 0.3}),
    # visemes (talking)
    "vis_AA": ({"JawDrop": 0.8, "UpperLipUp": 0.35}, {"jawOpen": 0.4, "mouthUpperUpLeft": 0.25, "mouthUpperUpRight": 0.25}),
    "vis_EE": ({"JawDrop": 0.3, "MouthLeftPullSide": 0.6, "MouthRightPullSide": 0.6},
               {"mouthStretchLeft": 0.5, "mouthStretchRight": 0.5, "jawOpen": 0.12}),
    "vis_OO": ({"LipsKiss": 1.0, "JawDrop": 0.2}, {"mouthPucker": 0.8, "mouthFunnel": 0.3}),
    "vis_FV": ({"lowerLipBackward": 0.8, "UpperLipUp": 0.3}, {"mouthRollLower": 0.5, "mouthUpperUpLeft": 0.2,
                                                              "mouthUpperUpRight": 0.2}),
    "vis_MBP": ({}, {"mouthPressLeft": 0.6, "mouthPressRight": 0.6, "mouthClose": 0.5}),
    "vis_CH": ({"JawDrop": 0.2, "LipsKiss": 0.4}, {"mouthFunnel": 0.5, "mouthShrugUpper": 0.3, "jawOpen": 0.08}),
    # eye direction (both eyes together; 1.0 = ~25 deg sideways / ~18 deg up-down)
    "look_left": ({"LeftEyeturnLeft": 1.0, "RightEyeturnLeft": 1.0}, {}),
    "look_right": ({"LeftEyeturnRight": 1.0, "RightEyeturnRight": 1.0}, {}),
    "look_up": ({"LeftEyeUp": 1.0, "RightEyeUp": 1.0}, {}),
    "look_down": ({"LeftEyeDown": 1.0, "RightEyeDown": 1.0, "LeftUpperLidClosed": 0.25, "RightUpperLidClosed": 0.25}, {}),
}
# always-on rest correction: MakeHuman's rest mouth is slightly parted -> lips together at rest,
# released while the jaw / O / visemes open the mouth
REST_CLOSE = 0.22
OPENERS = {"jaw_open": 1.0, "mouth_O": 1.0, "vis_AA": 1.0, "vis_EE": 0.6, "vis_OO": 0.6, "vis_CH": 0.6}

# presets: control weights (subtle, human)
EXPRESSIONS = {
    "neutral": {},
    "smile": {"smile_L": 0.5, "smile_R": 0.5, "cheeks_up": 0.2},
    "big_smile": {"smile_L": 0.7, "smile_R": 0.7, "cheeks_up": 0.4, "jaw_open": 0.14, "brow_inner_up": 0.1},
    "shock": {"brow_up_L": 0.6, "brow_up_R": 0.6, "brow_inner_up": 0.4, "lids_wide": 0.5, "jaw_open": 0.4},
    "sad": {"brow_inner_up": 0.65, "frown": 0.5, "look_down": 0.25, "mouth_press": 0.2},
    "angry": {"brow_down_L": 0.6, "brow_down_R": 0.6, "mouth_press": 0.55, "sneer": 0.35, "frown": 0.3,
              "cheeks_up": 0.2},
    "disgusted": {"sneer": 0.6, "brow_down_L": 0.45, "brow_down_R": 0.45, "frown": 0.45, "cheeks_up": 0.3},
    "blink": {"blink_L": 1.0, "blink_R": 1.0},
    "talk": {"vis_AA": 0.6},
    "look_left": {"look_left": 0.8},
    "look_right": {"look_right": 0.8},
    "sneaky": {"brow_down_L": 0.35, "brow_down_R": 0.35, "mouth_press": 0.35, "blink_L": 0.12, "blink_R": 0.12},
    "proud": {"smile_L": 0.35, "smile_R": 0.35, "brow_up_L": 0.15, "brow_up_R": 0.15},
}


def load_units():
    return json.load(open(os.path.join(FACE, "face_units.json")))


def _face_bones(units):
    s = set()
    for u in units.values():
        s |= set(u)
    return s


try:
    FACE_BONES = _face_bones(load_units())
except Exception:
    FACE_BONES = set()
FINGER_BONES = {f"{s}Hand{F}{k}" for s in ("Left", "Right") for F in ("Thumb", "Index", "Middle", "Ring", "Pinky")
                for k in (1, 2, 3)}


def _shape_objs(r):
    return [o for o in bpy.data.objects if o.type == 'MESH' and o.parent == r and o.data.shape_keys
            and "glasses" not in o.name]


def _drv_sum(fc, r, terms, const=0.0):
    """driver = const + sum(coef * rig[prop]) as a simple expression"""
    d = fc.driver
    d.type = 'SCRIPTED'
    for v in list(d.variables):
        d.variables.remove(v)
    parts = [repr(round(const, 6))] if abs(const) > 1e-9 else []
    for i, (prop, coef) in enumerate(terms):
        v = d.variables.new(); v.name = f"c{i}"; v.type = 'SINGLE_PROP'
        v.targets[0].id_type = 'OBJECT'; v.targets[0].id = r
        v.targets[0].data_path = f'["{prop}"]'
        parts.append(f"{coef:.6f}*c{i}")
    d.expression = " + ".join(parts) if parts else "0.0"
    for m in list(fc.modifiers):
        fc.modifiers.remove(m)


def setup_face(r):
    """custom properties + drivers (run once at build time, needs face/face_units.json baked for this rig)"""
    units = load_units()
    for c in CONTROLS:
        r[c] = 0.0
        r.id_properties_ui(c).update(min=0.0, max=1.0, soft_min=0.0, soft_max=1.0, description="face control 0..1")
    # bones: imaginary part of each unit quaternion, weighted (w stays 1, Blender normalises)
    bone_terms = {}
    for c, (uw, _) in CONTROLS.items():
        for un, w in uw.items():
            for bn, q in units[un].items():
                q = Quaternion(q)
                if q.w < 0:
                    q = -q
                for k in range(3):
                    bone_terms.setdefault((bn, k), {}).setdefault(c, 0.0)
                    bone_terms[(bn, k)][c] += w * q[k + 1]
    for bn in _face_bones(units):
        pb = r.pose.bones[bn]
        pb.rotation_mode = 'QUATERNION'
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.driver_remove("rotation_quaternion")
        for k in range(3):
            terms = [(c, v) for c, v in bone_terms.get((bn, k), {}).items() if abs(v) > 1e-6]
            fc = pb.driver_add("rotation_quaternion", k + 1)
            _drv_sum(fc, r, terms)
        fc = pb.driver_add("rotation_quaternion", 0)
        _drv_sum(fc, r, [], 1.0)
    # shape keys
    key_terms = {}
    for c, (_, aw) in CONTROLS.items():
        for k, w in aw.items():
            key_terms.setdefault(k, {}).setdefault(c, 0.0)
            key_terms[k][c] += w
    # resting lips-together, released by mouth openers
    key_terms.setdefault("mouthClose", {})
    for o in _shape_objs(r):
        kbs = o.data.shape_keys.key_blocks
        for kb in kbs:
            if kb.name not in key_terms:
                continue
            kb.driver_remove("value")
            fc = kb.driver_add("value")
            terms = list(key_terms[kb.name].items())
            const = 0.0
            if kb.name == "mouthClose":
                const = REST_CLOSE
                terms += [(c, -REST_CLOSE * s) for c, s in OPENERS.items()]
            _drv_sum(fc, r, terms, const)
            kb.slider_min = 0.0; kb.slider_max = 1.0


def set_controls(r, vals, reset=True):
    for c in CONTROLS:
        if reset or c in vals:
            r[c] = float(max(0.0, min(1.0, vals.get(c, 0.0))))
    r.update_tag()


def set_expression(r, name, scale=1.0):
    set_controls(r, {k: v * scale for k, v in EXPRESSIONS[name].items()})


def key_controls(r, vals, frame, reset=True):
    set_controls(r, vals, reset)
    for c in CONTROLS:
        r.keyframe_insert(f'["{c}"]', frame=frame, group="face")


def key_expression(r, name, frame, scale=1.0):
    key_controls(r, {k: v * scale for k, v in EXPRESSIONS[name].items()}, frame)


def key_blink(r, frame, base=None):
    """4-frame blink (UPDATES 2026-11-28): open -> closed (frame+2) -> open (frame+4); base = other controls"""
    base = dict(base or {})
    for df, w in ((0, 0.0), (1, 0.6), (2, 1.0), (3, 0.6), (4, 0.0)):
        v = dict(base); v["blink_L"] = max(base.get("blink_L", 0), w); v["blink_R"] = max(base.get("blink_R", 0), w)
        for c in ("blink_L", "blink_R"):
            r[c] = v[c]
            r.keyframe_insert(f'["{c}"]', frame=frame + df, group="face")


# ------------------------------------------------------------------ hands / fcurve helpers
# finger curls (deg, joints 1-2-3, +X = toward the palm); "ThumbIn" = thumb 1 swung toward the index (adduction,
# local Z: + on the right hand, - on the left - measured on this rig)
RELAX = {"Index": (12, 20, 12), "Middle": (16, 24, 14), "Ring": (20, 28, 16), "Pinky": (24, 32, 18), "Thumb": (8, 10, 10),
         "ThumbIn": 15}
FIST = {"Index": (85, 100, 65), "Middle": (88, 100, 65), "Ring": (90, 100, 65), "Pinky": (92, 100, 65),
        "Thumb": (30, 30, 35), "ThumbIn": 32}
POINT = {"Index": (0, 0, 0), "Middle": (85, 100, 65), "Ring": (90, 100, 65), "Pinky": (92, 100, 65),
         "Thumb": (25, 25, 25), "ThumbIn": 28}


def strip_bones(r, bones, act=None):
    act = act or (r.animation_data and r.animation_data.action)
    if not act:
        return
    for fc in list(act.fcurves):
        if fc.data_path.startswith('pose.bones["') and fc.data_path.split('"')[1] in bones:
            act.fcurves.remove(fc)


def hand_pose(r, side, pose=RELAX, frame=None):
    sides = ("Left", "Right") if side in (None, "both") else (side,)
    for s in sides:
        for F, angs in pose.items():
            if F == "ThumbIn":
                continue
            for k, a in zip((1, 2, 3), angs):
                pb = r.pose.bones.get(f"{s}Hand{F}{k}")
                if pb is None:
                    continue
                pb.rotation_mode = 'QUATERNION'
                q = Quaternion((1, 0, 0), math.radians(a))
                if F == "Thumb" and k == 1:
                    zin = pose.get("ThumbIn", 0) * (1 if s == "Right" else -1)
                    q = Quaternion((0, 0, 1), math.radians(zin)) @ q
                pb.rotation_quaternion = q
                if frame is not None:
                    pb.keyframe_insert("rotation_quaternion", frame=frame, group="fingers")


def relax_hands(r, frame=None):
    hand_pose(r, "both", RELAX, frame)


# ------------------------------------------------------------------ joint limits (CLAUDE.md 10.2)
# local Euler limits in degrees (x, y, z ranges) for the LEFT side; the right side mirrors y and z.
# Axes measured on this rig (scripts/probe notes in README): knee/elbow/wrist/finger flexion = +X,
# hip flexion = -X, spine/neck/head flexion (chin to chest) = +X, ankle plantarflexion = +X, Y = twist along the bone.
LIMITS = {
    # spine: 5 bones share the 80 deg forward / 25 back / 30 side / 40 twist of the whole back
    "Spine": ((-10, 30), (-15, 15), (-12, 12)), "spine04": ((-8, 25), (-12, 12), (-10, 10)),
    "Spine1": ((-8, 25), (-12, 12), (-10, 10)), "spine02": ((-6, 20), (-10, 10), (-8, 8)),
    "Spine2": ((-6, 20), (-10, 10), (-8, 8)),
    # neck + head: 45 chin-down / 60 up / 45 side / 80 turn, split over 4 bones
    "Neck": ((-25, 20), (-45, 45), (-15, 15)), "neck02": ((-20, 15), (-25, 25), (-15, 15)),
    "neck03": ((-15, 15), (-25, 25), (-15, 15)), "Head": ((-30, 30), (-35, 35), (-20, 20)),
    "LeftShoulder": ((-30, 30), (-30, 30), (-30, 30)),
    "shoulder01": ((-20, 20), (-20, 20), (-20, 20)),
    "LeftArm": ((-80, 180), (-90, 90), (-100, 180)),
    "upperarm02": ((-10, 10), (-90, 90), (-10, 10)),
    # elbow: the MakeHuman rest pose is already bent 46 deg (measured upperarm02 -> lowerarm01),
    # so 0..145 deg flexion (+5 hyper-extension) = local X -51 .. +99
    # (local Z: the rest bend axis is not exactly the hinge axis -> +-30 so CMU elbows are not bent sideways by the clamp)
    "LeftForeArm": ((-51, 99), (-85, 85), (-30, 30)),
    "lowerarm02": ((-10, 10), (-85, 85), (-10, 10)),
    # wrist (rest 13 deg): 80 down (+X, toward the palm) / 70 up / 20-30 sideways
    "LeftHand": ((-70, 80), (-25, 25), (-30, 30)),
    "LeftUpLeg": ((-120, 25), (-40, 40), (-45, 25)),
    "upperleg02": ((-10, 10), (-40, 40), (-10, 10)),
    # knee (rest 3.5 deg bent): 0..140 flexion (max 4.5 deg past straight), never backward
    "LeftLeg": ((-8, 136), (-15, 15), (-8, 8)),
    "lowerleg02": ((-10, 10), (-20, 20), (-10, 10)),
    # ankle: +X = toes down 50; -X = toes up. The MakeHuman foot bone runs ankle -> ball and also takes the
    # CMU toe roll (no toe bones in the mocap), so -45 is allowed to keep planted soles flat (see README).
    "LeftFoot": ((-50, 50), (-30, 30), (-30, 30)),
    "toe1-1": ((-40, 40), (-10, 10), (-10, 10)),
}
FINGER_LIM = ((-12, 110), (-8, 8), (-15, 15))
THUMB_LIM = ((-20, 70), (-30, 30), (-40, 40))


def _limit_for(bn):
    if bn in FACE_BONES:
        return None
    side = "Left" if (bn.startswith("Left") or bn.endswith(".L")) else ("Right" if (bn.startswith("Right") or bn.endswith(".R")) else None)
    key = bn
    if bn.startswith("Right"):
        key = "Left" + bn[5:]
    if bn.endswith(".L") or bn.endswith(".R"):
        key = bn[:-2]
    if any(f in bn for f in ("Index", "Middle", "Ring", "Pinky")) and "Hand" in bn:
        lim = FINGER_LIM
    elif "Thumb" in bn:
        lim = THUMB_LIM
    elif key in LIMITS:
        lim = LIMITS[key]
    else:
        return None
    x, y, z = lim
    if side == "Right":
        y = (-y[1], -y[0]); z = (-z[1], -z[0])
    return x, y, z


def add_limits(r):
    """Limit Rotation constraints (local space) on every body/finger bone with a 10.2 entry"""
    n = 0
    for pb in r.pose.bones:
        for c in [c for c in pb.constraints if c.type == 'LIMIT_ROTATION']:
            pb.constraints.remove(c)
        lim = _limit_for(pb.name)
        if lim is None:
            continue
        c = pb.constraints.new('LIMIT_ROTATION')
        c.name = "Limit 10.2"
        c.owner_space = 'LOCAL'
        c.euler_order = 'XZY'
        c.use_limit_x = c.use_limit_y = c.use_limit_z = True
        (c.min_x, c.max_x), (c.min_y, c.max_y), (c.min_z, c.max_z) = [tuple(math.radians(v) for v in a) for a in lim]
        n += 1
    return n


def limits_table(r):
    out = {}
    for pb in r.pose.bones:
        for c in pb.constraints:
            if c.type == 'LIMIT_ROTATION':
                out[pb.name] = [round(math.degrees(v)) for v in (c.min_x, c.max_x, c.min_y, c.max_y, c.min_z, c.max_z)]
    return out
