"""Final assembly: 2D cards + 3D frames (720x1280 -> 1080x1920 lanczos) + timer + on-screen lines + dissolves + fade,
soundtrack from the reference + 3D sound effects. Writes the main mp4 and an SFX-only mp4.
usage: python make_final.py <frames_dir> <out_basename> [first last]  (frames-only pass if 'frames' given)"""
import os, sys, json, math, subprocess, numpy as np, wave
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import overlay
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.join(HERE, '..', 'reference_1080p.mp4')
RAW, OUT = (sys.argv[1], sys.argv[2]) if __name__ == '__main__' else (os.environ.get('RAW', ''), '')
W, H = 1080, 1920
N = 3240
SCENE_START = [121, 727, 856, 1201, 1276, 1921, 1981, 2047, 2191, 2431, 2671]   # first global frame of each 3D scene
DISSOLVE = {727, 856, 1201, 1276, 2047, 2191, 2431, 2671}                       # time jumps get a 4-frame dissolve
CARD2 = (1843, 1920)                                                             # black 'So... / I DISAPPEARED.' card

# ---- lines: reference timing, placed like the reference (left / right / centre), stacked top to bottom
L = json.load(open(os.path.join(HERE, 'lines.json')))
table = []
for d in L:
    t0, t1 = d['t_in'], d['t_out']
    if d['text'] == 'So…': t1 = 63.9
    if d['text'] == 'I DISAPPEARED.': t1 = 63.9
    if d['text'] == 'THE REAL ME.': t1 = 107.6
    col, row = d['col'], d['row']
    al = 'left' if col <= 2.2 else ('right' if col >= 4.8 else 'center')
    y = 0.15 + row * 0.12
    if d['text'] in ('So…',): y = 0.40
    if d['text'] == 'I DISAPPEARED.': y = 0.47; al = 'center'
    size = 46 if d['big'] else 27
    table.append((d['text'], t0, t1, 0.07, y, al, size, d['big']))

def frame3d(g):
    p = os.path.join(RAW, f'f_{g:05d}.png')
    return Image.open(p).convert('RGB').resize((W, H), Image.LANCZOS) if os.path.exists(p) else None

def compose(g, cache):
    t = (g - 1) / 30.0
    if g <= 120:
        im = overlay.card(W, H, t)
    elif CARD2[0] <= g <= CARD2[1]:
        im = Image.new('RGB', (W, H), (0, 0, 0))
    else:
        im = frame3d(g)
        if im is None: im = cache.get('last') or Image.new('RGB', (W, H))
        if g in {s + k for s in DISSOLVE for k in range(4)}:
            s = max(x for x in DISSOLVE if x <= g); prev = frame3d(s - 1) or cache.get('last')
            if prev is not None: im = Image.blend(prev, im, (g - s + 1) / 5.0)
        # fades to black: into the card at 61.4 s (from 60.6), and the ending (from 107.0)
        f = 1.0
        if 1818 <= g < CARD2[0]: f = 1 - (g - 1818) / (CARD2[0] - 1818)
        if g >= 3211: f = max(0.0, 1 - (g - 3211) / 29.0)
        if f < 1: im = Image.blend(Image.new('RGB', (W, H)), im, max(0.0, f))
        cache['last'] = im
    im = overlay.timer(im, t)
    im = overlay.lines(im, t, table)
    return im

if __name__ == '__main__':
    mode = sys.argv[3] if len(sys.argv) > 3 else 'all'
    tmp = OUT + '_frames'; os.makedirs(tmp, exist_ok=True)
    if mode in ('frames', 'all'):
        a = int(sys.argv[4]) if len(sys.argv) > 4 else 1; b = int(sys.argv[5]) if len(sys.argv) > 5 else N
        cache = {}
        for g in range(a, b + 1):
            q = os.path.join(tmp, f'c_{g:05d}.jpg')
            if os.path.exists(q) and g < b: continue
            compose(g, cache).save(q, quality=95)
        print('frames', a, b)
