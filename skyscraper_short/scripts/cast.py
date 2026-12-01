"""skyscraper_short character: the Teen boy (assets/characters/teen_boy, CC BY 4.0, theskipper)
aged up to an adult man (~1.78 m): smaller head relative to the body, wider chest and shoulders,
longer neck; plain t-shirt, jeans, sneakers. Keeps the model's ARKit face shape keys.

    root, arm, meshes = cast.make_man()
    cast.face(meshes, cast.FACES['strain'])            # set an expression (shape-key values)
    cast.key_face(meshes, cast.FACES['smile'], frame)  # key it
Reuses walmart_short/scripts/chars.py helpers.
"""
import os, sys
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
sys.path.insert(0, os.path.join(REPO, 'walmart_short', 'scripts'))
sys.path.insert(0, os.path.join(REPO, 'mocap'))
import chars  # noqa: E402

HEIGHT = 1.78
SHIRT = (0.09, 0.13, 0.19)     # plain slate-blue t-shirt (linear)
JEANS = (0.035, 0.06, 0.13)
SKIN = (0.52, 0.32, 0.22)
HAIR = (0.06, 0.035, 0.02)

# adult proportions on the teen rig (pose-bone scales; mocap never keys scale)
HEAD_SCALE = 0.92          # adult head ~1/7.5 of the height instead of the teen's ~1/7
CHEST_WIDTH = 1.07         # Spine2 widened; shoulders/neck don't inherit the scale (no stretching)
NECK_LEN = 1.0

# expressions from PLAN.txt FACE / EMOTION TIMELINE (ARKit shape keys on the teen's head, lashes, teeth)
def _lr(name, v):
    return {name + 'Left': v, name + 'Right': v}


FACES = {
    'neutral': {},
    # 0.00-0.40 gripping the ledge: terrified strain (eyes wide, inner brows up, teeth gritted, nostrils)
    'terror_strain': {**_lr('eyeWide', 1.0), 'browInnerUp': 1.0, **_lr('mouthStretch', 0.9),
                      **_lr('mouthPress', 0.5), **_lr('noseSneer', 0.35), **_lr('mouthUpperUp', 0.45),
                      **_lr('mouthLowerDown', 0.35)},
    # 0.40-1.88 falling: pure terror scream
    'scream': {**_lr('eyeWide', 1.0), 'browInnerUp': 1.0, **_lr('browOuterUp', 1.0), 'jawOpen': 0.8,
               'mouthFunnel': 0.25, **_lr('mouthStretch', 0.3), **_lr('mouthUpperUp', 0.3)},
    # 1.88-2.60 button gag: goofy bliss
    'bliss': {**_lr('mouthSmile', 1.0), **_lr('eyeBlink', 0.5), **_lr('cheekSquint', 0.6), 'jawOpen': 0.1,
              **_lr('mouthUpperUp', 0.3), **_lr('mouthLowerDown', 0.3)},
    # 2.60-2.90 falling off: shock, small O
    'shock_o': {**_lr('eyeWide', 1.0), 'browInnerUp': 0.8, **_lr('browOuterUp', 0.8), 'jawOpen': 0.3,
                'mouthFunnel': 0.7},
    # 2.90-4.54 dead: eyes closed, relaxed, mouth closed
    'dead': {**_lr('eyeBlink', 1.0)},
    # 4.54-6.10 proud: big confident smile with teeth, cheeks up (chin up = head bone)
    'proud': {**_lr('mouthSmile', 1.0), **_lr('cheekSquint', 0.7), **_lr('mouthUpperUp', 0.5),
              **_lr('mouthLowerDown', 0.45), **_lr('eyeSquint', 0.25)},
    # 6.10-7.64 cool / smug: one brow up, one-sided half smile, slight squint
    'smug': {'browOuterUpLeft': 1.0, 'browDownRight': 0.4, 'mouthSmileLeft': 1.0, 'mouthSmileRight': 0.15,
             **_lr('eyeSquint', 0.4), 'cheekSquintLeft': 0.5},
    # 7.64-8.80 excited: small eager smile
    'excited': {**_lr('mouthSmile', 0.7), 'browInnerUp': 0.4, **_lr('browOuterUp', 0.4), **_lr('eyeWide', 0.3)},
    # 8.80-10.00 focused: lips pressed, brows slightly down
    'focused': {**_lr('mouthPress', 0.8), **_lr('browDown', 0.5), **_lr('eyeSquint', 0.25)},
    # 10.00-11.82 effort on the way up: teeth gritted, brows down, squint
    'effort': {**_lr('browDown', 1.0), **_lr('eyeSquint', 0.8), **_lr('mouthStretch', 0.9),
               **_lr('mouthUpperUp', 0.6), **_lr('mouthLowerDown', 0.45), **_lr('noseSneer', 0.6)},
    # ... and the quick smug smile toward the phone at the top of each pull
    'smug_quick': {'mouthSmileLeft': 1.0, 'mouthSmileRight': 0.35, 'browOuterUpLeft': 0.6, **_lr('eyeSquint', 0.3)},
    # 11.82-13.08 3rd pull-up: struggling, cheeks puffed, eyes squeezed, brows pinched
    'struggle': {'cheekPuff': 0.45, **_lr('eyeBlink', 0.75), **_lr('eyeSquint', 0.8), **_lr('browDown', 0.8),
                 'browInnerUp': 0.7, **_lr('mouthPress', 0.6), **_lr('noseSneer', 0.5)},
    # end of shot 6: worried
    'worried': {'browInnerUp': 1.0, **_lr('eyeWide', 0.5), **_lr('mouthFrown', 0.6), **_lr('mouthStretch', 0.3)},
    # 13.08-14.04 fingers slipping: panic
    'panic': {**_lr('eyeWide', 1.0), 'browInnerUp': 1.0, **_lr('browOuterUp', 0.8), 'jawOpen': 0.4,
              **_lr('mouthStretch', 0.5)},
    'blink': {**_lr('eyeBlink', 1.0)},
}
# PLAN timeline (seconds -> expression); key_timeline() eases each change over 0.2 s
TIMELINE = [(0.00, 'terror_strain'), (0.40, 'scream'), (1.88, 'bliss'), (2.60, 'shock_o'), (2.90, 'dead'),
            (4.54, 'proud'), (6.10, 'smug'), (7.64, 'excited'), (8.80, 'focused'), (10.00, 'effort'),
            (11.82, 'struggle'), (13.08, 'panic'), (13.40, 'terror_strain'), (13.80, 'scream')]
FACE_KEYS = sorted({k for f in FACES.values() for k in f})


def _scale_bones(arm):
    import bpy
    b = lambda c: chars._bone(arm, c)
    arm.data.bones[b('Head')].inherit_scale = 'NONE'          # neck stretch must not grow the head
    for c in ('LeftShoulder', 'RightShoulder', 'Neck'):        # wider chest without stretching arms/neck
        arm.data.bones[b(c)].inherit_scale = 'NONE'
    arm.pose.bones[b('Head')].scale = (HEAD_SCALE,) * 3
    arm.pose.bones[b('Neck')].scale = (1.0, NECK_LEN, 1.0)
    arm.pose.bones[b('Spine2')].scale = (CHEST_WIDTH, 1.0, 1.0 + (CHEST_WIDTH - 1) * 0.6)
    bpy.context.view_layer.update()


def make_man(height=HEIGHT):
    import bpy
    from mathutils import Matrix
    root, arm, meshes, new = chars._import(chars.TEEN)
    root.name = 'Man'
    chars._relink_textures(meshes, os.path.join(REPO, 'assets/characters/teen_boy/textures'))
    for o in meshes:
        mn = o.data.materials[0].name.split('.')[0] if o.data.materials else ''
        m = o.data.materials[0].copy(); o.data.materials[0] = m
        if mn == 'outfit_top':          # plain tee: the original print must not show
            o.data.materials[0] = chars._fabric('PlainTee', SHIRT, 0.85)
        elif mn == 'outfit_bottom':
            chars._tint_textured(m, JEANS, rough=0.8)
        elif mn == 'haircut':
            chars._tint_textured(m, HAIR, rough=0.5)
        elif mn in ('AvatarBody', 'AvatarHead'):
            chars._tint_textured(m, SKIN, rough=0.5)
    chars._normalize(root, arm, meshes, height)
    root, arm, meshes = chars._finish(root, arm, meshes)
    _scale_bones(arm)
    # re-fit the height after the proportion change (feet stay on z=0)
    p = chars._points(meshes)
    s = height / (p[:, 2].max() - p[:, 2].min())
    root.matrix_world = Matrix.Scale(s, 4) @ root.matrix_world
    bpy.context.view_layer.update()
    p = chars._points(meshes)
    root.location.z -= p[:, 2].min()
    bpy.context.view_layer.update()
    return root, arm, meshes


def face(meshes, expr):
    """set every face shape key used by FACES to the expression's value (others 0)"""
    for o in meshes:
        sk = o.data.shape_keys
        if not sk:
            continue
        for k in FACE_KEYS:
            if k in sk.key_blocks:
                sk.key_blocks[k].value = expr.get(k, 0.0)


def key_face(meshes, expr, frame):
    face(meshes, expr)
    for o in meshes:
        sk = o.data.shape_keys
        if not sk:
            continue
        for k in FACE_KEYS:
            if k in sk.key_blocks:
                sk.key_blocks[k].keyframe_insert('value', frame=frame)
