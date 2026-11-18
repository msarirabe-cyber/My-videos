import bpy, sys, math
sys.path.insert(0, "/home/user/My-videos/gas_short/work")
from lib import *; from chars import *
reset()
cs = [clerk("clerk", 1), clerk("clerk2", 2), robber("rob1", 1), robber("rob2", 2), manager("manager")]
for i, c in enumerate(cs):
    c["root"].location.x = (i - 2) * 1.1
    print(c["name"], "fwd", face_forward(c), "rest-arm-dir", (bone_world(c, "LeftForeArm") - bone_world(c, "LeftArm")).normalized())
sc = bpy.context.scene
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
cam.location = (0, float(sys.argv[-1]) * 7, 1.0); cam.rotation_euler = (math.radians(90), 0, math.radians(0 if float(sys.argv[-1]) < 0 else 180)); cam.data.lens = 40
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); sc.collection.objects.link(sun); sun.rotation_euler = (0.7, 0.3, 0.4); sun.data.energy = 3
w = bpy.data.worlds.new("w"); sc.world = w; w.color = (0.35, 0.35, 0.4)
sc.render.engine = "CYCLES"; sc.cycles.samples = 16; sc.render.resolution_x = 1200; sc.render.resolution_y = 600
sc.render.filepath = SCR + "chars_%s.png" % ("front" if float(sys.argv[-1]) < 0 else "back"); bpy.ops.render.render(write_still=True)
