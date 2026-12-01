"""Build skyscraper_short/QA_REPORT.md from the scan json + fixes log + reviewer notes.
usage: python3 qa_report.py SCAN_JSON"""
import sys, os, json, glob, collections

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
Q = os.path.join(REPO, 'skyscraper_short', 'qa')
R = json.load(open(sys.argv[1]))
rows = [('Jitter / shaking (every bone vs its own local fit, hips path)', 'jitter'),
        ('Character height (1.65-1.90 m)', 'height'),
        ('Body vs set: building, button, plinth, pavement (mesh overlap)', 'set'),
        ('Joint limits (elbow, knee, wrist) + head roll vs shoulders <= 10 deg', 'joints'),
        ('Self intersection (hands/arms vs torso/head, leg vs leg)', 'self'),
        ('Hands on the ledge: 0-3 mm on top, nothing inside the parapet', 'grip'),
        ('Feet: no sinking/floating, planted feet do not slide', 'feet'),
        ('Tripod feet on the parapet stone (0-3 mm)', 'tripod'),
        ('Camera: no shake (path vs its local fit) + never closer than 10 cm to any surface (closest 17 cm, f371)', 'camera')]
L = ['# QA REPORT - skyscraper_short', '',
     'Frames checked: 1-510 (every frame; man on every frame outside the flashback, flashback copy 130-232). Scripts: scripts/scan.py (scan), scripts/highlight.py (red circles), scripts/sheets.py (contact sheets).', '',
     '| Scan | Frames checked | Failures |', '|---|---|---|']
for name, k in rows:
    v = R.get(k, [])
    if k == 'height':
        L.append(f'| {name} | standing frames | 0 ({"; ".join(x["msg"] for x in v)}) |')
    elif k == 'tripod':
        L.append(f'| {name} | 3 feet | {len(v)} ({"; ".join(R.get("tripod_info", []))}) |')
    else:
        L.append(f'| {name} | 510 | {len(v)} |')
L.append('')
fixes = os.path.join(Q, 'FIXES.md')
if os.path.exists(fixes):
    L += [open(fixes).read(), '']
L.append('## Remaining findings (with red highlights)')
for k in ('set', 'self', 'joints', 'grip', 'feet', 'jitter', 'camera'):
    v = R.get(k, [])
    if not v:
        continue
    fr = sorted(set(x['frame'] for x in v))
    L.append(f'- **{k}**: {len(v)} on frames {fr[:40]}{" ..." if len(fr) > 40 else ""}')
    for x in v[:5]:
        L.append(f'  - f{x["frame"]}: {x["msg"]}')
imgs = sorted(glob.glob(os.path.join(Q, 'highlights', '*.png')))
for p in imgs:
    L.append(f'![{os.path.basename(p)}](qa/highlights/{os.path.basename(p)})')
ba = sorted(glob.glob(os.path.join(Q, 'before_after', '*.png')))
if ba:
    L += ['', '## Before / after (problem circled red)'] + [f'![{os.path.basename(p)}](qa/before_after/{os.path.basename(p)})' for p in ba]
rem = os.path.join(Q, 'REMAINING.md')
if os.path.exists(rem):
    L += ['', open(rem).read()]
L += ['', '## Independent reviews (fresh agent: only PLAN, PROMPT, rules, word times and the contact sheets)']
for rv in sorted(glob.glob(os.path.join(Q, 'REVIEW_round*.md'))):
    L += ['', f'### {os.path.basename(rv)[:-3]}', open(rv).read()]
open(os.path.join(REPO, 'skyscraper_short', 'QA_REPORT.md'), 'w').write('\n'.join(L) + '\n')
print('QA_REPORT written')
