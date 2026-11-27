"""Stills checkpoint renders -> museum_short/stills/*.png
~/bvenv/bin/python stills.py [samples]"""
import bpy, os, sys, math
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import chars, mocap, gallery, fool_face
OUT = os.path.join(HERE, '..', 'stills'); os.makedirs(OUT, exist_ok=True)
SPP = int(sys.argv[-1]) if sys.argv[-1].isdigit() else 48
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, '..', 'build', 'museum.blend'))
sc = bpy.context.scene
sc.cycles.samples = SPP; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 1080, 1920; sc.render.resolution_percentage = 50
G = bpy.data.objects['Guard']; M = bpy.data.objects['Manager']; V1 = bpy.data.objects['Visitor1']; V2 = bpy.data.objects['Visitor2']
C = gallery.CENTER
# idle poses (real CMU idle), all standing in rotunda A for the stills
seq = mocap.Sequence(); seq.add('idle_standing', start=0.5, end=1.5)
mocap.apply(G, seq, at=(C.x, C.y - 0.6), heading=0)
for a, xy, hd in ((M, (C.x - 1.3, C.y + 0.6), 0), (V1, (C.x + 1.2, C.y + 0.9), 0), (V2, (C.x + 2.2, C.y + 0.3), 0)):
    s2 = mocap.Sequence(); s2.add('idle_standing', start=0.5, end=1.5); mocap.apply(a, s2, at=xy, heading=hd)
sc.frame_set(10)
cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); sc.collection.objects.link(cam); sc.camera = cam


def shoot(name, loc, tgt, lens):
    cam.data.lens = lens; cam.location = loc
    cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(OUT, name); bpy.ops.render.render(write_still=True)


def head():
    return G.matrix_world @ G.pose.bones['Head'].head


gx, gy = C.x, C.y - 0.6
fool_face.set_expr(G, 'neutral')
shoot('01_guard_front', (gx, gy - 3.0, 1.0), (gx, gy, 0.92), 32)
shoot('02_guard_back_34', (gx + 1.9, gy + 2.0, 1.2), (gx, gy, 0.95), 32)
h = head()
shoot('03_guard_face_cap', h + Vector((0.12, -0.55, 0.06)), h + Vector((0, 0, 0.06)), 50)
sp = G.matrix_world @ G.pose.bones['Spine1'].head
shoot('04_uniform_badge_pocket_pen_radio', sp + Vector((0.18, -0.75, 0.05)), sp + Vector((0.03, 0, 0.02)), 50)
for e in ('proud', 'yawn', 'think', 'grin', 'sad', 'blink'):
    fool_face.set_expr(G, e); h = head()
    shoot(f'05_face_{e}', h + Vector((0.05, -0.55, 0.06)), h + Vector((0, -0.03, 0.06)), 55)
fool_face.set_expr(G, 'neutral')
# manager + visitors
for a in (M, V1, V2): a.hide_render = False
shoot('06_manager_visitors', (C.x + 0.2, C.y - 3.4, 1.1), (C.x + 0.4, C.y + 0.4, 0.95), 26)
# hide people for set shots
def people(show):
    for o in bpy.data.objects:
        if o.type == 'MESH' and any(m.type == 'ARMATURE' for m in o.modifiers) or (o.parent and o.parent.type == 'ARMATURE' and o.type == 'MESH') or o.name in ('Pen', 'PenButton', 'PenClip'):
            o.hide_render = not show
people(False)
shoot('07_gallery_wide', (C.x - 1.5, C.y - 3.4, 1.55), (C.x + 0.3, C.y + 3.0, 1.4), 18)
pc = bpy.data.objects['Canvas'].location
for o in bpy.data.objects:
    if o.name.startswith('InkDot'): o.hide_render = True
shoot('08_painting_blank', pc + Vector((0, -2.6, 0)), pc, 40)
for k in (1, 2):
    for d in ('L', 'R'):
        bpy.data.objects[f'InkDot_{k}_{d}'].hide_render = False
shoot('09_painting_eyes_drawn', pc + Vector((0, -2.6, 0)), pc, 40)
ck = bpy.data.objects['Clock']
n = (C - ck.location); n.z = 0; n.normalize()
shoot('10_clock', ck.location + n * 0.9, ck.location, 50)
print('STILLS DONE')
# ---- pen grip close-up (writing grip solved by grip.solve3; data/grip.json)
import json, posing, grip
people(True)
for o in bpy.data.objects:
    if o.name.startswith('InkDot'): o.hide_render = False
G.animation_data.action = None
fool_face.set_expr(G, 'think')
posing.aim(G, 'upper_arm.R', (-0.15, -0.45, -0.88)); posing.aim(G, 'forearm.R', (0.25, -0.9, 0.35)); posing.aim(G, 'hand.R', (0.3, -0.85, 0.1))
gd = json.load(open(os.path.join(HERE, '..', 'data', 'grip.json')))
grip.pose_fingers(G, {k: tuple(v) for k, v in gd['curls'].items()})
pen = bpy.data.objects['Pen']; pen.constraints.clear(); pen.parent = None
from mathutils import Matrix
bpy.context.view_layer.update()
pen.matrix_world = (G.matrix_world @ G.pose.bones['hand.R'].matrix) @ Matrix(gd['rel'])
bpy.context.view_layer.update()
hc = (G.matrix_world @ G.pose.bones['hand.R'].head + pen.matrix_world.to_translation()) / 2
n, f, s = grip._palm(G)
shoot('11_pen_grip_thumbside', hc + s * 0.30 + Vector((0, 0, 0.05)), hc, 50)
shoot('12_pen_grip_front', hc + Vector((0.05, -0.32, 0.08)), hc, 50)
print('GRIP STILLS DONE')
