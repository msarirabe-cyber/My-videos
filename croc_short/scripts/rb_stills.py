"""Rocketbox mom: body stills + face expression sheet (UPDATES 2026-11-28 face test)."""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', '..', 'mocap'))
import bpy, math, c_set as S, rb_face as RF, mocap
from mathutils import Vector
OUT = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else '/tmp/rb'
os.makedirs(OUT, exist_ok=True)
sc = S.reset(res=(540, 960), samples=24)
S.build_set()
mom, objs = S.load_rb_mom(1.70)
body = objs[0]
S.rim_light((0, 0, 1.2), from_dir=(0.3, 1, 0.7), power=500)
cam = S.camera((0, -3.6, 1.0), (0, 0, 0.9), 40)
q = mocap.Sequence(fps=30); q.add('idle_still')          # real CMU standing idle, not a T-pose
r = mocap.apply(mom, q, start_frame=1, at=(0, 0), heading=0)
r.M = S.rb_lean(r.T, r.M, 8.0); mom.animation_data.action = mocap.write_action(r.T, r.M, r.hips, 1, 'still')
sc.frame_set(46)
for v, (loc, tgt, lens) in {'front': ((0, -3.6, 1.0), (0, 0, 0.88), 40), 'side': ((3.6, 0, 1.0), (0, 0, 0.88), 40)}.items():
    S.aim(cam, loc, tgt, lens); sc.render.filepath = os.path.join(OUT, 'mom_rb_%s.png' % v); bpy.ops.render.render(write_still=True)
head = mom.matrix_world @ mom.pose.bones['Head'].head + Vector((0, 0, 0.07))
S.aim(cam, head + Vector((0, -0.75, 0.02)), head, 70)
sc.render.resolution_x, sc.render.resolution_y = 400, 400
E = {
 'neutral': {},
 'fear': dict(brows_up=1.1, brows_inner_up=0.6, eyes_wide=1.1, jaw_open=0.55, viseme_O=0.25),
 'effort': dict(brows_down=0.9, squint=0.35, lips_press=0.9, frown=0.3),
 'determined': dict(brows_down=0.6, squint=0.25, lips_press=0.6),
 'strike': dict(brows_down=1.0, squint=0.5, lips_press=0.4, jaw_open=0.2, sneer=0.2),
 'concern': dict(brows_inner_up=1.0, frown=0.35, jaw_open=0.15),
 'relief_smile': dict(smile=0.65, cheeks_up=0.3, brows_inner_up=0.35),
 'blink': dict(blink=1.0),
}
K = float(os.environ.get('FACEK', '1.6'))
for i, (n, e) in enumerate(E.items()):
    e2 = {k: v * (K if n != 'blink' else 1) for k, v in e.items()}
    for kb in body.data.shape_keys.key_blocks[1:]: kb.value = 0
    for s_, v_ in RF.weights(e2).items():
        k = [kb for kb in body.data.shape_keys.key_blocks if kb.name.endswith('_' + s_)]
        if k: k[0].value = v_
    sc.render.filepath = os.path.join(OUT, 'face_%d_%s.png' % (i, n)); bpy.ops.render.render(write_still=True)
sys.stdout.flush(); os._exit(0)
