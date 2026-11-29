"""Face rig for the MakeHuman man.

Two layers, both CC0:
  1. bones  - MakeHuman's standard face pose units (face/face-poseunits.bvh, 59 units such as
              JawDrop, LeftUpperLidClosed, LeftInnerBrowUp, MouthLeftPullUp) applied to the
              'default' rig's face bones (jaw, orbicularis = eyelids, oculi = brows,
              oris/risorius/levator = lips and mouth corners).
  2. shapes - ARKit face units (faceunits01 pack) as shape keys on the body, eyebrows and lashes.

    import face
    face.bake_units(rig)                       # once: BVH -> face/face_units.json
    face.set_expression(rig, "shocked")        # or a dict, see EXPRESSIONS
    face.key_expression(rig, "laughing", frame=40)
"""
import os, json, math, bpy
from mathutils import Matrix, Quaternion

HERE = os.path.dirname(os.path.abspath(__file__))
FACE = os.path.join(HERE, "..", "face")
BVH = os.path.join(FACE, "face-poseunits.bvh")
UNITS_JSON = os.path.join(FACE, "face_units.json")
# body bones were renamed (build_man.py REN); the BVH uses MakeHuman names
MH2RIG = {"root": "Hips", "spine05": "Spine", "spine03": "Spine1", "spine01": "Spine2", "neck01": "Neck", "head": "Head"}

# expression = (face pose unit weights, ARKit shape-key weights)
EXPRESSIONS = {
    "neutral": ({}, {}),
    "shocked": ({"LeftUpperLidOpen": 1.0, "RightUpperLidOpen": 1.0,
                 "LeftInnerBrowUp": 1.0, "RightInnerBrowUp": 1.0,
                 "LeftOuterBrowUp": 1.0, "RightOuterBrowUp": 1.0, "JawDrop": 1.0, "lowerLipDown": 0.5},
                {"eyeWideLeft": 1.0, "eyeWideRight": 1.0, "browInnerUp": 1.0,
                 "browOuterUpLeft": 0.9, "browOuterUpRight": 0.9, "jawOpen": 0.45, "mouthFunnel": 0.3,
                 "mouthStretchLeft": 0.2, "mouthStretchRight": 0.2}),
    "laughing": ({"MouthLeftPullUp": 1.0, "MouthRightPullUp": 1.0, "LeftCheekUp": 1.0, "RightCheekUp": 1.0,
                  "JawDrop": 0.75, "LeftLowerLidUp": 0.8, "RightLowerLidUp": 0.8, "UpperLipUp": 0.5,
                  "LeftInnerBrowUp": 0.3, "RightInnerBrowUp": 0.3},
                 {"mouthSmileLeft": 1.0, "mouthSmileRight": 1.0, "cheekSquintLeft": 1.0, "cheekSquintRight": 1.0,
                  "eyeSquintLeft": 0.8, "eyeSquintRight": 0.8, "jawOpen": 0.35,
                  "mouthUpperUpLeft": 0.5, "mouthUpperUpRight": 0.5, "mouthDimpleLeft": 0.4, "mouthDimpleRight": 0.4}),
    "sad": ({"LeftInnerBrowUp": 1.0, "RightInnerBrowUp": 1.0, "LeftBrowDown": 0.3, "RightBrowDown": 0.3,
             "MouthLeftPullDown": 1.0, "MouthRightPullDown": 1.0, "LeftUpperLidClosed": 0.4,
             "RightUpperLidClosed": 0.4, "lowerLipUp": 0.5},
            {"browInnerUp": 1.0, "mouthFrownLeft": 1.0, "mouthFrownRight": 1.0, "mouthShrugLower": 0.6,
             "eyeLookDownLeft": 0.3, "eyeLookDownRight": 0.3, "mouthPressLeft": 0.3, "mouthPressRight": 0.3,
             "browDownLeft": 0.0, "browDownRight": 0.0}),
}

# copcar expressions: subtle, human (UPDATES 2026-11-28: ~30-60 % of the full range, mouth opens <= ~2 cm)
EXPRESSIONS.update({
    # beat 1: sneaky - eyes narrowed a little, brows slightly down, lips pressed
    "sneaky": ({"LeftBrowDown": 0.35, "RightBrowDown": 0.35, "LeftUpperLidClosed": 0.1, "RightUpperLidClosed": 0.1},
               {"browDownLeft": 0.35, "browDownRight": 0.35, "eyeSquintLeft": 0.2, "eyeSquintRight": 0.2,
                "mouthPressLeft": 0.35, "mouthPressRight": 0.35}),
    # beat 1: disappointed - inner brows up, mouth corners down, lips pressed (small sigh)
    "disappointed": ({"LeftInnerBrowUp": 0.6, "RightInnerBrowUp": 0.6, "MouthLeftPullDown": 0.55,
                      "MouthRightPullDown": 0.55, "LeftUpperLidClosed": 0.1, "RightUpperLidClosed": 0.1},
                     {"browInnerUp": 0.6, "mouthFrownLeft": 0.55, "mouthFrownRight": 0.55, "mouthShrugLower": 0.35,
                      "mouthPressLeft": 0.25, "mouthPressRight": 0.25}),
    # beat 3: small sly grin, lips closed
    "grin": ({"MouthLeftPullUp": 0.5, "MouthRightPullUp": 0.45, "LeftCheekUp": 0.35, "RightCheekUp": 0.3},
             {"mouthSmileLeft": 0.5, "mouthSmileRight": 0.42, "cheekSquintLeft": 0.25, "cheekSquintRight": 0.2,
              "eyeSquintLeft": 0.2, "eyeSquintRight": 0.2}),
    # beat 5: shock - brows up, eyes a little wider, jaw dropped ~1.5 cm
    "shock": ({"LeftUpperLidOpen": 0.5, "RightUpperLidOpen": 0.5, "LeftInnerBrowUp": 0.7, "RightInnerBrowUp": 0.7,
               "LeftOuterBrowUp": 0.6, "RightOuterBrowUp": 0.6, "JawDrop": 0.45},
              {"eyeWideLeft": 0.5, "eyeWideRight": 0.5, "browInnerUp": 0.7, "browOuterUpLeft": 0.55,
               "browOuterUpRight": 0.55, "jawOpen": 0.22, "mouthFunnel": 0.12}),
    # beat 5: officer's warm, friendly smile (lips mostly closed)
    "warm_smile": ({"MouthLeftPullUp": 0.6, "MouthRightPullUp": 0.6, "LeftCheekUp": 0.45, "RightCheekUp": 0.45,
                    "LeftLowerLidUp": 0.25, "RightLowerLidUp": 0.25, "LeftInnerBrowUp": 0.15, "RightInnerBrowUp": 0.15},
                   {"mouthSmileLeft": 0.6, "mouthSmileRight": 0.6, "cheekSquintLeft": 0.3, "cheekSquintRight": 0.3,
                    "eyeSquintLeft": 0.25, "eyeSquintRight": 0.25, "mouthDimpleLeft": 0.2, "mouthDimpleRight": 0.2}),
    # beat 6: defeated - sad brows, mouth corners down, eyes lowered
    "defeated": ({"LeftInnerBrowUp": 0.55, "RightInnerBrowUp": 0.55, "MouthLeftPullDown": 0.5, "MouthRightPullDown": 0.5,
                  "LeftUpperLidClosed": 0.12, "RightUpperLidClosed": 0.12},
                 {"browInnerUp": 0.55, "mouthFrownLeft": 0.5, "mouthFrownRight": 0.5, "mouthShrugLower": 0.3,
                  "eyeLookDownLeft": 0.35, "eyeLookDownRight": 0.35}),
    "blink": ({"LeftUpperLidClosed": 1.0, "RightUpperLidClosed": 1.0}, {}),
})

# MakeHuman's rest mouth is slightly parted: close the lips gently in every closed-mouth expression
for _k, (_u, _a) in EXPRESSIONS.items():
    if "jawOpen" not in _a and "JawDrop" not in _u:
        _a.setdefault("mouthClose", 0.25)


def _rot(m):
    return m.to_3x3().normalized()


def bake_units(rig, forward='Y', up='Z'):
    """import the face pose-unit BVH, express every unit as local pose rotations
    (quaternions) of this rig's face bones, save to face_units.json"""
    names = json.load(open(os.path.join(FACE, "face-poseunits.json")))["framemapping"]
    before = set(bpy.data.objects)
    bpy.ops.import_anim.bvh(filepath=BVH, axis_forward=forward, axis_up=up, frame_start=1,
                            use_fps_scale=False, update_scene_duration=False, rotate_mode='NATIVE')
    B = [o for o in bpy.data.objects if o not in before][0]
    sc = bpy.context.scene
    W = []
    for f in range(len(names)):
        sc.frame_set(f + 1)
        W.append({pb.name: _rot(B.matrix_world @ pb.matrix) for pb in B.pose.bones})
    parent = {b.name: (b.parent.name if b.parent else None) for b in B.data.bones}
    face_bones = set()
    head = B.data.bones["head"]
    for b in head.children_recursive:
        face_bones.add(b.name)
    rw = _rot(rig.matrix_world)
    units = {}
    for f, un in enumerate(names):
        if f == 0:
            continue
        D = {n: W[f][n] @ W[0][n].inverted() for n in W[f]}
        out = {}
        for n in face_bones:
            rn = MH2RIG.get(n, n)
            if rn not in rig.data.bones:
                continue
            p = parent[n]
            L = D[p].inverted() @ D[n] if p else D[n]
            R = rw @ _rot(rig.data.bones[rn].matrix_local)
            q = (R.inverted() @ L @ R).to_quaternion()
            if q.angle > math.radians(0.05):
                out[rn] = [round(x, 6) for x in q]
        units[un] = out
    bpy.data.objects.remove(B)
    json.dump(units, open(UNITS_JSON, "w"), indent=0)
    return units


def load_units():
    return json.load(open(UNITS_JSON))


def _is_arkit(name):
    # ARKit face units are camelCase (eyeBlinkLeft); MakeHuman shape targets have '-' (nose-scale-depth-incr) and
    # macro targets start with '$' - those must never be touched by expressions
    return name[:1].islower() and '-' not in name and not name.startswith('$') and name != 'Basis'


def _shape_objects(rig):
    return [o for o in bpy.data.objects if o.type == 'MESH' and o.parent == rig and o.data.shape_keys]


def set_expression(rig, expr, units=None, scale=1.0):
    """expr: a name from EXPRESSIONS or (unit_weights, arkit_weights)"""
    uw, aw = EXPRESSIONS[expr] if isinstance(expr, str) else expr
    units = units or load_units()
    acc = {}
    for un, w in uw.items():
        for bn, q in units[un].items():
            qq = Quaternion().slerp(Quaternion(q), w * scale)
            acc[bn] = acc.get(bn, Quaternion()) @ qq
    face_bones = set()
    for u in units.values():
        face_bones |= set(u)
    for bn in face_bones:
        pb = rig.pose.bones[bn]
        pb.rotation_mode = 'QUATERNION'
        pb.rotation_quaternion = acc.get(bn, Quaternion())
    for o in _shape_objects(rig):
        kb = o.data.shape_keys.key_blocks
        for k in kb:
            if _is_arkit(k.name):
                k.value = aw.get(k.name, 0.0) * scale
    return acc


def key_expression(rig, expr, frame, units=None, scale=1.0):
    set_expression(rig, expr, units, scale)
    units = units or load_units()
    bones = set()
    for u in units.values():
        bones |= set(u)
    for bn in bones:
        rig.pose.bones[bn].keyframe_insert("rotation_quaternion", frame=frame, group="face")
    for o in _shape_objects(rig):
        for k in o.data.shape_keys.key_blocks:
            if _is_arkit(k.name):
                k.keyframe_insert("value", frame=frame)
