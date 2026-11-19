import sys, os, bpy, math, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
from city import *
t0=time.time()
s = reset()
snow = sys.argv[2] == 'snow'
cx, cy = float(sys.argv[3]), float(sys.argv[4])
if snow: overcast()
else: daylight(sun_elev=50, sun_rot=-40)
city, g = load_city((cx, cy), radius=None if not snow else 700, snow=snow)
sw, fp, dt = sidewalks(city, snow=snow)
ax, L = street_axis(fp, dt)
print('AXIS', tuple(ax), L, 'build', time.time()-t0)
if snow: mist((0.72,0.74,0.78), 10, 250, 0.85)
else: mist((0.75,0.82,0.9), 80, 2500, 0.5)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); link(cam); s.camera=cam
mode = sys.argv[5]
yaw = math.atan2(ax.y, ax.x) - math.pi/2
if mode == 'street':
    cam.data.lens = 20
    cam.location = (-ax.x*25, -ax.y*25, 1.7); cam.rotation_euler = (math.radians(95), 0, yaw)
else:
    cam.data.lens = 24
    cam.location = (-ax.x*250, -ax.y*250, 160); cam.rotation_euler = (math.radians(58), 0, yaw)
s.render.resolution_x, s.render.resolution_y = 540, 960; s.cycles.samples=16
s.render.filepath = sys.argv[1]; bpy.ops.render.render(write_still=True)
print('total', time.time()-t0)
