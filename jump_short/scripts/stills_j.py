"""stills checkpoint for jump_short (clean look)"""
import bpy, sys, os, math
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import j_set as J, face_rig
OUT = f'{J.VID}/outputs/stills'
J.su.clear(); sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE_NEXT'; sc.render.resolution_x = 540; sc.render.resolution_y = 960; sc.view_settings.view_transform = 'AgX'
cam = bpy.data.objects.new('CAM', bpy.data.cameras.new('CAM')); sc.collection.objects.link(cam); sc.camera = cam
def look(loc, tgt, lens):
    cam.location = loc; cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = lens
def shot(name, f):
    sc.frame_set(f); sc.render.filepath = f'{OUT}/{name}.png'; bpy.ops.render.render(write_still=True); print('STILL', name)
J.street(sc)
H = J.HERO; men = []
r, arm, ms, res = J.man(sc, H, heading=90.0, name='HERO'); K = face_rig.rig_face(ms)
import random; rng = random.Random(5)
for i in range(14):
    p = Vector((H.x - 2.2 - i * 1.9 + rng.uniform(-0.5, 0.5), H.y + rng.uniform(-5.5, 5.5), 0))
    men.append(J.man(sc, p, heading=90 + rng.uniform(-15, 15), outfit=J.OUTFITS[i % len(J.OUTFITS)], name=f'M{i}'))
print('JUMP frames', res.frames)
K['brow_down'].value = 1; K['lips_part'].value = 1; K['mouth_wide'].value = 1; K['squint'].value = 1
bpy.context.view_layer.update()
hb = res.hips; hp = arm.matrix_world @ arm.pose.bones[hb].head if isinstance(hb, str) else None
sc.frame_set(26); bpy.context.view_layer.update()
head = arm.matrix_world @ arm.pose.bones['mixamorig:Head_1'].head
look(head + Vector((0.75, -0.25, 0.02)), head + Vector((0, 0, 0.06)), 50); shot('j_face_crouch', 26)
look(H + Vector((7.0, -2.5, 1.4)), H + Vector((-10, 0, 1.2)), 24); shot('j_street_crouch', 26)
for k in K.values(): k.value = 0
K['jaw_open'].value = 0.8; K['brow_down'].value = 0.5
look(H + Vector((8.0, -3.0, 0.5)), H + Vector((-10, 0, 2.6)), 22); shot('j_street_air', 38)
os._exit(0)
