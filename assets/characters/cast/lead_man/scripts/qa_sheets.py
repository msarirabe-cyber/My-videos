"""Contact sheets for the reviewer from the montage frames: 4 frames per clip, clip name under each (QA only - never
in a video). python qa_sheets.py <framesdir> <outdir>"""
import sys, os, glob, json
from PIL import Image, ImageDraw
fd, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
segs = sorted((json.load(open(p)) for p in glob.glob(os.path.join(fd, "seg_*.json"))), key=lambda s: s["first"])
tiles = []
for s in segs:
    n = s["last"] - s["first"] + 1
    for k in (0, n // 3, 2 * n // 3, n - 1):
        f = s["first"] + k
        p = os.path.join(fd, f"m{f:05d}.png")
        if os.path.exists(p):
            tiles.append((p, f"{s['clip']} f{s['clip_frames'][0] + k}"))
W, H, cols, per = 180, 320, 8, 32
for i in range(0, len(tiles), per):
    chunk = tiles[i:i + per]
    rows = (len(chunk) + cols - 1) // cols
    G = Image.new("RGB", (W * cols, (H + 16) * rows), (15, 15, 15))
    d = ImageDraw.Draw(G)
    for j, (p, lab) in enumerate(chunk):
        x, y = (j % cols) * W, (j // cols) * (H + 16)
        G.paste(Image.open(p).convert("RGB").resize((W, H)), (x, y))
        d.text((x + 3, y + H + 2), lab, fill=(255, 255, 255))
    G.save(os.path.join(out, f"library_sheet_{i // per + 1:02d}.png"))
print(len(tiles), "tiles")
