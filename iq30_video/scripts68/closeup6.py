"""Grip / contact close-ups (UPDATES: every grip, 3 angles) from the built scene. usage: closeup6.py <armature> <frame> <out_prefix>"""
import sys
sys.path.insert(0, '/home/user/My-videos/iq30_video/scripts68')
import bpy, math
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
bpy.ops.wm.open_mainfile(filepath='/home/user/My-videos/iq30_video/scripts68/_src/scene6.blend')
from common import camera, look_at
sc = bpy.context.scene
a = bpy.data.objects[argv[0]]
f = int(argv[1])
sc.frame_set(f)
for m in sc.timeline_markers:
    m.camera = None
sc.timeline_markers.clear()
hand = a.matrix_world @ a.pose.bones['mixamorig:LeftHand'].head
chest = a.matrix_world @ a.pose.bones['mixamorig:Spine2'].head
tgt = (hand + chest) / 2
sc.render.engine = 'CYCLES'
sc.cycles.samples = 12
sc.render.resolution_x, sc.render.resolution_y = 640, 360
for k, (dx, dy, dz) in enumerate(((-1.0, -0.3, 0.2), (0.0, -1.0, 0.1), (0.7, -0.7, 0.5))):
    cam = camera(tuple(tgt + Vector((dx, dy, dz)) * 0.9), tuple(tgt), lens=40, name='CU%d' % k)
    sc.camera = cam
    sc.render.filepath = '%s_%d.png' % (argv[2], k)
    bpy.ops.render.render(write_still=True)
print('CU_DONE')
