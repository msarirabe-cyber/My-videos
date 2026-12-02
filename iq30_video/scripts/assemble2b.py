"""assemble scene 2B: PS1 frames -> 960x540 mp4 with the mix; 1920x1080 nearest-neighbour upscale; contact sheets.
usage: python assemble2b.py FRAMEDIR OUTDIR [first last]"""
import sys, os, subprocess, glob
from PIL import Image, ImageDraw
FR, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
a, b = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (1, 322)
HERE = os.path.dirname(os.path.abspath(__file__)); MIX = os.path.join(HERE, '..', 'audio', 'scene2b_mix.wav')
lst = os.path.join(OUT, 'frames.txt')
with open(lst, 'w') as f:
    for i in range(a, b + 1):
        f.write(f"file '{os.path.abspath(os.path.join(FR, f'ps1_{i:04d}.png'))}'\nduration {1/24:.6f}\n")
t0 = (a - 1) / 24; dur = (b - a + 1) / 24
name = 'scene2b' if (a, b) == (1, 322) else f'scene2b_{a}_{b}'
v540 = os.path.join(OUT, f'{name}_960x540.mp4'); v1080 = os.path.join(OUT, f'{name}_1920x1080.mp4')
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-ss', f'{t0}', '-t', f'{dur}', '-i', MIX,
                '-r', '24', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '16', '-c:a', 'aac', '-b:a', '192k', '-shortest', v540], check=True)
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', v540, '-vf', 'scale=1920:1080:flags=neighbor', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '16', '-c:a', 'copy', v1080], check=True)
# contact sheets: 30 frames per sheet (6 x 5), 320x180 each, frame numbers
frames = list(range(a, b + 1)); sheets = []
for k in range(0, len(frames), 30):
    W = Image.new('RGB', (6 * 320, 5 * 180))
    for j, fnum in enumerate(frames[k:k + 30]):
        im = Image.open(os.path.join(FR, f'ps1_{fnum:04d}.png')).convert('RGB').resize((320, 180))
        d = ImageDraw.Draw(im); d.rectangle((0, 0, 44, 14), fill=(0, 0, 0)); d.text((3, 2), str(fnum), fill=(255, 255, 0))
        W.paste(im, ((j % 6) * 320, (j // 6) * 180))
    p = os.path.join(OUT, f'sheet_{fnum:04d}.jpg'); W.save(p, quality=85); sheets.append(p)
print(v540, v1080, len(sheets), 'sheets')
