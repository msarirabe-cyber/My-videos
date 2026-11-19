import bpy, sys, math
sys.path.insert(0, "/home/user/My-videos/lemon_short/work")
from lib import *
from chars import *
reset()
sc = bpy.context.scene
w = wheeler()
peeps = {}
for i, n in enumerate(PEOPLE):
    c = person(n); c["root"].location.x = (i + 1) * 0.9; peeps[n] = c
w["juice"].default_value = 1.0
for o in w["goofy"]: o.hide_render = False
# cross eyes
from chars import cross_eyes
cross_eyes(w, 1.0)
fl = add_prim("plane", "floor", scale=(30, 30, 1), m=mat("fl", (0.4, 0.4, 0.42), 0.6))
w_ = bpy.data.worlds.new("w"); sc.world = w_; w_.use_nodes = True; w_.node_tree.nodes["Background"].inputs[0].default_value = (0.6, 0.65, 0.75, 1)
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); sc.collection.objects.link(sun); sun.rotation_euler = (0.7, 0.2, 0.4); sun.data.energy = 3
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
sc.render.engine = "CYCLES"; sc.cycles.samples = 24; sc.cycles.use_denoising = True
sc.view_settings.view_transform = "AgX"
bpy.context.view_layer.update()
print("fwd", face_forward(w))
def look(loc, tgt, lens, out, rx=540, ry=960):
    cam.location = loc; d = Vector(tgt) - Vector(loc); cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler(); cam.data.lens = lens
    sc.render.resolution_x, sc.render.resolution_y = rx, ry; sc.render.filepath = SCR + out; bpy.ops.render.render(write_still=True)
hc = bone_world(w, "Head") + Vector((0, 0, 0.08))
f = face_forward(w)
look(hc + f * 0.7 + Vector((0.15, 0, 0.02)), hc, 60, "t_face.png")
look((3.6, -9, 1.2), (3.6, 0, 0.95), 50, "t_lineup.png", 1600, 700)
cc = peeps["cop1"]; hh = bone_world(cc, "Head") + Vector((0,0,0.1)); ff = face_forward(cc)
look(hh + ff*1.0 + Vector((0.4,0,0.1)), hh, 50, "t_cop.png")
look(hc + f*3.2 + Vector((0.8,0,-0.6)), hc - Vector((0,0,0.75)), 50, "t_wbody.png")
