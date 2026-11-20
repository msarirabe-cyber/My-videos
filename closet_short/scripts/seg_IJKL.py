"""I (25.5-27.4) officers search, J (27.4-30.6) the tiny closet high in the wall, K (30.6-34.6) the woman, L (34.6-36.6) a year passes"""
import sys; sys.path.insert(0, '/home/user/My-videos/closet_short/scripts')
from common import *
from common import REG
from anim import F, CamPath, ease_out, ease_inout, lin, show_between, char_objs
RES = (int(os.environ.get('RX', 540)), int(os.environ.get('RY', 960)))
sc, cam = setup(RES, int(os.environ.get('SAMPLES', 16)))
# dim, cool "creepy" light: curtains drawn, light only through the paper doors
sc.world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.12
H = house_day(extra_lights=False); hc = bpy.data.collections['house']
def area(name, loc, energy, color, size=1.0, rot=(0, 0, 0)):
    ld = bpy.data.lights.new(name, 'AREA'); ld.energy = energy; ld.size = size; ld.color = color
    o = bpy.data.objects.new(name, ld); hc.objects.link(o); o.location = loc; o.rotation_euler = rot; return o
area('cool_tatami', (-0.7, 0.2, 2.3), 35, (0.62, 0.72, 1.0), 2.0)
area('cool_kitchen', (2.6, -0.3, 2.3), 18, (0.6, 0.7, 1.0), 1.5)
area('shoji_back', (0.95, 0.2, 1.2), 40, (0.75, 0.82, 1.0), 1.2, (0, math.radians(-90), 0))   # light falling through the paper
area('corr', (0.7, 3.2, 2.05), 10, (0.6, 0.7, 1.0), 0.8)
O_ = house.OSH
props_ = props.mattress_set(hc, O_['x0'] + 0.03, O_['x1'] - 0.03, O_['y0'] + 0.03, O_['y1'] - 0.03, O_['top'] + 0.03)
SH = H['shoji']          # panels 0..3 along y; odd ones on the front track
cc = coll('chars')

def officer_with_torch(variant, at, heading, seq, f0, name, floor_z=0.0, torch_hand='LeftHand'):
    o = chars.officer(cc, variant, (*at, 0), name)
    r = mocap.apply(o[1], seq, start_frame=f0, at=at, heading=heading, floor_z=floor_z)
    P = anim.joints(o[1], r)
    tr, beam = props.flashlight(cc, name + '_torch')
    beam.data.energy = 90
    anim.carry(tr, r, P, torch_hand, drop=0.0, palm=0.05, tilt=(math.radians(-12), 0))
    return o, r, P, tr

def slide_with_hand(panel, r, P, hand, f_a, f_b, axis=1):
    """panel follows the hand along the track between frames f_a..f_b (hand stays on the panel frame)"""
    h = anim.joint(r, P, hand); i0 = r.frames[0]
    base = panel.location.copy(); h0 = h[f_a - i0][axis]
    panel.keyframe_insert('location', frame=f_a - 1)
    prev = 0.0
    for f in range(f_a, f_b + 1):
        d = h[f - i0][axis] - h0
        d = max(-0.88, min(d, prev)) if d < 0 else prev      # only moves one way (opening), at most one panel width
        prev = d
        loc = base.copy(); loc[axis] += d; panel.location = loc; panel.keyframe_insert('location', frame=f)
    return prev

# ---- I: two officers walk along the paper doors, each pulls one open (towards -Y) as he passes
seq1 = mocap.Sequence(30); seq1.add('walk', start=0.3, end=2.0); seq1.add('look_around', start=0.5, end=3.5, blend=0.4)
o1, r1, P1, t1 = officer_with_torch(1, (1.02, 2.6), 0, seq1, F(25.4), 'off1')
seq2 = mocap.Sequence(30); seq2.add('walk', start=0.8, end=2.2); seq2.add('look_around', start=1.0, end=4.0, blend=0.4)
o2, r2, P2, t2 = officer_with_torch(2, (1.0, 1.0), 0, seq2, F(25.7), 'off2')
d3 = slide_with_hand(SH[3], r1, P1, 'RightHand', F(25.75), F(26.35))
d1 = slide_with_hand(SH[1], r2, P2, 'RightHand', F(26.0), F(26.6))
print('shoji slid', d3, d1)
show_between(char_objs(o1[0]) + [t1] + list(t1.children_recursive) + char_objs(o2[0]) + [t2] + list(t2.children_recursive), F(25.4), F(28.2))
# ---- J: officer 2 reaches up and slides the tiny upper closet door open (28.4-29.0)
UP = H['osh']['updoor_0']
# reach up (wave clip: the arm rising), then ONE sideways stroke with the hand on the pull = slide the door,
# then hold that pose (Sequence hold) - the hand stays on the door; no waving
def j_seq(end=None, hold=0.0):
    q = mocap.Sequence(30); q.add('idle_still', start=1.0, end=2.0); q.add('wave', start=2.9, end=end or 5.2, blend=0.4, hold=hold); return q
probe = chars.officer(cc, 2, (-1.80, -0.10, 0.07), 'probe')
rp = mocap.apply(probe[1], j_seq(), start_frame=F(27.6), at=(-1.80, -0.10), heading=-90, floor_z=0.07)
Pp = anim.joints(probe[1], rp)
_r, _l = anim.joint(rp, Pp, 'RightHand'), anim.joint(rp, Pp, 'LeftHand')
_k = int(np.argmax(np.maximum(_r[:60, 2], _l[:60, 2])))
DOOR_HAND = 'RightHand' if _r[_k, 2] >= _l[_k, 2] else 'LeftHand'     # the raised hand goes on the door
TORCH_HAND = 'LeftHand' if DOOR_HAND == 'RightHand' else 'RightHand'
print('door hand', DOOR_HAND)
hp_ = anim.joint(rp, Pp, DOOR_HAND)
k0 = int(np.argmax(hp_[:60, 2]))
# first stroke towards +Y after the top of the reach
k1 = k0
while k1 + 1 < len(hp_) and hp_[k1 + 1, 1] >= hp_[k1, 1] - 0.002: k1 += 1
if hp_[k1, 1] - hp_[k0, 1] < 0.08:   # it first swings -Y: wait for the +Y stroke
    k = k1
    while k + 1 < len(hp_) and hp_[k + 1, 1] <= hp_[k, 1] + 0.002: k += 1
    k0 = k; k1 = k0
    while k1 + 1 < len(hp_) and hp_[k1 + 1, 1] >= hp_[k1, 1] - 0.002: k1 += 1
end_t = 2.9 + (k1 - 18) / 30.0
print('door stroke frames', k0, k1, 'dy', hp_[k1, 1] - hp_[k0, 1], 'clip end', end_t)
for o in char_objs(probe[0]): bpy.data.objects.remove(o, do_unlink=True)
REG.pop()
seqj = j_seq(end_t, hold=3.5)
oj, rj, Pj, tj = officer_with_torch(2, (-1.80, -0.10), -90, seqj, F(27.6), 'offj', floor_z=0.07, torch_hand=TORCH_HAND)   # stands on the tatami
hj = anim.joint(rj, Pj, DOOR_HAND); i0 = rj.frames[0]
pull = UP.matrix_world @ Vector((0.012, (house.OSH['y1'] - house.OSH['y0']) / 4 - 0.08, 0.14))
print('pull at', pull, 'hand at stroke start', hj[k0])
# the door follows the hand along +Y during the stroke (hand on the pull), then rests open
UP.keyframe_insert('location', frame=1)
base = UP.location.copy(); h0 = hj[k0, 1]; prev = 0.0
for i in range(k0, len(hj)):
    if hj[i, 2] > 1.72:          # only while his hand is up on the door's pull
        d = max(prev, min(0.86, hj[i, 1] - h0)); prev = d
    UP.location = base + Vector((0, prev, 0)); UP.keyframe_insert('location', frame=i0 + i)
print('door opened by hand', prev)
# across the cut to the reveal (he pushed it further while off screen): open enough to see her
UP.location = base + Vector((0, 0.86, 0)); UP.keyframe_insert('location', frame=F(30.6))
show_between(char_objs(oj[0]) + [tj] + list(tj.children_recursive), F(27.5), F(30.55))
opened = prev
# ---- K/L: the woman curled up on the mattress in the upper closet
wc = coll('woman')
O = house.OSH; fz = O['top'] + 0.03 + 0.06
w = chars.woman_option(wc, (-2.5, 0.05, fz), 'woman_k')
seqw = mocap.Sequence(30); seqw.add('lay_down', start=11.0, end=13.4, hold=10.0)
rw = mocap.apply(w[1], seqw, start_frame=F(29.0), at=(-2.5, 0.05), heading=0, floor_z=fz, plant_feet=False)
# she lies curled on her side facing the opening (+X): turn the held lying pose about her long axis
bpy.context.scene.frame_set(F(31.5)); bpy.context.view_layer.update()
pb = w[1].pose.bones; mw = w[1].matrix_world
hpos = mw @ pb['Head'].head; eyes = (mw @ pb['LeftEye'].head + mw @ pb['RightEye'].head) / 2
fwd = eyes - hpos; ang = math.atan2(fwd.z, fwd.x)          # angle in the XZ plane from +X
top = w[0]; piv = Vector((-2.5, hpos.y, fz + 0.15))
Rm = Matrix.Translation(piv) @ Matrix.Rotation(ang - math.radians(-25), 4, 'Y') @ Matrix.Translation(-piv)
top.matrix_world = Rm @ top.matrix_world; bpy.context.view_layer.update()
print('turned woman by', math.degrees(ang))
import scene_utils as su
lo_, hi_ = su.mesh_bounds(w[2]); top.location.z -= (lo_[2] - fz - 0.004); bpy.context.view_layer.update()   # rest ON the mattress
mocap.fix_floor(w[1], rw)
sc.frame_set(F(31.5)); bpy.context.view_layer.update()
WH = w[1].matrix_world @ w[1].pose.bones['Head'].head; print('woman head', WH)
import scene_utils as su
print('woman mesh bounds', su.mesh_bounds(w[2]))
fill = area('closet_fill', (-2.45, 0.2, 2.12), 7, (0.7, 0.75, 0.9), 0.5, (math.pi, 0, 0))
show_between(char_objs(w[0]), F(28.9), F(36.7))
# fear on her face as the light hits her (31.0 s on)
km = [o for o in w[2] if o.data.shape_keys][0].data.shape_keys.key_blocks
for name_, v in (('browInnerUp', 1.0), ('eyeWideLeft', 0.9), ('eyeWideRight', 0.9), ('mouthStretchLeft', 0.5), ('mouthStretchRight', 0.5), ('jawOpen', 0.25)):
    if name_ in km:
        k = km[name_]
        for t, val in ((30.8, 0.0), (31.25, v), (34.4, v * 0.8)):
            k.value = val; k.keyframe_insert('value', frame=F(t))
# L: a year passes - light through the crack of the door: day -> night -> day (ticking clock)
cl = bpy.data.lights.new('crack_light', 'POINT'); cl.shadow_soft_size = 0.05
crack = bpy.data.objects.new('crack_light', cl); hc.objects.link(crack); crack.location = (-1.98, -0.69, 1.92)
for t, e, col in ((34.6, 0, (1.0, 0.9, 0.75)), (34.61, 45, (1.0, 0.9, 0.75)), (35.1, 3, (0.35, 0.45, 1.0)), (35.6, 45, (1.0, 0.9, 0.75)), (36.1, 3, (0.35, 0.45, 1.0)), (36.55, 45, (1.0, 0.9, 0.75))):
    crack.data.energy = e; crack.data.color = col
    crack.data.keyframe_insert('energy', frame=F(t)); crack.data.keyframe_insert('color', frame=F(t))
    fill.data.energy = 7 if t < 34.6 else (12 if e > 10 else 0.6); fill.data.color = col if t >= 34.6 else (0.7, 0.75, 0.9)
    fill.data.keyframe_insert('energy', frame=F(t)); fill.data.keyframe_insert('color', frame=F(t))
# ---- camera
cp = CamPath(cam)
# F22 side tracking along the paper doors as they are pulled open
cp.add(25.5, 26.6, ((1.35, 2.25, 1.4), (0.95, 1.2, 1.2), 22, 0), ((1.85, 0.4, 1.3), (0.9, -0.3, 1.15), 22, 0), ease_inout)
# F23 inside the empty tatami room looking back at the openings and beams (pull back)
cp.add(26.6, 27.4, ((-0.6, 0.9, 1.25), (0.8, 1.0, 1.2), 20, -10), ((-1.5, 0.4, 1.0), (0.8, 0.8, 1.25), 18, -14), ease_out)
# F24 slow creeping push towards the high little closet
cp.add(27.4, 28.3, ((-0.2, 0.25, 1.35), (-2.1, 0.2, 1.9), 26, 0), ((-0.75, 0.22, 1.42), (-2.1, 0.2, 1.9), 28, 0), lin)
# F25 low angle looking up at the officer's hand sliding the tiny door open
cp.add(28.3, 30.6, ((-1.15, 1.0, 0.95), (-2.05, 0.15, 1.85), 22, -8), ((-1.3, 0.8, 1.05), (-2.05, 0.1, 1.9), 24, -12), ease_out)
# F26 through the opening: the woman (big reveal, slow push)
cp.add(30.6, 33.2, ((WH.x + 0.95, WH.y - 0.25, WH.z + 0.12), tuple(WH), 26, 0), ((WH.x + 0.7, WH.y - 0.18, WH.z + 0.08), tuple(WH), 30, 0), lin)
# F27 lateral dolly along the water bottles and towel
cp.add(33.2, 34.6, ((-1.75, -0.85, 1.92), (-2.3, -0.62, 1.74), 32, 0), ((-1.75, -0.45, 1.92), (-2.35, -0.6, 1.74), 32, 0), ease_inout)
# F28 her view from inside: the crack of light at the door, a year in seconds
cp.add(34.6, 36.6, ((-2.86, WH.y + 0.32, min(WH.z + 0.16, 2.14)), (-2.05, -0.62, 1.88), 18, 0), ((-2.84, WH.y + 0.28, min(WH.z + 0.15, 2.13)), (-2.05, -0.62, 1.88), 20, 0), lin)
cp.bake(F(25.5), F(36.6))
# in L the upper door is almost closed again (a crack)
for f, y in ((F(34.55), None), (F(34.6), 0.07)):
    if y is None: UP.keyframe_insert('location', frame=f); continue
    UP.location = base + Vector((0, y, 0)); UP.keyframe_insert('location', frame=f)
fs, fe = int(os.environ.get('FSTART', F(25.5))), int(os.environ.get('FEND', F(36.6) - 1))
render_range(max(fs, F(25.5)), min(fe, F(36.6) - 1), cam)
