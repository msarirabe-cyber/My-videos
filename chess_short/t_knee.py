import sys; sys.path.insert(0,'/home/user/chess_work'); sys.path.insert(0,'/home/user/My-videos/mocap')
from lib_c_scene import *
sc, coll = new_scene('check', 0, 100)
for name, mk in (('king', CP.make_king), ('inv', CP.make_inventor)):
    ch = mk(coll); arm = ch['arm']
    seq = mocap.Sequence(30); seq.add('get_up_from_chair', start=0.0, end=0.5, hold=1.0); seq.add('walk', start=0.0, end=2.0, blend=0.3); seq.add('two_hand_work', start=1.0, end=2.0)
    AN.apply_at(ch, seq, at=(0,0), heading=37, floor_z=0, start_frame=1)
    for f in (5, 40, 50, 60, 70):
        sc.frame_set(f)
        out = []
        for side in ('Left','Right'):
            eq = C.pb(arm, f'{side}ForeArm').matrix_basis.to_quaternion(); eax, ean = eq.to_axis_angle(); print('ELB', name, f, side, tuple(round(x*math.degrees(ean)) for x in eax))
            th = P.wpos(arm, C.pb(arm, f'{side}Leg')) - P.wpos(arm, C.pb(arm, f'{side}UpLeg'))
            sh = P.wpos(arm, C.pb(arm, f'{side}Foot')) - P.wpos(arm, C.pb(arm, f'{side}Leg'))
            lx = (arm.matrix_world @ C.pb(arm, f'{side}Leg').matrix).to_3x3().col[0]
            ux = (arm.matrix_world @ C.pb(arm, f'{side}UpLeg').matrix).to_3x3().col[0]
            q = C.pb(arm, f'{side}Leg').matrix_basis.to_quaternion(); ax, an = q.to_axis_angle()
            out.append((side, round(math.degrees(th.angle(sh))), tuple(round(x*math.degrees(an)) for x in ax)))
        print('KNEE', name, f, out)
