"""Side-by-side comparisons (A | B) per expression + full body, and encode the clips (720x1280 frames -> 1080x1920 mp4)."""
import os, subprocess
from PIL import Image, ImageDraw, ImageFont
O = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'outputs')
A, B = os.path.join(O, 'A_makehuman'), os.path.join(O, 'B_coolman')
C = os.path.join(O, 'compare'); os.makedirs(C, exist_ok=True)
try:
    font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 34)
except Exception:
    font = ImageFont.load_default()
def pair(name, out):
    a = Image.open(os.path.join(A, name)).convert('RGB').resize((540, 960), Image.LANCZOS)
    b = Image.open(os.path.join(B, name)).convert('RGB').resize((540, 960), Image.LANCZOS)
    im = Image.new('RGB', (1080, 1020), (20, 20, 20)); im.paste(a, (0, 60)); im.paste(b, (540, 60))
    d = ImageDraw.Draw(im)
    d.text((20, 12), 'A  MakeHuman (MPFB)', fill='white', font=font); d.text((560, 12), 'B  Cool Man + Rigify', fill='white', font=font)
    im.save(os.path.join(C, out))
for e in ('neutral', 'shocked', 'laughing', 'sad'):
    pair(f'face_{e}.png', f'compare_{e}.png')
pair('full_front.png', 'compare_full_front.png'); pair('full_34.png', 'compare_full_34.png')
for d, tag in ((A, 'A_makehuman'), (B, 'B_coolman')):
    fr = os.path.join(d, 'clip_frames')
    if os.path.isdir(fr) and len(os.listdir(fr)) >= 90:
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', '30', '-i', os.path.join(fr, '%04d.png'),
                        '-vf', 'scale=1080:1920:flags=lanczos', '-c:v', 'libx264', '-crf', '17', '-pix_fmt', 'yuv420p',
                        os.path.join(d, f'clip_{tag}.mp4')], check=True)
ca, cb = os.path.join(A, 'clip_A_makehuman.mp4'), os.path.join(B, 'clip_B_coolman.mp4')
if os.path.exists(ca) and os.path.exists(cb):
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', ca, '-i', cb, '-filter_complex',
                    '[0:v]scale=540:960[a];[1:v]scale=540:960[b];[a][b]hstack=inputs=2,pad=1080:1920:0:480:color=0x141414[v]',
                    '-map', '[v]', '-c:v', 'libx264', '-crf', '18', '-pix_fmt', 'yuv420p', os.path.join(C, 'compare_clip.mp4')], check=True)
print('POST DONE')
