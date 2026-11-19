import bpy, sys, math
sys.path.insert(0, "/home/user/My-videos/lemon_short/work")
from lib import *
from PIL import Image
reset()
ch = import_char(ASSET+"cool_man/scene.gltf", "c", 1.84)
sc = bpy.context.scene
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
cam.location = (2.2, -3.8, 1.2); d = Vector((0,0,0.95)) - cam.location; cam.rotation_euler = d.to_track_quat("-Z","Y").to_euler()
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); sc.collection.objects.link(sun); sun.rotation_euler=(0.6,0.2,0.5); sun.data.energy=3
w = bpy.data.worlds.new("w"); sc.world = w; w.color=(0.4,0.4,0.45)
sc.render.engine="CYCLES"; sc.cycles.samples=4; sc.render.resolution_x=200; sc.render.resolution_y=300
tiles=[]
for an in ("Pose","salute","shakehand","cough"):
    act = [a for n,a in ch["acts"].items() if n.startswith(an)][0]
    ch["arm"].animation_data.action = act
    fr = act.frame_range; print(an, fr)
    for i in range(5):
        f = int(fr[0] + (fr[1]-fr[0])*i/4); sc.frame_set(f)
        p = SCR+f"an_{an}_{i}.png"; sc.render.filepath = p; bpy.ops.render.render(write_still=True); tiles.append(p)
S = Image.new("RGB",(1000,1200))
for k,p in enumerate(tiles): S.paste(Image.open(p).convert("RGB"),((k%5)*200,(k//5)*300))
S.save(SCR+"anims.png")
