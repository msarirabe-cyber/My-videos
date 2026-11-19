import sys, os, bpy, math, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shots
from shots import *
s = reset(); daylight(sun_rot=-30)
c = mn_char({})
place(c, Vector((0,0,0)), Vector((0,-1,0)))   # faces -Y (toward camera at -Y)
P = json.loads(sys.argv[2])
key_ik(c, 'R', 1, wrist=P['w'], fingers=P['f'], palm=P['p'], pole=P.get('pole', (-0.55, 0.15, 1.0)))
key_fingers(c, 'R', 1, P['c'])
arm_down(c, 'L', 1, kind='MN')
s.frame_set(1)
ti = finger_tip(c, 'R', 'Index'); tt = finger_tip(c, 'R', 'Thumb')
print('TIPS', tuple(round(x,3) for x in ti), tuple(round(x,3) for x in tt), 'gap', round((ti-tt).length,4))
tiny = apple(TINY_H, 'tiny'); apple_material_punch(tiny, 1.5, 1.0)
mid = (ti + tt) / 2; d = (ti - tt).normalized()
zc = Vector((0, 0, 1)); xc = (d - zc * zc.dot(d)).normalized(); yc = zc.cross(xc)
M = Matrix((xc, yc, zc)).transposed().to_4x4(); M.translation = mid - zc * TINY_H * 0.45
tiny.matrix_world = M @ Matrix.Scale(TINY_H, 4)
cam, tgt = make_cam(50)
hw = bone_world(c, 'RightHand').translation
from PIL import Image
sheet = Image.new('RGB', (1200, 500))
for i, off in enumerate([(0, -0.7, 0.05), (-0.5, -0.45, 0.05), (0.25, -0.6, 0.25)]):
    cam.location = mid + Vector(off); tgt.location = mid; s.frame_set(1)
    s.render.resolution_x, s.render.resolution_y = 400, 500; s.cycles.samples = 12; s.render.use_motion_blur = False
    s.render.filepath = '/tmp/claude-0/-home-user-My-videos/cb9c0dd1-0c6d-5d38-84b2-a5cf88fb6c99/scratchpad/_q.png'; bpy.ops.render.render(write_still=True)
    sheet.paste(Image.open(s.render.filepath), (400 * i, 0))
sheet.save(sys.argv[1])
