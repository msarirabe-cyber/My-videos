"""Checkpoint 1: stills of every code-built prop."""
import sys; sys.path.insert(0, '/home/user/My-videos/inflation_short/scripts')
from props import *
OUT = VID + '/stills/'
which = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['coins', 'piles', 'press', 'furnace', 'bread', 'printer', 'notes', 'bars']


def table(size=(1.6, 1.0)):
    m = cached('tabletop', lambda: img_mat('tabletop', 'wood_table_worn', 1.5))
    return rbox('table', (size[0], size[1], 0.05), (0, 0, -0.025), 0.004, m)


def setup(res=(540, 960)):
    reset(); render_setup(res, 64); daylight(strength=0.7, sun_energy=3.0)
    bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, -0.051))
    bpy.context.object.data.materials.append(cached('floorstone', lambda: img_mat('floorstone', 'cobblestone_floor_001', 0.6)))


for w in which:
    setup()
    cam = camera(lens=50)
    if w == 'coins':
        table()
        coin('c1', (0, 0, 0.0011))
        coin('c2', (0.03, 0.012, 0.0011), (0, 0, 1.0))
        coin_stack('st', 9, (-0.032, 0.01, 0))
        c = coin('c3', (0.008, 0.035, 0.012), (1.35, 0, 0.3))
        c.location.z = 0.012 * math.sin(1.35) + 0.0011 * math.cos(1.35) - 0.0008
        coin('dull', (0.055, -0.02, 0.0011), (0, 0, 0.4), mat=coin_mat(1.0))
        area('key', (0.25, -0.2, 0.35), (0, 0, 0), 8, 0.3)
        cam.data.lens = 100; look(cam, (0.02, -0.26, 0.2), (0.005, 0.01, 0.0))
    elif w == 'piles':
        table((1.8, 1.0))
        coin_pile('pileA', 260, 0.13, 1, loc=(-0.2, 0.05, 0))
        coin_pile('pileB', 260, 0.13, 1, loc=(0.22, 0.05, 0))
        coin_sack('sack', loc=(0.0, 0.3, 0))
        coin_pile('hf', 14, 0.03, 3, loc=(0.05, -0.25, 0))
        area('key', (0.8, -0.8, 1.2), (0, 0, 0), 40, 0.8)
        cam.data.lens = 50; look(cam, (0.0, -0.95, 0.65), (0.0, 0.1, 0.06))
    elif w == 'press':
        coin_press('press', (0, 0, -0.05))
        coin_pile('heap', 120, 0.08, 4, loc=(0.55, -0.1, -0.05))
        area('rim', (-1, 1.5, 2.2), (0, 0, 0.8), 400, 1.0)
        cam.data.lens = 35; look(cam, (1.3, -2.3, 1.2), (0, 0, 0.75))
    elif w == 'furnace':
        furnace('furnace', (0, 0, -0.05))
        crucible('cru', (0, 0, 0.4), fill=0.45)
        ladle('ladle', (0.2, -0.16, 0.71), (0.0, 0.0, -0.5))
        cam.data.lens = 40; look(cam, (0.75, -1.25, 1.35), (0.05, -0.02, 0.55))
    elif w == 'bread':
        bread_counter('counter', (0, 0, -0.05))
        H = 0.95 - 0.05
        for k, (x, y, kind) in enumerate([(-0.45, 0.1, 'round'), (-0.2, 0.15, 'oval'), (0.05, 0.12, 'round'), (0.3, 0.15, 'oval'), (-0.05, -0.1, 'round')]):
            loaf('loaf%d' % k, (x, y, H), rz=k * 0.7, kind=kind, seed=k)
        coin('c1', (0.35, -0.15, H + 0.0011)); coin('c2', (0.38, -0.14, H + 0.0011), (0, 0, 2))
        cam.data.lens = 45; look(cam, (0.5, -1.6, 1.45), (0, 0, 0.9))
    elif w == 'printer':
        printing_press('pr', (0, 0, -0.05))
        for i in range(6):
            r = random.Random(i)
            o = note_sheet('fly%d' % i, (2.3 + i * 0.22, r.uniform(-0.35, 0.35), 0.75 + i * 0.13 + r.uniform(0, 0.1)), bend=0.4)
            o.rotation_euler = (r.uniform(-0.6, 0.6), r.uniform(-0.5, 0.5), r.uniform(-1, 1))
        area('rim', (3.5, 2.5, 3), (1, 0, 1), 1500, 2)
        cam.data.lens = 24; look(cam, (3.9, -3.2, 2.0), (0.5, 0, 0.9))
    elif w == 'notes':
        m = mattress('mat', (0, 0, -0.05))
        for k in range(6):
            note_stack('ns%d' % k, (-0.3 + (k % 3) * 0.18, -0.3 + (k // 3) * 0.1, 0.17), h=0.03, rz=k * 0.3, which='a' if k % 2 else 'b')
        note('loose', (0.25, -0.45, -0.0495), (0, 0, 0.5))
        cam.data.lens = 40; look(cam, (0.6, -1.4, 0.9), (0, -0.2, 0.15))
    elif w == 'bars':
        table()
        for k in range(5):
            gold_bar('bar%d' % k, ((k - 2) * 0.09, 0, 0), rz=0.05 * k)
        gold_bar('bar5', (-0.045, 0.002, 0.018), rz=0.02); gold_bar('bar6', (0.045, 0.002, 0.018), rz=-0.03)
        area('key', (0.3, -0.4, 0.5), (0, 0, 0), 10, 0.3)
        cam.data.lens = 70; look(cam, (0.15, -0.45, 0.28), (0, 0, 0.01))
    render(OUT + 'prop_%s.png' % w)
