#!/usr/bin/env python3
"""TAKES.md -> CUTS.txt: one line per cut between takes: '<frame> <ZOOM|WHIP|DISS|IN> <take_in>'.
The cut frame is the first frame of the incoming take (frame = 1 + round(t * 30)); the type is the outgoing take's
'out' column. usage: python3 bk_cuts.py [TAKES.md] [CUTS.txt]"""
import os, re, sys
here = os.path.dirname(os.path.abspath(__file__))
src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, '..', 'TAKES.md')
dst = sys.argv[2] if len(sys.argv) > 2 else os.path.join(here, '..', 'CUTS.txt')
takes = []
for ln in open(src):
    m = re.match(r'\|\s*([A-E]\d+)\s*\|\s*([\d.]+)-([\d.]+)\s*\|.*\|\s*([^|]*)\|\s*$', ln)
    if m: takes.append((m.group(1), float(m.group(2)), float(m.group(3)), m.group(4).strip().split(' ')[0].upper()))
out = []
for (a, a0, a1, kind), (b, b0, b1, _) in zip(takes, takes[1:]):
    assert abs(a1 - b0) < 1e-6, (a, b)
    out.append('%d %s %s' % (1 + round(b0 * 30), kind if kind in ('ZOOM', 'WHIP', 'DISS', 'IN') else 'IN', b))
open(dst, 'w').write('\n'.join(out) + '\n')
print(len(takes), 'takes,', len(out), 'cuts ->', dst)
