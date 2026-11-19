"""Composite rendered frames: captions, pop-ups, flashes, security-cam look, dream bubble, sparkles; then encode with the soundtrack.
usage: post.py <frames_dir> <out_mp4> <first> <last> <out_w>"""
import sys, os, json, math, subprocess, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
ROOT = "/home/user/My-videos/lemon_short/"; FPS = 24
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
words = json.load(open(ROOT + "work/words.json"))
ov = json.load(open(ROOT + "work/overlay_data.json"))
def T(f): return (f - 1) / FPS
def F(s): return int(round(s * FPS)) + 1

# captions: 2-3 words, break after punctuation
chunks = []; cur = []
for w in words:
    cur.append(w)
    if len(cur) == 3 or w["w"][-1] in ",.!?" or (len(cur) == 2 and len(cur[0]["w"]) + len(cur[1]["w"]) > 13):
        chunks.append(cur); cur = []
if cur: chunks.append(cur)
CAPS = []
for i, c in enumerate(chunks):
    s = c[0]["s"]; e = chunks[i + 1][0]["s"] if i + 1 < len(chunks) else c[-1]["e"] + 0.6
    CAPS.append((s, min(e, c[-1]["e"] + 0.6), c))

# pop-ups: start, end, text, colour, y (fraction), size, arrow-to ("w_head" or None)
POPS = [(0.15, 2.2, "IDIOT", (255, 60, 40), 0.17, 150, "w_head"),
        (2.8, 4.2, "LEMON JUICE", (255, 214, 0), 0.18, 120, None),
        (4.45, 5.8, "1995", (90, 200, 255), 0.2, 170, None),
        (6.66, 7.6, "McARTHUR WHEELER", (255, 214, 0), 0.16, 84, "w_head"),
        (8.94, 9.75, "INVISIBLE INK", (120, 230, 255), 0.18, 110, None),
        (10.06, 10.6, "TRUE", (80, 255, 120), 0.18, 150, None),
        (10.6, 11.25, "...sometimes", (200, 200, 200), 0.2, 80, None),
        (19.58, 20.4, "UGLY FACE", (255, 60, 40), 0.16, 120, "w_head"),
        (22.9, 23.55, "INVISIBLE!", (255, 214, 0), 0.17, 130, None),
        (24.34, 25.85, "2 BANKS", (80, 255, 120), 0.17, 140, None),
        (27.54, 28.2, "1 HOUR", (255, 214, 0), 0.18, 130, None),
        (29.52, 30.55, "ARRESTED", (255, 60, 40), 0.17, 130, None),
        (33.68, 35.1, "DUNNING-KRUGER", (90, 200, 255), 0.13, 96, None),
        (33.68, 35.1, "EFFECT", (90, 200, 255), 0.2, 96, None),
        (35.4, 37.25, "GENIUS?", (255, 214, 0), 0.16, 140, None),
        (38.98, 40.1, "TOO SMART", (255, 140, 40), 0.17, 130, None),
        (42.45, 44.65, "SUBSCRIBED ✓", (80, 255, 120), 0.17, 112, None)]
FLASH_A = [0.12, 0.5, 0.9, 1.3, 1.72]

def font(sz): return ImageFont.truetype(FONT, max(4, int(sz)))
def text_layer(img, text, cx, cy, sz, fill, stroke, sw, glow=None, scale=1.0, alpha=1.0):
    sz = max(4, int(sz * scale)); f = font(sz)
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    bb = d.textbbox((0, 0), text, font=f, stroke_width=sw); w, h = bb[2] - bb[0], bb[3] - bb[1]
    if w > img.size[0] * 0.92:      # fit long captions inside the frame
        sz = max(4, int(sz * img.size[0] * 0.92 / w)); f = font(sz); sw = max(1, int(sw * img.size[0] * 0.92 / w))
        bb = d.textbbox((0, 0), text, font=f, stroke_width=sw); w, h = bb[2] - bb[0], bb[3] - bb[1]
    x, y = cx - w / 2 - bb[0], cy - h / 2 - bb[1]
    if glow:
        g = Image.new("RGBA", img.size, (0, 0, 0, 0)); gd = ImageDraw.Draw(g)
        gd.text((x, y), text, font=f, fill=glow + (255,), stroke_width=sw * 3, stroke_fill=glow + (255,))
        g = g.filter(ImageFilter.GaussianBlur(sz * 0.3)); layer = Image.alpha_composite(layer, g); d = ImageDraw.Draw(layer)
    d.text((x, y), text, font=f, fill=fill, stroke_width=sw, stroke_fill=stroke)
    if alpha < 1: layer.putalpha(layer.split()[3].point(lambda v: int(v * alpha)))
    return Image.alpha_composite(img, layer), (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)
def pop_scale(u):
    k = min(u / 0.2, 1.0)
    return 0.2 + 0.8 * k + 0.25 * math.sin(k * math.pi) if k < 1 else 1.0 + 0.03 * math.sin(u * 9)
def arrow(img, p0, p1, colr, s, alpha=1.0):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    x0, y0 = p0; x1, y1 = p1; L = math.hypot(x1 - x0, y1 - y0)
    if L < 10: return img
    ux, uy = (x1 - x0) / L, (y1 - y0) / L; hl = 50 * s
    bx, by = x1 - ux * hl, y1 - uy * hl
    for wdt, c in ((int(22 * s), (0, 0, 0, 255)), (int(13 * s), colr + (255,))):
        d.line((x0, y0, bx, by), fill=c, width=wdt)
    for grow, c in ((1.35, (0, 0, 0, 255)), (1.0, colr + (255,))):
        px, py = -uy * hl * 0.6 * grow, ux * hl * 0.6 * grow
        d.polygon([(x1 + ux * 8 * s * (grow - 1) * 3, y1 + uy * 8 * s * (grow - 1) * 3), (bx + px, by + py), (bx - px, by - py)], fill=c)
    if alpha < 1: layer.putalpha(layer.split()[3].point(lambda v: int(v * alpha)))
    return Image.alpha_composite(img, layer)
def proj(o, key, W, H):
    v = o.get(key)
    if not v or v[2] <= 0: return None
    return v[0] * W, (1 - v[1]) * H

def security(img, t):
    W, H = img.size; s = W / 1080
    a = np.asarray(img.convert("RGB")).astype(np.float32) / 255
    lum = a @ np.array([0.3, 0.59, 0.11]); g = np.stack([lum * 0.85, lum * 1.0, lum * 0.8], -1) * 0.8 + a * 0.2
    rng = np.random.default_rng(int(t * 1000)); g += rng.normal(0, 0.05, g.shape[:2])[..., None]
    g[::3] *= 0.82
    yy, xx = np.mgrid[0:H, 0:W]; v = 1 - 0.45 * (((xx - W / 2) / (W / 1.3)) ** 2 + ((yy - H / 2) / (H / 1.3)) ** 2)
    img = Image.fromarray((np.clip(g * v[..., None], 0, 1) * 255).astype(np.uint8)).convert("RGBA")
    d = ImageDraw.Draw(img); f = font(40 * s)
    sec = 17 + int(t - 25.85)
    d.text((40 * s, H - 150 * s), f"04/19/1995  10:42:{sec:02d}", font=f, fill=(235, 235, 235), stroke_width=int(3 * s), stroke_fill=(0, 0, 0))
    d.text((40 * s, 50 * s), "CAM 03", font=f, fill=(235, 235, 235), stroke_width=int(3 * s), stroke_fill=(0, 0, 0))
    if int(t * 2) % 2 == 0:
        d.ellipse((W - 190 * s, 52 * s, W - 160 * s, 82 * s), fill=(255, 30, 30)); d.text((W - 150 * s, 50 * s), "REC", font=f, fill=(235, 235, 235))
    return img

def cloud_mask(w, h, puffs=11, seed=3):
    m = Image.new("L", (w, h), 0); d = ImageDraw.Draw(m); rnd = random.Random(seed)
    d.ellipse((w * 0.1, h * 0.15, w * 0.9, h * 0.85), fill=255)
    for k in range(puffs):
        a = 2 * math.pi * k / puffs; r = min(w, h) * rnd.uniform(0.16, 0.22)
        cx = w / 2 + math.cos(a) * w * 0.38; cy = h / 2 + math.sin(a) * h * 0.36
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=255)
    return m.filter(ImageFilter.GaussianBlur(3))

def dream_bubble(img, o, t, src, W, H, s, grow):
    """thought bubble above his head showing the dream (frames from shot E2)"""
    p = proj(o, "w_top", W, H)
    if p is None: return img
    bw, bh = int(560 * s * grow), int(470 * s * grow)
    if bw < 20: return img
    cx = min(max(p[0] + 60 * s, bw / 2 + 20 * s), W - bw / 2 - 20 * s); cy = max(bh / 2 + 40 * s, p[1] - 320 * s * grow)
    # dream content: loop through E2's frames
    e2a, e2b = F(12.95), F(14.0) - 1
    fr = e2a + int((t * FPS) % (e2b - e2a + 1))
    path = os.path.join(src, f"{fr:04d}.png")
    content = Image.open(path).convert("RGBA") if os.path.exists(path) else Image.new("RGBA", img.size, (230, 235, 255, 255))
    cw = content.size[0]; ch = content.size[1]
    crop = content.crop((0, int(ch * 0.18), cw, int(ch * 0.18) + int(cw * bh / bw))).resize((bw, bh))
    mask = cloud_mask(bw, bh)
    border = Image.new("RGBA", (bw + int(24 * s), bh + int(24 * s)), (0, 0, 0, 0))
    bm = cloud_mask(bw + int(24 * s), bh + int(24 * s)); border.paste((255, 255, 255, 255), (0, 0), bm)
    img.alpha_composite(border, (int(cx - border.size[0] / 2), int(cy - border.size[1] / 2)))
    img.paste(crop, (int(cx - bw / 2), int(cy - bh / 2)), mask)
    d = ImageDraw.Draw(img)
    for k, r in enumerate((34, 22, 13)):
        u = (k + 1) / 4; bx = cx + (p[0] - cx) * u; by = cy + bh / 2 + (p[1] - 30 * s - cy - bh / 2) * u
        d.ellipse((bx - r * s * grow, by - r * s * grow, bx + r * s * grow, by + r * s * grow), fill=(255, 255, 255), outline=(40, 40, 40), width=max(1, int(3 * s)))
    return img

def composite(img, f, src):
    t = T(f); W, H = img.size; s = W / 1080
    o = ov.get(str(f), {}); shot = o.get("shot", "")
    if shot == "H3": img = security(img, t)
    if shot == "E2":   # inside the dream: soft cloud vignette
        a = np.asarray(img.convert("RGB")).astype(np.float32) / 255
        yy, xx = np.mgrid[0:H, 0:W]; r = (((xx - W / 2) / (W / 1.7)) ** 2 + ((yy - H / 2) / (H / 1.7)) ** 2)
        k = np.clip((r - 0.35) / 0.4, 0, 1)[..., None]; a = a * (1 - k) + np.array([1, 1, 1]) * k
        img = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).convert("RGBA")
    if shot == "E1" and t > 11.5:
        img = dream_bubble(img, o, t, src, W, H, s, min(1.0, (t - 11.5) / 0.25) * (1 + 0.6 * max(0, (t - 12.5) / 0.45)))
    if shot == "E3" and t < 14.3:
        img = dream_bubble(img, o, t, src, W, H, s, max(0.0, 1 - (t - 14.0) / 0.3))
    if shot in ("I1",):  # clock
        u = t - 27.45
        if u > 0:
            d = ImageDraw.Draw(img); cx, cy, r = W * 0.5, H * 0.33, 120 * s * min(1, u / 0.15)
            d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(255, 255, 255), outline=(20, 20, 20), width=int(10 * s))
            a = -math.pi / 2 + u * 2 * math.pi * 1.2
            d.line((cx, cy, cx + math.cos(a) * r * 0.8, cy + math.sin(a) * r * 0.8), fill=(220, 20, 20), width=int(10 * s))
            d.line((cx, cy, cx, cy - r * 0.5), fill=(20, 20, 20), width=int(12 * s))
    if shot == "G2" and t > 22.85:   # sparkles around his head
        p = proj(o, "w_head", W, H)
        if p:
            d = ImageDraw.Draw(img); rnd = random.Random(f // 2)
            for k in range(14):
                a = rnd.uniform(0, 2 * math.pi); rr = rnd.uniform(220, 420) * s
                x, y = p[0] + math.cos(a) * rr, p[1] + math.sin(a) * rr * 0.9; L = rnd.uniform(16, 40) * s
                c = (255, 240, 120)
                d.line((x - L, y, x + L, y), fill=c, width=int(6 * s)); d.line((x, y - L, x, y + L), fill=c, width=int(6 * s))
                d.ellipse((x - 6 * s, y - 6 * s, x + 6 * s, y + 6 * s), fill=(255, 255, 255))
    for a, b, txt, colr, yf, sz, arr in POPS:
        if a <= t < b:
            u = t - a; fade = min(1.0, (b - t) / 0.12)
            img, bb = text_layer(img, txt, W / 2, H * yf, sz * s, (255, 255, 255), colr, max(2, int(7 * s)), glow=colr, scale=pop_scale(u), alpha=fade)
            if arr:
                p = proj(o, arr, W, H)
                if p and 0 < p[0] < W and 0 < p[1] < H and u > 0.12:
                    start = ((bb[0] + bb[2]) / 2, bb[3] + 15 * s)
                    end = (p[0] + (start[0] - p[0]) * 0.32, p[1] + (start[1] - p[1]) * 0.32)
                    img = arrow(img, start, end, colr, s, fade)
    for a, b, c in CAPS:
        if a <= t < b:
            txt = " ".join(w["w"] for w in c).upper().replace("MACARTHUR", "McARTHUR")
            img, _ = text_layer(img, txt, W / 2, H * 0.68, 78 * s, (255, 255, 255), (0, 0, 0), max(2, int(8 * s)))
            break
    # flashes: police camera (A) + Polaroid (F3)
    fl = 0.0
    if shot == "A":
        for ft in FLASH_A:
            if ft <= t < ft + 3 / FPS: fl = max(fl, 1.0 - (t - ft) * FPS / 3.2)
    if shot == "F3" and 18.38 <= t < 18.38 + 3 / FPS: fl = 1.0 - (t - 18.38) * FPS / 3.2
    if fl > 0:
        img = Image.blend(img, Image.new("RGBA", img.size, (255, 255, 255, 255)), min(0.92, 0.95 * fl))
    return img

def main():
    src, out, first, last, outw = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
    tmp = out + "_frames"; os.makedirs(tmp, exist_ok=True)
    for f in range(first, last + 1):
        img = Image.open(os.path.join(src, f"{f:04d}.png")).convert("RGBA")
        if img.size[0] != outw: img = img.resize((outw, int(outw * 16 / 9)), Image.LANCZOS)
        composite(img, f, src).convert("RGB").save(os.path.join(tmp, f"{f:04d}.png"))
    t0 = (first - 1) / FPS; dur = (last - first + 1) / FPS
    cmd = ["ffmpeg", "-loglevel", "error", "-y", "-framerate", str(FPS), "-start_number", str(first), "-i", os.path.join(tmp, "%04d.png"),
           "-ss", f"{t0:.3f}", "-t", f"{dur:.3f}", "-i", ROOT + "work/soundtrack.wav",
           "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out]
    subprocess.run(cmd, check=True); print("WROTE", out)

if __name__ == "__main__": main()
