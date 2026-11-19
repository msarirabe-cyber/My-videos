"""contact sheets: 30 frames per sheet (6x5), frame number + time + shot on each. usage: sheets.py <frames_dir> <out_dir>"""
import sys, os, glob, json
from PIL import Image, ImageDraw, ImageFont
src, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
ov = json.load(open("/home/user/My-videos/lemon_short/work/overlay_data.json"))
fs = sorted(glob.glob(os.path.join(src, "*.png"))); W, H = 150, 267
font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 15)
for k in range(0, len(fs), 30):
    sheet = Image.new("RGB", (W * 6, H * 5), (20, 20, 20))
    for i, p in enumerate(fs[k:k + 30]):
        fr = int(os.path.basename(p)[:4]); im = Image.open(p).convert("RGB").resize((W, H)); d = ImageDraw.Draw(im)
        d.text((3, 3), f"{fr} {(fr - 1) / 24:.2f}s {ov.get(str(fr), {}).get('shot', '')}", font=font, fill=(255, 255, 0), stroke_width=2, stroke_fill=(0, 0, 0))
        sheet.paste(im, ((i % 6) * W, (i // 6) * H))
    sheet.save(os.path.join(out, f"sheet_{k // 30 + 1:02d}.jpg"), quality=88)
print("sheets", (len(fs) + 29) // 30)
