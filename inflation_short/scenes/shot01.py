"""Shot 1 (frames 1-87, 0.0-2.9 s): "The greedy king paid everyone in gold coins."
FOCUS: the king's hand flinging coins -> the line of townspeople catching them.
Camera: over-the-shoulder push from behind the king toward the line (moving from frame 1)."""
import sys; sys.path.insert(0, '/home/user/My-videos/inflation_short/scripts')
from sets import *
from cast import *
from anim import *
import random

F0, F1 = 1, 87


def build(samples=24):
    reset(); scn = render_setup((540, 960), samples)
    scn.frame_start, scn.frame_end = F0, F1
    daylight(strength=1.0, sun_rot=(math.radians(30), 0, math.radians(160)), sun_energy=4.0)
    g, objs = throne_room()
    meshes = [o for o in objs if o.type == 'MESH' and not o.hide_render]
    def floor(x, y): return ray_down(meshes, x, y, 3.0).z
    area('fill', (0, 5, 8), (0, 10, 1), 2500, 6, (1, 0.94, 0.84))
    # king on the dais facing down the hall; his gold beside him
    kx, ky = 0.07, 10.6
    K = king(at=(kx, ky, floor(kx, ky)))
    seqk = mocap.Sequence(fps=FPS); seqk.add('throw_football', start=1.75, end=1.75 + (F1 - F0 + 8) / FPS)
    rk = mocap.apply(K['arm'], seqk, start_frame=F0, at=(kx, ky), heading=0, floor_z=floor(kx, ky))
    pile = coin_pile('KingPile', 520, 0.17, 2, loc=(1.15, 10.9, floor(1.15, 10.9)))
    phmodel('treasure_chest', (-1.3, 11.2, floor(-1.3, 11.2)), rz=10)
    # release = fastest right hand in the first 1.2 s
    sp = []
    prev = None
    for f in range(F0, F0 + 36):
        p = hand_point(K, 'Right', f)
        if prev is not None: sp.append(((p - prev).length * FPS, f))
        prev = p
    v, rel = max(sp)
    print('RELEASE frame', rel, 'hand speed %.1f' % v)
    # townspeople line on the carpet below the dais, facing the king
    xs = [-1.95, -0.65, 0.65, 1.95]; ly = 6.4
    T = [townsman(0, (xs[0], ly, floor(xs[0], ly))), townswoman((xs[1], ly, floor(xs[1], ly))),
         townsman(1, (xs[2], ly, floor(xs[2], ly))), townsman(2, (xs[3], ly, floor(xs[3], ly)))]
    arrive = [rel + 15, rel + 18, rel + 21, rel + 24]
    CATCH = 3.05            # catch moment inside catch_football (s)
    coins = []
    rnd = random.Random(4)
    # coins sit in the king's right hand until the release
    for i, (c, fa) in enumerate(zip(T, arrive)):
        x, y = xs[i], ly
        st = CATCH - (fa - F0) / FPS
        seq = mocap.Sequence(fps=FPS); seq.add('catch_football', start=st, end=st + (F1 - F0 + 8) / FPS)
        r = mocap.apply(c['arm'], seq, start_frame=F0, at=(x, y), heading=180 + math.degrees(math.atan2(kx - x, ky - y)) * -1, floor_z=floor(x, y))
        c['res'] = r
        for side in ('Left', 'Right'):
            grip(c['arm'], r, side, (fa - 1, fa + 5), deg=50)
        for k in range(5):
            o = coin('fly%d_%d' % (i, k))
            p0 = hand_point(K, 'Right', rel) + Vector((rnd.uniform(-0.025, 0.025), rnd.uniform(-0.025, 0.025), 0.01 + 0.004 * k))
            fk = fa + k // 2
            hand_l = hand_point(c, 'Left', fk); hand_r = hand_point(c, 'Right', fk)
            p1 = (hand_l + hand_r) / 2 + Vector((rnd.uniform(-0.02, 0.02), rnd.uniform(-0.01, 0.01), 0.012 + 0.003 * k))
            # in the king's hand before the release
            for f in range(F0, rel):
                key_obj(o, f, hand_point(K, 'Right', f) + Vector((0.008 * (k - 2), 0.006 * (i - 1.5), 0.014 + 0.003 * k)), (1.4, 0.2 * i, 0.3 * k))
            ballistic(o, p0, p1, rel, fk, spin=(rnd.uniform(8, 14), rnd.uniform(-5, 5), 0), rot0=(1.4, 0.2 * i, 0.3 * k))
            # caught: ride with the closing right hand
            bpy.context.scene.frame_set(fk); o.location = p1
            follow_bone(o, c, 'RightHand', (fk, F1 + 8))
            coins.append(o)
    # lights: rim behind the line and behind the king
    area('rim_line', (0, 3.5, 3.2), (0, 6.4, 1.3), 1500, 3.0, (1, 0.9, 0.75))
    area('rim_king', (kx, 13.2, 3.4), (kx, ky, 1.6), 1200, 1.5, (1, 0.85, 0.6))
    # camera: behind the king's right shoulder, pushing toward the line (one continuous move)
    cam = camera(lens=32)
    def centroid(f):
        bpy.context.scene.frame_set(f)
        return sum((o.matrix_world.translation for o in coins), Vector()) / len(coins)
    hk = hand_point(K, 'Right', rel)
    c28, c36, c44 = centroid(rel + 7), centroid(rel + 14), centroid(arrive[1] + 2)
    cam_path(cam, [
        (F0, (kx - 1.35, ky - 1.25, 2.2), (kx - 0.05, ky, 1.95), 35),
        (rel, (kx - 1.55, ky - 1.6, 2.15), (kx - 0.25, ky - 0.45, 1.8), 33),
        (rel + 14, (kx - 1.6, ky - 2.7, 2.0), (kx - 0.6, ly + 0.2, 1.3), 28),
        (arrive[1] + 4, (kx - 1.1, ly + 1.75, 1.65), (kx - 0.7, ly, 1.2), 32),
        (F1, (kx + 0.7, ly + 1.75, 1.6), (kx + 0.55, ly, 1.2), 32),
    ], F0, F1 + 8)
    chars = [K] + T
    return dict(king=K, rk=rk, line=T, coins=coins, cam=cam, chars=chars, pile=pile)


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    if args and args[0] in ('test', 'testhq'):
        S = build(samples=8 if args[0] == 'test' else 24)
        bpy.context.scene.render.resolution_percentage = 50 if args[0] == 'test' else 100
        if 'ortho' in args: pass
        for f in [int(a) for a in args[1:] if a.isdigit()]:
            bpy.context.scene.frame_set(f); render(VID + '/work/test_s01_%03d.png' % f)
    else:
        res = args[0]
        S = build(samples=6 if res == 'check' else 12)
        scn = bpy.context.scene
        scn.render.resolution_x, scn.render.resolution_y = (360, 640) if res == 'check' else (720, 1280)
        render_frames(VID + '/work/%s_s01' % res, int(args[1]), int(args[2]))
