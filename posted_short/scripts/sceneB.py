"""SHOTS 4-8 (front door -> living room -> phone) global frames 139-379"""
from common import *
from mathutils import Quaternion
import props as P
args = sys.argv[sys.argv.index('--') + 1:]
quality = args[0]; frames = [int(x) for x in args[1].split(',')] if len(args) > 1 and args[1] else None
FA, FB = 139, 379
scn, cam = setup((720, 1280)); sun(3.5)
# ---------------- exterior: house + street, door open
e, new, door, hinge, db = house((0, 0, 0))
hinge.rotation_euler[2] = math.radians(80)
street((0, 16.5, 0))
ph('island_tree_02', loc=(9, 6, 0.13)); ph('shrub_01', loc=(-3.5, 6.2, 0.13))
mn, mx = db; dc = Vector(((mn[0] + mx[0]) / 2, mx[1], 0))
pz = ground_z(dc.x, dc.y + 0.8, z_from=1.5, ignore=('front_door',))
idiot = dress(character('idiot'))
r1 = animate(idiot, [('walk', 0.3, 2.3)], (dc.x + 0.05, dc.y + 1.75), 0, pz, start_frame=FA)
# hide the idiot outside once he is inside the dark doorway (he reappears in the living room copy)
# ---------------- living room (somewhere else; the dark doorway hides the change)
LX, LY = 40.0, 0.0
living_room((LX, LY, 0))
from sets import plane as _pl
_pl('lr_ceiling', (LX + 0.4, LY - 2.5, 3.0), (8.4, 5.6), rot=(math.pi, 0, 0), mat=pbr('lr_ceil', (0.92, 0.92, 0.9), 0.9))
for k, (x, y) in enumerate([(LX + 0.5, LY - 1.5), (LX + 2.5, LY - 3.5), (LX - 1.5, LY - 3.0)]):
    point(f'lr_light{k}', (x, y, 2.7), 260, (1, 0.9, 0.78), 0.3)
area('lr_fill', (LX + 0.4, LY - 3.8, 2.2), (LX + 0.4, LY - 1.0, 1.4), 120, 2.0)
me2 = dress(character('idiot'))
for o in me2['meshes']: o.name = 'in_' + o.name
P0 = 178
r2 = animate(me2, [('cheer', 0.85, 2.0), ('idle', 0.5, 1.2, 0.4), ('point', 1.3, 6.4, 0.4)], (LX + 0.4, LY - 1.2), 0, 0.0, start_frame=P0)
print('B floor lift', mocap.fix_floor(me2['arm'], r2))
# headphones on his head
hp_ = P.headphones('worn_headphones')
scn.frame_set(P0)
hb = bone_world(me2, 'Head')
hair = [o for o in me2['meshes'] if 'Hair' in o.data.materials[0].name]
hpnt = mesh_pts(hair)
hm = bone_world(me2, 'Head'); up = (hm.to_3x3() @ Vector((0, 1, 0))).normalized()
# phone in the right hand, screen towards his face (offset found at a frame with the arm out)
ph_root, ph_screen = P.phone('selfie_phone', GEN + '/pov_still.png')
FARM = 265
scn.frame_set(FARM)
hand = bone_world(me2, 'RightHand'); hand = Matrix.LocRotScale(hand.translation, hand.to_quaternion(), Vector((1, 1, 1))); head = bone_world(me2, 'Head').translation + Vector((0, 0, 0.1))
pal = hand @ Vector((0, 0.08, 0.0))
look_dir = (head - pal); look_dir.z *= 0.3; look_dir.normalize()
rot = look_dir.to_track_quat('-Y', 'Z').to_matrix().to_4x4()   # phone screen (-Y) faces the face, upright
# held from above: the top edge of the phone sits in the hand, screen towards his face
elb = bone_world(me2, 'RightForeArm').translation
armdir = (hand.translation - elb); armdir.z = 0; armdir.normalize()
ph_root.matrix_world = Matrix.Translation(hand.translation + armdir * 0.06 + Vector((0, 0, -0.072))) @ rot
bpy.context.view_layer.update(); attach(ph_root, me2, 'RightHand')
# headphones fitted to the head (cups over the ears, band on top of the hair)
hm = bone_world(me2, 'Head'); R3 = hm.to_3x3().normalized()
bx, by, bz = R3.col[0], R3.col[1], R3.col[2]
top = max((hpnt - np.array(hm.translation)) @ np.array(by))
ear = hm.translation + by * (top - 0.15) + bz * 0.0
basis = Matrix((bx, -bz, by)).transposed().to_4x4()
hp_.matrix_world = Matrix.Translation(ear) @ basis @ Matrix.Diagonal((1.4, 1.4, 1.4, 1))
bpy.context.view_layer.update(); attach(hp_, me2, 'Head')
# a stolen snack in his left hand
snack = P.snack_bag('pose_snack', 1, w=0.15, h=0.22)
scn.frame_set(FARM); lhm = bone_world(me2, 'LeftHand'); lhm = Matrix.LocRotScale(lhm.translation, lhm.to_quaternion(), Vector((1, 1, 1)))
snack.matrix_world = lhm @ Matrix.Translation((0.0, 0.1, 0.04)) @ Matrix.Rotation(math.radians(90), 4, 'X') @ Matrix.Translation((0, 0, -0.11))
bpy.context.view_layer.update(); attach(snack, me2, 'LeftHand')
# second screen face for the "post" page (switched on at shot 8)
post_scr = ph_screen.copy(); post_scr.data = ph_screen.data.copy(); scn.collection.objects.link(post_scr)
pm = bpy.data.materials.new('post_screen'); pm.use_nodes = True; nt = pm.node_tree; bs = nt.nodes['Principled BSDF']
ti = nt.nodes.new('ShaderNodeTexImage'); ti.image = bpy.data.images.load(GEN + '/phone_post.png', check_existing=True)
bs.inputs['Base Color'].default_value = (0, 0, 0, 1); nt.links.new(ti.outputs['Color'], bs.inputs['Emission Color']); bs.inputs['Emission Strength'].default_value = 1.0
post_scr.data.materials.clear(); post_scr.data.materials.append(pm)
post_scr.parent = ph_screen.parent; post_scr.matrix_parent_inverse = ph_screen.matrix_parent_inverse.copy()
post_scr.location = ph_screen.location; post_scr.location.y -= 0.0003
SW = 318
for o, vis in ((post_scr, False), (ph_screen, True)):
    o.hide_render = not vis; o.keyframe_insert('hide_render', frame=SW - 1)
    o.hide_render = vis; o.keyframe_insert('hide_render', frame=SW)
# the posted clip flying up out of the screen
card = bpy.data.objects.new('clip_card', bpy.data.meshes.new('card'))
card.data.from_pydata([(-0.035, 0, -0.03), (0.035, 0, -0.03), (0.035, 0, 0.03), (-0.035, 0, 0.03)], [], [(0, 1, 2, 3)])
card.data.uv_layers.new(); uv = card.data.uv_layers[0].data
for i, c in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]): uv[i].uv = c
cm = bpy.data.materials.new('card'); cm.use_nodes = True; nt = cm.node_tree; bs = nt.nodes['Principled BSDF']
ti = nt.nodes.new('ShaderNodeTexImage'); ti.image = bpy.data.images.load(GEN + '/pov_still.png', check_existing=True)
nt.links.new(ti.outputs['Color'], bs.inputs['Emission Color']); bs.inputs['Emission Strength'].default_value = 1.0; bs.inputs['Base Color'].default_value = (0, 0, 0, 1)
card.data.materials.append(cm); scn.collection.objects.link(card)
TAP, FLY0, FLY1 = 330, 334, 362
def screen_m(f):
    scn.frame_set(f); return ph_screen.matrix_world.copy()
mats = {}
for f in range(FA, FB + 1):
    if f < FLY0: mats[f] = Matrix.Translation((0, 0, -50))
    else:
        if f == FLY0: base = screen_m(FLY0) @ Matrix.Translation((0, -0.003, 0.0)) @ Matrix.Rotation(math.radians(90), 4, 'X')
        k = CP.ease_io((f - FLY0) / (FLY1 - FLY0)) if f <= FLY1 else 1.0
        tr = base.translation + Vector((0, 0.05, 1.0)) * k * 1.0
        mats[f] = Matrix.LocRotScale(tr, base.to_quaternion(), Vector((1 + 3 * k, 1, 1 + 3 * k)))
card.rotation_mode = 'XYZ'
bake_follow(card, range(FA, FB + 1), lambda f: mats[f])
# thumb tap (finger pose on top of the mocap)
arm2 = me2['arm']
th = [b for b in arm2.pose.bones if 'RightHandThumb2' in b.name or 'RightHandThumb3' in b.name]
for b in th:
    q0 = b.rotation_quaternion.copy()
    for f, ang in ((TAP - 6, 0), (TAP - 1, 28), (TAP + 3, 0)):
        scn.frame_set(f)
        b.rotation_quaternion = b.rotation_quaternion @ Quaternion((1, 0, 0), math.radians(ang)) if ang else b.rotation_quaternion
        b.keyframe_insert('rotation_quaternion', frame=f)
# ---------------- camera
scn.frame_set(176); back = bone_world(idiot, 'Spine2').translation
FP, FW = track_face(scn, me2, 178, 340)
SP, SN = track_obj(scn, ph_screen, 230, FB)
def scr(f):   # screen centre + normal pointing at his face
    n = SN[f]
    if (FP[min(f, 340)] - SP[f]).dot(n) < 0: n = -n
    return SP[f], n
def pov(f):
    c, n = scr(f); return tuple(c + n * 0.16 + Vector((0.13, 0, 0.06))), tuple(FP[min(f, 340)] + Vector((0, 0, -0.12)))
def push(f):
    c, n = scr(f); k = CP.ease_out((f - 278) / 14.0); d = 0.5 - 0.38 * k
    return tuple(c + n * d + Vector((0, 0, 0.06)) * (1 - k)), tuple(c)
def macro(f):
    c, n = scr(f); k = (f - 320) / 15.0
    return tuple(c + n * (0.32 - 0.06 * k) + Vector((0.14, 0, 0.1))), tuple(c + Vector((0, 0, -0.01)))
right = Vector((-1, 0, 0))
F = [
 dict(f0=FA, f1=168, eye0=(dc.x + 0.65, dc.y + 4.3, pz + 1.75), tgt0=(dc.x, dc.y + 1.2, pz + 1.2), eye1=(dc.x + 0.2, dc.y + 1.9, pz + 1.45), tgt1=(dc.x, dc.y - 0.5, pz + 1.2), lens0=26, lens1=28),
 dict(f0=176, f1=177, eye0=(back.x, back.y + 0.3, back.z), tgt0=(back.x, back.y - 1, back.z), eye1=(back.x, back.y + 0.3, back.z), tgt1=(back.x, back.y - 1, back.z), lens0=28, lens1=28),
 dict(f0=178, f1=222, fn=lambda f: (tuple(FP[f] + Vector((0.22, -1.25 + 0.006 * (f - 178), -0.08))), tuple(FP[f] + Vector((0, 0, -0.1)))), lens0=45, lens1=50),
 dict(f0=232, f1=270, fn=lambda f: (tuple(FP[f] + right * (0.8 + 0.004 * (f - 232)) + Vector((0, -0.9, 0.05))), tuple((FP[f] + SP[f]) / 2)), lens0=32, lens1=30),
 dict(f0=278, f1=292, fn=push, lens0=35, lens1=35),
 dict(f0=293, f1=316, fn=pov, lens0=20, lens1=22),
 dict(f0=320, f1=335, fn=macro, lens0=40, lens1=44),
 dict(f0=342, f1=FB, fn=lambda f: (tuple(Vector(mats[f].translation) + Vector((0.0, -0.35, -0.2))), tuple(mats[f].translation)), lens0=38, lens1=38),
]
# hide the outside idiot after the doorway and the house while inside
idiot['root'].hide_render = False
for o in idiot['meshes'] + [idiot['backpack']] + list(idiot['backpack'].children_recursive):
    o.hide_render = False; o.keyframe_insert('hide_render', frame=177); o.hide_render = True; o.keyframe_insert('hide_render', frame=178)
if '--pov' in sys.argv:
    CP.apply(cam, F, FA, FB); render_setup(scn, quality); scn.frame_set(293)
    scn.render.filepath = GEN + '/pov_still.png'; bpy.ops.render.render(write_still=True); sys.exit(0)
if frames == [999]:
    for f in (240, 280, 300):
        scn.frame_set(f)
        print(f, 'hand', bone_world(me2, 'RightHand').translation, 'phone', ph_root.matrix_world.translation, 'scr', ph_screen.matrix_world.translation, 'face', FP[f], 'cam', cam.matrix_world.translation)
    sys.exit(0)
run(scn, cam, F, FA, FB, quality, 'B', frames)
