"""Checkpoint 1: stills of the main sets (with characters placed)."""
import sys; sys.path.insert(0, '/home/user/My-videos/inflation_short/scripts')
from sets import *
from cast import *
OUT = VID + '/stills/'
which = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['throne', 'castle', 'square', 'bedroom', 'house']

for w in which:
    reset(); render_setup((540, 960), 64)
    cam = camera(lens=30)
    if w == 'throne':
        daylight(strength=1.0, sun_rot=(math.radians(25), 0, math.radians(160)), sun_energy=4.0)
        throne_room()
        area('fill', (0, 6, 8), (0, 12, 1), 7000, 6, (1, 0.85, 0.65))
        k = king(at=(1.25, 11.9, 0.7)); pose_idle(k, heading=-15)
        phmodel('treasure_chest', (-1.6, 11.6, 0.7), rz=15)
        coin_pile('pileK', 520, 0.17, 2, loc=(-0.9, 11.2, 0.7))
        coin_sack('sackK', loc=(-1.85, 11.0, 0.7))
        area('rim', (1.0, 14.2, 3.0), (1.25, 11.9, 1.6), 1500, 1.5, (1, 0.85, 0.6))
        cam.data.lens = 30; look(cam, (1.4, 7.4, 2.2), (0.3, 12.0, 1.3))
    elif w == 'castle':
        daylight(strength=1.0, sun_energy=4.0)
        castle()
        cam.data.lens = 30; look(cam, (45, -60, 62), (-1, 8, -6))
    elif w == 'square':
        daylight(strength=1.0, sun_energy=4.0)
        g, objs = castle()
        mn, mx = bounds(objs); c = (mn + mx) / 2
        f = ray_down(objs, -0.3, 8.1, 300)
        fl = [ray_down(objs, f.x + dx, f.y + dy, 300).z for dx in (-3, 0, 3) for dy in (-3, 0, 3)]
        f = Vector((f.x, f.y, max(fl) + 0.02)); cobble_ground(30, f)
        ps = [townsman(0, (f.x - 1.2, f.y + 0.6, f.z)), townsman(1, (f.x + 0.9, f.y + 1.2, f.z)), townsman(2, (f.x + 0.2, f.y - 0.6, f.z)), townswoman((f.x - 0.3, f.y + 2.0, f.z))]
        for i, p in enumerate(ps):
            pose_idle(p, clip='cheer', t=3.6 + 0.15 * i, heading=[-20, 10, 0, 5][i])
        cam.data.lens = 22; look(cam, (f.x + 1.2, f.y - 4.8, f.z + 1.7), (f.x, f.y + 0.8, f.z + 1.5))
    elif w == 'bedroom':
        daylight(strength=1.5, sun_rot=(math.radians(60), 0, math.radians(-40)), sun_energy=3.0)
        objs, bed = bedroom()
        c = bed['center']
        area('ceiling', (c.x, c.y, 2.35), (c.x, c.y, 0), 900, 3.0, (1, 0.95, 0.88))
        area('fill', (2.5, -2.5, 1.8), (c.x, c.y, 0.6), 500, 2.0, (1, 0.95, 0.9))
        for k in range(4):
            note_stack('ns%d' % k, (c.x - 0.25 + k * 0.17, c.y + 0.12 + (k % 2) * 0.1, c.z + 0.2 - 0.004), h=0.03, rz=k * 0.4, which='a' if k % 2 else 'b')
        man = modern_man(at=(c.x + 0.95, c.y - 0.4, bed['floor'])); pose_idle(man, heading=-90)
        area('rim', (c.x - 1.2, c.y + 1.6, 2.2), (c.x + 0.9, c.y - 0.4, 1.2), 300, 1.0)
        cam.data.lens = 20; look(cam, (c.x + 2.1, c.y - 1.7, 1.65), (c.x + 0.2, c.y + 0.1, 0.75))
    elif w == 'bakery':
        daylight(strength=1.0, sun_rot=(math.radians(50), 0, math.radians(30)), sun_energy=4.0)
        g, objs = castle()
        f = ray_down(objs, -0.3, 8.1, 300)
        fl = [ray_down(objs, f.x + dx, f.y + dy, 300).z for dx in (-3, 0, 3) for dy in (-3, 0, 3, 5)]
        print('FLOOR spread', round(min(fl), 3), round(max(fl), 3))
        z0 = max(fl) + 0.02
        cobble_ground(30, (f.x, f.y, z0))
        st, info = bakery(at=(f.x, f.y + 1.5, z0))
        bk = baker(at=(f.x - 0.1, f.y + 2.35, z0)); pose_idle(bk, heading=0)
        cu = townsman(1, (f.x + 0.2, f.y + 0.35, z0)); pose_idle(cu, heading=180)
        coin('c1', (f.x + 0.15, f.y + 1.3, z0 + 0.96 + 0.0011))
        area('rim', (f.x - 1.5, f.y + 4.0, z0 + 2.6), (f.x, f.y + 2.3, z0 + 1.4), 800, 1.5, (1, 0.88, 0.7))
        cam.data.lens = 28; look(cam, (f.x + 1.6, f.y - 2.6, z0 + 1.75), (f.x, f.y + 1.6, z0 + 1.15))
    elif w == 'house':
        daylight(strength=1.0, sun_rot=(math.radians(45), 0, math.radians(-30)), sun_energy=4.0)
        g, objs = house()
        mn, mx = bounds(objs); print('HOUSE', mn.round(2), mx.round(2))
        grass_ground(120, (0, 0, mn[2] + 1.1))
        cam.data.lens = 24; look(cam, (6, -18, 2.5), (0, 0, 2.5))
    render(OUT + 'set_%s.png' % w)
