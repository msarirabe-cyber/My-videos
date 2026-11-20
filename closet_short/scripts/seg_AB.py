"""A (0-3.1 s) + B (3.1-5.7 s): fridge, camera mounting, push into the lens, CCTV view"""
import sys; sys.path.insert(0, '/home/user/My-videos/closet_short/scripts')
from common import *
from anim import F, CamPath, ease_out, ease_inout, lin, show_between, char_objs
RES = (int(os.environ.get('RX', 540)), int(os.environ.get('RY', 960)))
sc, cam = setup(RES, int(os.environ.get('SAMPLES', 16)))
H = house_day()
hc = bpy.data.collections['house']
fr = house.FRIDGE
H['food']['yogurt_1'].hide_render = True                 # one yogurt missing from the row
H['fridge']['fr_door'].rotation_euler.z = math.radians(-100)
fl = bpy.data.lights.new('fridge_glow', 'POINT'); fl.energy = 12; fl.color = (0.85, 0.93, 1.0); fl.shadow_soft_size = 0.2
flo = bpy.data.objects.new('fridge_glow', fl); hc.objects.link(flo); flo.location = (3.95, -0.22, 1.0)

cc = coll('chars')
# --- man at the fridge (F1-F2)
m1 = chars.man(cc, (3.28, -0.05, 0), 'man_fridge')
seq = mocap.Sequence(30); seq.add('look_around', start=0.2, end=2.4)
r1 = mocap.apply(m1[1], seq, start_frame=1, at=(3.28, -0.05), heading=90)
P1 = anim.joints(m1[1], r1); head1 = anim.joint(r1, P1, 'Head')
# --- man on a stool mounting the camera under the (lower) corridor ceiling (F3-F4)
STOOL = (0.90, 3.50)
stool, sn = props.ph_model('folding_wooden_stool', c=hc, loc=(*STOOL, 0), rot_z=0, name='stool')   # Poly Haven CC0
stool.scale = (1, 1, 0.82)            # 0.36 m step: his head stays clear of the low hallway ceiling
m2 = chars.man(cc, (STOOL[0], STOOL[1], 0.36), 'man_mount')
seq = mocap.Sequence(30); seq.add('write_whiteboard', start=0.6, end=4.6)
T0 = F(1.75)
r2 = mocap.apply(m2[1], seq, start_frame=T0, at=STOOL, heading=180, floor_z=0.36)   # stands ON the stool
P2 = anim.joints(m2[1], r2); rh = anim.joint(r2, P2, 'RightHand')
k = int(np.argmax(rh[:, 2])); hand = Vector(rh[k])
print('hand max at clip frame', k, 'pos', hand)
# Poly Haven security camera, hung upside-down from the ceiling (its plate is the mount):
# flipped, its lens looks along +Y -> yaw 180 to look down the corridor (-Y). Body sits 0.2 m from the
# origin towards the lens and hangs ~0.29 m below the ceiling -> put the body right at his hand.
CC = house.CORR_CEIL
seccam, scn = props.security_cam(hc, (hand.x, hand.y + 0.20, CC - 0.004), 0)
seccam.rotation_euler = (math.pi, 0, math.pi)
props.cable(hc, [(hand.x, hand.y + 0.45, CC - 0.01), (1.47, hand.y + 0.45, CC - 0.01), (1.47, hand.y + 0.45, 0.3)], 'cable_a')
show_between(char_objs(m1[0]), 1, F(1.78) - 1)
show_between(char_objs(m2[0]), F(1.78), F(4.15))
# --- the dark figure (the woman) crossing the far end, seen through the corridor in the CCTV view
wc = coll('woman')
w = chars.woman_option(wc, (2.7, 1.35, 0), 'woman_b')
seq = mocap.Sequence(30); seq.add('walk', start=0.3, end=2.2)
rw = mocap.apply(w[1], seq, start_frame=F(4.3), at=(2.7, 1.35), heading=-90)
show_between(char_objs(w[0]), F(4.25), F(5.8))

# --- camera
hf = Vector(head1[F(0.2) - 1]) + Vector((0.0, 0.0, 0.06))      # face
bpy.context.view_layer.update()
body = seccam.matrix_world @ Vector((0.0, -0.20, 0.20))        # camera body centre (local)
lensp = seccam.matrix_world @ Vector((0.0, -0.30, 0.205))      # lens front
lens_dir = (seccam.matrix_world.to_3x3() @ Vector((0, -1, 0))).normalized()
print('body', body, 'lens', lensp, lens_dir)
cp = CamPath(cam)
cp.add(0.0, 1.1, ((hf.x + 0.40, hf.y - 0.16, hf.z + 0.02), hf, 32, 4), ((2.45, -1.0, 1.78), (4.05, -0.22, 0.95), 22, -3))     # fast pull-back
cp.add(1.1, 1.78, ((2.45, -1.0, 1.78), (4.05, -0.22, 0.95), 22, -3), ((3.42, -0.48, 1.12), (4.05, -0.24, 0.9), 34, 0))        # push to the gap
A3 = (0.62, 4.32, 1.55)
# hard cut (1 of the 0-3 allowed): no clean flight path exists from the fridge into the hallway,
# so the hallway framing starts with its own fast push-in
cp.add(1.78, 2.15, ((0.5, 4.45, 1.45), tuple(body), 22, 10), (A3, tuple(body), 26, 8), ease_out)
A3b = (0.78, 4.22, 1.62)
cp.add(2.15, 3.1, (A3, tuple(body), 26, 8), (A3b, tuple(body), 28, 4), lin)                                   # creep on the hands
cp.add(3.1, 4.3, (A3b, tuple(lensp), 28, 4), (tuple(lensp + lens_dir * 0.04), tuple(lensp + lens_dir * -1.0), 55, 0), lambda x: x ** 2.2)   # push into the lens
cp.bake(1, F(4.3))
# CCTV camera = the security camera's view
cc_cam = bpy.data.objects.new('cctv', bpy.data.cameras.new('cctv')); sc.collection.objects.link(cc_cam)
cc_cam.location = lensp + lens_dir * 0.03
cc_cam.rotation_euler = (Vector((1.0, 0.8, 0.6)) - cc_cam.location).to_track_quat('-Z', 'Y').to_euler()
cc_cam.data.lens = 13; cc_cam.data.clip_start = 0.05
for o in scn: o.hide_render = False

f_end = int(os.environ.get('FEND', F(5.7)))
render_range(1, min(F(4.3), f_end), cam)
render_range(F(4.2), min(F(5.7), f_end), cc_cam, prefix='cctv')
