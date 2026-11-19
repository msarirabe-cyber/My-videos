import sys, os, bpy, math, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
from city import *
from props import *
t0=time.time()
s = reset(); overcast()
c=(float(sys.argv[2]), float(sys.argv[3]))
city, g = load_city(c, radius=600, snow=True)
sw, fp, dt = sidewalks(city, snow=True)
sb = snowbanks(dt)
ax, L = street_axis(fp, dt)
print('AXIS', tuple(ax), L)
mist((0.74,0.76,0.8), 15, 260, 0.9)
falling_snow((0,0,0), (40,40,14), 8000)
yaw = math.atan2(ax.y, ax.x) - math.pi/2
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); link(cam); s.camera=cam
cam.data.lens = 22
cam.location = (-ax.x*15, -ax.y*15, 1.6); cam.rotation_euler = (math.radians(92), 0, yaw)
s.render.resolution_x, s.render.resolution_y = 540, 960; s.cycles.samples=16
s.frame_set(10)
s.render.filepath = sys.argv[1]; bpy.ops.render.render(write_still=True)
print('total', time.time()-t0)
