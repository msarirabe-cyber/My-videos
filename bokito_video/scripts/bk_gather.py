#!/usr/bin/env python3
"""Lay the per-segment frames (FR/<seg>/NNNNN.png) out for bk_post.py as FR/main/NNNNN.png symlinks (one per video
frame). Zack D takes (TAKES.md): segments don't overlap, cuts are made in bk_post.py from CUTS.txt.
FALLBACK=1: a frame that is not rendered yet is linked to that take's approved still (stills/seg<S>_*_<take>_*.png or
stills/seg<S>_<take>_*.png); bk_post.py holds it with a slow push so the preview can go out on time. Prints what is
missing / filled. usage: [FR=...] [FALLBACK=1] python3 bk_gather.py"""
import os, re, glob
FR = os.environ.get('FR', '/mnt/project-files/bokito_video/frames')   # preview: FR=.../frames_preview
ST = '/mnt/project-files/bokito_video/stills'
HERE = os.path.dirname(os.path.abspath(__file__))
SEGS = [('A', 1, 441), ('B', 442, 942), ('C', 943, 1872), ('D', 1873, 2532), ('E', 2533, 3166)]
main = os.environ.get('MAIN', '/tmp/bk_asm/main'); os.makedirs(main, exist_ok=True)   # symlinks: local disk (the project folder can't hold links)
takes = []
for ln in open(os.path.join(HERE, '..', 'TAKES.md')):
    m = re.match(r'\|\s*([A-E]\d+)\s*\|\s*([\d.]+)-([\d.]+)\s*\|', ln)
    if m: takes.append((m.group(1), 1 + round(float(m.group(2)) * 30), round(float(m.group(3)) * 30)))
def take_of(f):
    for t, a, b in takes:
        if a <= f <= b: return t
def still_for(t):
    s = t[0]
    c = sorted(glob.glob(os.path.join(ST, 'seg%s_*_%s_*.png' % (s, t))) + glob.glob(os.path.join(ST, 'seg%s_%s_*.png' % (s, t))))
    c = [x for x in c if 'xray' not in x and 'bandages' not in x]     # round 6: X-ray and bandage shots are gone
    return max(c, key=os.path.getmtime) if c else None                # newest approved still of the take
miss, filled = {}, {}
FR2 = os.environ.get('FR2', '')   # second source (e.g. frames_lq): used where FR has no frame
nlq = 0
for s, a, b in SEGS:
    for f in range(a, b + 1):
        src = os.path.join(FR, s, '%05d.png' % f); dst = os.path.join(main, '%05d.png' % f)
        if os.path.lexists(dst): os.remove(dst)
        if os.path.exists(src): os.symlink(src, dst); continue
        src2 = os.path.join(FR2, s, '%05d.png' % f) if FR2 else ''
        if src2 and os.path.exists(src2): os.symlink(src2, dst); nlq += 1; continue
        t = take_of(f); st = still_for(t) if os.environ.get('FALLBACK') == '1' and t else None
        if st: os.symlink(st, dst); filled.setdefault(t, 0); filled[t] += 1
        else: miss.setdefault(s, []).append(f)
# dissolve frames (the other side of a DISS cut) that helpers rendered into FR/<seg>/xfade/
xf = os.environ.get('XFD', '/tmp/bk_asm/xfade'); os.makedirs(xf, exist_ok=True); nx = 0
for s, a, b in SEGS:
    d = os.path.join(FR, s, 'xfade')
    if not os.path.isdir(d): continue
    for n in os.listdir(d):
        if not n.endswith('.png'): continue
        dst = os.path.join(xf, n)
        if os.path.lexists(dst): os.remove(dst)
        os.symlink(os.path.join(d, n), dst); nx += 1
print('frames from FR2:', nlq)
print('dissolve frames linked:', nx, '->', xf)
for s, fs in miss.items(): print('missing', s, len(fs), 'frames', fs[0], '...', fs[-1])
print('filled from take stills:', filled if filled else 'none')
