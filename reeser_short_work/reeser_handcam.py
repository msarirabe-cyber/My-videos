import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.argv = ['reeser_shots.py', 'CDE', '/tmp/claude-0/-home-user-My-videos/37a8ee23-0606-5807-814a-d245a8a0bc24/scratchpad/reeser/dbg', '316', '400', '1', '100', '100']
os.environ['ONLY'] = '99999'
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'reeser_shots.py')).read())
import bpy
from mathutils import Vector
LL = info['S']['landlady']; arm = LL.arm; cam = info['cam']; cam.animation_data_clear(); cam.data.animation_data_clear() if cam.data.animation_data else None
render_setup((400, 400), 12)
for g in (319, 380):
    bpy.context.scene.frame_set(g); bpy.context.view_layer.update()
    h = arm.matrix_world @ arm.pose.bones['RightHand'].head
    for i, off in enumerate((Vector((-0.35, 0.0, 0.05)), Vector((-0.1, 0.35, 0.1)), Vector((-0.1, -0.35, 0.1)))):
        aim(cam, h + off, h - Vector((0, 0, 0.05))); cam.data.lens = 35
        bpy.context.scene.render.filepath = f'/tmp/claude-0/-home-user-My-videos/37a8ee23-0606-5807-814a-d245a8a0bc24/scratchpad/reeser/dbg/hand_{g}_{i}.jpg'; bpy.ops.render.render(write_still=True)
