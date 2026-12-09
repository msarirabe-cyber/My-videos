import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nylib import *
what = sys.argv[sys.argv.index('--') + 1]
OUT = X + '/stills'; os.makedirs(OUT, exist_ok=True)
sc = new_scene(1, 40)
world((0.6, 0.65, 0.72), 1.0); sun((50, 0, 30), 3.0)
cam = bpy.data.objects.new('C', bpy.data.cameras.new('C')); sc.collection.objects.link(cam); sc.camera = cam
def shoot(name, pos, look, lens, W=540, H=960):
    cam.location = pos; cam.rotation_euler = (Vector(look) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = lens
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 16; sc.render.resolution_x = W; sc.render.resolution_y = H
    sc.render.filter_size = 0.01; sc.view_settings.view_transform = 'Standard'
    sc.render.filepath = OUT + '/%s.png' % name; bpy.ops.render.render(write_still=True)
if what == 'chars':
    a1, m1, _, r1 = person('newyorker', [dict(clip='idle_still', start=0.5, end=3.0)], 1, (-0.6, 0, 0), 0)
    a2, m2, _, r2 = person('blond', [dict(clip='idle_still', start=0.5, end=3.0)], 1, (0.6, 0, 0), 0)
    for o in m1: print('NY', o.name)
    sc.frame_set(20)
    for m, n in ((m1, 'neutral'), (m2, 'smile')): face_key(m, 1, n)
    for k, (d, nm) in enumerate(((Vector((0, -1, 0)), 'front'), (Vector((1, 0, 0)), 'side'), (Vector((0, 1, 0)), 'back'))):
        shoot('cast_' + nm, Vector((0, 0, 1.0)) + d * 5.5, (0, 0, 0.95), 40, 960, 960)
    for m, n in ((m1, 'evil grin'), (m2, 'big grin')): face_key(m, 1, n)
    sc.frame_set(20)
    shoot('face_ny_grin', (-0.6, -0.9, 1.68), (-0.6, 0, 1.64), 50)
    face_key(m1, 1, 'neutral'); sc.frame_set(20); shoot('face_ny_neutral', (-0.6, -0.9, 1.68), (-0.6, 0, 1.64), 50)
    face_key(m2, 1, 'smile'); sc.frame_set(20); shoot('face_blond_smile', (0.6, -0.9, 1.7), (0.6, 0, 1.66), 50)
    face_key(m2, 1, 'scream'); sc.frame_set(20); shoot('face_blond_scream', (0.6, -0.9, 1.7), (0.6, 0, 1.66), 50)
if what == 'animals':
    arm, ms = load_shark('SHARK', 6.0)
    shark_clips(arm, [('Shark Bite', 1, 1, 40, 1.0, 0)])
    sc.frame_set(12)
    lo, hi = build34.eval_bbox(ms); print('shark bbox', lo, hi)
    c = (lo + hi) / 2
    shoot('shark_side', c + Vector((9, 0, 1)), c, 35, 960, 540)
    shoot('shark_front', c + Vector((0, -9, 1)) if (hi.y - lo.y) > (hi.x - lo.x) else c + Vector((-9, 0, 1)), c, 35, 960, 540)
    sh = load_snail('SNAIL', 0.04)
    root, sms = sh; root.location = (0, 0, -50); bpy.context.view_layer.update()
    lo, hi = build34.eval_bbox(sms); c = (lo + hi) / 2; print('snail', lo, hi, [o.data.shape_keys and [k.name for k in o.data.shape_keys.key_blocks] for o in sms])
    shoot('snail_a', c + Vector((0.12, -0.08, 0.05)), c, 50, 960, 540)
    shoot('snail_b', c + Vector((-0.12, 0.08, 0.05)), c, 50, 960, 540)
