"""compare.png: Cool Man (original, CC BY) vs lead_man - pairs for front / 3-4 / side, full body row + head row.
python make_compare.py <coolman_dir> <lead_tmp_dir> <out.png>"""
import sys
from PIL import Image
cm, ld, out = sys.argv[1:4]
w = 300
rows = []
for kind in ("full", "head"):
    ims = []
    for v in ("front", "34", "side"):
        ims += [Image.open(f"{cm}/coolman_{kind}_{v}.png").convert("RGB"), Image.open(f"{ld}/lead_{kind}_{v}.png").convert("RGB")]
    rows.append(ims)
h = int(rows[0][0].height * w / rows[0][0].width)
G = Image.new("RGB", (w * 6 + 5 * 6, h * 2 + 6), (255, 255, 255))
for r, ims in enumerate(rows):
    for i, im in enumerate(ims):
        x = i * w + (i // 2) * 12 + (i % 2) * 2
        G.paste(im.resize((w, h), Image.LANCZOS), (x, r * (h + 6)))
G.save(out)
