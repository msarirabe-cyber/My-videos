"""Contact sheets (30 frames per sheet, frame number + shot on each) for the frame-by-frame check.
usage: python sheets.py SHORT FRAMES_DIR OUT_DIR"""
import sys, os, glob, importlib
from PIL import Image, ImageDraw, ImageFont
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
short, frames, out = sys.argv[1:4]
sys.path.insert(0, os.path.join(REPO, f'{short}_short'))
T = importlib.import_module(f'{short}_timing')
os.makedirs(out, exist_ok=True)
font = ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-Bold.otf', 15)
fs = sorted(glob.glob(os.path.join(frames, '*.png')))
cols, rows, w = 6, 5, 180
def shot_of(f):
    for k, (a, b) in T.SHOTS.items():
        if a <= f <= b: return k
    return '?'
for i in range(0, len(fs), cols * rows):
    chunk = fs[i:i + cols * rows]
    im0 = Image.open(chunk[0]); h = int(im0.height * w / im0.width)
    sheet = Image.new('RGB', (cols * w, rows * h)); d = ImageDraw.Draw(sheet)
    for j, p in enumerate(chunk):
        f = int(os.path.basename(p)[:4]); x, y = (j % cols) * w, (j // cols) * h
        sheet.paste(Image.open(p).convert('RGB').resize((w, h)), (x, y))
        d.text((x + 3, y + 2), f'{f} {shot_of(f)}', font=font, fill=(255, 255, 0), stroke_width=2, stroke_fill=(0, 0, 0))
    a = int(os.path.basename(chunk[0])[:4]); b = int(os.path.basename(chunk[-1])[:4])
    sheet.save(os.path.join(out, f'sheet_{a:04d}-{b:04d}.png'))
print('sheets', (len(fs) + cols * rows - 1) // (cols * rows))
