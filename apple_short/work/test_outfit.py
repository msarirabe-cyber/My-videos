import sys, os, bpy, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
from chars import *
s = reset(); daylight(sun_rot=-30)
ny = load_char('cool_man', 'NY'); newyorker_textures(ny); set_action(ny, 'Pose'); ny.ctrl.location=(-0.5,0,0)
mn = load_char('mr_man_walking', 'MN'); minnesotan_outfit(mn); mn.ctrl.location=(0.5,0,0)
s.frame_set(10)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); link(cam); s.camera=cam
cam.data.lens=float(sys.argv[2]); z=float(sys.argv[3]); d=float(sys.argv[4])
cam.location=(float(sys.argv[5]) if len(sys.argv)>5 else 0,-d,z); cam.rotation_euler=(math.radians(90),0,0)
bpy.ops.mesh.primitive_plane_add(size=50); assign(bpy.context.active_object, principled('fl',(0.3,0.3,0.3),0.8))
s.render.resolution_x, s.render.resolution_y = 900, 900; s.cycles.samples=24
s.render.filepath = sys.argv[1]; bpy.ops.render.render(write_still=True)
