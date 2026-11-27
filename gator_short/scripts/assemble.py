"""Frames -> video: IDIOT pop-up + red arrow (first 1.2 s), voice+fx mix.
usage: python3 assemble.py FRAMES_DIR OUT.mp4 [--last N] [--upscale]"""
import os, sys, json, subprocess, shutil, tempfile
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.join(HERE, '..', 'build')
FONT = '/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf'
POP_END = 36

def popup(im, f, track):
    W, H = im.size
    if f > POP_END: return im
    k = min(1.0, f / 5.0)                        # pop-in over 5 frames
    sc = 0.6 + 0.4 * k + (0.08 * (1 - abs(f - 5) / 5) if f <= 10 else 0)
    if f > POP_END - 3: sc *= (POP_END - f + 1) / 4.0
    d = ImageDraw.Draw(im)
    size = int(H * 0.075 * sc)
    if size < 4: return im
    font = ImageFont.truetype(FONT, size)
    hx, hy = track.get(str(f), (0.5, 0.4))
    hx *= W; hy *= H
    tx, ty = W * 0.5, H * 0.14
    tw = d.textlength('IDIOT', font=font)
    d.text((tx - tw / 2, ty - size / 2), 'IDIOT', font=font, fill=(255, 225, 40), stroke_width=max(2, size // 12), stroke_fill=(0, 0, 0))
    # red arrow from under the word to just above the head
    x0, y0 = tx, ty + size * 0.65
    x1, y1 = hx, hy - H * 0.035
    if y1 > y0 + 10:
        lw = max(3, int(W * 0.012 * sc))
        d.line([(x0, y0), (x1, y1)], fill=(0, 0, 0), width=lw + 4)
        d.line([(x0, y0), (x1, y1)], fill=(230, 20, 20), width=lw)
        import math
        a = math.atan2(y1 - y0, x1 - x0); L = W * 0.045 * sc
        p1 = (x1 - L * math.cos(a - 0.45), y1 - L * math.sin(a - 0.45)); p2 = (x1 - L * math.cos(a + 0.45), y1 - L * math.sin(a + 0.45))
        d.polygon([(x1, y1), p1, p2], fill=(230, 20, 20), outline=(0, 0, 0))
    return im

def main():
    src, out = sys.argv[1], sys.argv[2]
    last = int(sys.argv[sys.argv.index('--last') + 1]) if '--last' in sys.argv else 624
    up = '--upscale' in sys.argv
    track = json.load(open(os.path.join(BUILD, 'popup_track.json'))) if os.path.exists(os.path.join(BUILD, 'popup_track.json')) else {}
    tmp = tempfile.mkdtemp(dir=BUILD)
    prev = None
    for f in range(1, last + 1):
        p = None
        for d in [src] + [x for x in sys.argv[3:] if os.path.isdir(x)]:
            for ext in ('png', 'jpg'):
                q = os.path.join(d, 'f%04d.%s' % (f, ext))
                if os.path.exists(q) and p is None: p = q
        if p is None:
            p = prev
        prev = p
        im = Image.open(p).convert('RGB')
        if up:
            im = im.resize((1080, 1920), Image.LANCZOS)
        im = popup(im, f, track)
        im.save(os.path.join(tmp, 'f%04d.png' % f))
    dur = last / 30.0
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', '30', '-i', os.path.join(tmp, 'f%04d.png'),
                    '-i', os.path.join(BUILD, 'mix.wav'), '-t', '%.3f' % dur,
                    '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '17', '-preset', 'medium',
                    '-c:a', 'aac', '-b:a', '192k', '-shortest', out], check=True)
    shutil.rmtree(tmp)
    print('wrote', out)

if __name__ == '__main__':
    main()
