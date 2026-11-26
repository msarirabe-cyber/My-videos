"""Post: overlays (IDIOT pop-up + arrow at the very start, 3-frame white flash on the BOOM),
then encode the frames with the sound.
  python3 post.py <frames_dir> <first> <last> <out.mp4> [audio.wav] [scale WxH]"""
import sys, os, subprocess, math
from PIL import Image, ImageDraw, ImageFont

BOOM = int(os.environ.get('MW_BOOM', '241'))      # v2: MW_BOOM=299
FONT = '/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf'


def idiot_overlay(im, f):
    """'IDIOT' pops in (scale overshoot) with an arrow down at his face; gone by frame 42"""
    if f > 42:
        return im
    W, H = im.size
    if f <= 4:
        s = 0.3 + 0.85 * (f / 4)
    elif f <= 7:
        s = 1.15 - 0.15 * ((f - 4) / 3)
    else:
        s = 1.0
    a = 1.0 if f <= 36 else max(0.0, 1 - (f - 36) / 6)
    lay = Image.new('RGBA', im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    size = int(W * 0.20 * s)
    fnt = ImageFont.truetype(FONT, max(8, size))
    txt = 'IDIOT'
    tw = d.textlength(txt, font=fnt)
    cx, cy = W * 0.5, H * 0.115
    sw = max(2, int(size * 0.09))
    d.text((cx - tw / 2, cy - size / 2), txt, font=fnt, fill=(255, 214, 0, int(255 * a)), stroke_width=sw, stroke_fill=(0, 0, 0, int(255 * a)))
    # arrow from under the word down toward his face (upper-middle of the frame in shot 1)
    if f >= 3:
        import json
        ht = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'build', 'head_track.json')))
        hx, hy = ht[str(min(f, 45))]
        x0, y0 = W * 0.47, H * 0.17
        # tip stops just above his head (head centre minus a little), wherever the camera is
        tx, ty = W * hx, H * hy
        dx, dy = tx - x0, ty - y0
        dist = math.hypot(dx, dy)
        stop = W * (0.20 if f < 12 else 0.06)
        x1, y1 = x0 + dx * max(0.2, (dist - stop) / dist), y0 + dy * max(0.2, (dist - stop) / dist)
        L = min(1.0, (f - 3) / 4)
        xe, ye = x0 + (x1 - x0) * L, y0 + (y1 - y0) * L
        lw = max(3, int(W * 0.018))
        d.line([(x0, y0), (xe, ye)], fill=(0, 0, 0, int(255 * a)), width=lw + 6)
        d.line([(x0, y0), (xe, ye)], fill=(230, 20, 20, int(255 * a)), width=lw)
        if L >= 1:
            ang = math.atan2(y1 - y0, x1 - x0)
            hl = W * 0.05
            p = [(x1, y1), (x1 - hl * math.cos(ang - 0.45), y1 - hl * math.sin(ang - 0.45)),
                 (x1 - hl * math.cos(ang + 0.45), y1 - hl * math.sin(ang + 0.45))]
            d.polygon(p, fill=(230, 20, 20, int(255 * a)), outline=(0, 0, 0, int(255 * a)))
    return Image.alpha_composite(im.convert('RGBA'), lay).convert('RGB')


def flash(im, f):
    k = {BOOM: 1.0, BOOM + 1: 0.75, BOOM + 2: 0.4}.get(f)
    if not k:
        return im
    white = Image.new('RGB', im.size, (255, 255, 255))
    return Image.blend(im, white, k)


def main():
    src, f0, f1, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    audio = sys.argv[5] if len(sys.argv) > 5 and sys.argv[5] != '-' else None
    scale = sys.argv[6] if len(sys.argv) > 6 else None
    tmp = out + '_frames'
    os.makedirs(tmp, exist_ok=True)
    for i, f in enumerate(range(f0, f1 + 1)):
        im = Image.open(f'{src}/{f:04d}.png').convert('RGB')
        im = flash(idiot_overlay(im, f), f)
        im.save(f'{tmp}/{i:04d}.png')
    cmd = ['ffmpeg', '-v', 'error', '-y', '-framerate', '30', '-i', f'{tmp}/%04d.png']
    if audio:
        cmd += ['-ss', f'{(f0 - 1) / 30:.4f}', '-i', audio, '-shortest']
    vf = []
    if scale:
        vf.append(f'scale={scale}:flags=lanczos')
    if vf:
        cmd += ['-vf', ','.join(vf)]
    cmd += ['-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-pix_fmt', 'yuv420p']
    if audio:
        cmd += ['-c:a', 'aac', '-b:a', '192k']
    cmd += [out]
    subprocess.run(cmd, check=True)
    print('wrote', out)


if __name__ == '__main__':
    main()
