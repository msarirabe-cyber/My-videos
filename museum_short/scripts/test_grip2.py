import bpy, os, sys, math, json
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import chars, mocap, grip
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, '..', 'build', 'museum.blend'))
sc = bpy.context.scene
G = bpy.data.objects['Guard']; body = bpy.data.objects['MH_Man']
seq = mocap.Sequence(); seq.add('idle_standing', start=0.5, end=1.5); mocap.apply(G, seq, at=(12.37, -0.55), heading=0)
sc.frame_set(10); G.animation_data.action = None
curls = json.loads(sys.argv[-1]) if sys.argv[-1].startswith('{') else {k:(0,0,0) for k in grip.WRITE}
grip.pose_fingers(G, curls)
for o in bpy.data.objects:
    if o.name.startswith('Pen'): o.hide_render = True
cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); sc.collection.objects.link(cam); sc.camera = cam
bpy.context.view_layer.update()
W = lambda n: G.matrix_world @ G.pose.bones[n].head
c = (W('RightHand') + G.matrix_world @ G.pose.bones['RightHandMiddle3'].tail) / 2
n, f, s = grip._palm(G)
print('AXES n', n, 'f', f, 's', s)
sc.render.resolution_x, sc.render.resolution_y = 400, 400; sc.cycles.samples = 12
for k, dv in (('palm', n), ('front', Vector((0,-1,0))), ('thumb', s)):
    cam.location = c + dv * 0.32; cam.data.lens = 50
    cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(HERE, '..', 'build', f'h_{k}.png'); bpy.ops.render.render(write_still=True)
