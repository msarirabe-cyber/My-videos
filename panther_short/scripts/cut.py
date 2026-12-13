"""Owner: take "open your jacket" out of audio and video. Removes source frames CUT0..CUT1 (5.875-6.875 s = 1.0 s)
from the composed 1080x1920 frames, with a 4-frame dissolve into the join; writes words json shifted to match.
usage: cut.py IN_DIR OUT_DIR WORDS_IN WORDS_OUT   -> prints the new LAST frame"""
import sys, os, json
from PIL import Image
IN, OUT, WI, WO = sys.argv[1:5]; os.makedirs(OUT, exist_ok=True)
CUT0, CUT1, LAST, X = 142, 165, 488, 4
n = CUT1 - CUT0 + 1; T0, DT = (CUT0 - 1) / 24, n / 24
k = 0
for f in list(range(1, CUT0)) + list(range(CUT1 + 1, LAST + 1)):
    k += 1; im = Image.open(f'{IN}/f_{f:04d}.png').convert('RGB')
    if CUT0 - X <= f < CUT0:                                   # dissolve: blend in the frames just before the join's far side
        j = f - (CUT0 - X); im = Image.blend(im, Image.open(f'{IN}/f_{f + n:04d}.png').convert('RGB'), (j + 1) / (X + 1))
    im.save(f'{OUT}/f_{k:04d}.png')
W = json.load(open(WI))
W2 = [w for w in W if not (T0 <= w[0] < T0 + DT)]
W2 = [[a - DT, b - DT, t] if a >= T0 + DT else [a, b, t] for a, b, t in W2]
json.dump(W2, open(WO, 'w'))
print(k)
