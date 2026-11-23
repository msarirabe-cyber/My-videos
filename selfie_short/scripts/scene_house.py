"""HOUSE scene: shot 10 (arrest at the door, 18.0-19.35 s) and shots 11-12 (back seat, car drives off, 19.35-26 s).
saves blend/house.blend"""
import sys; sys.path.insert(0, '/home/user/My-videos/selfie_short/scripts')
from sets import *
from timeline import *

reset(); render_setup(540, 960, 16)
sky(1.0, sun=4.5, sun_rot=(math.radians(45), 0, math.radians(120)))
s = bpy.context.scene; s.frame_start = fr(17.8); s.frame_end = N_FRAMES + 1
GZ = -0.49
# ---------------- set (same as the stills)
H = house(); hr = group(H, 'House', (0, 0, -0.04))
gm = pbr_mat('grass', PH + 'aerial_grass_rock', scale=0.25); recolor(gm, (0.16, 0.3, 0.07), 0.5, 1.3)
ground_plane('lawn', 1, gm, (0, 0, GZ), sx=120, sy=120)
ground_plane('road', 1, pbr_mat('asph', PH + 'asphalt_02', scale=0.25), (16.5, -10, GZ + 0.01), sx=8, sy=120)
ground_plane('sidewalk', 1, pbr_mat('conc', PH + 'concrete_floor_02', scale=0.5), (11.6, -10, GZ + 0.02), sx=1.8, sy=120)
ground_plane('path', 1, pbr_mat('conc2', PH + 'concrete_floor_02', scale=0.5), (8.3, 0.8, GZ + 0.015), sx=5.0, sy=1.3)
for p in ((9.5, -6.5), (8.5, 8.0), (9.0, -24.0), (21.5, -14.0)): polyhaven('island_tree_01', (p[0], p[1], GZ), 30, 1.0)
for y in (-3.5, -1.8, 3.2, 4.6): polyhaven('shrub_01', (5.3, y, GZ), 90, 0.9)
polyhaven('street_lamp_01', (12.7, -6.0, GZ), 90)
nb = import_usd(A + 'buildings/suburban_shabby_house/Suburban_shabby_house.usdz'); group(nb, 'Neighbor', (0, -17, GZ), 0)
nb2 = import_usd(A + 'buildings/suburban_shabby_house/Suburban_shabby_house.usdz'); group(nb2, 'Neighbor2', (0, -32, GZ), 0)

# ---------------- police car on the road, front towards -Y; wheels pivot on their own centres
objs = import_usd(A + 'vehicles/police_car_modern/Police_car.usdz')
replace_image('body_baseColor', TX + 'car_body_notext.jpg')
wheels = [o for o in objs if o.name.startswith('CrownVic_Wheel_') or o.name.startswith('CrownVic_WheelBrake')]
for w in wheels:
    bpy.ops.object.select_all(action='DESELECT'); w.select_set(True); bpy.context.view_layer.objects.active = w
    bpy.ops.object.origin_set(type='ORIGIN_GEOMETRY', center='BOUNDS')
CS = 0.95                                            # car scale: rear bench = sitting-clip seat height, head clears the roof
K = CS / 0.81                                        # car-local measurements were taken at scale 0.81
CAR0 = np.array([14.75, -1.0, GZ])
car = group(objs, 'PoliceCar', tuple(CAR0), 0, CS)
# slightly tinted glass (the rear side window stays see-through close up)
for o in objs:
    if o.name.startswith('windows_glass'):
        for sl in o.material_slots:
            m = sl.material; b = m.node_tree.nodes.get('Principled BSDF')
            if b:
                b.inputs['Base Color'].default_value = (0.05, 0.06, 0.07, 1)
                b.inputs['Roughness'].default_value = 0.05
                b.inputs['Alpha'].default_value = 0.3
# drive off: 21.6 s -> end, accelerating 2.2 m/s^2 towards -Y
t0 = 21.6; a_ = 2.2
for f in range(fr(17.8), N_FRAMES + 2):
    t = (f - 1) / FPS; dist = 0.5 * a_ * max(0.0, t - t0) ** 2
    car.location = Vector((CAR0[0], CAR0[1] - dist, CAR0[2])); car.keyframe_insert('location', frame=f)
    for w in wheels:
        w.rotation_euler = (dist / (0.32 * K), 0, 0) if 'Wheel_' in w.name else (0, 0, 0)
        w.keyframe_insert('rotation_euler', frame=f)
for o in [car] + wheels:
    for fc in o.animation_data.action.fcurves:
        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'

# ---------------- characters on the porch (porch floor = 0)
F0 = fr(17.8)
d = donald(name='DonaldPorch')
officerB = officer_b(name='OfficerB')
officerA = officer_a(name='OfficerA')
def peak(clip, side, t_from=0.0):
    q = mocap.Sequence(30); q.add(clip)
    r = mocap.apply(officerA['arm'], q, start_frame=1, at=(20, 20), heading=0)
    P = mocap.target_fk(r.T, r.M, r.hips)
    fw = -(P[:, r.T.map[side + 'Hand'], 1] - P[:, r.T.map['Hips'], 1])
    i0 = int(t_from * 30)
    return (i0 + int(np.argmax(fw[i0:]))) / 30.0
T_CLICK = 18.45
pk_hs = peak('handshake', 'Right')
pk_po = peak('pass_object', 'Left')
print('peaks: handshake', pk_hs, 'pass_object', pk_po)
# Donald: standing with the phone (look_at_device), right hand held out (handshake) at the click
low = mocap.Sequence(30); low.add('look_at_device', start=2.6, end=7.5)
lead = T_CLICK - 17.8 - pk_hs          # seconds of look_at_device before the handshake clip starts
hs0 = max(0.0, -lead)
# simpler + exact: pad the right-arm clip with the look_at_device hold before the handshake
upR = mocap.Sequence(30)
if lead > 0.3:
    upR.add('look_at_device', start=2.6, end=2.6 + lead - 0.3)
    upR.add('handshake', start=0.0, end=2.0, blend=0.3)
else:
    upR.add('handshake', start=hs0, end=2.0)
upR.add('idle_still', start=1.0, end=6.0, blend=0.5)
def mapply_layered(ch, lowq, upq, at, heading, right):
    r = math.radians(-heading)
    at2 = (at[0] * math.cos(r) - at[1] * math.sin(r), at[0] * math.sin(r) + at[1] * math.cos(r))
    return layered(ch, lowq, upq, at=at2, heading=heading, start_frame=F0, right_seq=right)
lowI = mocap.Sequence(30); lowI.add('idle_still', start=0.5, end=8.0)
res_d = mapply_layered(d, lowI, low, (3.35, 0.8), 90, upR)
# Officer B: idle, then reaches with the cuffs in his left hand (pass_object), idle
qb = mocap.Sequence(30)
lead_b = T_CLICK - 17.8 - pk_po
qb.add('pass_object', start=max(0.0, -lead_b), end=pk_po + 2.5)
qb.add('idle_still', start=1.0, end=8.0, blend=0.5)
res_b = mapply(officerB['arm'], qb, at=(4.05, 0.78), heading=-90, start_frame=F0)
qa = mocap.Sequence(30); qa.add('idle_still', start=0.5, end=9.5)
res_a = mapply(officerA['arm'], qa, at=(4.55, 1.95), heading=-120, start_frame=F0)
for ch, r in ((officerA, res_a), (officerB, res_b), (d, res_d)):
    print('fix_floor', ch['name'], mocap.fix_floor(ch['arm'], r))
key_face(d, F0, smile=1.0)
key_face(d, fr(18.7), smile=1.0); key_face(d, fr(19.1), smile=0.6)
# phone in Donald's left hand (same fit as at home)
ph, scr = phone('Phone', GEN + 'phone_chat.png')
grip(d, res_d, 'Left', (F0, N_FRAMES), kind='phone', ease=1, amount=0.8, thumb_swing=-20)
fit_phone_in_left_hand(d, ph, range(F0, fr(19.8)), fr(18.0))

# ---------------- handcuffs: ring 0 closes round Donald's right wrist at the click
cu = handcuffs('Cuffs')
for c in cu.children: c.location.x += 0.07          # pivot = centre of ring 0
grip(officerB, res_b, 'Left', (F0, fr(18.7)), kind='fist', ease=4, amount=0.7)
def bone_M(ch, name, f):
    s.frame_set(f); arm = ch['arm']; pb = [p for p in arm.pose.bones if p.name.startswith('mixamorig:' + name + '_')][0]
    return arm.matrix_world @ pb.matrix, pb
FC = fr(T_CLICK)
Mh, pbh = bone_M(d, 'RightHand', FC); Mf, _ = bone_M(d, 'RightForeArm', FC)
wrist = np.array(Mh.translation); fore = np.array(Mf.translation)
axis = wrist - fore; axis /= np.linalg.norm(axis)
Mo, _ = bone_M(officerB, 'LeftHand', FC); oh = np.array(Mo.translation)
cdir = oh - wrist; cdir -= axis * (cdir @ axis); cdir /= np.linalg.norm(cdir)
zc = np.cross(cdir, axis)
R = Matrix(np.stack([cdir, axis, zc], 1).tolist())
D = Matrix.LocRotScale(Vector(wrist - axis * 0.015), R.to_quaternion(), Vector((1, 1, 1)))
O1 = Mo.inverted() @ D; O2 = Mh.inverted() @ D
cu.rotation_mode = 'QUATERNION'
for f in range(F0, fr(19.8)):
    if f < FC:
        M, _ = bone_M(officerB, 'LeftHand', f); cu.matrix_world = M @ O1
    else:
        M, _ = bone_M(d, 'RightHand', f); cu.matrix_world = M @ O2
    cu.keyframe_insert('location', frame=f); cu.keyframe_insert('rotation_quaternion', frame=f)

# ---------------- Donald in the back seat (rear right), parented to the car, head turned to the window
d2 = donald(name='DonaldCar')
seat = CAR0 + np.array([-0.80 * K, 0.92 * K, 0.0])          # rear-right seat, car local -> world (car not moved yet)
lowc = mocap.Sequence(30)
for i in range(4): lowc.add('sit_down_get_up', start=1.35, end=2.35, speed=0.3, blend=0.6)
r0 = mocap.apply(d2['arm'], lowc, start_frame=F0, at=(0, 0), heading=0)
h0, top = seat_of(d2, r0)
res_c = mocap.apply(d2['arm'], lowc, start_frame=F0, at=(seat[0] - h0[0], seat[1] - h0[1]), heading=0)
floor_car = GZ + 0.26 * K
d2['root'].location.z += floor_car + 0.01
head_turn(d2, res_c, -58, fr(19.6), None, ramp=15)
key_face(d2, F0, smile=0.0); key_face(d2, fr(20.2), smile=1.2)
mocap.nod(d2['arm'], res_c, fr(20.6), count=1, deg=8)
s.frame_set(F0); bpy.context.view_layer.update()
mw = d2['root'].matrix_world.copy(); d2['root'].parent = car; d2['root'].matrix_parent_inverse = car.matrix_world.inverted()
d2['root'].matrix_world = mw

# ---------------- rim lights for the porch
area_light('rimP', (2.0, 0.6, 2.4), (3.6, 0.8, 1.1), 180, 1.2, (1, 0.95, 0.85))
area_light('rimC', (14.6, 1.2, 1.6), tuple(seat + [0, 0, 1.1]), 60, 0.6, (1, 0.95, 0.88))
cl = area_light('carFill', tuple(seat + [0.35, -0.55, 1.35]), tuple(seat + [0, 0, 1.05]), 25, 0.25, (1, 0.97, 0.92)); cl.parent = car; cl.matrix_parent_inverse = car.matrix_world.inverted()
s['CAR0'] = list(CAR0); s['seat'] = list(seat)
for nm, ch in (('DonaldPorch', d), ('OfficerB', officerB), ('OfficerA', officerA), ('DonaldCar', d2)):
    s['ch_' + nm] = [o.name for o in ch['meshes']] + [ch['root'].name]
s['cuffs'] = [cu.name] + [c.name for c in cu.children]
s['phone'] = [ph.name] + [c.name for c in ph.children]
for ch, r in ((d, res_d), (officerB, res_b), (officerA, res_a)):
    print('check', ch['name']); mocap.check(ch['arm'], r, obstacles=[], every=10)
print('check DonaldCar'); mocap.check(d2['arm'], res_c, obstacles=[], every=10)

s.frame_set(F0)
bpy.ops.wm.save_as_mainfile(filepath=SS + 'blend/house.blend')
print('saved house.blend')
