"""checkpoint stills: character lineup in the lot, set wide, props, knob top"""
import bpy, sys, os, math, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scene, shots, anim, mocap, props
from mathutils import Vector
out = sys.argv[-1]; os.makedirs(out, exist_ok=True)
scene.clean()
S = scene.build()
scene.render_settings(res=(1080, 1080), samples=48)
C = S['C']; sc = bpy.context.scene
for k, x in (('fool', 1.5), ('cool', 2.4), ('teen', 3.3), ('granny', 4.2)):
    r, a, m = C[k]
    res = anim.apply_seq(r, a, shots.idle_seq(1.5, 'idle_still', 1.0), 1, at=(x, -4.0), heading=0)
    if k == 'fool':
        shots.fool_hands_relaxed(res); anim.rewrite(res)
sc.frame_set(10)
cam = shots.camera(40)
def shoot(loc, look, lens, name, res=(1080, 1080)):
    sc.render.resolution_x, sc.render.resolution_y = res
    cam.location = Vector(loc); cam.data.lens = lens
    cam.rotation_mode = 'XYZ'; cam.rotation_euler = (Vector(look) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(out, name + '.png'); bpy.ops.render.render(write_still=True)
shoot((2.85, -9.5, 1.2), (2.85, -4, 0.95), 40, 'lineup', (1440, 1080))
for k in C: pass
# set wide (characters moved away)
for k in ('fool', 'cool', 'teen', 'granny'):
    C[k][0].location.z -= 50
shoot((9, -16, 4.0), (-1, -3, 1.0), 24, 'set_wide', (1440, 1080))
# gear stick: knob top (shift pattern) + boot + pedals; keys
knob = np.array(S['gear']['knob'].matrix_world.translation)
A = S['A']
for p in A['parts']:
    if 'Paint' in p.name: pass
shoot(knob + np.array([0.0, 0.03, 0.16]), knob, 50, 'knob_top')
shoot(knob + np.array([0.55, -0.35, 0.45]), knob - np.array([0, 0, 0.3]), 24, 'stick_pedals')
k = S['keys']; k.location = (0, -6, 0.5); k.rotation_euler = (0, 0, 0)
shoot((0.0, -6.22, 0.53), (0, -6, 0.48), 60, 'keys')
