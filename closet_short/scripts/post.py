"""frames -> CCTV look on the camera-view frames -> word-timed captions -> mp4 with the mix"""
import numpy as np, json, os, sys, subprocess
from PIL import Image, ImageDraw, ImageFont, ImageFilter
FR = '/home/user/work/frames'
WORDS = json.load(open('/home/user/My-videos/closet_short/work/words.json'))
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
FPS = 30
# camera-view (CCTV) ranges: (first frame, last frame, zoom start, zoom end); dissolve in over 3 frames
CCTV = [(128, 171, 1.0, 1.12)]
def chunks():
    out = []; cur = []
    for i, (w, s, e) in enumerate(WORDS):
        cur.append((w, s, e))
        end_punct = w[-1] in ',.?!'
        if len(cur) == 3 or end_punct or (len(cur) == 2 and i + 1 < len(WORDS) and WORDS[i + 1][1] - e > 0.35):
            out.append(cur); cur = []
    if cur: out.append(cur)
    res = []
    for i, c in enumerate(out):
        s = c[0][1]; e = c[-1][2] + 0.25
        if i + 1 < len(out): e = min(max(e, c[-1][2]), out[i + 1][0][1])
        res.append((s, e, ' '.join(w.strip(',.?!') for w, _, _ in c).upper().replace('2008', 'TWO THOUSAND EIGHT') if False else ' '.join(w.strip(',.?!') for w, _, _ in c).upper()))
    return res
CAPS = chunks()
def cctv_look(im, x, f):
    W, H = im.size
    z = x
    cw, ch = int(W / z), int(H / z); l, t = (W - cw) // 2, (H - ch) // 2
    im = im.crop((l, t, l + cw, t + ch)).resize((W, H), Image.BILINEAR)
    g = im.convert('L').filter(ImageFilter.GaussianBlur(1.1))
    a = np.asarray(g).astype(float)
    a = (a - 128) * 1.25 + 128
    a += np.random.default_rng(f).normal(0, 16, a.shape)
    yy, xx = np.mgrid[0:H, 0:W]; v = 1 - 0.55 * (((xx - W / 2) / W) ** 2 + ((yy - H / 2) / H) ** 2) * 2.2
    a = a * v
    a[::3] *= 0.93          # faint scan lines
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert('RGB')
def caption(im, t):
    W, H = im.size
    for s, e, txt in CAPS:
        if s <= t < e:
            d = ImageDraw.Draw(im); size = int(W * 0.085); f = ImageFont.truetype(FONT, size)
            bb = d.textbbox((0, 0), txt, font=f, stroke_width=max(2, size // 9))
            if bb[2] - bb[0] > W * 0.9:
                size = int(size * W * 0.9 / (bb[2] - bb[0])); f = ImageFont.truetype(FONT, size)
                bb = d.textbbox((0, 0), txt, font=f, stroke_width=max(2, size // 9))
            x = (W - (bb[2] - bb[0])) / 2; y = H * 0.70
            d.text((x, y), txt, font=f, fill='white', stroke_width=max(2, size // 9), stroke_fill='black')
    return im
def main(out_mp4, nframes, outdir='/home/user/work/post', scale=None):
    os.makedirs(outdir, exist_ok=True)
    for f in range(1, nframes + 1):
        p = f'{FR}/f{f:04d}.png'
        im = Image.open(p).convert('RGB') if os.path.exists(p) else None
        for a, b, z0, z1 in CCTV:
            if a - 3 <= f <= b and os.path.exists(f'{FR}/cctv{f:04d}.png'):
                c = cctv_look(Image.open(f'{FR}/cctv{f:04d}.png').convert('RGB'), z0 + (z1 - z0) * max(0, f - a) / (b - a), f)
                if f < a and im is not None: im = Image.blend(im, c, (f - (a - 3)) / 3)
                else: im = c
        if im is None:
            print('missing frame', f); im = Image.new('RGB', (540, 960))
        if scale: im = im.resize(scale, Image.LANCZOS)
        im = caption(im, (f - 1) / FPS)
        im.save(f'{outdir}/p{f:04d}.png')
    dur = nframes / FPS
    sys.path.insert(0, os.path.dirname(__file__)); import mix
    mix.main('/home/user/work/mix.wav', dur)
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-framerate', '30', '-i', f'{outdir}/p%04d.png', '-i', '/home/user/work/mix.wav',
                    '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18', '-c:a', 'aac', '-b:a', '192k', '-shortest', out_mp4], check=True)
if __name__ == '__main__':
    main(sys.argv[1], int(sys.argv[2]))
