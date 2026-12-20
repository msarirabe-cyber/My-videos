"""rare_traits_long - copy one arm's mocap onto the other arm as its mirror image (so both hands do the same thing at
once, like writing with both hands). Mirror plane: the vertical plane x = plane_x in world space (the figure faces +Y
or -Y). Works on rigs whose left and right bones are mirror images of each other (Mixamo-style names)."""
import bpy
from mathutils import Matrix

CHAIN = ['Shoulder', 'Arm', 'ForeArm', 'Hand'] + [f'Hand{f}{i}' for f in ('Thumb', 'Index', 'Middle', 'Ring', 'Pinky')
                                                for i in range(1, 5)]


def _bone(arm, side, part):
    for b in arm.pose.bones:
        n = b.name.split(':')[-1]
        if n == side + part: return b
    return None


def mirror_arm(arm, src='Right', dst='Left', f0=1, f1=100, plane_x=0.0):
    sc = bpy.context.scene
    S = Matrix.Translation((plane_x, 0, 0)) @ Matrix.Scale(-1, 4, (1, 0, 0)) @ Matrix.Translation((-plane_x, 0, 0))
    pairs = [(_bone(arm, src, p), _bone(arm, dst, p)) for p in CHAIN]
    pairs = [(s, d) for s, d in pairs if s and d]
    inv = arm.matrix_world.inverted()
    for f in range(f0, f1 + 1):
        sc.frame_set(f); bpy.context.view_layer.update()
        want = [S @ (arm.matrix_world @ s.matrix) @ S for s, _ in pairs]     # src world matrices, mirrored
        for (s, d), Wm in zip(pairs, want):
            d.matrix = inv @ Wm
            bpy.context.view_layer.update()
            d.keyframe_insert('rotation_quaternion' if d.rotation_mode == 'QUATERNION' else 'rotation_euler', frame=f)
            if not d.bone.use_connect: d.keyframe_insert('location', frame=f)
    print('MIRROR', src, '->', dst, len(pairs), 'bones', f0, f1, flush=True)
