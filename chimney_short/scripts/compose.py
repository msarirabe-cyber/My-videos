"""Captions + opening IDIOT pop-up on rendered frames, mix sound, encode.
usage: compose.py <frames_dir> <out_mp4> [start end] [WxH] [--stems]"""
import sys, os, json, math, glob, re, subprocess
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import audio
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"; FPS = 30
def font(px): return ImageFont.truetype(FB, max(8, int(px)))

def captions():
    W = json.load(open(os.path.join(ROOT, "build", "words.json")))["words"]
    groups, cur = [], []
    for i, w in enumerate(W):
        cur.append(w)
        end_punct = w["w"][-1] in ".,!?"
        gap = W[i + 1]["s"] - w["e"] if i + 1 < len(W) else 9
        left = len(W) - i - 1
        if end_punct or gap > 0.35 or len(cur) == 3 or (len(cur) == 2 and left in (1,)) :
            if len(cur) == 1 and not end_punct and gap < 0.35 and left > 0: continue
            groups.append(cur); cur = []
    if cur: groups.append(cur)
    out = []
    for k, g in enumerate(groups):
        t0 = g[0]["s"]; t1 = g[-1]["e"] + 0.3
        if k + 1 < len(groups): t1 = min(t1, groups[k + 1][0]["s"])
        txt = " ".join(w["w"] for w in g).upper()
        txt = re.sub(r"[.,!?]", "", txt).replace("911", "9-1-1").replace("BARUBE", "BERUBE")
        out.append((t0, t1, txt))
    return out

def draw_caption(img, text, t, t0):
    W, H = img.size; k = min(1.0, (t - t0) * FPS / 3.0); s = 0.85 + 0.15 * k
    d = ImageDraw.Draw(img); fs = H * 0.052
    while d.textlength(text, font=font(fs)) > W * 0.86: fs *= 0.95
    d.text((W / 2, H * 0.70), text, font=font(fs * s), fill=(255, 255, 255, 255), anchor="mm",
           stroke_width=max(3, int(H * 0.0065)), stroke_fill=(0, 0, 0, 255))

def pop_scale(t, t0):
    k = (t - t0) * FPS
    if k < 0: return 0
    seq = [0.0, 0.55, 1.0, 1.18, 1.08, 1.0]
    return seq[int(k)] if k < len(seq) else 1.0

def draw_idiot(img, t, t0, t1, head):
    """The one allowed pop-up: IDIOT with an arrow at Jesse (idiot videos only)."""
    if t < t0 or t > t1: return
    s = pop_scale(t, t0)
    if s < 0.05: return
    W, H = img.size; layer = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    fs = H * 0.075 * s; f = font(fs); cx, cy = W * 0.5, H * 0.14
    bb = d.textbbox((0, 0), "IDIOT", font=f); tw, th = bb[2] - bb[0], bb[3] - bb[1]; pad = fs * 0.32
    box = [cx - tw / 2 - pad, cy - th / 2 - pad * 0.8, cx + tw / 2 + pad, cy + th / 2 + pad * 0.8]
    red = (220, 30, 40)
    if head:
        ax, ay = head[0] * W, head[1] * H
        sx, sy = cx, box[3]; dx, dy = ax - sx, ay - sy; L = math.hypot(dx, dy)
        if L > 40:
            ux, uy = dx / L, dy / L; ex, ey = ax - ux * H * 0.05, ay - uy * H * 0.05
            lw = max(4, int(H * 0.012 * s))
            d.line([(sx, sy), (ex, ey)], fill=(0, 0, 0, 255), width=lw + 6); d.line([(sx, sy), (ex, ey)], fill=red + (255,), width=lw)
            hl = H * 0.04 * s; px, py = -uy, ux
            tip = (ax - ux * H * 0.03, ay - uy * H * 0.03)
            tri = [tip, (ex + px * hl * 0.6, ey + py * hl * 0.6), (ex - px * hl * 0.6, ey - py * hl * 0.6)]
            d.polygon(tri, fill=red + (255,), outline=(0, 0, 0, 255), width=4)
    d.rounded_rectangle(box, radius=fs * 0.3, fill=red + (255,), outline=(0, 0, 0, 255), width=max(3, int(fs * 0.08)))
    d.text((cx, cy), "IDIOT", font=f, fill=(255, 255, 255, 255), anchor="mm", stroke_width=max(2, int(fs * 0.05)), stroke_fill=(0, 0, 0, 255))
    img.alpha_composite(layer)

def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]; stems = "--stems" in sys.argv
    fdir, out = args[0], args[1]
    frames = sorted(glob.glob(os.path.join(fdir, "f_*.png")))
    if len(args) > 3:
        a, b = int(args[2]), int(args[3]); frames = [f for f in frames if a <= int(re.findall(r"(\d+)", os.path.basename(f))[0]) <= b]
    size = tuple(map(int, args[4].split("x"))) if len(args) > 4 else None
    pts = json.load(open(os.path.join(fdir, "points.json"))) if os.path.exists(os.path.join(fdir, "points.json")) else {}
    marks = json.load(open(os.path.join(ROOT, "build", "words.json")))["marks"]
    caps = captions(); odir = fdir.rstrip("/") + "_comp"; os.makedirs(odir, exist_ok=True)
    for i, fp in enumerate(frames):
        n = int(re.findall(r"(\d+)", os.path.basename(fp))[0]); t = (n - 1) / FPS
        cpath = os.path.join(odir, "c_%04d.png" % (i + 1))
        if os.environ.get("SKIP_EXISTING") and os.path.exists(cpath) and os.path.getsize(cpath): continue
        img = Image.open(fp).convert("RGBA")
        if size and img.size != size: img = img.resize(size, Image.LANCZOS)
        draw_idiot(img, t, marks["idiot"] - 0.05, marks["rob"] - 0.1, pts.get(str(n), {}).get("head"))
        for (t0, t1, txt) in caps:
            if t0 <= t < t1: draw_caption(img, txt, t, t0)
        img.convert("RGB").save(cpath)
    first = int(re.findall(r"(\d+)", os.path.basename(frames[0]))[0]); t_start = (first - 1) / FPS; dur = len(frames) / FPS
    wav = out[:-4] + ".wav"
    vo = out[:-4] + "_voice.wav" if stems else None; sf = out[:-4] + "_sfx.wav" if stems else None
    audio.mix(wav, t_start, dur, vo, sf)
    enc = ["-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart"]
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(odir, "c_%04d.png"), "-i", wav] + enc + [out], check=True)
    print("wrote", out)

if __name__ == "__main__":
    main()
