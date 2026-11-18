import bpy, sys, math, time
sys.path.insert(0, "/home/user/My-videos/gas_short/work")
from lib import *; from chars import *; from set_build import *
from mathutils import Vector
import os
OUT = "/home/user/My-videos/gas_short/outputs/stage2_stills/"; os.makedirs(OUT, exist_ok=True)
reset()
sc = bpy.context.scene
P = build_all(); W = night_world()
C = dict(clerk=clerk("clerk", 1), clerk2=clerk("clerk2", 2), rob1=robber("rob1", 1), rob2=robber("rob2", 2), manager=manager("manager"))
def act(ch, prefix, frame):
    a = [v for k, v in ch["acts"].items() if k.startswith(prefix)][0]
    ch["arm"].animation_data.action = a; sc.frame_set(int(frame)); return a
# clerk sitting on stool behind counter facing -x
c = C["clerk"]; c["root"].rotation_euler = (0, 0, -math.pi / 2); act(c, "sit", 30)
bpy.context.view_layer.update()
hip = bone_world(c, "Hips"); knee = bone_world(c, "LeftLeg")
c["root"].location += Vector((21.4 - hip.x, -2.9 - hip.y, 0.73 - (hip.z - 0.12)))
for o in ("stool_seat", "stool_leg", "stool_base"): pass
# clerk2 standing behind counter in station 2
c2 = C["clerk2"]; c2["root"].rotation_euler = (0, 0, -math.pi / 2); c2["root"].location = (21.4, 190 - 2.6, 0); act(c2, "Pose", 10)
# lineup outside for character stills
for i, (k, x) in enumerate((("rob1", 8.0), ("rob2", 8.0), ("manager", 8.0))):
    pass
r1 = C["rob1"]; r1["root"].location = (7.5, -0.6, 0); r1["root"].rotation_euler = (0, 0, -math.pi / 2); act(r1, "mixamo", 5)
r2 = C["rob2"]; r2["root"].location = (7.5, 0.6, 0); r2["root"].rotation_euler = (0, 0, -math.pi / 2)
r2["arm"].animation_data.action = r1["arm"].animation_data.action and [v for k, v in r2["acts"].items()][0]
m = C["manager"]; m["root"].location = (19.0, -1.0, 0); m["root"].rotation_euler = (0, 0, -math.pi / 2)
m["arm"].animation_data.action = None
ax = char_axes(m)
for side, sg in (("Left", 1), ("Right", -1)):
    aim_bone(m, side + "Arm", -ax["up"] + ax["left"] * sg * 0.26 + ax["fwd"] * 0.04)
    aim_bone(m, side + "ForeArm", -ax["up"] + ax["left"] * sg * 0.14 + ax["fwd"] * 0.3)
sc.frame_set(12)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
sc.render.engine = "CYCLES"; sc.cycles.samples = int(sys.argv[-2]); sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 1080 // int(sys.argv[-1]), 1920 // int(sys.argv[-1])
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = -0.3
def look(loc, tgt, lens=28):
    cam.location = loc; d = Vector(tgt) - Vector(loc); cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler(); cam.data.lens = lens
def head(ch): return (bone_world(ch, "Head") + bone_world(ch, "HeadTop_End")) / 2
shots = {
 "exterior": ((-6, -16, 3.0), (14, 1, 2.5), 22),
 "interior": ((16.6, 4.5, 2.4), (22.5, -3.2, 1.0), 20),
 "clerk": (tuple(head(c) + Vector((-1.3, 0.35, -0.05))), tuple(head(c) - Vector((0, 0, 0.35))), 35),
 "clerk2": (tuple(head(c2) + Vector((-1.6, 0.5, -0.1))), tuple(head(c2) - Vector((0, 0, 0.45))), 35),
 "robbers": ((4.6, 0, 1.4), (7.5, 0, 1.0), 28),
 "manager": (tuple(head(m) + Vector((-1.5, 0.3, -0.4))), tuple(head(m) - Vector((0, 0, 0.6))), 35),
 "subscribe_in": ((17.2, -0.5, 1.9), (24.9, -4.0, 2.3), 24),
 "subscribe": ((-3, -52, 2.0), (-9, -40, 5.0), 30),
 "station2": ((-5, 170, 3.0), (14, 191, 2.5), 22),
}
only = sys.argv[-3].split(",")
for k, (loc, tgt, lens) in shots.items():
    if only != ["all"] and k not in only: continue
    look(loc, tgt, lens); sc.render.filepath = OUT + f"still_{k}.png"
    t = time.time(); bpy.ops.render.render(write_still=True); print("STILL", k, round(time.time() - t, 1))
bpy.ops.wm.save_as_mainfile(filepath=SCR + "stills.blend")
