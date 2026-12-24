"""ring_finger_short: the red X pops over the young man on "aren't" (quick pop with a small overshoot, then held to the end),
positions from xpos.json (his crown and chin projected each frame). Frames that need no X are linked, not copied.
usage: hz_compose.py FRAMES_IN FRAMES_OUT LAST"""
import sys, os, json
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hz_redx import red_x
IN, OUT, LAST = sys.argv[1], sys.argv[2], int(sys.argv[3]); os.makedirs(OUT, exist_ok=True)
HERE = os.path.dirname(os.path.abspath(__file__))
W = json.load(open(os.path.join(HERE, '..', 'rf_words.json')))
NOT = next(a for a, b, x in W if x.strip('.,!?').lower() == "aren't")
X0 = int(round(NOT * 24)) + 1
XP = {int(k): v for k, v in json.load(open(os.environ.get('XPOS') or os.path.join(HERE, '..', 'xpos.json'))).items()}
POP = [0.0, 0.55, 1.05, 1.22, 1.12, 1.0]
for f in range(1, LAST + 1):
    src, dst = f'{IN}/{f:04d}.png', f'{OUT}/{f:04d}.png'
    if os.path.exists(dst): os.remove(dst)
    if f < X0 or f not in XP: os.symlink(os.path.abspath(src), dst); continue
    s = POP[min(len(POP) - 1, f - X0)]
    red_x(Image.open(src).convert('RGB'), XP[f], s).save(dst, compress_level=1)
print('composed, X from frame', X0)
