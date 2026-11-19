import sys, os, bpy, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
from city import *
s = reset(); daylight()
city, g = load_city((-8.58, -3.5))
sw, fp, dt = sidewalks(city)
print('splines', len(sw.data.splines))
city.hide_render = True
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); link(cam); s.camera=cam
cam.data.type='ORTHO'; cam.data.ortho_scale=400; cam.location=(0,0,300)
s.render.resolution_x=s.render.resolution_y=600; s.cycles.samples=4
s.render.filepath=sys.argv[1]; bpy.ops.render.render(write_still=True)
