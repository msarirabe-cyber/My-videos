"""Fast iteration render of the New Fool head/body in the shared studio, same cameras as ref_render.py.
    ~/bpyenv/bin/python quick_compare.py -- <in.blend> <outdir> <samples> [views csv] [head|body|both]"""
import bpy, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..', '..'))
sys.path.insert(0, HERE); sys.path.insert(0, REPO + '/mocap')
import studio, mocap, look_fool, face, pose_cast
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]
src, out, spp = a[0], a[1], int(a[2])
views = a[3].split(',') if len(a) > 3 else ['front', '34', 'side']
what = a[4] if len(a) > 4 else 'both'
os.makedirs(out, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=src)
rig = bpy.data.objects['NewFool.rig']
if not rig.get('looked'):
    look_fool.apply(rig)
look_fool.set_outfit(rig, os.environ.get('OUTFIT', 'fool'))
seq = mocap.Sequence(fps=30); seq.add('idle_standing', start=0.5, end=3.0)
res = mocap.apply(rig, seq, start_frame=1, at=(0, 0), heading=0)
fb = set()
for u in face.load_units().values():
    fb |= set(u)
pose_cast.strip_fcurves(rig, fb)
pose_cast.relax_hands(rig)
bpy.context.scene.frame_set(20)
face.set_expression(rig, os.environ.get('EXPR', 'neutral'))
eL = rig.matrix_world @ rig.pose.bones['eye.L'].head
eR = rig.matrix_world @ rig.pose.bones['eye.R'].head
em = (eL + eR) / 2
print('NF eye mid', tuple(round(x, 3) for x in em), 'eye sep', round((eL - eR).length, 3))
studio.render_settings(720, 1280, spp); studio.stage()
hc = em + Vector((0, 0.03, 0.0))
for v in views:
    if what in ('both', 'body'):
        studio.body_cam(v)
        bpy.context.scene.render.filepath = f'{out}/nf_body_{v}.png'; bpy.ops.render.render(write_still=True)
    if what in ('both', 'head'):
        studio.head_cam(v, hc)
        bpy.context.scene.render.filepath = f'{out}/nf_head_{v}.png'; bpy.ops.render.render(write_still=True)
print('QC DONE')
