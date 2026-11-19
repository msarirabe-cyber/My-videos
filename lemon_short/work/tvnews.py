"""render the TV news picture: anchor at the desk + inset photo of Wheeler; composited with PIL into tex/tv_news.png"""
import bpy, sys, math
sys.path.insert(0, "/home/user/My-videos/lemon_short/work")
from lib import *
from chars import *
import sets as S
from sets import *
from PIL import Image, ImageDraw, ImageFont, ImageFilter
reset(); sc = bpy.context.scene
base_mats(); col = col_("SETS"); studio(col)
an = person("anchor"); an["root"].location = STUDIO + Vector((0, 0.25, 0))
rest_eval(an); a = dict(fwd=Vector((0, -1, 0)), left=Vector((1, 0, 0)), up=Vector((0, 0, 1)))
for side, sg in (("Left", 1), ("Right", -1)):
    aim_bone(an, side + "Arm", -a["up"] + a["left"] * sg * 0.25 + a["fwd"] * 0.4)
    aim_bone(an, side + "ForeArm", a["fwd"] - a["left"] * sg * 0.35 - a["up"] * 0.15)
    aim_bone(an, side + "Hand", a["fwd"] - a["left"] * sg * 0.3 - a["up"] * 0.2); set_palm(an, side, -a["up"]); curl(an, side, 20, 10)
rot_bone(an, "Head", a["left"], -3)
w = bpy.data.worlds.new("w"); sc.world = w; w.color = (0.05, 0.05, 0.08)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
cam.location = STUDIO + Vector((0.55, -2.9, 1.75)); cam.rotation_euler = (STUDIO + Vector((0.55, 0.25, 1.62)) - cam.location).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = 40
sc.render.engine = "CYCLES"; sc.cycles.samples = 48; sc.cycles.use_denoising = True; sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
sc.render.resolution_x, sc.render.resolution_y = 640, 480
p = SCR + "anchor.png"; sc.render.filepath = p; bpy.ops.render.render(write_still=True)
im = Image.open(p).convert("RGB")
B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
d = ImageDraw.Draw(im)
ins = Image.open(sys.argv[-1]).convert("RGB")
w_, h_ = ins.size; s = min(w_, h_); ins = ins.crop((0, 0, s, s)).resize((240, 240))
im.paste(ins, (380, 60)); d.rectangle((380, 60, 620, 300), outline=(240, 240, 240), width=4)
d.rectangle((0, 360, 640, 430), fill=(170, 10, 10)); d.rectangle((0, 430, 640, 470), fill=(15, 15, 40))
d.text((16, 368), "BREAKING NEWS", font=ImageFont.truetype(B, 26), fill=(255, 255, 255))
d.text((16, 398), "\"INVISIBLE\" BANK ROBBER CAUGHT", font=ImageFont.truetype(B, 24), fill=(255, 230, 120))
d.text((16, 438), "PITTSBURGH  -  CHANNEL 4 NEWS  -  APR 19 1995", font=ImageFont.truetype(B, 18), fill=(220, 220, 220))
d.text((20, 20), "LIVE", font=ImageFont.truetype(B, 26), fill=(255, 40, 40))
# CRT look: scanlines
px = im.load()
for y in range(0, 480, 3):
    for x in range(640):
        r, g, b = px[x, y]; px[x, y] = (int(r * 0.8), int(g * 0.8), int(b * 0.8))
im.save("/home/user/My-videos/lemon_short/work/tex/tv_news.png"); print("TV OK")
