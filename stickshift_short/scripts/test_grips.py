"""stills: wheel grip, gear knob grip (Fool in the driver seat)"""
import bpy, sys, os, math, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scene, carpose, anim, setbuild as sb
from mathutils import Vector
out = sys.argv[-1]
scene.clean()
S = scene.build(chars_wanted=('fool',), car_b=False, shop=False)
scene.render_settings(res=(800, 800), samples=32)
A = S['A']; r, a, m = S['C']['fool']
N = 40
res = carpose.seated(r, a, A, 'driver', 1, N)
w = np.ones(N)
W = S['wheel']; c, n, rad = W['center'], W['normal'], W['radius']
up = np.array([0, 0, 1.0]); up = up - (up @ n) * n; up /= np.linalg.norm(up)
left = np.cross(n, up)          # driver's left in car-local
if left[0] < 0: left = -left
ur = math.cos(math.radians(60)) * up + math.sin(math.radians(60)) * left
rim = c + rad * ur
wrist = rim - ur * 0.085 + n * 0.035
carpose.hand_on(res, 'Left', carpose.L2W(A, wrist), carpose.L2Wdir(A, ur), carpose.L2Wdir(A, -n), w)
carpose.blend_curls(res, 'Left', 'rim', 'rim', w)
# right hand on the knob
knob = np.array(S['gear']['knob'].matrix_world.translation)
fd = carpose.L2Wdir(A, (0, -1, 0)); dn = np.array([0, 0, -1.0])
wr = knob - fd * 0.075 + np.array([0, 0, 0.026 + 0.03])
carpose.hand_on(res, 'Right', wr, fd + np.array([0, 0, -0.25]), dn, w)
carpose.blend_curls(res, 'Right', 'knob', 'knob', w)
anim.rewrite(res)
sc = bpy.context.scene; sc.frame_set(10)
cd = bpy.data.cameras.new('c'); cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam); sc.camera = cam
def shoot(loc, look, lens, name):
    cam.location = Vector(loc); cd.lens = lens
    cam.rotation_euler = (Vector(look) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = out + name + '.png'; bpy.ops.render.render(write_still=True)
rimw = carpose.L2W(A, rim)
shoot(carpose.L2W(A, (0.9, -0.25, 1.05)), carpose.L2W(A, (0.3, -0.5, 0.8)), 24, '_driver')
shoot(rimw + carpose.L2Wdir(A, n * 0.25 + up * 0.12 + left * 0.10), rimw, 40, '_wheelgrip')
shoot(knob + carpose.L2Wdir(A, (0.25, 0.10, 0.18)), knob, 40, '_knobgrip')
