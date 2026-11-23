"""Shot 3 (frames 157-237, 5.2-7.9 s): "But the king wanted more money, so he made more coins"
FOCUS: the king's greedy face over his single pile (then the coin press - later part).
Camera: low push-in over the pile to the king. (Preview renders 154-186.)"""
import sys; sys.path.insert(0, '/home/user/My-videos/inflation_short/scripts')
from sets import *
from cast import *
from anim import *

F0, F1 = 154, 240


def build(samples=24):
    reset(); scn = render_setup((540, 960), samples)
    scn.frame_start, scn.frame_end = F0, F1
    daylight(strength=1.0, sun_rot=(math.radians(30), 0, math.radians(160)), sun_energy=4.0)
    g, objs = throne_room()
    meshes = [o for o in objs if o.type == 'MESH' and not o.hide_render]
    def floor(x, y): return ray_down(meshes, x, y, 3.0).z
    area('fill', (0, 5, 8), (0, 10, 1), 2500, 6, (1, 0.94, 0.84))
    kx, ky = 0.07, 11.0
    fz = floor(kx, ky)
    K = king(at=(kx, ky, fz))
    seq = mocap.Sequence(fps=FPS); seq.add('two_hand_work', start=1.6, end=1.6 + (F1 - F0 + 10) / FPS)
    rk = mocap.apply(K['arm'], seq, start_frame=F0, at=(kx, ky), heading=0, floor_z=fz)
    tg, to = phmodel('WoodenTable_01', (kx, ky - 0.78, fz))
    ttop = fz + 0.5488
    pile = coin_pile('KingPile', 520, 0.17, 2, loc=(kx, ky - 0.74, ttop))
    phmodel('treasure_chest', (kx - 1.25, ky + 0.1, fz), rz=10)
    area('rim_king', (kx + 0.4, ky + 2.0, fz + 2.6), (kx, ky, fz + 1.5), 1400, 1.5, (1, 0.85, 0.6))
    area('key', (kx + 1.2, ky - 1.8, fz + 1.4), (kx, ky - 0.6, fz + 1.0), 300, 1.0, (1, 0.9, 0.75))
    cam = camera(lens=30)
    head = lambda f: (bpy.context.scene.frame_set(f), bone_head(K, 'Head')[0])[1]
    pc = Vector((kx, ky - 0.74, ttop + 0.02))
    cam_path(cam, [
        (F0, Vector((kx + 0.35, ky - 2.25, ttop + 0.12)), pc.lerp(head(F0), 0.55), 30),
        (200, Vector((kx + 0.25, ky - 1.75, ttop + 0.18)), pc.lerp(head(200), 0.65), 32),
        (F1, Vector((kx + 0.2, ky - 1.5, ttop + 0.22)), pc.lerp(head(F1), 0.7), 33),
    ], F0, F1 + 8)
    return dict(king=K, rk=rk, cam=cam, chars=[K], pile=pile, table=to)


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    if args and args[0] in ('test', 'testhq'):
        S = build(samples=8 if args[0] == 'test' else 24)
        bpy.context.scene.render.resolution_percentage = 50 if args[0] == 'test' else 100
        for fr in [int(a) for a in args[1:]]:
            bpy.context.scene.frame_set(fr); render(VID + '/work/test_s03_%03d.png' % fr)
    else:
        S = build(samples=16)
        render_frames(VID + '/work/frames_s03', int(args[0]), int(args[1]))
