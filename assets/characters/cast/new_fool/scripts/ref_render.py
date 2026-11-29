"""Render The Fool reference (assets/characters/new_fool/new_fool.blend = The Fool's own model, smoothed, brown hair,
natural skin - the owner-approved look) in the shared studio: body + head, front / 3-4 / side / back.
    ~/bpyenv/bin/python ref_render.py -- <outdir> [samples]"""
import bpy, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..', '..'))
sys.path.insert(0, HERE); sys.path.insert(0, REPO + '/mocap')
sys.path.insert(0, REPO + '/assets/characters/new_fool/scripts')
import studio, mocap
a = sys.argv[sys.argv.index('--') + 1:]
out = a[0]; spp = int(a[1]) if len(a) > 1 else 32
os.makedirs(out, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=REPO + '/assets/characters/new_fool/new_fool.blend')
arm = bpy.data.objects['NewFool']
seq = mocap.Sequence(fps=30); seq.add('idle_standing', start=0.5, end=3.0)
res = mocap.apply(arm, seq, start_frame=1, at=(0, 0), heading=0)
import fool_tools
fool_tools.arms_out(arm, res); fool_tools.ground(arm, res)
bpy.context.scene.frame_set(20)
eL = bpy.data.objects['NewFool.eye_L'].matrix_world.translation
eR = bpy.data.objects['NewFool.eye_R'].matrix_world.translation
em = (eL + eR) / 2
print('REF eye mid', tuple(round(x, 3) for x in em), 'eye sep', round((eL - eR).length, 3))
studio.render_settings(720, 1280, spp)
studio.stage()
from mathutils import Vector
hc = em + Vector((0, 0.03, 0.0))
for v in ('front', '34', 'side', 'back'):
    studio.body_cam(v)
    bpy.context.scene.render.filepath = f'{out}/ref_body_{v}.png'; bpy.ops.render.render(write_still=True)
    studio.head_cam(v, hc)
    bpy.context.scene.render.filepath = f'{out}/ref_head_{v}.png'; bpy.ops.render.render(write_still=True)
print('REF DONE')
