import bpy, sys, math
sys.path.insert(0,'/home/user/My-videos/mocap'); sys.path.insert(0,'/home/user/My-videos/mocap/examples')
import scene_utils as su
from mathutils import Vector
su.clear()
cam=su.stage(res=(900,700),samples=16)
A='/home/user/My-videos/assets/characters/'
r1,a1,m1=su.import_character(A+'mr_man_walking/scene.gltf',1.78,at=(-0.5,0,0))
r2,a2,m2=su.import_character(A+'cool_man/scene.gltf',1.80,at=(0.5,0,0))
for m in m1+m2: print(m.name,[s.name for s in m.material_slots], len(m.data.vertices), m.data.shape_keys and [k.name for k in m.data.shape_keys.key_blocks][:60])
print([b.name for b in a1.data.bones][:80])
print([b.name for b in a2.data.bones][:80])
su.aim(cam,(0,0,0.95),4.2,0,5,40)
bpy.context.scene.render.filepath='/tmp/claude-0/look/chars.png'; bpy.ops.render.render(write_still=True)
su.aim(cam,(0,0,1.6),1.6,0,0,50)
bpy.context.scene.render.filepath='/tmp/claude-0/look/chars_face.png'; bpy.ops.render.render(write_still=True)
