"""Review contact sheets from the rendered library frames (labels only on the sheets, never in the videos).
python3 sheets_kid.py <framesdir> <timeline.json> <outdir> [per_clip=4]"""
import json, sys, os, subprocess
fr, tl, outd = sys.argv[1], json.load(open(sys.argv[2])), sys.argv[3]
k = int(sys.argv[4]) if len(sys.argv) > 4 else 4
os.makedirs(outd, exist_ok=True)
tiles = []
for i, (clip, first, s0, s1) in enumerate(tl):
    n = len(range(s0, s1 + 1, 2))
    for j in range(k):
        idx = first + int(round(j * (n - 1) / max(1, k - 1)))
        tiles.append((f"{fr}/{idx:05d}.png", f"{clip} #{j + 1}"))
per = 32
for p in range(0, len(tiles), per):
    args = ["montage"]
    for f, lab in tiles[p:p + per]:
        args += ["-label", lab, f]
    args += ["-tile", "8x", "-geometry", "180x320+2+2", "-pointsize", "11", os.path.join(outd, f"library_sheet_{p // per + 1:02d}.jpg")]
    subprocess.run(args, check=True)
print("sheets", (len(tiles) + per - 1) // per)
