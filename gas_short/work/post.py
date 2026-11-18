"""Composite rendered frames + captions/pop-ups/Zzz, then encode with the soundtrack.
usage: post.py <frames_dir> <out_mp4> <first> <last> <scale_to_w> [split_dir]"""
import sys, os, json, math, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
ROOT = "/home/user/My-videos/gas_short/"; FPS = 24
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
words = json.load(open(ROOT + "work/words.json"))
ov = json.load(open(ROOT + "work/overlay_data.json")) if os.path.exists(ROOT + "work/overlay_data.json") else {}

# --- captions: 2-3 words, break after punctuation ---
chunks = []; cur = []
for w in words:
    cur.append(w)
    if len(cur) == 3 or w["w"][-1] in ",.!?" or (len(cur) == 2 and len(cur[0]["w"]) + len(cur[1]["w"]) > 13):
        chunks.append(cur); cur = []
if cur: chunks.append(cur)
CAPS = []
for i, c in enumerate(chunks):
    s = c[0]["s"]; e = chunks[i + 1][0]["s"] if i + 1 < len(chunks) else c[-1]["e"] + 0.6
    e = min(e, c[-1]["e"] + 0.7)
    CAPS.append((s, e, c))

POPS = [  # start, end, text, colour
    (2.12, 3.40, "SAVED HIS LIFE", (255, 214, 0)), (6.46, 7.45, "MIDNIGHT SHIFT", (90, 200, 255)),
    (16.82, 17.55, "ROBBED!", (255, 60, 40)), (20.50, 21.75, "SAVED", (80, 255, 120)),
    (22.30, 25.10, "SAME NIGHT", (255, 140, 40)), (27.10, 27.60, "AWAKE", (255, 60, 40)),
    (31.46, 34.00, "SAFETY FIRST", (255, 214, 0))]
ZZZ_SHOTS = {"A1": 0.9, "A2": 0.0, "D": 10.96, "E2": 0.0, "F": 0.0, "K1": 0.0}
FLASHBACK = {"E2", "F"}
GRADE = {"E1": (1.12, 0.98, 0.85), "E3": (1.12, 0.98, 0.85), "G": (1.12, 0.98, 0.85), "K1": (1.1, 1.06, 0.96), "K2": (1.1, 1.06, 0.96)}

def font(sz): return ImageFont.truetype(FONT, sz)

def draw_text_center(img, text, cx, cy, sz, fill, stroke, sw, glow=None, scale=1.0, alpha=1.0):
    sz = max(4, int(sz * scale)); f = font(sz)
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    bb = d.textbbox((0, 0), text, font=f, stroke_width=sw); w, h = bb[2] - bb[0], bb[3] - bb[1]
    x, y = cx - w / 2 - bb[0], cy - h / 2 - bb[1]
    if glow:
        g = Image.new("RGBA", img.size, (0, 0, 0, 0)); gd = ImageDraw.Draw(g)
        gd.text((x, y), text, font=f, fill=glow + (255,), stroke_width=sw * 3, stroke_fill=glow + (255,))
        g = g.filter(ImageFilter.GaussianBlur(sz * 0.35))
        layer = Image.alpha_composite(layer, g); layer = Image.alpha_composite(layer, g)
        d = ImageDraw.Draw(layer)
    d.text((x, y), text, font=f, fill=fill, stroke_width=sw, stroke_fill=stroke)
    if alpha < 1:
        a = layer.split()[3].point(lambda v: int(v * alpha)); layer.putalpha(a)
    return Image.alpha_composite(img, layer)

def pop_scale(u):  # u seconds since start -> overshoot pop
    k = min(u / 0.22, 1.0)
    return 0.2 + 0.8 * k + 0.25 * math.sin(k * math.pi) if k < 1 else 1.0 + 0.03 * math.sin(u * 9)

def composite(img, f):
    t = (f - 1) / FPS; W, H = img.size; s = W / 1080
    o = ov.get(str(f), {}); shot = o.get("shot", "")
    if shot in GRADE:     # dawn = warm, day = bright & warm
        a = np.asarray(img.convert("RGB")).astype(np.float32) / 255 * np.array(GRADE[shot])
        img = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).convert("RGBA")
    if shot in FLASHBACK:   # cool blue flashback grade + vignette
        a = np.asarray(img.convert("RGB")).astype(np.float32) / 255
        lum = a @ np.array([0.3, 0.59, 0.11])
        g = np.stack([lum * 0.55, lum * 0.8, lum * 1.15 + 0.04], -1) * 0.75 + a * 0.25
        yy, xx = np.mgrid[0:H, 0:W]; v = 1 - 0.55 * (((xx - W / 2) / (W / 1.4)) ** 2 + ((yy - H / 2) / (H / 1.4)) ** 2)
        img = Image.fromarray((np.clip(g * v[..., None], 0, 1) * 255).astype(np.uint8)).convert("RGBA")
        img = draw_text_center(img, "FLASHBACK", W * 0.17, H * 0.045, 34 * s, (200, 225, 255), (0, 0, 0), max(1, int(3 * s)), alpha=0.8)
    # Zzz floating up from the sleeping clerk
    if shot in ZZZ_SHOTS and t >= ZZZ_SHOTS[shot] and "clerk_head" in o:
        hx, hy, hz = o["clerk_head"]
        if hz > 0 and -0.1 < hx < 1.1 and -0.1 < hy < 1.2:
            px, py = hx * W, (1 - hy) * H
            for k in range(3):
                u = ((t * 0.9 + k / 3) % 1.0)
                zx = px + (40 + 90 * u + 25 * math.sin(u * 6 + k)) * s; zy = py - (60 + 260 * u) * s
                img = draw_text_center(img, "Z", zx, zy, (34 + 34 * u + k * 6) * s, (255, 255, 255), (30, 60, 140), max(1, int(4 * s)), glow=(80, 140, 255), alpha=min(1, (1 - u) * 1.6))
    for a, b, txt, colr in POPS:
        if a <= t < b:
            u = t - a; fade = min(1.0, (b - t) / 0.15)
            img = draw_text_center(img, txt, W / 2, H * 0.22, 118 * s if len(txt) < 12 else 100 * s, (255, 255, 255), colr, max(2, int(7 * s)),
                                   glow=colr, scale=pop_scale(u), alpha=fade)
    for a, b, c in CAPS:
        if a <= t < b:
            txt = " ".join(w["w"] for w in c).upper()
            img = draw_text_center(img, txt, W / 2, H * 0.70, 76 * s, (255, 255, 255), (0, 0, 0), max(2, int(8 * s)))
            break
    return img

def main():
    src, out, first, last, outw = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
    split = sys.argv[6] if len(sys.argv) > 6 else None
    tmp = out + "_frames"; os.makedirs(tmp, exist_ok=True)
    for f in range(first, last + 1):
        img = Image.open(os.path.join(src, f"{f:04d}.png")).convert("RGBA")
        o = ov.get(str(f), {})
        if split and o.get("shot") == "J" and os.path.exists(os.path.join(split, f"{f:04d}.png")):
            b = Image.open(os.path.join(split, f"{f:04d}.png")).convert("RGBA").resize(img.size)
            W, H = img.size; top = img.crop((0, H // 4, W, H // 4 + H // 2)); bot = b.crop((0, H // 4, W, H // 4 + H // 2))
            img = Image.new("RGBA", (W, H)); img.paste(top, (0, 0)); img.paste(bot, (0, H // 2))
            d = ImageDraw.Draw(img); d.rectangle((0, H // 2 - 4, W, H // 2 + 4), fill=(255, 255, 255, 255))
            img = draw_text_center(img, "AWAKE", W * 0.5, H * 0.06, 60 * W / 1080, (255, 255, 255), (200, 30, 30), 5)
            img = draw_text_center(img, "ASLEEP", W * 0.5, H * 0.56, 60 * W / 1080, (255, 255, 255), (40, 90, 220), 5)
        if img.size[0] != outw: img = img.resize((outw, int(outw * 16 / 9)), Image.LANCZOS)
        composite(img, f).convert("RGB").save(os.path.join(tmp, f"{f:04d}.png"))
    t0 = (first - 1) / FPS; dur = (last - first + 1) / FPS
    cmd = ["ffmpeg", "-loglevel", "error", "-y", "-framerate", str(FPS), "-start_number", str(first), "-i", os.path.join(tmp, "%04d.png"),
           "-ss", f"{t0:.3f}", "-t", f"{dur:.3f}", "-i", ROOT + "work/soundtrack.wav",
           "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out]
    subprocess.run(cmd, check=True); print("WROTE", out)

if __name__ == "__main__": main()
