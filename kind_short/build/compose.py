"""frames + title + sound -> mp4.   python compose.py <frames dir> <audio.wav> <out.mp4> <shots e.g. 0,1> [max_seconds] [scale WxH]
The title 'Be kind for no reason' (white bold, black outline) sits at the top for the whole video."""
import sys, os, glob, subprocess
from PIL import Image, ImageDraw, ImageFont
src, wav, out = sys.argv[1:4]; shots = [int(v) for v in sys.argv[4].split(',')]
maxs = float(sys.argv[5]) if len(sys.argv) > 5 else 1e9
scale = sys.argv[6] if len(sys.argv) > 6 else None
tmp = os.path.join(src, '_seq'); os.makedirs(tmp, exist_ok=True)
for f in glob.glob(tmp + '/*.png'): os.remove(f)
FONT = '/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf'
n = 0; title = None
for k in shots:
    for f in sorted(glob.glob(os.path.join(src, f's{k}_*.png'))):
        if n >= maxs * 30: break
        im = Image.open(f).convert('RGB')
        if title is None:
            W, H = im.size
            title = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(title)
            size = int(W * 0.082); font = ImageFont.truetype(FONT, size)
            txt = 'Be kind for no reason'
            tw = d.textlength(txt, font=font)
            d.text(((W - tw) / 2, H * 0.085), txt, font=font, fill=(255, 255, 255, 255), stroke_width=max(2, int(size * 0.10)), stroke_fill=(0, 0, 0, 255))
        im.paste(title, (0, 0), title)
        im.save(os.path.join(tmp, f'{n:05d}.png')); n += 1
vf = ['-vf', f'scale={scale.replace("x", ":")}:flags=lanczos'] if scale else []
cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-framerate', '30', '-i', os.path.join(tmp, '%05d.png'), '-i', wav, *vf,
       '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '17', '-preset', 'slow', '-c:a', 'aac', '-b:a', '192k', '-t', f'{n / 30:.3f}', out]
subprocess.check_call(cmd); print('wrote', out, n, 'frames')
