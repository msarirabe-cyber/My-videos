"""D (9.6-12.7) home + fridge + empty juice, E (12.7-15.9) confused + reveal pan, F (15.9-19.3) cameras -> phone"""
import sys; sys.path.insert(0, '/home/user/My-videos/closet_short/scripts')
from common import *
from anim import F, CamPath, ease_out, ease_inout, lin, show_between, char_objs
RES = (int(os.environ.get('RX', 540)), int(os.environ.get('RY', 960)))
sc, cam = setup(RES, int(os.environ.get('SAMPLES', 16)))
H = house_day(); hc = bpy.data.collections['house']
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun)
sun.data.energy = 2.5; sun.rotation_euler = (math.radians(50), 0, math.radians(160))
# outside the front door: ground, a block wall and a neighbour's house (seen when the door opens)
oc = coll('outside')
box('out_ground', (0.7, 9.0, -0.03), (14, 8.6, 0.06), tex('lot', 'concrete_tiles', 0.5, 'world', tint=(0.55, 0.56, 0.57)), oc)
sets.block_wall('out_wall', -3, 8.0, 4.5, 8.0, oc)
sets.jp_house('out_house', 1.0, 13.0, 7.5, 6.0, 2, oc, (0.88, 0.86, 0.8), (0.36, 0.4, 0.46))
# fridge state: one yogurt missing; nearly empty juice
H['food']['yogurt_1'].hide_render = True
fd = H['fridge']['fr_door']
fl = bpy.data.lights.new('fridge_glow', 'POINT'); fl.energy = 12; fl.color = (0.85, 0.93, 1.0); fl.shadow_soft_size = 0.2
flo = bpy.data.objects.new('fridge_glow', fl); hc.objects.link(flo); flo.location = (3.95, -0.22, 1.0)
# used bowl in the sink (Poly Haven wooden_bowl_01), cabinet door left ajar (built in code)
bowl, _ = props.ph_model('wooden_bowl_01', c=hc, loc=(2.58, 0.66, 0.648), scale=0.6, name='sink_bowl')
props.ph_model('wooden_spoon', c=hc, loc=(2.62, 0.62, 0.70), rot_z=0.7, scale=0.9, name='sink_spoon')
cab_piv = bpy.data.objects.new('cab_door', None); hc.objects.link(cab_piv); cab_piv.location = (2.72, 1.815, 1.55)
cd = box('cab_door_leaf', (0.22, -0.01, 0.29), (0.44, 0.02, 0.58), tex('cab', 'japanese_cedar_planks', 2.0, 'object', tint=(0.8, 0.62, 0.42), rough=0.4), hc, bevel=0.004)
cd.parent = cab_piv; cab_piv.rotation_euler.z = math.radians(-28)
box('cab_dark', (2.94, 1.83, 1.84), (0.42, 0.01, 0.54), flat('cab_inside', (0.05, 0.04, 0.03), 0.9), hc)
# second security camera in the kitchen ceiling corner + cable down the wall
CEIL = 2.386
cam2, c2 = props.security_cam(hc, (4.18, -1.55, CEIL - 0.004), 0)
cam2.rotation_euler = (math.pi, 0, math.radians(180 + 128))
props.cable(hc, [(4.25, -1.55, CEIL - 0.01), (4.495, -1.55, CEIL - 0.01), (4.495, -1.55, 1.12), (4.495, -1.3, 1.12)], 'cable_b')
router = box('router', (4.47, -1.22, 1.12), (0.05, 0.16, 0.11), flat('router', (0.85, 0.85, 0.83), 0.4), hc, bevel=0.006)
led = box('router_led', (4.443, -1.17, 1.15), (0.004, 0.01, 0.01), flat('led', (0.1, 1, 0.2), emit=(0.1, 1, 0.2), estr=6), hc)

cc = coll('chars')
# --- D F9: he comes home through the front door
m1 = chars.man(cc, (0.68, 5.7, 0), 'man_home')
seq = mocap.Sequence(30); seq.add('walk', start=0.3, end=2.0)
r1 = mocap.apply(m1[1], seq, start_frame=F(9.6), at=(0.68, 5.7), heading=0)
P1 = anim.joints(m1[1], r1)
bc = props.briefcase(cc); anim.carry(bc, r1, P1, 'RightHand', drop=0.37)
dp = H['door']
for t, a in ((9.0, 0), (9.6, 0), (10.15, -98)):
    dp.rotation_euler.z = math.radians(a); dp.keyframe_insert('rotation_euler', frame=F(t))
show_between(char_objs(m1[0]) + [bc], F(9.5), F(11.0))
# --- D F10-F11, E F12: at the fridge: looks in, holds up the nearly empty juice, shrugs
m2 = chars.man(cc, (3.28, -0.05, 0), 'man_fridge2')
seq = mocap.Sequence(30)
seq.add('look_around', start=0.2, end=1.1)
seq.add('drink_coffee', start=0.6, end=2.2, blend=0.35)   # holds the bottle up to look at it
seq.add('shrug', start=0.2, end=2.1, blend=0.35)
r2 = mocap.apply(m2[1], seq, start_frame=F(11.0), at=(3.28, -0.05), heading=90)
P2 = anim.joints(m2[1], r2)
anim.grip(m2[1], 'Right')
jb = H['food']['juice']
held = jb.copy(); held.data = jb.data; hc.objects.link(held); held.parent = None
anim.carry(held, r2, P2, 'RightHand', drop=0.16, fwd_off=0.0, frames=(F(11.75), F(14.3)), palm=0.075)
show_between([jb], 1, F(11.75) - 1)
show_between([held], F(11.75), F(14.3))
for t, a in ((11.0, -55), (11.35, -100)):
    fd.rotation_euler.z = math.radians(a); fd.keyframe_insert('rotation_euler', frame=F(t))
show_between(char_objs(m2[0]), F(10.95), F(15.95))
# --- F F14-F16: under the kitchen camera with his flip phone
m3 = chars.man(cc, (3.75, -1.25, 0), 'man_phone')
seq = mocap.Sequence(30); seq.add('drink_coffee', start=0.6, end=4.4)   # holds the phone up in front of him
r3 = mocap.apply(m3[1], seq, start_frame=F(15.9), at=(3.72, -1.2), heading=55)
P3 = anim.joints(m3[1], r3)
anim.grip(m3[1], 'Right')
ph_root, ph_lid, ph_sm, ph_ext = props.flip_phone(cc, '/home/user/work/stills/cctv.png', 'phone_f')
ph_lid.rotation_euler.x = math.radians(20)
anim.carry(ph_root, r3, P3, 'RightHand', drop=0.0, fwd_off=0.0, tilt=(math.radians(-50), 0), yaw_off=0, palm=0.07)
show_between(char_objs(m3[0]) + [ph_root] + list(ph_root.children_recursive), F(15.95), F(19.4))

# --- camera
cp = CamPath(cam)
# F9 front retreat in the hallway as he walks in
cp.add(9.6, 11.0, ((0.86, 3.75, 1.32), (0.68, 5.0, 1.25), 26, 0), ((0.98, 2.35, 1.42), (0.7, 3.7, 1.3), 24, 0), ease_inout)
# F10 over-the-shoulder push at the fridge
cp.add(11.0, 11.9, ((2.45, -0.62, 1.72), (4.0, -0.2, 0.95), 28, 0), ((2.95, -0.42, 1.62), (4.0, -0.2, 0.95), 36, 0), ease_out)
# F11 macro: his hand holding up the nearly empty juice bottle (creep)
hj = Vector(anim.joint(r2, P2, 'RightHand')[F(12.3) - F(11.0)])
fj = anim.follow(r2, P2, 'RightHand', (0, 0, 0.02))
cp.add(11.9, 12.7, (anim.rel(hj, 90, 0.22, 0.7, 0.12), fj, 34, 3), (anim.rel(hj, 90, 0.2, 0.6, 0.1), fj, 38, 0), lin)
# F12 wrap-around orbit while he shrugs
hd = Vector(anim.joint(r2, P2, 'Head')[F(13.4) - F(11.0)])
def orb(a, r=1.25, z=0.0):
    return (hd.x + r * math.cos(math.radians(a)), hd.y + r * math.sin(math.radians(a)), hd.z + z)
cp.add(12.7, 14.2, (orb(-85, 1.1, -0.05), tuple(hd - Vector((0, 0, 0.2))), 26, 0), (orb(-42, 1.05, 0.05), tuple(hd - Vector((0, 0, 0.25))), 26, 0), ease_out)
# F13 reveal pan: bowl in the sink, then the cabinet left open
cp.add(14.2, 15.0, ((2.35, -0.55, 1.95), (2.6, 0.62, 0.66), 28, 0), ((2.3, -0.3, 1.98), (2.6, 0.64, 0.66), 32, 0), ease_inout)
cp.add(15.0, 15.9, ((2.3, -0.3, 1.98), (2.6, 0.64, 0.66), 32, 0), ((2.25, -0.75, 1.65), (2.95, 1.8, 1.8), 30, 0), ease_inout)
# F14 crane up to the second camera in the ceiling corner
cp.add(15.9, 17.3, ((3.2, -0.6, 1.0), (4.0, -1.5, 1.3), 24, 0), ((3.6, -1.0, 1.8), (4.18, -1.55, 2.15), 30, -6), ease_out)
# F15 line-follow: down the cable to the router, on to the phone in his hand
php = Vector(anim.joint(r3, P3, 'RightHand')[F(18.4) - F(15.9)])
A15 = anim.rel(php, 55, -0.12, 0.32, 0.38)
cp.add(17.3, 17.85, ((4.15, -1.5, 1.98), (4.5, -1.55, 1.75), 30, -6), (A15, tuple(php), 34, 0), ease_out, via=(4.25, -1.6, 1.2))
# F16 macro: thumb on the keys, over his right shoulder (creep)
fp = anim.follow(r3, P3, 'RightHand')
cp.add(17.85, 19.3, (anim.rel(php, 55, -0.06, 0.2, 0.3), fp, 36, 0), (anim.rel(php, 55, -0.04, 0.15, 0.24), fp, 44, 0), lin)
cp.bake(F(9.6), F(19.3))
fs, fe = int(os.environ.get('FSTART', F(9.6))), int(os.environ.get('FEND', F(19.3) - 1))
render_range(max(fs, F(9.6)), min(fe, F(19.3) - 1), cam)
