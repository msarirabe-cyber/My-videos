import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nylib import *
sc = new_scene(1, 200); arm, ms = load_shark('SHARK', 6.0)
for an in ('Shark Bite', 'AttackJumpNotMoving', 'Shark_JumpUp', 'Shark_Fall.001', 'Shark Swim'):
    arm.animation_data.action = bpy.data.actions['Shark Rig|' + an]; a0, a1 = map(int, arm.animation_data.action.frame_range)
    out = []
    for f in range(a0, a1 + 1, 4):
        sc.frame_set(f); bpy.context.view_layer.update()
        lj = arm.pose.bones['Lower Jaw']; uj = arm.pose.bones['Upper Jaw']
        v1 = (arm.matrix_world @ lj.tail - arm.matrix_world @ lj.head).normalized(); v2 = (arm.matrix_world @ uj.tail - arm.matrix_world @ uj.head).normalized()
        mc = arm.matrix_world @ arm.pose.bones['Main Control'].head; hd = arm.matrix_world @ arm.pose.bones['Head'].head
        out.append('%d:%d(%.1f,%.1f,%.1f)' % (f, round(math.degrees(v1.angle(v2))), hd.x, hd.y, hd.z))
    print(an, ' '.join(out))
