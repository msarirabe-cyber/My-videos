import bpy, os, sys, math, json
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import chars, mocap, grip
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, '..', 'build', 'museum.blend'))
sc = bpy.context.scene
G = bpy.data.objects['Guard']; body = bpy.data.objects['Fool.body']
seq = mocap.Sequence(); seq.add('idle_standing', start=0.5, end=1.5); mocap.apply(G, seq, at=(12.37, -0.55), heading=0)
sc.frame_set(10); G.animation_data.action = None
import posing
posing.aim(G, 'upper_arm.R', (-0.15, -0.45, -0.88)); posing.aim(G, 'forearm.R', (0.25, -0.9, 0.35)); posing.aim(G, 'hand.R', (0.3, -0.85, 0.1))
pen = bpy.data.objects['Pen']; pen.constraints.clear(); pen.parent = None
curls, Mw, rel, rep = grip.solve3(G, body)
print('CURLS', curls, rep)
pen.matrix_world = Mw
json.dump({'curls': curls, 'rel': [list(r) for r in rel], 'rep': {k: float(v) for k, v in rep.items()}}, open(os.path.join(HERE, '..', 'build', 'grip.json'), 'w'))
cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); sc.collection.objects.link(cam); sc.camera = cam
bpy.context.view_layer.update()
c = (G.matrix_world @ G.pose.bones['hand.R'].head + Mw.to_translation()) / 2
n, f, s = grip._palm(G)
sc.render.resolution_x, sc.render.resolution_y = 400, 400; sc.cycles.samples = 16
for k, dv in (('palm', n), ('front', Vector((0, -1, 0))), ('thumb', s), ('back', -s)):
    cam.location = c + dv * 0.32; cam.data.lens = 50
    cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(HERE, '..', 'build', f'g_{k}.png'); bpy.ops.render.render(write_still=True)
