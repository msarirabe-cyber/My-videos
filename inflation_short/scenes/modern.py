"""Modern scenes:
 s14  (888-915)   "they print"                              FOCUS printing press spitting out notes (pull-back)
 s15  (915-969)   "So if your money is sitting under your mattress"  FOCUS man lifts mattress -> notes under it (crane down)
 s16  (969-1011)  "it's slowly melting"                     FOCUS stack of notes sagging/shrinking (macro push)
 s17a (1011-1062) "And this is why you should invest"       FOCUS notes in his hands turn into gold bars (push-in)
 s17b (1062-1134) "to make sure your money is backed up with actual value"  FOCUS the house (pull-back)"""
import sys; sys.path.insert(0, '/home/user/My-videos/inflation_short/scripts')
from sets import *
from cast import *
from anim import *
import random

RANGES = {'s14': (885, 918), 's15': (912, 972), 's16': (966, 1014), 's17a': (1008, 1065), 's17b': (1059, 1137)}


def tips(c, side, f):
    bpy.context.scene.frame_set(f)
    acc = Vector()
    for k in ('Index', 'Middle', 'Thumb'):
        h2 = bone_head(c, side + 'Hand%s2' % k)[0]; h3 = bone_head(c, side + 'Hand%s3' % k)[0]
        acc += h3 + (h3 - h2) * 1.1
    return acc / 3


def build(shot, samples=16):
    reset(); scn = render_setup((540, 960), samples)
    F0, F1 = RANGES[shot]; scn.frame_start, scn.frame_end = F0, F1
    cam = camera(lens=35); chars = []
    if shot == 's14':
        daylight(strength=1.2, sun_energy=3.0)
        bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, -0.05))
        bpy.context.object.data.materials.append(pbr('concrete', (0.42, 0.42, 0.41), 0.8, noise=0.3, noise_scale=4, bump=0.1))
        pr = printing_press('pr', (0, 0, -0.05))
        area('top', (0, 0, 4), (0, 0, 0), 2500, 5, (1, 0.97, 0.92))
        rnd = random.Random(2)
        for i in range(10):          # sheets of generic notes flying out of the delivery end
            o = note_sheet('fly%d' % i, (0, 0, 0), bend=0.25)
            f0 = F0 + 2 * i
            p0 = Vector((1.75, rnd.uniform(-0.1, 0.1), 0.75)); p1 = Vector((2.3 + rnd.uniform(0, 0.9), rnd.uniform(-0.8, 0.8), 0.9 + rnd.uniform(0, 0.6)))
            o.hide_render = True; o.keyframe_insert('hide_render', frame=f0 - 1)
            o.hide_render = False; o.keyframe_insert('hide_render', frame=f0)
            for fr in range(f0, F1 + 12):
                t = (fr - f0) / 30
                p = p0.lerp(p1, min(1, t / 0.9)) + Vector((0, 0, -0.25 * max(0, t - 0.5) ** 2))   # paper floats then drifts down
                key_obj(o, fr, p, (rnd.uniform(-0.3, 0.3) + 2.0 * t * (i % 2 - 0.5), 0.8 * t, rnd.uniform(-1, 1) + 0.6 * t))
        cam_path(cam, [
            (F0, Vector((2.9, -1.4, 1.25)), Vector((1.8, 0, 0.8)), 30),
            (F1, Vector((3.6, -2.6, 1.6)), Vector((1.3, 0, 0.8)), 26),
        ], F0, F1 + 12)
        return dict(cam=cam, chars=chars)

    daylight(strength=1.5, sun_rot=(math.radians(60), 0, math.radians(-40)), sun_energy=3.0)
    if shot in ('s15', 's16', 's17a'):
        objs, bed = bedroom()
        c = bed['center']; m = bed['mattress']; fz = bed['floor']
        area('ceiling', (c.x, c.y, 2.35), (c.x, c.y, 0), 900, 3.0, (1, 0.95, 0.88))
        area('fill', (2.5, -2.5, 1.8), (c.x, c.y, 0.6), 500, 2.0, (1, 0.95, 0.9))
        # money under the mattress: bundles on the bed base, mattress resting on top of them
        H = 0.03
        rnd = random.Random(5)
        for k in range(6):
            note_stack('ns%d' % k, (c.x - 0.35 + (k % 3) * 0.3, c.y - 0.12 + (k // 3) * 0.22, c.z), h=H, rz=rnd.uniform(-0.3, 0.3), which='a' if k % 2 else 'b')
        m.location.z += H
        W = 0.8                                     # mattress width (along y)
        hinge = Vector((c.x, c.y + W / 2, c.z + H))
        piv = bpy.data.objects.new('mat_hinge', None); scn.collection.objects.link(piv); piv.location = hinge
        mw = m.matrix_world.copy(); m.parent = piv; m.matrix_world = mw
        if shot in ('s15', 's16'):
            man = modern_man(at=(c.x - 0.1, c.y - 0.85, fz))
            sq = mocap.Sequence(fps=FPS); sq.add('look_at_device', start=0.9, end=0.9 + (1026 - 912) / FPS)   # upright: hands rise to chest height
            r = mocap.apply(man['arm'], sq, start_frame=912, at=(c.x - 0.1, c.y - 0.85), heading=180, floor_z=fz)
            man['res'] = r; chars.append(man)
            # near edge of the mattress goes up with his hands (hinge on the far edge)
            top0 = c.z + H + 0.2
            lift = {}
            for fr in range(912, 1027):
                t = ease((fr - 922) / 22)
                h = 0.0 + 0.42 * t                       # edge rises 42 cm
                ang = math.asin(min(0.95, h / W))
                piv.rotation_euler = (-ang, 0, 0); piv.keyframe_insert('rotation_euler', frame=fr)
                lift[fr] = ang
            # hands on the near edge (two grips 0.5 m apart), via arm IK on the fingertips
            for side, dx in (('Left', -0.25), ('Right', 0.25)):
                tg = {}
                for fr in range(916, 1027):
                    a = lift[fr]
                    edge = hinge + Vector((dx, -W * math.cos(a), W * math.sin(a))) + Vector((0, -0.01, 0.03 * math.cos(a)))
                    bpy.context.scene.frame_set(fr)
                    tg[fr] = bone_head(man, side + 'Hand')[0] + (edge - tips(man, side, fr))
                ik_wrist(man['arm'], r, side, tg, ramp=6)
                grip(man['arm'], r, side, (914, 920), deg=45)
            hd = lambda fr: (bpy.context.scene.frame_set(fr), bone_head(man, 'Head')[0])[1]
            under = Vector((c.x, c.y, c.z + 0.02))
            if shot == 's15':
                cam_path(cam, [
                    (912, Vector((c.x + 1.9, c.y - 1.1, fz + 1.7)), hd(912).lerp(under, 0.35), 28),
                    (940, Vector((c.x + 1.75, c.y - 0.95, fz + 1.5)), hd(940).lerp(under, 0.65), 28),
                    (972, Vector((c.x + 1.5, c.y - 0.75, fz + 1.25)), under + Vector((0, -0.05, 0)), 30),
                ], 912, 984)
            else:
                # notes melting: each bundle sags and shrinks
                for k in range(6):
                    g_ = bpy.data.objects['ns%d' % k]
                    for fr, s_ in ((975, 1.0), (1012, 0.45)):
                        g_.scale = (1.0, 1.0, s_); g_.keyframe_insert('scale', frame=fr)
                cam_path(cam, [
                    (966, Vector((c.x + 1.3, c.y - 0.6, c.z + 0.55)), under + Vector((0.1, 0, 0)), 34),
                    (1014, Vector((c.x + 1.05, c.y - 0.45, c.z + 0.42)), under + Vector((0.1, 0, 0)), 40),
                ], 966, 1026)
        else:   # s17a: he holds a bundle of notes at his chest; it turns into gold bars
            man = modern_man(at=(c.x + 0.9, c.y - 0.95, fz))
            sq = mocap.Sequence(fps=FPS); sq.add('look_at_device', start=1.9, end=1.9 + (F1 - F0 + 12) / FPS)
            r = mocap.apply(man['arm'], sq, start_frame=F0, at=(c.x + 0.9, c.y - 0.95), heading=-20, floor_z=fz)
            man['res'] = r; chars.append(man)
            for side in ('Left', 'Right'): grip(man['arm'], r, side, (F0 - 5, F0 - 4), deg=30)
            bundle = note_stack('bundle', (0, 0, 0), h=0.04)
            bars = [gold_bar('gb%d' % k, (0, 0, 0)) for k in range(2)]
            def mid(fr):
                bpy.context.scene.frame_set(fr)
                return (hand_point(man, 'Left', fr) + hand_point(man, 'Right', fr)) / 2
            for fr in range(F0, F1 + 13):
                p = mid(fr)
                # notes shrink away 1040-1052 while three small bars grow in the same place
                tn = 1 - ease((fr - 1040) / 12); tb = ease((fr - 1044) / 12)
                bundle.location = p + Vector((0, 0, 0.02)); bundle.scale = (max(tn, 0.001),) * 3
                bundle.keyframe_insert('location', frame=fr); bundle.keyframe_insert('scale', frame=fr)
                for k, b in enumerate(bars):
                    b.location = p + Vector((0, 0, 0.012 + 0.03 * k)); b.scale = (max(tb, 0.001) * 1.6,) * 3
                    b.keyframe_insert('location', frame=fr); b.keyframe_insert('scale', frame=fr)
            hd = lambda fr: (bpy.context.scene.frame_set(fr), bone_head(man, 'Head')[0])[1]
            cam_path(cam, [
                (F0, mid(F0) + Vector((0.4, -0.95, 0.3)), mid(F0).lerp(hd(F0), 0.3), 34),
                (F1, mid(F1) + Vector((0.18, -0.48, 0.12)), mid(F1).lerp(hd(F1), 0.05), 45),
            ], F0, F1 + 12)
        return dict(cam=cam, chars=chars)

    if shot == 's17b':
        g, objs = house()
        mn, mx = bounds(objs)
        grass_ground(160, (0, 0, mn[2] + 1.1))
        cam_path(cam, [
            (F0, Vector((2.5, -9.5, 2.3)), Vector((0, 0, 2.6)), 30),
            (F1, Vector((4.5, -16.5, 2.6)), Vector((0, 0, 2.5)), 26),
        ], F0, F1 + 12)
        return dict(cam=cam, chars=chars)


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    shot = args[0]
    if args[1] in ('test', 'testhq'):
        R = build(shot, samples=8 if args[1] == 'test' else 16)
        bpy.context.scene.render.resolution_percentage = 50 if args[1] == 'test' else 100
        for fr in [int(a) for a in args[2:]]:
            bpy.context.scene.frame_set(fr); render(VID + '/work/test_%s_%03d.png' % (shot, fr))
    else:
        res = args[1]
        R = build(shot, samples=6 if res == 'check' else 12)
        scn = bpy.context.scene
        scn.render.resolution_x, scn.render.resolution_y = (360, 640) if res == 'check' else (720, 1280)
        a, b = RANGES[shot]
        render_frames(VID + '/work/%s_%s' % (res, shot), int(args[2]) if len(args) > 2 else a, int(args[3]) if len(args) > 3 else b)
