"""Test A character: MPFB man, CMU idle mocap, face = default-rig face bones (jaw, eyes) + ARKit face shape keys."""
import bpy, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mpfb_mocap
BLEND = '/home/user/My-videos/assets/characters/makehuman_man/makehuman_man.blend'
NAME = 'A - MakeHuman man'

# expression = (shape keys, jaw open deg, eye look-down deg)
EXPR = {
    'neutral': ({}, 0, 0),
    'shocked': ({'eyeWideLeft': 1, 'eyeWideRight': 1, 'browInnerUp': 1, 'browOuterUpLeft': 1, 'browOuterUpRight': 1,
                 'mouthFunnel': 0.3, 'mouthStretchLeft': 0.25, 'mouthStretchRight': 0.25, 'mouthLowerDownLeft': 0.3,
                 'mouthLowerDownRight': 0.3, 'mouthUpperUpLeft': 0.2, 'mouthUpperUpRight': 0.2}, 16, -2),
    'laughing': ({'mouthSmileLeft': 1, 'mouthSmileRight': 1, 'cheekSquintLeft': 0.3, 'cheekSquintRight': 0.3,
                  'eyeSquintLeft': 0.3, 'eyeSquintRight': 0.3, 'eyeBlinkLeft': 0.35, 'eyeBlinkRight': 0.35,
                  'mouthUpperUpLeft': 0.45, 'mouthUpperUpRight': 0.45, 'mouthDimpleLeft': 0.4, 'mouthDimpleRight': 0.4,
                  'mouthLowerDownLeft': 0.5, 'mouthLowerDownRight': 0.5, 'browInnerUp': 0.25}, 11, 0),
    'sad': ({'browInnerUp': 1.0, 'browDownLeft': 0.25, 'browDownRight': 0.25, 'mouthFrownLeft': 1, 'mouthFrownRight': 1,
             'mouthShrugLower': 0.6, 'mouthPressLeft': 0.35, 'mouthPressRight': 0.35, 'eyeSquintLeft': 0.1,
             'eyeSquintRight': 0.1, 'eyeBlinkLeft': 0.3, 'eyeBlinkRight': 0.3, 'mouthRollLower': 0.15}, 0, 9),
    'blink': ({'eyeBlinkLeft': 1, 'eyeBlinkRight': 1}, 0, 0),
}
CLIP = ('idle_standing', 0.3, 3.8)

def load():
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    global rig, body
    rig = bpy.data.objects['Human.rig']; body = bpy.data.objects['Human']
    return rig

def apply_mocap(clip=None, start=None, end=None, heading=0, frame0=1):
    mocap = mpfb_mocap.patch(); c = CLIP
    seq = mocap.Sequence(fps=30); seq.add(clip or c[0], start=start or c[1], end=end or c[2])
    res = mocap.apply(rig, seq, start_frame=frame0, at=(0, 0), heading=heading)
    return mocap, res

def head_bone(): return rig.pose.bones['head']
def eye_pos():
    a = rig.matrix_world @ rig.pose.bones['eye.L'].head; b = rig.matrix_world @ rig.pose.bones['eye.R'].head
    return (a + b) / 2
def face_frame():
    from mathutils import Vector
    m = rig.matrix_world
    side = ((m @ rig.pose.bones['eye.L'].head) - (m @ rig.pose.bones['eye.R'].head)).normalized()
    hb = rig.pose.bones['head']
    up = ((m @ hb.tail) - (m @ hb.head)).normalized()
    f = up.cross(side).normalized()                # forward = up x left
    if f.y > 0 and abs(f.y) > 0.3: f = -f
    up = side.cross(f).normalized() * -1
    return eye_pos(), f, up, side

def key_mix(frame, mix):
    kb = body.data.shape_keys.key_blocks
    allk = sorted(set(k for e in EXPR.values() for k in e[0]))
    tot = {k: 0.0 for k in allk}; jaw = 0; look = 0
    for name, w in mix.items():
        keys, j, l = EXPR[name]
        for k, v in keys.items(): tot[k] += v * w
        jaw += j * w; look += l * w
    for k in allk:
        kb[k].value = min(1.0, tot[k]); kb[k].keyframe_insert('value', frame=frame)
    jb = rig.pose.bones['jaw']; jb.rotation_mode = 'XYZ'
    jb.rotation_euler = (math.radians(jaw), 0, 0); jb.keyframe_insert('rotation_euler', frame=frame)
    for s in ('L', 'R'):
        e = rig.pose.bones['eye.' + s]; e.rotation_mode = 'XYZ'
        e.rotation_euler = (math.radians(-look), 0, 0); e.keyframe_insert('rotation_euler', frame=frame)

def key_expr(name, frame, w=1.0):
    key_mix(frame, {name: w})
