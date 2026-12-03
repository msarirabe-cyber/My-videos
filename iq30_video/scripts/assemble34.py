"""collect the rendered low-res frames of every shot (frame numbers are global), PS1 post to 1920x1080
(nearest upscale + 15-bit dither) and contact sheets (30 frames each, frame numbers on them).
usage: python3 assemble34.py RENDER_DIR OUT_DIR"""
import sys, os, glob, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw
import ps1
R, O = sys.argv[1], sys.argv[2]
os.makedirs(O + '/hd', exist_ok=True); os.makedirs(O + '/sheets', exist_ok=True)
order = ['out_x_1', 'out_x_116', 'out_4a_230', 'out_4b_300', 'out_5_397', 'out_6_447', 'out_7a_542', 'out_7b_647', 'out_8_690', 'out_9_803', 'out_10a_899', 'out_10b_928', 'out_11_1045', 'out_12_1136']
frames = {}
for d in order:
    for f in glob.glob(f'{R}/{d}/lo/*.png'): frames[int(os.path.basename(f)[:4])] = f
N = max(frames); missing = [i for i in range(1, N + 1) if i not in frames]
print('frames', len(frames), 'max', N, 'missing', missing[:20])
for i in range(1, N + 1):
    if i in frames: ps1.post(frames[i], f'{O}/hd/{i:04d}.png', (1920, 1080))
# contact sheets at 320x180 (the 360-p check size for 16:9), 30 per sheet
for s0 in range(1, N + 1, 30):
    W = Image.new('RGB', (320 * 6, 180 * 5), (0, 0, 0)); d = ImageDraw.Draw(W)
    for k, i in enumerate(range(s0, min(N + 1, s0 + 30))):
        if i not in frames: continue
        im = Image.open(f'{O}/hd/{i:04d}.png').resize((320, 180)); W.paste(im, ((k % 6) * 320, (k // 6) * 180))
        d.text(((k % 6) * 320 + 4, (k // 6) * 180 + 3), str(i), fill=(255, 255, 0))
    W.save(f'{O}/sheets/sheet_{s0:04d}.jpg', quality=85)
print('done')
