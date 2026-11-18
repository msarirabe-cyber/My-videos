import bpy, sys
sys.path.insert(0, "/home/user/My-videos/gas_short/work")
from lib import *
reset()
ch = import_char(ASSET+"cool_man/scene.gltf", "clerk")
sc = bpy.context.scene
act_name = sys.argv[-1]
act = [a for n,a in ch["acts"].items() if n.startswith(act_name)][0]
ch["arm"].animation_data.action = act
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
cam.location = (3.2, -3.2, 1.2); cam.rotation_euler = (math.radians(85), 0, math.radians(45))
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); sc.collection.objects.link(sun); sun.rotation_euler=(0.6,0.2,0.5); sun.data.energy=3
w = bpy.data.worlds.new("w"); sc.world = w; w.color=(0.3,0.3,0.35)
sc.render.engine="CYCLES"; sc.cycles.samples=8; sc.render.resolution_x=270; sc.render.resolution_y=360
fr = act.frame_range; n=8
for i in range(n):
    f = int(fr[0] + (fr[1]-fr[0])*i/(n-1)); sc.frame_set(f)
    sc.render.filepath = SCR+f"anim_{act_name}_{i}.png"; bpy.ops.render.render(write_still=True)
print("range", fr)
