import sys, os, bpy, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
from chars import *
s = reset(); daylight(sun_rot=-30)
c = load_char(sys.argv[2], 'C')
if sys.argv[2]=='cool_man': newyorker_textures(c)
else: minnesotan_outfit(c)
set_action(c, sys.argv[3])
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); link(cam); s.camera=cam
cam.data.lens=35; cam.location=(1.2,-3.6,1.1); cam.rotation_euler=(math.radians(88),0,math.radians(18))
bpy.ops.mesh.primitive_plane_add(size=50); assign(bpy.context.active_object, principled('fl',(0.3,0.3,0.3),0.8))
s.render.resolution_x, s.render.resolution_y = 300, 450; s.cycles.samples=8
from PIL import Image
fr=[int(x) for x in sys.argv[4].split(',')]
sheet=Image.new('RGB',(300*len(fr),450))
for i,f in enumerate(fr):
    s.frame_set(f); s.render.filepath=f'/tmp/claude-0/-home-user-My-videos/cb9c0dd1-0c6d-5d38-84b2-a5cf88fb6c99/scratchpad/_f.png'; bpy.ops.render.render(write_still=True)
    sheet.paste(Image.open(s.render.filepath),(300*i,0))
sheet.save(sys.argv[1])
