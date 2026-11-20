"""Contact sheets: N frames per sheet with frame numbers. usage: sheets.py <frames_dir> <out_prefix> [per_sheet] [cols] [step] [start] [end]"""
import sys, glob, os, re
from PIL import Image, ImageDraw, ImageFont
d, outp = sys.argv[1], sys.argv[2]
per = int(sys.argv[3]) if len(sys.argv) > 3 else 30
cols = int(sys.argv[4]) if len(sys.argv) > 4 else 6
step = int(sys.argv[5]) if len(sys.argv) > 5 else 1
fs = sorted(glob.glob(os.path.join(d, "f_*.png")))
if len(sys.argv) > 7:
    a, b = int(sys.argv[6]), int(sys.argv[7])
    fs = [f for f in fs if a <= int(re.findall(r"(\d+)", os.path.basename(f))[0]) <= b]
fs = fs[::step]
F = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 22)
W = 240
for si in range(0, len(fs), per):
    chunk = fs[si:si + per]
    im0 = Image.open(chunk[0]); h = int(W * im0.height / im0.width)
    rows = (len(chunk) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * W, rows * h), "black"); dr = ImageDraw.Draw(sheet)
    for i, f in enumerate(chunk):
        im = Image.open(f).convert("RGB").resize((W, h))
        x, y = (i % cols) * W, (i // cols) * h
        sheet.paste(im, (x, y))
        n = re.findall(r"(\d+)", os.path.basename(f))[0]
        dr.rectangle([x, y, x + 62, y + 26], fill="black"); dr.text((x + 3, y + 1), n, font=F, fill="yellow")
    sheet.save("%s_%02d.png" % (outp, si // per))
    print("%s_%02d.png" % (outp, si // per))
