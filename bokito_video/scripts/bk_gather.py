#!/usr/bin/env python3
"""Lay the render helpers' per-segment frames (frames/<seg>/NNNNN.png) out for bk_post.py: frames/main/NNNNN.png
(one picture per video frame) and frames/xfade/NNNNN.png (the other side of each 6-frame dissolve), as symlinks.
Prints any missing frame. usage: python3 bk_gather.py"""
import os
FR = '/mnt/project-files/bokito_video/frames'
SEGS = [('A', 1, 433), ('B', 427, 940), ('C', 934, 1843), ('D', 1844, 2692), ('E', 2686, 3022), ('E2', 3016, 3166)]
JOINS = {430: ('A', 'B'), 937: ('B', 'C'), 2689: ('D', 'E'), 3019: ('E', 'E2')}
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
