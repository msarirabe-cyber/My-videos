"""PSX rigged hand (assets/characters/psx/psx_rigged_hand, CC BY 4.0, Alexander Snitko) posed as a THUMBS-UP and
mirrored to a right hand. Fingers curl into the palm (within CLAUDE.md 10.2), the thumb is straight and points
along the fist. attach_thumbs_up(r1, frames, heading_left) puts it on R1's right wrist (his own mitten hand is
shrunk away inside it)."""
import bpy, os, math
from mathutils import Quaternion, Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..', '..', 'assets/characters/psx/psx_rigged_hand')
BLEND = os.path.join(ROOT, 'source/Sketchfab_2022_11_22_02_02_08.blend')
CURL = {'f_index': (88, 100, 65), 'f_middle': (90, 100, 65), 'f_ring': (92, 100, 65), 'f_pinky': (94, 100, 65)}
# rest frame of the (left) model: hand axis +Z, palm normal +Y, thumb side -X

def _rot_world(arm, pb, axis_w, ang):
    bpy.context.view_layer.update()
    M = (arm.matrix_world @ pb.matrix).to_3x3().normalized()
    a = (M.inverted() @ axis_w).normalized()
    pb.rotation_quaternion = pb.rotation_quaternion @ Quaternion(a, ang); bpy.context.view_layer.update()

def make_thumb_hand():
    with bpy.data.libraries.load(BLEND) as (src, dst):
        dst.objects = [n for n in src.objects if n in ('Hand', 'Cube')]
    arm = me = None
    for o in dst.objects:
        bpy.context.scene.collection.objects.link(o)
        if o.type == 'ARMATURE': arm = o
        else: me = o
    arm.animation_data_clear(); arm.matrix_world = Matrix.Identity(4)
    for img in bpy.data.images:
        if img.filepath.replace('\\', '/').endswith('Hand.png'):
            img.filepath = os.path.join(ROOT, 'textures/Hand.png'); img.reload()
    for pb in arm.pose.bones:
        pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = Quaternion()
        base = pb.name.split('.')[0]
        if base in CURL:
            pb.rotation_quaternion = Quaternion((1, 0, 0), math.radians(CURL[base][int(pb.name.split('.')[1]) - 1]))
    bpy.context.view_layer.update()
    # thumb: straight, along the fist (slightly out to the side, in front of the curled index)
    t1 = arm.pose.bones['thumb.01.L']
    cur = ((arm.matrix_world @ t1.tail) - (arm.matrix_world @ t1.head)).normalized()
    want = Vector((-1.0, 0.1, 0.3)).normalized()     # thumb straight out from the fist (perpendicular to the hand)
    _rot_world(arm, t1, cur.cross(want).normalized(), cur.angle(want))
    for n in ('thumb.02.L', 'thumb.03.L'): arm.pose.bones[n].rotation_quaternion = Quaternion()
    bpy.context.view_layer.update()
    wrist_local = arm.data.bones['hand.L'].head_local.copy()
    return arm, me, wrist_local

def attach_thumbs_up(r1, frames, wrist_fn, forearm_fn, inward_fn, size):
    """size: world length wrist -> middle fingertip of the open hand (model rest ~1.85 units)"""
    arm, me, wl = make_thumb_hand()
    s = size / 1.85
    arm.rotation_mode = 'QUATERNION'
    for f in frames:
        bpy.context.scene.frame_set(f)
        A = forearm_fn(f).normalized()
        Pn = inward_fn(f); Pn = (Pn - A * Pn.dot(A)).normalized()
        T = Pn.cross(A).normalized()
        R = Matrix((T, Pn, A)).transposed()            # columns: where local +X(mirrored thumb side), +Y, +Z go
        S = Matrix.Diagonal((-s, s, s))
        loc = wrist_fn(f) - R @ (S @ wl)
        arm.location = loc; arm.rotation_quaternion = R.to_quaternion(); arm.scale = (-s, s, s)
        arm.keyframe_insert('location', frame=f); arm.keyframe_insert('rotation_quaternion', frame=f); arm.keyframe_insert('scale', frame=f)
    return arm, me
