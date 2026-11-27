import bpy, os, sys
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import chars, mocap
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, '..', 'build', 'museum.blend'))
sc = bpy.context.scene
G = bpy.data.objects['Guard']
if sys.argv[-1] == 'idle':
    seq = mocap.Sequence(); seq.add('idle_standing', start=0.5, end=1.5); mocap.apply(G, seq, at=(12.37, -0.55), heading=0); sc.frame_set(10)
else:
    G.location = (12.37, -0.55, 0)
cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); sc.collection.objects.link(cam); sc.camera = cam
sc.render.resolution_x, sc.render.resolution_y = 500, 700; sc.cycles.samples = 16
for k, p in (('f', (12.6, -2.4, 1.1)), ('s', (11.0, -1.6, 1.1))):
    cam.location = p; cam.data.lens = 40; cam.rotation_euler = (Vector((12.37, -0.55, 1.0)) - Vector(p)).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(HERE, '..', 'build', f'mid_{k}_{sys.argv[-1]}.png'); bpy.ops.render.render(write_still=True)
