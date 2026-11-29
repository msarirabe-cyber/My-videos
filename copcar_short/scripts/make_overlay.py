"""IDIOT pop-up (0-1.2 s, allowed exception for idiot videos): bold white text, black outline, red arrow at him."""
from PIL import Image, ImageDraw, ImageFont
W, H = 1080, 1920
im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
d = ImageDraw.Draw(im)
f = ImageFont.truetype("/usr/share/fonts/opentype/inter/InterDisplay-Black.otf", 190) if __import__("os").path.exists("/usr/share/fonts/opentype/inter/InterDisplay-Black.otf") else ImageFont.truetype("/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf", 190)
txt = "IDIOT"
bb = d.textbbox((0, 0), txt, font=f)
x = (W - (bb[2] - bb[0])) // 2; y = 300
d.text((x, y), txt, font=f, fill=(255, 255, 255, 255), stroke_width=14, stroke_fill=(0, 0, 0, 255))
# red arrow from under the text down-left toward his face (left-centre of the frame in the opening close-up)
import math
sx, sy, ex, ey = 640, 560, 470, 860
ang = math.atan2(ey - sy, ex - sx)
for wdt, col in ((44, (0, 0, 0, 255)), (30, (230, 20, 20, 255))):
    d.line([(sx, sy), (ex - 40 * math.cos(ang), ey - 40 * math.sin(ang))], fill=col, width=wdt)
    hl = 95 if wdt == 30 else 115
    pts = [(ex + (8 if wdt == 44 else 0) * math.cos(ang), ey + (8 if wdt == 44 else 0) * math.sin(ang)),
           (ex - hl * math.cos(ang - 0.5), ey - hl * math.sin(ang - 0.5)),
           (ex - hl * math.cos(ang + 0.5), ey - hl * math.sin(ang + 0.5))]
    d.polygon(pts, fill=col)
im.save("overlay/idiot_overlay.png")
im.resize((540, 960), Image.LANCZOS).save("overlay/idiot_overlay_540.png")
print("ok")
