import bpy, os, sys, math
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import chars, mocap, grip
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, '..', 'build', 'museum.blend'))
sc = bpy.context.scene
G = bpy.data.objects['Guard']; body = bpy.data.objects['MH_Man']
for md in body.modifiers:
    if md.type == 'SUBSURF': md.levels = md.render_levels
seq = mocap.Sequence(); seq.add('idle_standing', start=0.5, end=1.5); mocap.apply(G, seq, at=(12.37, -0.55), heading=0)
sc.frame_set(10)
# take the action off so pose edits stick for the test
G.animation_data.action = None
curls = dict(grip.WRITE)
pen = bpy.data.objects['Pen']; pen.constraints.clear(); pen.parent = None
for it in range(5):
    grip.pose_fingers(G, curls)
    Mw, rel, rep = grip.fit_pen(G, body)
    if all(0 <= rep[k] <= 2.0 for k in ('thumb', 'index', 'middle')) and rep['deepest_mm'] <= 0.5: break
    curls = grip.tighten(G, body, Mw, rep, curls)
print('CURLS', curls)
pen.matrix_world = Mw
import json; json.dump({'curls': curls, 'rel': [list(r) for r in rel], 'rep': rep}, open(os.path.join(HERE, '..', 'build', 'grip.json'), 'w'))
cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); sc.collection.objects.link(cam); sc.camera = cam
h = G.matrix_world @ G.pose.bones['RightHand'].head
n, f, s = grip._palm(G)
for k, off in (('a', -n * 0.0 + Vector((0, -0.28, 0.02)) ), ('b', Vector((-0.25, -0.12, 0.02)))):
    cam.location = h + f * 0.05 + off; cam.data.lens = 60
    cam.rotation_euler = ((h + f * 0.05) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.resolution_x, sc.render.resolution_y = 540, 960; sc.cycles.samples = 24
    sc.render.filepath = os.path.join(HERE, '..', 'build', f'grip_{k}.png'); bpy.ops.render.render(write_still=True)
