"""Overlay pop-ups + captions on rendered frames, mix audio, encode mp4.
usage: compose.py <frames_dir> <out_mp4> [start_frame] [end_frame] [scale_to WxH]"""
import sys, os, json, math, glob, re, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from timeline import POPUPS
import audio
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FPS = 30

def font(px): return ImageFont.truetype(FB, max(8, int(px)))

CAP_GROUPS = [2, 3, 3, 3, 3,  2, 2, 2, 2, 3, 2, 2,  3, 2, 2, 1, 3,  3, 2,  2, 2, 3, 2,  3, 2,  3, 3,  2, 3,
              3, 2, 2,  2, 3,  3, 2, 1, 3]

def captions():
    words = json.load(open(os.path.join(ROOT, "build", "words.json")))
    assert sum(CAP_GROUPS) == len(words), (sum(CAP_GROUPS), len(words))
    chunks, i = [], 0
    for g in CAP_GROUPS:
        chunks.append(words[i:i + g]); i += g
    out = []
    for k, c in enumerate(chunks):
        t0 = c[0][0]; t1 = c[-1][1] + 0.25
        if k + 1 < len(chunks): t1 = min(t1, chunks[k + 1][0][0])
        txt = " ".join(w[2] for w in c).upper().replace(".", "").replace(",", "").replace("$1600", "$1,600")
        out.append((t0, t1, txt))
    return out

def outlined(d, xy, text, f, fill, stroke, sw, anchor="mm"):
    d.text(xy, text, font=f, fill=fill, anchor=anchor, stroke_width=sw, stroke_fill=stroke)

STYLES = {
    "red": ((220, 30, 40), (255, 255, 255)),
    "yellow": ((255, 205, 20), (20, 20, 20)),
    "green": ((40, 160, 70), (255, 255, 255)),
    "nametag": ((255, 255, 255), (0, 83, 170)),
    "screen": ((10, 30, 60), (80, 255, 120)),
}

def pop_scale(t, t0):
    k = (t - t0) * FPS
    if k < 0: return 0
    seq = [0.0, 0.55, 1.0, 1.18, 1.08, 1.0]
    return seq[int(k)] if k < len(seq) else 1.0

def draw_popup(img, text, style, t, t0, t1, anchor_pt, pos):
    W, H = img.size
    s = pop_scale(t, t0)
    if s < 0.05: return
    if s <= 0 or t > t1: return
    bg, fg = STYLES[style]
    fs = H * 0.062
    probe = ImageDraw.Draw(img)
    while probe.textlength(text, font=font(fs)) > W * 0.78: fs *= 0.94
    fs *= s
    f = font(fs)
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    cx, cy = pos[0] * W, pos[1] * H
    bb = d.textbbox((0, 0), text, font=f, stroke_width=0)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    pad = fs * 0.35
    box = [cx - tw / 2 - pad, cy - th / 2 - pad * 0.8, cx + tw / 2 + pad, cy + th / 2 + pad * 0.8]
    # arrow from bubble to the subject
    if anchor_pt is not None and anchor_pt[2] > 0:
        ax, ay = anchor_pt[0] * W, anchor_pt[1] * H
        sx, sy = cx, box[3] if ay > cy else box[1]
        dx, dy = ax - sx, ay - sy; L = math.hypot(dx, dy)
        if L > 30:
            ux, uy = dx / L, dy / L
            ex, ey = ax - ux * H * 0.03, ay - uy * H * 0.03
            lw = max(3, int(H * 0.012 * s))
            d.line([(sx, sy), (ex, ey)], fill=(0, 0, 0, 255), width=lw + 6)
            d.line([(sx, sy), (ex, ey)], fill=bg + (255,), width=lw)
            hl = H * 0.035 * s
            px, py = -uy, ux
            tri = [(ax - ux * H * 0.012, ay - uy * H * 0.012), (ex - ux * hl * 0.2 + px * hl * 0.6, ey - uy * hl * 0.2 + py * hl * 0.6),
                   (ex - ux * hl * 0.2 - px * hl * 0.6, ey - uy * hl * 0.2 - py * hl * 0.6)]
            d.polygon(tri, fill=bg + (255,), outline=(0, 0, 0, 255), width=4)
    d.rounded_rectangle(box, radius=fs * 0.3, fill=bg + (255,), outline=(0, 0, 0, 255), width=max(3, int(fs * 0.08)))
    outlined(d, (cx, cy), text, f, fg + (255,), (0, 0, 0, 255) if style in ("red", "green") else bg + (255,), max(2, int(fs * 0.06)) if style in ("red", "green") else 0)
    img.alpha_composite(layer)

def draw_caption(img, text, t, t0):
    W, H = img.size
    k = min(1.0, (t - t0) * FPS / 3.0)
    s = 0.85 + 0.15 * k
    d = ImageDraw.Draw(img)
    fs = H * 0.052
    while d.textlength(text, font=font(fs)) > W * 0.86: fs *= 0.95
    f = font(fs * s)
    outlined(d, (W / 2, H * 0.70), text, f, (255, 255, 255, 255), (0, 0, 0, 255), max(3, int(H * 0.0065)))

def draw_subscribe(img, t):
    """Red SUBSCRIBE button pops up (31.0 s) and gets clicked by a cursor (31.6 s)."""
    t0, tc = 30.95, 31.55
    if t < t0: return
    W, H = img.size
    s = pop_scale(t, t0)
    pressed = tc <= t < tc + 0.12
    clicked = t >= tc
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    bw, bh = W * 0.62 * s, H * 0.075 * s
    if pressed: bw *= 0.94; bh *= 0.94
    cx, cy = W / 2, H * 0.83
    col = (110, 110, 110) if clicked else (215, 25, 30)
    d.rounded_rectangle([cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2], radius=bh * 0.22, fill=col + (255,), outline=(0, 0, 0, 255), width=max(2, int(H * 0.004)))
    label = "SUBSCRIBED" if clicked else "SUBSCRIBE"
    fs = bh * 0.55
    while fs > 6 and d.textlength(label, font=font(fs)) > bw * 0.85: fs *= 0.95
    d.text((cx, cy), label, font=font(fs), fill=(255, 255, 255, 255), anchor="mm")
    # cursor arrow moving in to click
    k = max(0.0, min(1.0, (t - (t0 + 0.2)) / (tc - t0 - 0.2)))
    k = 1 - (1 - k) ** 3
    px = cx + W * 0.30 * (1 - k) + bw * 0.18; py = cy + H * 0.12 * (1 - k) + bh * 0.15
    sc_ = H * 0.045
    arrow = [(0, 0), (0, 1.0), (0.28, 0.75), (0.45, 1.1), (0.58, 1.04), (0.42, 0.7), (0.78, 0.7)]
    pts = [(px + x * sc_, py + y * sc_) for x, y in arrow]
    d.polygon(pts, fill=(255, 255, 255, 255), outline=(0, 0, 0, 255), width=max(2, int(H * 0.003)))
    img.alpha_composite(layer)

def main():
    fdir, out = sys.argv[1], sys.argv[2]
    pts = json.load(open(os.path.join(fdir, "points.json")))
    params = json.load(open(os.path.join(fdir, "params.json")))
    frames = sorted(glob.glob(os.path.join(fdir, "f_*.png")))
    if len(sys.argv) > 4:
        a, b = int(sys.argv[3]), int(sys.argv[4])
        frames = [f for f in frames if a <= int(re.findall(r"(\d+)", os.path.basename(f))[0]) <= b]
    size = tuple(map(int, sys.argv[5].split("x"))) if len(sys.argv) > 5 else None
    caps = captions()
    odir = fdir.rstrip("/") + "_comp"; os.makedirs(odir, exist_ok=True)
    for i, fp in enumerate(frames):
        n = int(re.findall(r"(\d+)", os.path.basename(fp))[0])
        t = (n - 1) / FPS
        cpath = os.path.join(odir, "c_%04d.png" % (i + 1))
        if os.environ.get("SKIP_EXISTING") and os.path.getsize(cpath if os.path.exists(cpath) else fp) and os.path.exists(cpath): continue
        img = Image.open(fp).convert("RGBA")
        if size and img.size != size: img = img.resize(size, Image.LANCZOS)
        P = pts.get(str(n), {})
        for (text, t0, t1, style, anc, pos) in POPUPS:
            if t0 <= t <= t1 + 0.0001:
                draw_popup(img, text, style, t, t0, t1, P.get(anc) if anc else None, pos)
        draw_subscribe(img, t)
        for (t0, t1, txt) in caps:
            if t0 <= t < t1: draw_caption(img, txt, t, t0)
        img.convert("RGB").save(os.path.join(odir, "c_%04d.png" % (i + 1)))
    first = int(re.findall(r"(\d+)", os.path.basename(frames[0]))[0])
    t_start = (first - 1) / FPS; dur = len(frames) / FPS
    wav = out[:-4] + ".wav"
    audio.mix(wav, t_start, dur, slap_t=(params.get("slap", 19) - 1) / FPS)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(odir, "c_%04d.png"), "-i", wav,
                    "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                    "-shortest", "-movflags", "+faststart", out], check=True)
    print("wrote", out)

if __name__ == "__main__":
    main()
