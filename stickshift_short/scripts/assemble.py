"""assemble.py FRAMES_DIR OUT.mp4 [--upscale]  - frames named f0001.png.. (global frame
numbers). Adds the IDIOT pop-up with red arrows (frames 1-36, the only text allowed),
muxes mix.wav, H.264. --upscale: lanczos to 1080x1920."""
import sys, os, json, math, subprocess, glob
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, '..')
src, out = sys.argv[1], sys.argv[2]
up = '--upscale' in sys.argv
heads = json.load(open(os.path.join(D, 'idiot_heads.json')))
FONT = '/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf'
tmp = src.rstrip('/') + '_pop'
os.makedirs(tmp, exist_ok=True)
files = sorted(glob.glob(os.path.join(src, 'f*.png')))
for fp in files:
    f = int(os.path.basename(fp)[1:5])
    dst = os.path.join(tmp, os.path.basename(fp))
    if f > 36:
        if not os.path.exists(dst): os.symlink(os.path.abspath(fp), dst)
        continue
    im = Image.open(fp).convert('RGB'); W, H = im.size
    d = ImageDraw.Draw(im)
    s = W / 720
    t = (f - 1) / 30
    pop = min(1.0, t / 0.12) if t < 0.12 else (1.0 + 0.08 * math.sin(min(1, (t - 0.12) / 0.15) * math.pi))
    if f > 33: pop *= max(0, (36 - f) / 3)
    if pop > 0.02:
        fs = int(150 * s * pop)
        font = ImageFont.truetype(FONT, max(fs, 4))
        cx, cy = W / 2, H * 0.17
        bb = d.textbbox((0, 0), 'IDIOT', font=font)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        tx, ty = cx - tw / 2, cy - th / 2 - bb[1]
        d.text((tx, ty), 'IDIOT', font=font, fill=(235, 20, 20), stroke_width=int(9 * s * pop), stroke_fill=(255, 255, 255))
        # arrows from under the word to each idiot's head
        for k, pts in heads.items():
            hp = [p for p in pts if p[0] == f]
            if not hp: continue
            hx, hy = hp[0][1] * W, hp[0][2] * H - 40 * s
            sx, sy = cx + (hx - cx) * 0.25, cy + th * 0.6
            ex, ey = sx + (hx - sx) * pop * 0.92, sy + (hy - sy) * pop * 0.92
            for col, wd in (((255, 255, 255), 20), ((230, 20, 20), 12)):
                d.line([(sx, sy), (ex, ey)], fill=col, width=int(wd * s))
                ang = math.atan2(ey - sy, ex - sx); L = (34 if wd == 20 else 26) * s
                tip = [(ex + math.cos(ang) * L * 0.6, ey + math.sin(ang) * L * 0.6),
                       (ex + math.cos(ang + 2.5) * L, ey + math.sin(ang + 2.5) * L),
                       (ex + math.cos(ang - 2.5) * L, ey + math.sin(ang - 2.5) * L)]
                d.polygon(tip, fill=col)
    im.save(dst)
vf = 'scale=1080:1920:flags=lanczos' if up else 'null'
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', '30', '-start_number', '1', '-i', os.path.join(tmp, 'f%04d.png'),
                '-i', os.path.join(D, 'mix.wav'), '-vf', vf, '-c:v', 'libx264', '-crf', '17', '-preset', 'slow', '-pix_fmt', 'yuv420p',
                '-c:a', 'aac', '-b:a', '192k', '-shortest', out], check=True)
print('wrote', out)
