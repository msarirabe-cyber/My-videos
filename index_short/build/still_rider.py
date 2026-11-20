import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, lib, numpy as np
out = sys.argv[-1]
lib.clear(); lib.sky(); lib.setup_render('CYCLES', (720, 720), 24)
lib.box('Ground', (40, 40, 0.2), (0, 0, -0.1), lib.mat('Dirt', (0.42, 0.28, 0.17), 0.95))
h = lib.import_horse('Horse0', 'brown')
tab = lib.gallop_root_table(h)
print('loop distance (unscaled)', tab[1], 'speed m/s', tab[1] * lib.HORSE_SCALE * lib.STRIDES_PER_S)
lib.setup_gallop(h, 0.0, None, (1, 60))
j = lib.rider(h, (0.85, 0.1, 0.1), 'Jockey0', frame=1)
print('fit', j['fit']); rep = lib.mocap.check(j['arm'], j['res'], obstacles=[h['body']] + j['parts'][:2], every=1)
cam = lib.camera()
for i, (f, yaw) in enumerate(((1, 90), (5, 60), (9, 130))):
    bpy.context.scene.frame_set(f)
    a = math.radians(yaw)
    lib.look(cam, (5.5 * math.sin(a), -5.5 * math.cos(a), 1.6), (0, 0, 1.2), 40)
    bpy.context.scene.render.filepath = f'{out}_{i}.png'
    bpy.ops.render.render(write_still=True)
