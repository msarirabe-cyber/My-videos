import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.argv = ['reeser_shots.py', 'CDE', '/tmp/claude-0/-home-user-My-videos/37a8ee23-0606-5807-814a-d245a8a0bc24/scratchpad/reeser/dbg', '319', '470', '1', '100', '100']
os.environ['ONLY'] = '99999'
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'reeser_shots.py')).read())
import bpy
from mathutils import Vector
tel = bpy.data.objects['Telegram']; LL = info['S']['landlady']; arm = LL.arm
for g in (330, 360, 385, 420):
    bpy.context.scene.frame_set(g); bpy.context.view_layer.update()
    n = tel.matrix_world.to_3x3() @ Vector((0, 0, 1))
    H = arm.matrix_world @ arm.pose.bones['LeftHand'].head
    print('DBG4', g, 'env normal', tuple(round(x, 2) for x in n), 'env pos', tuple(round(x, 2) for x in tel.matrix_world.translation), 'hand', tuple(round(x, 2) for x in H))
