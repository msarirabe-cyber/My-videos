import sys, os, bpy, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
from chars import *
s = reset(); daylight(sun_rot=-30)
c = load_char('cool_man', 'NY'); newyorker_textures(c)
set_action(c, None)
add_arm_ik(c, 'L'); add_arm_ik(c, 'R')
curl = float(sys.argv[2]); up_sign=float(sys.argv[3]); along=float(sys.argv[4]); out=float(sys.argv[5])
f = 1
key_ik(c, 'L', f, wrist=(0.2, 0.0, 0.97), fingers=(0.05, -0.05, -1), palm=(-1, 0, 0), pole=(0.3, 0.6, 1.2))
key_ik(c, 'R', f, wrist=(-0.16, -0.25, 1.12), fingers=(0.4, -0.75, 0.3), palm=(0.8, 0.3, 0.2), pole=(-0.5, 0.4, 1.0))
key_fingers(c, 'R', f, {'Index': (curl, curl, curl*0.7), 'Middle': (curl, curl, curl*0.7), 'Ring': (curl, curl, curl*0.7), 'Pinky': (curl, curl, curl*0.7), 'Thumb': (curl*0.2, curl*0.4, curl*0.3)})
key_fingers(c, 'L', f, {'Index': (15, 20, 10), 'Middle': (18, 22, 10), 'Ring': (20, 24, 10), 'Pinky': (22, 25, 10), 'Thumb': (5, 10, 5)})
s.frame_set(f)
cup = coffee_cup()
grip_cup(c, cup, 'R', along, out, up_sign)
s.frame_set(f)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); link(cam); s.camera=cam
from PIL import Image
hw = bone_world(c,'RightHand').translation
views = [((hw.x+0.0,hw.y-0.6,hw.z+0.05),(88,0,0),50),((hw.x-0.5,hw.y-0.3,hw.z+0.1),(85,0,-60),50),((hw.x+0.4,hw.y-0.4,hw.z+0.15),(80,0,45),50)]
sheet=Image.new('RGB',(1200,500))
bpy.ops.mesh.primitive_plane_add(size=50); assign(bpy.context.active_object, principled('fl',(0.3,0.3,0.3),0.8))
for i,(loc,rot,lens) in enumerate(views):
    cam.location=loc; cam.rotation_euler=[math.radians(a) for a in rot]; cam.data.lens=lens
    s.render.resolution_x, s.render.resolution_y = 400, 500; s.cycles.samples=8
    s.render.filepath='/tmp/claude-0/-home-user-My-videos/cb9c0dd1-0c6d-5d38-84b2-a5cf88fb6c99/scratchpad/_p.png'; bpy.ops.render.render(write_still=True)
    sheet.paste(Image.open(s.render.filepath),(400*i,0))
sheet.save(sys.argv[1])
