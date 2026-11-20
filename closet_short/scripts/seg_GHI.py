"""G (19.3-21.7) at work, phone buzzes; H (21.7-24.4) camera picture on the phone, he goes pale; I-a (24.4-25.5) he calls the police"""
import sys; sys.path.insert(0, '/home/user/My-videos/closet_short/scripts')
from common import *
from anim import F, CamPath, ease_out, ease_inout, lin, show_between, char_objs
RES = (int(os.environ.get('RX', 540)), int(os.environ.get('RY', 960)))
sc, cam = setup(RES, int(os.environ.get('SAMPLES', 16)))
oc = coll('office'); O = sets.office(oc); A = O['at']
O['chair'].location = A + Vector((1.3, -0.9, 0)); O['chair'].rotation_euler.z = math.radians(150)   # pushed aside
cc = coll('chars')
HEAD = 180   # facing +Y, towards the desk
at = (A.x - 0.05, A.y - 0.32)
m = chars.man(cc, (*at, 0), 'man_office')
seq = mocap.Sequence(30)
seq.add('buy_handover', start=1.0, end=2.6)           # working with papers at the desk (19.3-20.9)
seq.add('drink_coffee', start=0.5, end=3.0, blend=0.4)    # picks the phone up and looks at it
seq.add('surprised', start=0.6, end=2.6, blend=0.3)    # shock
seq.add('phone_answer', start=1.0, end=3.2, blend=0.35)   # phone to the ear: calls the police
r = mocap.apply(m[1], seq, start_frame=F(19.3), at=at, heading=HEAD)
P = anim.joints(m[1], r); rh = anim.joint(r, P, 'RightHand'); lh = anim.joint(r, P, 'LeftHand')
# the phone lies open on the desk, buzzes (20.75-21.6); from 21.7 s (next framing) it is in his right hand
desk_top = 0.79
kf = F(21.7)
pick = Vector((A.x - 0.12, A.y + 0.08, desk_top))
ph, lid, sm, ext = props.flip_phone(cc, '/home/user/work/cctv_woman.png', 'phone_g')
lid.rotation_euler.x = math.radians(20)
grip = bpy.data.objects.new('phone_grip', None); cc.objects.link(grip)
ph.parent = grip; ph.location = (0, 0.05, 0.012)        # palm holds the keypad half, screen above the fingers
ph_ = ph; ph = grip
for f in range(1, kf):
    t = (f - 1) / 30
    buzz = 20.75 <= t <= 21.6 and (f % 2 == 0)
    ph.location = (pick.x + (0.003 if buzz else 0), pick.y + 0.05, desk_top); ph.rotation_euler = (0, 0, math.radians(180 + (2.5 if buzz else 0)))
    ph.keyframe_insert('location', frame=f); ph.keyframe_insert('rotation_euler', frame=f)
anim.carry(ph, r, P, 'RightHand', drop=0.0, tilt=(math.radians(35), 0), palm=0.06, fwd_off=0.03, frames=(kf, F(25.6)))
# screen brightness: dark until it buzzes, bright after
b = sm.node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
for t, v in ((19.3, 0.2), (20.7, 0.2), (20.75, 3.0)):
    b.default_value = v; b.keyframe_insert('default_value', frame=F(t))
# "goes pale": skin colour drains a little (23.2-24.0)
for o in m[2]:
    for s_ in o.material_slots:
        if s_.material and 'Skin' in s_.material.name:
            nt = s_.material.node_tree; bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
            src = bs.inputs['Base Color'].links[0].from_socket
            hsv = nt.nodes.new('ShaderNodeHueSaturation'); nt.links.new(src, hsv.inputs['Color']); nt.links.new(hsv.outputs['Color'], bs.inputs['Base Color'])
            for t, sat, val in ((19.3, 1.0, 1.0), (22.9, 1.0, 1.0), (23.7, 0.55, 1.12)):
                hsv.inputs['Saturation'].default_value = sat; hsv.inputs['Value'].default_value = val
                hsv.inputs['Saturation'].keyframe_insert('default_value', frame=F(t)); hsv.inputs['Value'].keyframe_insert('default_value', frame=F(t))
cp = CamPath(cam)
hd = lambda t: Vector(anim.joint(r, P, 'Head')[F(t) - F(19.3)])
# F17 crane down from above the desk to him at work
cp.add(19.3, 20.6, (anim.rel(at, HEAD, 1.4, 0.9, 2.6), (A.x, A.y + 0.1, 0.9), 22, -8), (anim.rel(at, HEAD, 1.05, 0.8, 1.45), (A.x - 0.05, A.y - 0.1, 1.1), 26, -3), ease_out)
# F18 fast push-in on the buzzing phone as his hand comes to it
pp = (pick.x, pick.y, desk_top)
cp.add(20.6, 21.7, (anim.rel(pp, HEAD, 0.55, -0.5, 0.45), pp, 30, 0), (anim.rel(pp, HEAD, 0.22, -0.2, 0.2), pp, 40, 0), lambda x: 1 - (1 - x) ** 4)
# F19 POV over his right shoulder onto the phone screen (slow creep)
def phone_at(t): return Vector(rh[F(t) - F(19.3)])
p1 = phone_at(22.4)
# F19 is shot with a camera riding on the phone's screen half (screen always readable), creeping in
povcam = bpy.data.objects.new('povcam', bpy.data.cameras.new('povcam')); sc.collection.objects.link(povcam)
povcam.data.lens = 26; povcam.data.clip_start = 0.005; povcam.parent = lid
for t, z in ((21.7, 0.075), (22.9, 0.064)):
    povcam.location = (0.004, 0.052, z); povcam.keyframe_insert('location', frame=F(t))
povcam.rotation_euler = (math.radians(-8), 0, math.radians(4))
for f_, c_ in ((F(19.3), cam), (F(21.7), povcam), (F(22.9), cam)):
    mk = sc.timeline_markers.new(f'm{f_}', frame=f_); mk.camera = c_
cp.add(21.7, 22.9, ((0, 0, 0), (0, 1, 0), 30, 0), ((0, 0, 0), (0, 1, 0), 30, 0), lin)   # main cam unused here
# F20 push-in on his shocked face (wide lens, close)
h2 = hd(23.8)
cp.add(22.9, 24.4, (anim.rel(h2, HEAD, 0.75, 0.15, 0.0), tuple(h2), 22, 6), (anim.rel(h2, HEAD, 0.38, 0.08, 0.0), tuple(h2), 20, 10), ease_out)
# I-a: pull back as he lifts the phone to his ear (calls the police)
h3 = hd(25.0)
cp.add(24.4, 25.5, (anim.rel(h3, HEAD, 0.55, -0.45, -0.1), tuple(h3), 26, 0), (anim.rel(h3, HEAD, 1.3, -0.9, -0.15), tuple(h3 - Vector((0, 0, 0.25))), 26, -4), ease_out)
cp.bake(F(19.3), F(25.5))
fs, fe = int(os.environ.get('FSTART', F(19.3))), int(os.environ.get('FEND', F(25.5) - 1))
render_range(max(fs, F(19.3)), min(fe, F(25.5) - 1), None)
