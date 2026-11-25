"""Post: upscale 720x1280 frames -> 1080x1920, burn word-timed captions (2-3 words, white bold,
black outline, lower-middle) + the opening IDIOT pop-up, add the audio.
    python3 finish.py FRAMES_DIR OUT.mp4 [audio.wav] [first_frame last_frame]"""
import json, os, sys, subprocess, math
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H, FPS = 1080, 1920, 30
FONT = '/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf'
if not os.path.exists(FONT):
    FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'


PHRASES = ("This idiot|robbed a|gas station|wearing a|clear bag.|In 2012,|in England,|an idiot|named Jamie|robbed a|"
           "gas station|with his friend.|His friend|wore a scarf|on his face.|But Jamie's|mask was a|clear plastic bag.|"
           "He was|quickly recognized,|and got|two years|in jail.|Scientists study|this idiot's brain|till today.|"
           "Comment your|idiot story,|and if you're|subscribed,|I may make it|my next video.")


def groups():
    w = json.load(open(os.path.join(ROOT, 'words.json')))
    sizes = [len(p.split()) for p in PHRASES.split('|')]
    assert sum(sizes) == len(w), (sum(sizes), len(w))
    out, i = [], 0
    for n in sizes:
        out.append(w[i:i + n]); i += n
    caps = []
    for k, g in enumerate(out):
        t0 = g[0][1]
        t1 = out[k + 1][0][1] if k + 1 < len(out) else g[-1][2] + 0.5
        t1 = min(t1, g[-1][2] + 0.45)
        caps.append((t0, t1, ' '.join(x[0] for x in g).upper()))
    return caps


def outline_text(d, xy, text, font, fill=(255, 255, 255), stroke=9):
    d.text(xy, text, font=font, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0), anchor='mm')


def overlay(t, caps, fnt, big):
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for t0, t1, txt in caps:
        if t0 <= t < t1:
            # pop-in: tiny scale-up on the first 3 frames
            k = min(1.0, (t - t0) * 30 / 3)
            f = fnt if k >= 1 else ImageFont.truetype(FONT, int(86 * (0.85 + 0.15 * k)))
            outline_text(d, (W // 2, int(H * 0.70)), txt, f)
    # IDIOT pop-up with an arrow at Jamie's face (only at the very start)
    if 0.05 <= t < 0.92:
        k = min(1.0, (t - 0.05) * 30 / 4)
        s = 0.6 + 0.4 * (1 - (1 - k) ** 3)
        f = ImageFont.truetype(FONT, int(170 * s))
        cx, cy = W // 2 + 150, int(H * 0.17)
        d.text((cx, cy), 'IDIOT', font=f, fill=(255, 214, 0), stroke_width=12, stroke_fill=(0, 0, 0), anchor='mm')
        # arrow from the word down-left to the face
        x0, y0, x1, y1 = cx - 120, cy + 110, W // 2 + 10, int(H * 0.34)
        ang = math.atan2(y1 - y0, x1 - x0)
        for wd, col in ((34, (0, 0, 0)), (20, (255, 214, 0))):
            d.line((x0, y0, x1 - 40 * math.cos(ang), y1 - 40 * math.sin(ang)), fill=col, width=wd)
        hx, hy = x1, y1
        pts = [(hx, hy), (hx - 75 * math.cos(ang - 0.45), hy - 75 * math.sin(ang - 0.45)),
               (hx - 75 * math.cos(ang + 0.45), hy - 75 * math.sin(ang + 0.45))]
        d.polygon(pts, fill=(255, 214, 0), outline=(0, 0, 0), width=8)
    return im


def main():
    src, out = sys.argv[1], sys.argv[2]
    audio = sys.argv[3] if len(sys.argv) > 3 else os.path.join(ROOT, 'audio', 'mix.wav')
    f0 = int(sys.argv[4]) if len(sys.argv) > 4 else 1
    f1 = int(sys.argv[5]) if len(sys.argv) > 5 else 730
    caps = groups(); fnt = ImageFont.truetype(FONT, 86)
    tmp = out + '_frames'; os.makedirs(tmp, exist_ok=True)
    for f in range(f0, f1 + 1):
        t = (f - 1) / FPS
        base = Image.open(os.path.join(src, f'{f:04d}.png')).convert('RGB').resize((W, H), Image.LANCZOS)
        base.paste(ov := overlay(t, caps, fnt, None), (0, 0), ov)
        base.save(os.path.join(tmp, f'{f - f0 + 1:04d}.png'))
    dur = (f1 - f0 + 1) / FPS
    cmd = ['ffmpeg', '-y', '-v', 'error', '-framerate', str(FPS), '-i', os.path.join(tmp, '%04d.png'),
           '-ss', str((f0 - 1) / FPS), '-t', str(dur), '-i', audio,
           '-c:v', 'libx264', '-preset', 'slow', '-crf', '18', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k',
           '-shortest', out]
    subprocess.run(cmd, check=True)
    print('wrote', out)


if __name__ == '__main__':
    main()
