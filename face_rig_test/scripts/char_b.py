"""Test B character: Cool Man + Rigify face bones (cool_man_face_rig.blend). Expressions = bone poses."""
import bpy, math, os, sys
from mathutils import Vector, Quaternion, Matrix
sys.path.insert(0, '/home/user/My-videos/mocap')
import mocap
BLEND = '/home/user/My-videos/assets/characters/cool_man/cool_man_face_rig.blend'
NAME = 'B - Cool Man + Rigify face'
mm = 0.001
def LR(d):
    """mirror an L-side dict {bone: (dx,dy,dz)} to R (x flipped)"""
    out = {}
    for k, v in d.items():
        out[k] = v
        if '.L' in k: out[k.replace('.L', '.R')] = (-v[0], v[1], v[2])
    return out
BROW_ALL = ['brow.B.L', 'brow.B.L.001', 'brow.B.L.002', 'brow.B.L.003', 'brow.T.L.001', 'brow.T.L.002']
BROW_IN = ['brow.B.L.002', 'brow.B.L.003', 'brow.T.L.002']
BROW_OUT = ['brow.B.L', 'brow.B.L.001', 'brow.T.L.001', 'brow.T.L']
LID_T = ['lid.T.L.001', 'lid.T.L.002', 'lid.T.L.003']
LID_B = ['lid.B.L.001', 'lid.B.L.002', 'lid.B.L.003']
CORNER = ['lip.T.L.001', 'lip.B.L.001', 'cheek.B.L', 'chin.L']
def g(bones, v): return {b: v for b in bones}
# expression = (bone translations in head space [m], jaw open deg, eye look-down deg, (upper lid, lower lid) rotation deg; + = down)
EXPR = {
    'neutral': ({}, 0, 0, (0, 0)),
    'shocked': (LR({**g(BROW_ALL, (0, 1.5 * mm, 5.5 * mm)),
                    **g(['forehead.L', 'forehead.L.001', 'forehead.L.002'], (0, 0, 3.5 * mm)),
                    **g(CORNER, (-1.5 * mm, 0, -1 * mm))}), 19, -2, (-9, 5)),
    'laughing': (LR({**g(CORNER, (6 * mm, 2 * mm, 13 * mm)), 'cheek.B.L.001': (1.5 * mm, 0, 5 * mm),
                     'cheek.T.L.001': (0, -1 * mm, 4 * mm), 'cheek.T.L': (0, 0, 2.5 * mm),
                     'lip.T.L': (0, 0, 2 * mm), 'nose.L.001': (0, 0, 1.2 * mm),
                     **g(BROW_ALL, (0, 0, 1.5 * mm))}), 7, 0, (10, -9)),
    'sad': (LR({**g(BROW_IN, (-1.5 * mm, 0, 8 * mm)), **g(BROW_OUT, (0, 0, -2.5 * mm)),
                **g(CORNER, (-0.5 * mm, 0, -8 * mm)), 'lip.B.L': (0, -1 * mm, 1.5 * mm)}), 0, 10, (9, 0)),
    'blink': ({}, 0, 0, (30, -5)),
}
CLIP = ('idle_standing', 0.3, 3.8)

def load():
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    global rig
    rig = bpy.data.objects['CoolMan.rig']
    return rig

def apply_mocap(clip=None, start=None, end=None, heading=0, frame0=1):
    c = CLIP
    seq = mocap.Sequence(fps=30); seq.add(clip or c[0], start=start or c[1], end=end or c[2])
    res = mocap.apply(rig, seq, start_frame=frame0, at=(0, 0), heading=heading)
    return mocap, res

def head_bone(): return [b for b in rig.pose.bones if 'Head_' in b.name and 'Top' not in b.name][0]
def eye_pos():
    return (rig.matrix_world @ rig.pose.bones['eye.L'].head + rig.matrix_world @ rig.pose.bones['eye.R'].head) / 2
def face_frame():
    """eye centre, forward, up (world) from the eye bones"""
    m = rig.matrix_world
    f = sum(((m @ rig.pose.bones[n].tail) - (m @ rig.pose.bones[n].head) for n in ('eye.L', 'eye.R')), Vector()).normalized()
    side = ((m @ rig.pose.bones['eye.L'].head) - (m @ rig.pose.bones['eye.R'].head)).normalized()
    return eye_pos(), f, side.cross(f).normalized() * -1, side

ALLB = None
def key_mix(frame, mix):
    """key a blend of expressions, mix = {name: weight}"""
    global ALLB
    if ALLB is None:
        ALLB = sorted(set(k for e in EXPR.values() for k in e[0]))
    tot = {n: Vector() for n in ALLB}; jaw = 0; look = 0; lidT = 0; lidB = 0
    for name, w in mix.items():
        moves, j, l, (lt, lb) = EXPR[name]
        for n, d in moves.items(): tot[n] += Vector(d) * w
        jaw += j * w; look += l * w; lidT += lt * w; lidB += lb * w
    sc = rig.matrix_world.to_scale()[0]
    for n in ALLB:
        pb = rig.pose.bones[n]
        R = pb.bone.matrix_local.to_3x3()
        pb.location = R.inverted() @ (tot[n] / sc)
        pb.keyframe_insert('location', frame=frame)
    for n, ang in (('jaw', jaw), ('eye.L', -look), ('eye.R', -look), ('lid_pivot.T.L', lidT + 0.6 * look), ('lid_pivot.T.R', lidT + 0.6 * look),
                   ('lid_pivot.B.L', lidB + 0.3 * look), ('lid_pivot.B.R', lidB + 0.3 * look)):
        pb = rig.pose.bones[n]; pb.rotation_mode = 'QUATERNION'
        R = pb.bone.matrix_local.to_3x3()
        qa = Quaternion(Vector((1, 0, 0)), math.radians(ang))
        pb.rotation_quaternion = (R.inverted() @ qa.to_matrix() @ R).to_quaternion()
        pb.keyframe_insert('rotation_quaternion', frame=frame)

def key_expr(name, frame, w=1.0):
    key_mix(frame, {name: w})
