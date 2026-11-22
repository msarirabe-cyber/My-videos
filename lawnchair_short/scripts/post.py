"""Overlay the opening "IDIOT" pop-up + arrow (the only text allowed besides captions) and encode the video.
usage: python post.py <frames_dir> <out.mp4> [voice.mp3]   (captions are added here too once the voice is word-timed)"""
import sys, os, json, glob, math, subprocess
from PIL import Image, ImageDraw, ImageFont
d, out = sys.argv[1], sys.argv[2]; voice = sys.argv[3] if len(sys.argv) > 3 else None
FPS = 30; IDIOT = (5, 40)                      # frames the pop-up is visible (retimed to the word "IDIOT" with Whisper later)
head = {}
for f in glob.glob(d + '/head_*.json'): head.update({int(k): v for k, v in json.load(open(f)).items()})
FONT = [p for p in ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf') if os.path.exists(p)][0]
os.makedirs(d + '/post', exist_ok=True)
def ease_out_back(t): c = 1.9; t = min(max(t, 0), 1); return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2
for p in sorted(glob.glob(d + '/f*.png')):
    f = int(os.path.basename(p)[1:5]); im = Image.open(p).convert('RGB'); W, H = im.size
    if IDIOT[0] <= f <= IDIOT[1] and f in head:
        k = ease_out_back((f - IDIOT[0]) / 5) * min(1, (IDIOT[1] - f + 1) / 3)
        hx, hy = head[f][0] * W, head[f][1] * H; dr = ImageDraw.Draw(im)
        fs = int(W * .17 * k)
        if fs > 6:
            font = ImageFont.truetype(FONT, fs); tw = dr.textlength('IDIOT', font=font)
            tx = min(max(W * .5 - tw / 2, W * .04), W * .96 - tw); ty = H * .10
            dr.text((tx, ty), 'IDIOT', font=font, fill=(255, 225, 0), stroke_width=max(2, fs // 9), stroke_fill=(0, 0, 0))
            # arrow from under the word down to just above his head
            ax, ay = tx + tw / 2, ty + fs * 1.25; bx, by = hx, max(ay + 10, hy - H * .03)
            if by - ay > 14:
                ang = math.atan2(by - ay, bx - ax); w = max(4, W // 60) * k; hl = W * .06 * k
                for col, extra in (((0, 0, 0), W // 110), ((255, 225, 0), 0)):
                    ex, ey = bx - math.cos(ang) * hl * .8, by - math.sin(ang) * hl * .8
                    dr.line([(ax, ay), (ex, ey)], fill=col, width=int(w + extra * 2))
                    nx, ny = -math.sin(ang), math.cos(ang); hw = hl * .55 + extra
                    tip = (bx + math.cos(ang) * extra, by + math.sin(ang) * extra); bxk, byk = bx - math.cos(ang) * (hl + extra), by - math.sin(ang) * (hl + extra)
                    dr.polygon([tip, (bxk + nx * hw, byk + ny * hw), (bxk - nx * hw, byk - ny * hw)], fill=col)
    im.save(f'{d}/post/f{f:04d}.png')
first = int(os.path.basename(sorted(glob.glob(d + '/post/f*.png'))[0])[1:5])
cmd = ['ffmpeg', '-loglevel', 'error', '-y', '-framerate', str(FPS), '-start_number', str(first), '-i', d + '/post/f%04d.png']
if voice: cmd += ['-i', voice, '-c:a', 'aac', '-b:a', '192k', '-shortest']
cmd += ['-c:v', 'libx264', '-crf', '17', '-pix_fmt', 'yuv420p', out]; subprocess.check_call(cmd); print('wrote', out)
