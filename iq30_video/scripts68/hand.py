"""PSX rigged hand (CC BY, Alexander Snitko) for macro shots: load, scale to a real hand, pose grips."""
import bpy, math
from mathutils import Vector, Euler
from common import PSX, set_tex

HAND_BLEND = PSX + 'psx_rigged_hand/source/Sketchfab_2022_11_22_02_02_08.blend'
HAND_TEX = PSX + 'psx_rigged_hand/textures/Hand.png'


def load_hand(name='Hand', length=0.19):
    with bpy.data.libraries.load(HAND_BLEND) as (src, dst):
        dst.objects = ['Hand', 'Cube']
    arm = next(o for o in dst.objects if o.type == 'ARMATURE')
    mesh = next(o for o in dst.objects if o.type == 'MESH')
    for o in (arm, mesh):
        bpy.context.scene.collection.objects.link(o)
    arm.name, mesh.name = name + '_arm', name + '_mesh'
    if arm.animation_data:
        arm.animation_data.action = None
    s = length / 2.44
    arm.scale = (s, s, s)
    for p in mesh.data.polygons:
        p.use_smooth = True
    set_tex(mesh, HAND_TEX)
    return arm, mesh


def curl(arm, finger, a1, a2=None, a3=None, axis=0, spread=0.0):
    a2 = a1 if a2 is None else a2
    a3 = a2 * 0.8 if a3 is None else a3
    pre = {'thumb': 'thumb', 'index': 'f_index', 'middle': 'f_middle', 'ring': 'f_ring', 'pinky': 'f_pinky'}[finger]
    for k, a in zip((1, 2, 3), (a1, a2, a3)):
        pb = arm.pose.bones['%s.0%d.L' % (pre, k)]
        pb.rotation_mode = 'XYZ'
        e = [0.0, 0.0, 0.0]
        e[axis] = math.radians(a)
        if k == 1:
            e[2] += math.radians(spread)
        pb.rotation_euler = e


def tip(arm, finger):
    pre = {'thumb': 'thumb', 'index': 'f_index', 'middle': 'f_middle', 'ring': 'f_ring', 'pinky': 'f_pinky'}[finger]
    bpy.context.view_layer.update()
    pb = arm.pose.bones['%s.03.L' % pre]
    return arm.matrix_world @ pb.tail


def pinch(arm, sign=1.0):
    """Precision pinch: index + thumb tips meet, middle/ring/pinky curled into the palm."""
    curl(arm, 'index', 20 * sign, 50 * sign, 30 * sign)
    pb = arm.pose.bones['thumb.01.L']
    pb.rotation_mode = 'XYZ'
    pb.rotation_euler = (math.radians(30), 0, math.radians(-15))
    for k in (2, 3):
        arm.pose.bones['thumb.0%d.L' % k].rotation_euler = (0, 0, 0)
    curl(arm, 'middle', 55 * sign, 70 * sign, 50 * sign)
    curl(arm, 'ring', 65 * sign, 75 * sign, 55 * sign)
    curl(arm, 'pinky', 70 * sign, 80 * sign, 60 * sign)
