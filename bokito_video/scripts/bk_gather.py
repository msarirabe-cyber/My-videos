#!/usr/bin/env python3
"""Lay the render helpers' per-segment frames (frames/<seg>/NNNNN.png) out for bk_post.py: frames/main/NNNNN.png
(one picture per video frame) and frames/xfade/NNNNN.png (the other side of each 6-frame dissolve), as symlinks.
Prints any missing frame. usage: python3 bk_gather.py"""
import os
FR = os.environ.get('FR', '/mnt/project-files/bokito_video/frames')   # preview: FR=.../frames_preview
SEGS = [('A', 1, 441), ('B', 442, 942), ('C', 943, 1872), ('D', 1873, 2532), ('E', 2533, 3166)]   # Zack D takes (TAKES.md): no overlap
JOINS = {}
CONT = {1844: ('C', 'D')}
main, xf = os.path.join(FR, 'main'), os.path.join(FR, 'xfade')
for d in (main, xf): os.makedirs(d, exist_ok=True)
owner = {}
for s, a, b in SEGS:
    for f in range(a, b + 1): owner.setdefault(f, s)
for J, (o, i) in JOINS.items():
    for f in range(J, J + 3): owner[f] = i            # incoming owns J.. ; outgoing J..J+2 go to xfade
miss = []
def link(seg, f, d):
    src = os.path.join(FR, seg, '%05d.png' % f); dst = os.path.join(d, '%05d.png' % f)
    if not os.path.exists(src): miss.append((seg, f)); return
    if os.path.lexists(dst): os.remove(dst)
    os.symlink(src, dst)
for f in range(1, 3167):
    s = owner[f]
    if any(J <= f < J + 3 or J - 3 <= f < J for J in JOINS):
        pass
    link(s, f, main)
for J, (o, i) in JOINS.items():
    for f in range(J - 3, J): link(i, f, xf)
    for f in range(J, J + 3): link(o, f, xf)
print('missing', len(miss), miss[:20])
