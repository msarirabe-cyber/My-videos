"""Owner: take "make yourself look huge" and "open your jacket" out of audio and video. Removes source frame ranges CUTS
from the composed 1080x1920 frames, each join with a 4-frame dissolve; writes the words json shifted to match and the
audio cut list (seconds) for ffmpeg.
usage: cut.py IN_DIR OUT_DIR WORDS_IN WORDS_OUT   -> prints the new LAST frame"""
import sys, os, json
from PIL import Image
IN, OUT, WI, WO = sys.argv[1:5]; os.makedirs(OUT, exist_ok=True)
CUTS = [(81, 117), (142, 165)]     # 3.333-4.875 s "make yourself look huge" | 5.875-6.875 s "open your jacket"
LAST, X = 488, 4
removed = {f for a, b in CUTS for f in range(a, b + 1)}
k = 0
for f in range(1, LAST + 1):
    if f in removed: continue
    k += 1; im = Image.open(f'{IN}/f_{f:04d}.png').convert('RGB')
    for a, b in CUTS:                # dissolve into the far side of the join over the X frames before it
        if a - X <= f < a:
            j = f - (a - X); im = Image.blend(im, Image.open(f'{IN}/f_{f + (b - a + 1):04d}.png').convert('RGB'), (j + 1) / (X + 1))
    im.save(f'{OUT}/f_{k:04d}.png')
SEC = [((a - 1) / 24, b / 24) for a, b in CUTS]
W = json.load(open(WI)); out = []
for s, e, t in W:
    if any(c0 <= s < c1 for c0, c1 in SEC): continue
    d = sum(c1 - c0 for c0, c1 in SEC if s >= c1)
    out.append([s - d, e - d, t])
json.dump(out, open(WO, 'w'))
print(k)
