"""Contact sheets for review (labels allowed on QA sheets, not in the videos).
    python3 make_sheets.py frames <dir> <out_prefix> <cols> <every>        -> numbered frame sheets
    python3 make_sheets.py library <dir> <out_prefix>                       -> 3 frames per clip, labelled"""
import sys, os, glob, json
from PIL import Image, ImageDraw, ImageFont
mode = sys.argv[1]
try:
    FONT = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 16)
except Exception:
    FONT = ImageFont.load_default()


def sheet(items, cols, out, tw=180):
    ims = []
    for lab, p in items:
        im = Image.open(p).convert("RGB")
        im = im.resize((tw, int(im.height * tw / im.width)))
        ims.append((lab, im))
    w, h = ims[0][1].size
    rows = (len(ims) + cols - 1) // cols
    S = Image.new("RGB", (w * cols, (h + 22) * rows), (18, 18, 20))
    d = ImageDraw.Draw(S)
    for i, (lab, im) in enumerate(ims):
        x, y = (i % cols) * w, (i // cols) * (h + 22)
        S.paste(im, (x, y)); d.text((x + 4, y + h + 2), lab, fill=(235, 235, 235), font=FONT)
    S.save(out)
    print(out)


if mode == "frames":
    d, pre, cols, every = sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5])
    fs = sorted(glob.glob(os.path.join(d, "f*.png")))[::every]
    per = cols * 5
    for k in range(0, len(fs), per):
        sheet([(os.path.basename(f)[1:-4], f) for f in fs[k:k + per]], cols, f"{pre}_{k // per + 1:02d}.png")
else:
    d, pre = sys.argv[2], sys.argv[3]
    idx = json.load(open(os.path.join(d, "index.json")))
    fs = sorted(glob.glob(os.path.join(d, "f*.png")))
    starts = [int(round(t * 30)) for _, t in idx] + [len(fs)]
    items = []
    for i, (clip, _) in enumerate(idx):
        a, b = starts[i], starts[i + 1]
        for j, k in enumerate((a, (a + b) // 2, b - 1)):
            if 0 <= k < len(fs):
                items.append((f"{clip} {j + 1}", fs[k]))
    per = 6 * 7
    for k in range(0, len(items), per):
        sheet(items[k:k + per], 6, f"{pre}_{k // per + 1:02d}.png", tw=160)
