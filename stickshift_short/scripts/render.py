"""render.py SHOT [--still f1,f2] [--res 720x1280] [--samples 48] [--out DIR] [--range a-b]"""
import bpy, sys, os, argparse, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scene, shots
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
ap = argparse.ArgumentParser()
ap.add_argument('shot'); ap.add_argument('--still', default=None); ap.add_argument('--res', default='720x1280')
ap.add_argument('--samples', type=int, default=48); ap.add_argument('--out', default='/tmp/ss_out')
ap.add_argument('--range', default=None); ap.add_argument('--blend', default=None)
a = ap.parse_args(argv)
NEEDS = {'s1': dict(car_b=True), 's2': dict(car_b=True), 's3a': dict(car_b=True), 's3b': dict(car_b=False),
         's4': dict(car_b=False, shop=False), 's5': dict(car_b=True), 's6': dict(car_b=True), 's7': dict(car_b=True),
         's8a': dict(car_b=False), 's8b': dict(car_b=True), 's9': dict(car_b=True)}
scene.clean()
S = scene.build(**NEEDS.get(a.shot, {}))
W, H = map(int, a.res.split('x'))
scene.render_settings(res=(W, H), samples=a.samples)
cam = shots.camera()
f0, f1, info = getattr(shots, a.shot)(S, cam)
sc = bpy.context.scene
os.makedirs(a.out, exist_ok=True)
if a.shot == 's1':
    # screen positions of the three idiots' heads for the IDIOT pop-up arrows
    import json, numpy as np, mocap
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector
    dump = {}
    for k in ('fool', 'cool', 'teen'):
        r = info[k]; P = mocap.target_fk(r.T, r.M, r.hips)[:, r.T.map['Head']]
        pts = []
        for f in range(f0, f1 + 1):
            sc.frame_set(f)
            v = world_to_camera_view(sc, sc.camera, Vector(P[f - r.frames[0]] + np.array([0, 0, 0.12])))
            pts.append([f, v.x, 1 - v.y])
        dump[k] = pts
    json.dump(dump, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'idiot_heads.json'), 'w'))
if a.blend:
    bpy.ops.wm.save_as_mainfile(filepath=a.blend)
t = time.time()
if a.still:
    for f in [int(x) for x in a.still.split(',')]:
        sc.frame_set(f); sc.render.filepath = os.path.join(a.out, f'{a.shot}_f{f:04d}.png')
        bpy.ops.render.render(write_still=True)
else:
    r0, r1 = (map(int, a.range.split('-')) if a.range else (f0, f1))
    sc.frame_start, sc.frame_end = r0, r1
    sc.render.filepath = os.path.join(a.out, 'f####')
    sc.render.image_settings.file_format = 'PNG'
    bpy.ops.render.render(animation=True)
print('RENDER_TIME', a.shot, round(time.time() - t, 1), 'frames', f0, f1)
