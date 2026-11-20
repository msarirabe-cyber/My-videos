"""Composite pop-ups + captions over rendered frames, then encode with audio.
Usage: python3 post.py FRAMES_DIR OUT_DIR words.json mix.wav OUT.mp4 [--scale WxH] [--frames A-B]"""
import sys, os, json, glob, math, subprocess
from PIL import Image, ImageDraw, ImageFont, ImageFilter

FPS = 24
FB = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'


def font(px):
    return ImageFont.truetype(FB, max(8, int(px)))


def T(f):
    return (f - 1) / FPS


# --------------------------------------------------------------------------- pop-up events
# kind: label | arrow (label + arrow to anchor) | big | circle | tag | quotes | phone
EVENTS = [
    dict(t0=0.30, t1=1.10, kind='arrow', text='IDIOT', anchor='parker_head', pos=(0.5, 0.17), color=(230, 40, 40)),
    dict(t0=2.30, t1=3.375, kind='label', text='STILL LOGGED IN', pos=(0.5, 0.2), color=(230, 40, 40)),
    dict(t0=4.20, t1=5.22, kind='big', text='2009', pos=(0.5, 0.3), color=(255, 205, 40)),
    dict(t0=5.86, t1=7.40, kind='quotes', text='GENIUS', anchor='parker_head', pos=(0.5, 0.16), color=(255, 215, 60)),
    dict(t0=7.45, t1=8.48, kind='tag', text='JONATHAN PARKER', anchor='parker_head', pos=(0.5, 0.2), color=(40, 90, 200)),
    dict(t0=8.50, t1=10.20, kind='phone', pos=(0.5, 0.33)),
    dict(t0=10.40, t1=11.20, kind='label', text='BREAK IN', pos=(0.5, 0.18), color=(230, 40, 40)),
    dict(t0=14.30, t1=15.65, kind='big', text='!', pos=(0.72, 0.22), color=(255, 205, 40)),
    dict(t0=16.70, t1=17.75, kind='label', text='GENIUS MOVE', pos=(0.5, 0.18), color=(255, 160, 20)),
    dict(t0=23.20, t1=24.20, kind='small', text='...forgot this', anchor='logout', pos=(0.5, 0.30), color=(40, 40, 40)),
    dict(t0=24.24, t1=25.40, kind='bigarrow', anchor='logout', pos=(0.5, 0.42), color=(235, 30, 30)),
    dict(t0=27.20, t1=28.20, kind='label', text='JEWELRY: GONE', pos=(0.5, 0.18), color=(230, 40, 40)),
    dict(t0=30.72, t1=31.55, kind='circle', anchor='name', text='NAME', color=(235, 30, 30)),
    dict(t0=31.60, t1=32.28, kind='circle', anchor='photo', text='FACE', color=(235, 30, 30)),
    dict(t0=32.32, t1=33.30, kind='circle', anchor='friends', text='FRIENDS', color=(235, 30, 30)),
    dict(t0=34.20, t1=35.10, kind='label', text='SAME DAY', pos=(0.5, 0.17), color=(40, 90, 200)),
    dict(t0=36.08, t1=38.30, kind='big', text='BRUH', pos=(0.5, 0.25), color=(255, 255, 255)),
]


def pop_scale(t, t0, dur=0.22):
    """0 -> 1.18 -> 1 overshoot."""
    u = (t - t0) / dur
    if u <= 0:
        return 0.0
    if u >= 1:
        return 1.0
    c1 = 1.6
    c3 = c1 + 1
    return 1 + c3 * (u - 1) ** 3 + c1 * (u - 1) ** 2      # ease-out-back, peaks ~1.1


def draw_text_box(base, text, cx, cy, size, color, sc, text_color=(255, 255, 255), pad=0.35, radius=0.25, rot=0.0):
    if sc <= 0.01:
        return None
    f = font(size)
    tmp = ImageDraw.Draw(base)
    bb = tmp.textbbox((0, 0), text, font=f, stroke_width=int(size * 0.06))
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    p = int(size * pad)
    w, h = tw + 2 * p, th + 2 * p
    if w * 1.12 > base.width * 0.94:            # keep the overshoot inside the frame
        return draw_text_box(base, text, cx, cy, size * base.width * 0.94 / (w * 1.12), color, sc, text_color, pad, radius, rot)
    cx = min(max(cx, w * 0.6 + 10), base.width - w * 0.6 - 10)
    layer = Image.new('RGBA', (w + 20, h + 20), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle([12, 14, 12 + w, 14 + h], int(h * radius), fill=(0, 0, 0, 110))      # shadow
    d.rounded_rectangle([8, 8, 8 + w, 8 + h], int(h * radius), fill=color + (255,), outline=(255, 255, 255, 255), width=max(2, int(size * 0.07)))
    d.text((8 + p - bb[0], 8 + p - bb[1]), text, font=f, fill=text_color, stroke_width=int(size * 0.06), stroke_fill=(0, 0, 0))
    if rot:
        layer = layer.rotate(rot, resample=Image.BICUBIC, expand=True)
    if sc != 1:
        layer = layer.resize((max(1, int(layer.width * sc)), max(1, int(layer.height * sc))), Image.BICUBIC)
    base.alpha_composite(layer, (int(cx - layer.width / 2), int(cy - layer.height / 2)))
    return (cx - w * sc / 2, cy - h * sc / 2, cx + w * sc / 2, cy + h * sc / 2)


def draw_arrow(base, x0, y0, x1, y1, color, width, head=None):
    d = ImageDraw.Draw(base)
    head = head or width * 3
    ang = math.atan2(y1 - y0, x1 - x0)
    bx, by = x1 - math.cos(ang) * head, y1 - math.sin(ang) * head
    for c, w in (((0, 0, 0, 255), width + 6), (color + (255,), width)):
        d.line([x0, y0, bx, by], fill=c, width=w)
    pts = [(x1, y1), (bx + math.sin(ang) * head * 0.7, by - math.cos(ang) * head * 0.7),
           (bx - math.sin(ang) * head * 0.7, by + math.cos(ang) * head * 0.7)]
    d.polygon(pts, fill=color + (255,), outline=(0, 0, 0, 255))


def anchor_px(anchors, f, name, W, H):
    a = anchors.get(str(f), {}).get('px', {}).get(name)
    if not a or a[2] <= 0:
        return None
    return a[0] * W, a[1] * H


def draw_phone(base, cx, cy, s, sc, t):
    if sc <= 0.01:
        return
    W = int(300 * s * sc)
    H = int(560 * s * sc)
    layer = Image.new('RGBA', (W + 20, H + 20), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    r = int(40 * s * sc)
    d.rounded_rectangle([10, 10, 10 + W, 10 + H], r, fill=(20, 20, 24, 255), outline=(200, 200, 210, 255), width=max(2, int(5 * s * sc)))
    m = int(18 * s * sc)
    d.rounded_rectangle([10 + m, 10 + m * 3, 10 + W - m, 10 + H - m * 3], int(r * 0.4), fill=(245, 245, 245, 255))
    # video thumb + channel row + red SUBSCRIBE
    d.rectangle([10 + m, 10 + m * 3, 10 + W - m, 10 + int(H * 0.42)], fill=(60, 60, 70, 255))
    d.polygon([(10 + W * 0.43, 10 + H * 0.22), (10 + W * 0.43, 10 + H * 0.32), (10 + W * 0.6, 10 + H * 0.27)], fill=(255, 255, 255, 230))
    bx0, by0, bx1, by1 = 10 + W * 0.15, 10 + H * 0.56, 10 + W * 0.85, 10 + H * 0.67
    d.rounded_rectangle([bx0, by0, bx1, by1], int(8 * s * sc), fill=(220, 20, 30, 255))
    f = font(30 * s * sc)
    tb = d.textbbox((0, 0), 'SUBSCRIBE', font=f)
    d.text(((bx0 + bx1) / 2 - (tb[2] - tb[0]) / 2, (by0 + by1) / 2 - (tb[3] - tb[1]) / 2 - tb[1]), 'SUBSCRIBE', font=f, fill='white')
    for k in range(3):
        d.rounded_rectangle([10 + m * 2, 10 + H * (0.72 + k * 0.07), 10 + W * (0.85 - 0.15 * k), 10 + H * (0.75 + k * 0.07)], 4, fill=(200, 200, 205, 255))
    # big red X slams on 0.35 s later
    xs = pop_scale(t, 8.85, 0.18)
    if xs > 0:
        cx2, cy2 = 10 + W / 2, 10 + H * 0.615
        L = W * 0.42 * xs
        for c, wd in (((255, 255, 255, 255), int(34 * s * sc)), ((235, 20, 20, 255), int(24 * s * sc))):
            d.line([cx2 - L, cy2 - L, cx2 + L, cy2 + L], fill=c, width=wd)
            d.line([cx2 - L, cy2 + L, cx2 + L, cy2 - L], fill=c, width=wd)
    base.alpha_composite(layer, (int(cx - layer.width / 2), int(cy - layer.height / 2)))


def popups(base, f, anchors):
    W, H = base.size
    t = T(f)
    s = W / 1080
    for e in EVENTS:
        if not (e['t0'] <= t < e['t1']):
            continue
        sc = pop_scale(t, e['t0'])
        # quick shrink-out in the last 0.1 s
        if e['t1'] - t < 0.1:
            sc *= max(0, (e['t1'] - t) / 0.1)
        k = e['kind']
        cx, cy = (e.get('pos') or (0.5, 0.2))[0] * W, (e.get('pos') or (0.5, 0.2))[1] * H
        wob = math.sin(t * 9) * 2.5
        if k in ('label', 'arrow'):
            box = draw_text_box(base, e['text'], cx, cy, 92 * s, e['color'], sc, rot=wob)
            if k == 'arrow' and box and sc > 0.6:
                a = anchor_px(anchors, f, e['anchor'], W, H)
                if a:
                    draw_arrow(base, cx, box[3] + 6 * s, a[0], a[1] - 10 * s, e['color'], int(16 * s))
        elif k == 'big':
            fsz = 230 * s if len(e['text']) <= 4 else 160 * s
            f_ = font(fsz * max(sc, 0.01))
            d = ImageDraw.Draw(base)
            tb = d.textbbox((0, 0), e['text'], font=f_, stroke_width=int(fsz * 0.06 * sc))
            d.text((cx - (tb[2] - tb[0]) / 2 - tb[0], cy - (tb[3] - tb[1]) / 2 - tb[1]), e['text'], font=f_, fill=e['color'],
                   stroke_width=max(1, int(fsz * 0.06 * sc)), stroke_fill=(0, 0, 0))
        elif k == 'quotes':
            a = anchor_px(anchors, f, e['anchor'], W, H)
            if a:
                cx, cy = a[0], a[1] - 70 * s
            glow = Image.new('RGBA', base.size, (0, 0, 0, 0))
            draw_text_box(glow, '“GENIUS”', cx, cy, 96 * s, (255, 200, 40), sc, text_color=(255, 255, 255))
            base.alpha_composite(glow.filter(ImageFilter.GaussianBlur(14 * s)))
            draw_text_box(base, '“GENIUS”', cx, cy, 96 * s, (40, 30, 10), sc, text_color=e['color'], rot=wob)
        elif k == 'tag':
            a = anchor_px(anchors, f, e['anchor'], W, H)
            if a:
                cx, cy = a[0], a[1] - 60 * s
            cx = min(max(cx, 300 * s), W - 300 * s)
            draw_text_box(base, 'HELLO my name is', cx, cy - 62 * s * sc, 40 * s, (200, 30, 30), sc, pad=0.25)
            draw_text_box(base, e['text'], cx, cy + 10 * s * sc, 64 * s, (255, 255, 255), sc, text_color=(20, 20, 30), pad=0.35, radius=0.12)
        elif k == 'phone':
            draw_phone(base, cx, cy, s, sc, t)
        elif k == 'small':
            a = anchor_px(anchors, f, e['anchor'], W, H)
            if a:
                cx, cy = a[0] - 120 * s, a[1] + 150 * s
            draw_text_box(base, e['text'], cx, cy, 52 * s, (255, 255, 255), sc, text_color=(30, 30, 30), pad=0.3)
        elif k == 'bigarrow':
            a = anchor_px(anchors, f, e['anchor'], W, H)
            if a and sc > 0.05:
                L = 330 * s * sc
                ang = math.radians(125)
                x0, y0 = a[0] + math.cos(ang) * L - 30 * s, a[1] - math.sin(ang) * -L
                draw_arrow(base, a[0] - 260 * s * sc, a[1] + 300 * s * sc, a[0] - 30 * s, a[1] + 35 * s, e['color'], int(34 * s), head=int(90 * s))
        elif k == 'circle':
            a = anchor_px(anchors, f, e['anchor'], W, H)
            if a:
                ed = anchor_px(anchors, f, e['anchor'] + '_edge', W, H)
                r = (math.hypot(ed[0] - a[0], ed[1] - a[1]) * 1.15 if ed else 200 * s) * (0.6 + 0.4 * sc)
                r = max(90 * s, min(r, W * 0.46))
                d = ImageDraw.Draw(base)
                for c, wd in (((0, 0, 0, 255), int(22 * s)), (e['color'] + (255,), int(14 * s))):
                    d.ellipse([a[0] - r, a[1] - r * 0.75, a[0] + r, a[1] + r * 0.75], outline=c, width=wd)
                draw_text_box(base, e['text'], a[0], a[1] - r * 0.75 - 60 * s, 70 * s, e['color'], sc)


# --------------------------------------------------------------------------- captions
def caption_chunks(words):
    """Group words into 2-3 word chunks, breaking at punctuation / pauses."""
    chunks, cur = [], []
    for i, (a, b, w) in enumerate(words):
        cur.append((a, b, w))
        nxt = words[i + 1] if i + 1 < len(words) else None
        brk = (w[-1] in '.,!?' and len(cur) >= 1) or len(cur) >= 3 or (nxt and nxt[0] - b > 0.25)
        if len(cur) == 2 and nxt and not (w[-1] in '.,!?') and nxt[2][-1] in '.,!?' and len(nxt[2]) < 7:
            brk = False
        if brk:
            chunks.append(cur)
            cur = []
    if cur:
        chunks.append(cur)
    out = []
    for i, c in enumerate(chunks):
        t0 = c[0][0]
        t1 = chunks[i + 1][0][0] if i + 1 < len(chunks) else c[-1][1] + 0.6
        t1 = min(t1, c[-1][1] + 0.6)
        out.append((t0, t1, c))
    return out


def captions(base, f, chunks):
    W, H = base.size
    s = W / 1080
    t = T(f)
    for t0, t1, c in chunks:
        if t0 <= t < t1:
            words = [w for a, b, w in c]
            txt = ' '.join(words).upper().replace('2009,', '2009')
            sz = 86 * s
            fnt = font(sz)
            d = ImageDraw.Draw(base)
            tb = d.textbbox((0, 0), txt, font=fnt, stroke_width=int(9 * s))
            while tb[2] - tb[0] > W * 0.9:
                sz *= 0.92
                fnt = font(sz)
                tb = d.textbbox((0, 0), txt, font=fnt, stroke_width=int(9 * s))
            sc = min(1.0, 0.85 + 0.15 * (t - t0) / 0.08)
            x = W / 2 - (tb[2] - tb[0]) / 2 - tb[0]
            y = H * 0.70 - (tb[3] - tb[1]) / 2 - tb[1]
            d.text((x, y), txt, font=fnt, fill=(255, 255, 255), stroke_width=int(9 * s), stroke_fill=(0, 0, 0))
            return


def main():
    fd, od, wj, mix, outmp4 = sys.argv[1:6]
    opts = sys.argv[6:]
    scale = None
    rng = None
    for i, o in enumerate(opts):
        if o == '--scale':
            scale = tuple(int(x) for x in opts[i + 1].split('x'))
        if o == '--frames':
            rng = tuple(int(x) for x in opts[i + 1].split('-'))
    os.makedirs(od, exist_ok=True)
    anchors = {}
    for j in glob.glob(os.path.join(fd, 'anchors_*.json')):
        anchors.update(json.load(open(j)))
    words = [tuple(w) for w in json.load(open(wj))]
    chunks = caption_chunks(words)
    files = sorted(glob.glob(os.path.join(fd, 'f*.png')))
    if rng:
        files = [p for p in files if rng[0] <= int(os.path.basename(p)[1:5]) <= rng[1]]
    for p in files:
        f = int(os.path.basename(p)[1:5])
        im = Image.open(p).convert('RGBA')
        if scale:
            im = im.resize(scale, Image.LANCZOS)
        # no pop-ups/arrows: subtitles only
        captions(im, f, chunks)
        im.convert('RGB').save(os.path.join(od, 'c%04d.png' % f))
    first = int(os.path.basename(files[0])[1:5])
    n = len(files)
    t0 = T(first)
    cmd = ['ffmpeg', '-y', '-v', 'error', '-framerate', str(FPS), '-start_number', str(first), '-i', os.path.join(od, 'c%04d.png'),
           '-ss', '%.4f' % t0, '-t', '%.4f' % (n / FPS), '-i', mix,
           '-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k',
           '-shortest', '-movflags', '+faststart', outmp4]
    subprocess.run(cmd, check=True)
    print('WROTE', outmp4, n, 'frames')


if __name__ == '__main__':
    main()
