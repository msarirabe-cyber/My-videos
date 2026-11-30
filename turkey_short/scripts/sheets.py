"""contact sheets from the final video: every frame at 360x640, 30 per sheet (6x5), frame numbers on each.
    python3 sheets.py outputs/turkey_final.mp4 qa/sheets"""
import sys, os, subprocess, glob
from PIL import Image, ImageDraw
src, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
tmp = os.path.join(out, '_f'); os.makedirs(tmp, exist_ok=True)
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', src, '-vf', 'scale=360:640', os.path.join(tmp, '%04d.png')], check=True)
fs = sorted(glob.glob(os.path.join(tmp, '*.png')))
for s in range(0, len(fs), 30):
    W = Image.new('RGB', (360 * 6, 640 * 5), 'black')
    for i, f in enumerate(fs[s:s + 30]):
        im = Image.open(f); d = ImageDraw.Draw(im)
        n = int(os.path.basename(f)[:4]); d.rectangle((0, 0, 120, 22), fill=(0, 0, 0)); d.text((4, 4), f'f{n} {(n - 1) / 30:.2f}s', fill=(255, 255, 0))
        W.paste(im, ((i % 6) * 360, (i // 6) * 640))
    W.save(os.path.join(out, f'sheet_{s + 1:04d}.jpg'), quality=85)
for f in fs:
    os.remove(f)
os.rmdir(tmp)
print('sheets', (len(fs) + 29) // 30)
