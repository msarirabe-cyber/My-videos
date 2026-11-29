"""render face close-ups of presets. ~/bpyenv/bin/python expr_test.py -- <blend> <outdir> <spp> <w> <h> preset,preset,..."""
import bpy, sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(os.path.join(HERE, *['..'] * 5))
sys.path.insert(0, HERE); sys.path.insert(0, REPO + '/mocap')
import studio, face_ctl, mocap, pose_cast
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0]); out = a[1]; os.makedirs(out, exist_ok=True)
spp, W, H = int(a[2]), int(a[3]), int(a[4]); presets = a[5].split(',')
rig = bpy.data.objects['NewFool.rig']
seq = mocap.Sequence(fps=30); seq.add('idle_standing', start=0.5, end=2.0)
mocap.apply(rig, seq, start_frame=1, at=(0, 0), heading=0)
pose_cast.strip_fcurves(rig, face_ctl.face_bones())
bpy.context.scene.frame_set(20)
eL = rig.matrix_world @ rig.pose.bones['eye.L'].head; eR = rig.matrix_world @ rig.pose.bones['eye.R'].head
em = (eL + eR) / 2
studio.render_settings(W, H, spp); studio.stage()
studio.camera(em + Vector((0, 0.0, -0.035)), 0.62, 15, em.z + 0.0, 70)
for p in presets:
    face_ctl.pose(rig, p)
    bpy.context.scene.frame_set(20)
    bpy.context.scene.render.filepath = f'{out}/{p}.png'; bpy.ops.render.render(write_still=True)
print('EXPR DONE')
