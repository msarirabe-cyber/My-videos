"""Shot 2 (frames 88-156, 2.9-5.2 s): "and one gold coin could buy a piece of bread"
FOCUS: ONE coin pushed across the baker's counter, then the baker's hand giving ONE bread roll.
Camera: slow slide along the counter with the coin, rising to the hand-over."""
import sys; sys.path.insert(0, '/home/user/My-videos/inflation_short/scripts')
from sets import *
from cast import *
from anim import *

F0, F1 = 85, 160          # rendered range (incl. 3 frames each side for the dissolves)


def build(samples=24):
    reset(); scn = render_setup((540, 960), samples)
    scn.frame_start, scn.frame_end = F0, F1
    daylight(strength=1.0, sun_rot=(math.radians(50), 0, math.radians(30)), sun_energy=4.0)
    g, objs = castle()
    f = ray_down(objs, -0.3, 8.1, 300)
    fl = [ray_down(objs, f.x + dx, f.y + dy, 300).z for dx in (-3, 0, 3) for dy in (-3, 0, 3, 5)]
    z0 = max(fl) + 0.02
    cobble_ground(30, (f.x, f.y, z0))
    S = Vector((f.x, f.y + 1.5, z0))
    st, info = bakery(at=S, loaves=3)
    top = z0 + info['top']
    # baker behind the counter (+Y side), customer in front (-Y side)
    bk = baker(at=(S.x - 0.1, S.y + 0.55, z0))
    cu = townsman(1, (S.x + 0.12, S.y - 0.6, z0))
    sb = mocap.Sequence(fps=FPS); sb.add('buy_handover', start=2.4, end=2.4 + (F1 - F0 + 10) / FPS)
    rb = mocap.apply(bk['arm'], sb, start_frame=F0, at=(S.x - 0.1, S.y + 0.55), heading=0, floor_z=z0)
    sc = mocap.Sequence(fps=FPS); sc.add('buy_handover', start=2.53 - (88 - F0) / FPS, end=2.53 + (F1 - 88 + 10) / FPS)
    rc = mocap.apply(cu['arm'], sc, start_frame=F0, at=(S.x + 0.12, S.y - 0.6), heading=180, floor_z=z0)
    # ONE coin on the counter in front of the customer (he has just put it down)
    coin_o = coin('the_coin', (S.x + 0.14, S.y - 0.2, top + 0.0011), (0, 0, 0.4))
    c0 = Vector((S.x + 0.14, S.y - 0.2, top))
    # bread roll: the baker sets it down at the front of the counter (f118-128), the customer
    # picks it up (f138-150). Wrists placed with arm IK so the fingertips are on the roll.
    from chars import bone_head
    def tips(c, f):
        bpy.context.scene.frame_set(f)
        acc = Vector()
        for k in ('Index', 'Middle', 'Thumb'):
            h2 = bone_head(c, 'RightHand%s2' % k)[0]; h3 = bone_head(c, 'RightHand%s3' % k)[0]
            acc += h3 + (h3 - h2) * 1.1          # the rigs' tip bones are unreliable: extrapolate
        return acc / 3
    R = 0.032                                    # roll height above the counter for its centre
    rp = Vector((S.x + 0.02, S.y - 0.02, top + R))   # where it rests
    hold_b = {}
    for fr in range(112, 131):
        t = ease((fr - 112) / 14)
        hold_b[fr] = rp + Vector((0, 0.0, 0.11 * (1 - t)))     # roll centre target, coming down
    def place_tips(c, res, targets, ramp):
        # arm IK keeps the hand's world rotation, so wrist - fingertips is constant per frame
        wr = {}
        for fr, p in targets.items():
            bpy.context.scene.frame_set(fr)
            wr[fr] = bone_head(c, 'RightHand')[0] + (p - tips(c, fr))
        ik_wrist(c['arm'], res, 'Right', wr, ramp=ramp)
        err = max((targets[fr] - tips(c, fr)).length for fr in targets)
        print('TIPS err %.3f' % err)
    place_tips(bk, rb, {fr: p + Vector((0, 0, R + 0.005)) for fr, p in hold_b.items()}, 10)
    pick = {fr: rp + Vector((0, 0, R + 0.005 + 0.12 * ease((fr - 146) / 10) * (fr > 146))) for fr in range(136, 157)}
    place_tips(cu, rc, pick, 10)
    roll = loaf('roll', (0, 0, 0), kind='round', seed=11); roll.scale = (0.6, 0.6, 0.62)
    for fr in range(F0, 129):
        key_obj(roll, fr, tips(bk, fr) - Vector((0, 0, R + 0.005)), (0, 0, 0.3))
    for fr in range(129, 147):
        key_obj(roll, fr, rp, (0, 0, 0.3))
    for fr in range(147, F1 + 11):
        key_obj(roll, fr, tips(cu, fr) - Vector((0, 0, R + 0.005)), (0, 0, 0.3))
    grip(bk['arm'], rb, 'Right', (F0 - 5, F0 - 4), deg=40, release=(127, 132))
    grip(cu['arm'], rc, 'Right', (140, 146), deg=40)
    # lights
    area('rim', (S.x - 1.4, S.y + 2.6, z0 + 2.6), (S.x, S.y + 0.6, z0 + 1.4), 800, 1.5, (1, 0.88, 0.7))
    area('rim2', (S.x + 1.5, S.y - 2.6, z0 + 2.4), (S.x, S.y - 0.6, z0 + 1.4), 400, 1.5, (1, 0.92, 0.8))
    cam = camera(lens=40)
    # camera stays in the open space beside the counter's right end (posts at its corners)
    hm = rp + Vector((0, 0, 0.08))
    cam_path(cam, [
        (F0, Vector((c0.x + 0.48, c0.y + 0.0, top + 0.3)), c0 + Vector((0, 0, 0.003)), 60),
        (112, Vector((c0.x + 0.75, c0.y + 0.03, top + 0.38)), c0 + Vector((-0.05, 0.1, 0.04)), 50),
        (132, Vector((S.x + 1.25, S.y + 0.02, hm.z + 0.34)), hm, 40),
        (F1, Vector((S.x + 1.12, S.y - 0.02, hm.z + 0.3)), hm + Vector((0, -0.06, 0.04)), 42),
    ], F0, F1 + 10)
    return dict(baker=bk, cust=cu, coin=coin_o, roll=roll, cam=cam, chars=[bk, cu], res=[rb, rc], top=top, meet=rp)


def follow_bone_from(o, c, bone_key, frames):
    """switch an object to follow another bone from frames[0] (keeps its current world transform)"""
    bpy.context.scene.frame_set(frames[0])
    fc = o.animation_data.action.fcurves if o.animation_data and o.animation_data.action else []
    # current world transform at frames[0] comes from the previous keys
    follow_bone(o, c, bone_key, frames)


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    if args and args[0] in ('test', 'testhq'):
        S = build(samples=8 if args[0] == 'test' else 24)
        bpy.context.scene.render.resolution_percentage = 50 if args[0] == 'test' else 100
        for fr in [int(a) for a in args[1:]]:
            bpy.context.scene.frame_set(fr); render(VID + '/work/test_s02_%03d.png' % fr)
    else:
        res = args[0]
        S = build(samples=6 if res == 'check' else 12)
        scn = bpy.context.scene
        scn.render.resolution_x, scn.render.resolution_y = (360, 640) if res == 'check' else (720, 1280)
        render_frames(VID + '/work/%s_s02' % res, int(args[1]), int(args[2]))
