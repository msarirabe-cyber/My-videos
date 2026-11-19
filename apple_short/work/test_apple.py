import sys, os, bpy, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
from props import *
s = reset(); daylight()
a = apple(1.0); a.rotation_euler.z = 0
for i,(x,rx) in enumerate([(-0.8,0),(0.0,90),(0.8,180)]):
    b = apple(0.6, f'a{i}'); b.location=(x,0,0); b.rotation_euler=(math.radians(rx) if i==1 else 0,0,math.radians(rx))
bpy.data.objects.remove(a)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); link(cam); s.camera=cam
cam.location=(0,-3,0.6); cam.rotation_euler=(math.radians(85),0,0); cam.data.lens=40
bpy.ops.mesh.primitive_plane_add(size=20); assign(bpy.context.active_object, principled('f',(0.5,0.5,0.5)))
s.render.resolution_x, s.render.resolution_y = 900, 450; s.cycles.samples=16
s.render.filepath=sys.argv[1]; bpy.ops.render.render(write_still=True)
