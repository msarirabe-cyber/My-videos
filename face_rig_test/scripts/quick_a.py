import bpy, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import look
bpy.ops.wm.open_mainfile(filepath='/home/user/My-videos/assets/characters/makehuman_man/makehuman_man.blend')
from mathutils import Vector
b = bpy.data.objects['Human']
ws=[b.matrix_world@Vector(c) for c in b.bound_box]
print('BBOX', [round(min(v[i] for v in ws),3) for i in range(3)],[round(max(v[i] for v in ws),3) for i in range(3)])
look.render_settings(540, 960, 24); look.stage(); look.lights((0,0,1.5))
cam = look.camera((0,-4.2,1.0),(0,0,0.92), lens=40)
bpy.context.scene.render.filepath='/tmp/claude-0/qa_full.png'; bpy.ops.render.render(write_still=True)
look.aim(cam,(0.25,-0.55,1.68),(0,0,1.63)); cam.data.lens=28
bpy.context.scene.render.filepath='/tmp/claude-0/qa_face.png'; bpy.ops.render.render(write_still=True)
for m in bpy.data.materials: print('MAT', m.name, m.users)
