import bpy, sys, math
sys.path.insert(0, "/home/user/My-videos/lemon_short/work")
from lib import *
from chars import *
from PIL import Image
reset(); sc = bpy.context.scene
w = wheeler(); v = person("viewer"); v["root"].location.x = 1.5
fk = face_keys(w, w["head"], w["teeth"])
vbody = [m for m in v["meshes"] if len(m.data.vertices) == 9904][0]
vteeth = [m for m in v["meshes"] if len(m.data.vertices) == 106][0]
mp = mouth_from_eyes(v, vbody); print("MOUTH", mp, bone_world(v,"LeftEye"))
vk = face_keys(v, vbody, None, scale=1.0, mouth_pt=mp, half_w=0.022, cav_depth=0.03)
w_ = bpy.data.worlds.new("w"); sc.world = w_; w_.color = (0.6, 0.62, 0.66)
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); sc.collection.objects.link(sun); sun.rotation_euler = (0.9, 0.1, 0.3); sun.data.energy = 3
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
sc.render.engine = "CYCLES"; sc.cycles.samples = 16; sc.cycles.use_denoising = True; sc.view_settings.view_transform = "AgX"
sc.render.resolution_x, sc.render.resolution_y = 300, 300
tiles = []
for ch, keys in ((w, fk), (v, vk)):
    hc = bone_world(ch, "Head") + Vector((0, 0, 0.07)); f = face_forward(ch)
    cam.location = hc + f * 0.55 + Vector((0.12, 0, 0)); cam.rotation_euler = (hc - cam.location).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = 70
    for name in ("Basis", "smile", "smirk", "jaw", "oh"):
        for kb in keys.key_blocks[1:]: kb.value = 0
        if name != "Basis": keys.key_blocks[name].value = 1.0
        p = SCR + f"face_{ch['name']}_{name}.png"; sc.render.filepath = p; bpy.ops.render.render(write_still=True); tiles.append(p)
S = Image.new("RGB", (1500, 600))
for k, p in enumerate(tiles): S.paste(Image.open(p).convert("RGB"), ((k % 5) * 300, (k // 5) * 300))
S.save(SCR + "faces.png")
