import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.argv = ['reeser_shots.py', 'GH', '/tmp/claude-0/-home-user-My-videos/37a8ee23-0606-5807-814a-d245a8a0bc24/scratchpad/reeser/dbg', '928', '1266', '1', '100', '100']
os.environ['ONLY'] = '99999'
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'reeser_shots.py')).read())
import bpy
from bpy_extras.object_utils import world_to_camera_view
b = info['button']; cam = info['cam']
for g in (1100, 1180):
    bpy.context.scene.frame_set(g); bpy.context.view_layer.update()
    for o in [b] + list(b.children):
        print('DBG6', g, o.name, tuple(round(x, 2) for x in o.matrix_world.translation), 'scale', tuple(round(x, 2) for x in o.matrix_world.to_scale()), 'hide', o.hide_render, 'view', tuple(round(x, 2) for x in world_to_camera_view(bpy.context.scene, cam, o.matrix_world.translation)))
