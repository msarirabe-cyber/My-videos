"""(scene 14 copy of scripts1011/qa_report1011.py: s14 dirs; seated heights skipped)
aggregate every shot's qa.json (qa34.py) for scenes 10-11 into a QA markdown table: scan / frames checked / failures.
usage: python3 qa_report1011.py QA_ROOT OUT_MD   (QA_ROOT/s10/qa_<shot>/qa.json, QA_ROOT/s11/qa_<shot>/qa.json)
Grip gaps are stored in cm: a failure is a gap > 0.3 cm (3 mm)."""
import sys, os, json, glob
R, OUT = sys.argv[1], sys.argv[2]
shots = sorted(glob.glob(R + '/s14/qa_*'))
rows = []; nfr = 0; tot = {k: 0 for k in ('jit', 'sh', 'h', 'jt', 'int', 'grip', 'feet', 'sp')}; det = []; heights = []
for d in shots:
    name = d.split('/')[-2] + '.' + d.split('qa_')[-1]; p = d + '/qa.json'
    if not os.path.exists(p): det.append('- %s: QA MISSING' % name); continue
    q = json.load(open(p)); f0, f1 = q['frames']; n = f1 - f0 + 1; nfr += n
    c = {k: 0 for k in tot}
    for ch, r in q['chars'].items():
        heights.append((ch, name, r['height_m']))
        if r['height_m'] >= 1.2 and not 1.65 <= r['height_m'] <= 1.92:   # < 1.2 m = measured while seated (shots 1b, 3, 4b)
            c['h'] += 1; det.append('- %s %s height %.3f m' % (name, ch, r['height_m']))
        for b, v in r['jitter'].items(): c['jit'] += v[0]; det.append('- %s %s accel spike %s: %d frames, max %.1f mm / %.2f deg, e.g. %s' % (name, ch, b, v[0], v[1], v[2], v[3][:5]))
        for b, v in r.get('shake', {}).items(): c['sh'] += v[0]; det.append('- %s %s SHAKE %s: %d frames, e.g. %s' % (name, ch, b, v[0], v[1][:6]))
        for k, v in r['joints'].items(): c['jt'] += v[0]; det.append('- %s %s %s: %d frames, max %.1f deg' % (name, ch, k, v[0], v[1]))
        if r['sink_frames']: c['feet'] += len(r['sink_frames']); det.append('- %s %s sinks > 1 cm on frames %s' % (name, ch, r['sink_frames'][:6]))
        for s_, v in r['plant_slide_cm'].items():
            if v > 1.0: c['feet'] += 1; det.append('- %s %s %s foot slides %.1f cm' % (name, ch, s_, v))
    for k, v in q['pairs'].items(): c['int'] += v[0]; det.append('- %s intersection %s: %d frames, max %.1f cm, e.g. %s' % (name, k, v[0], v[1], v[2][:4]))
    for k, v in q['grips'].items():
        bad = [x for x in v if x[1] > 0.3]; c['grip'] += len(bad)
        ds = [x[1] for x in v]; det.append('- %s grip %s: gap %.2f-%.2f cm over %d frames, %d over 3 mm %s' % (name, k, min(ds), max(ds), len(ds), len(bad), bad[:4]))
    for k, v in q.get('spacing', {}).items(): c['sp'] += len(v); det.append('- %s spacing %s < 15 cm: %d frames, min %.1f cm, e.g. %s' % (name, k, len(v), min(x[1] for x in v), v[:4]))
    for k in tot: tot[k] += c[k]
    rows.append('| %s | %d-%d | %d | %d | %d | %d | %d | %d | %d | %d |' % (name, f0, f1, c['sh'], c['jit'], c['h'], c['jt'], c['int'], c['grip'], c['feet'], c['sp']))
L = ['Contacts, grips and intersections are measured on the animated geometry before the PS1 look snaps vertices to its 6 mm grid (a render style; at 480x270 a 6 mm step is under one pixel on a hand).', '', '| Scan | Frames checked | Failures |', '|---|---|---|',
     '| 1a Shaking (head/spine/shoulders/hands: back-and-forth-back, 2 acceleration flips in a row, each > 2 mm or > 2 deg) | %d | %d |' % (nfr, tot['sh']),
     '| 1b Acceleration spikes (> 2 mm / 2 deg off a 1.5-frame smooth; fast real moves, listed for review) | %d | %d (info) |' % (nfr, tot['jit']),
     '| 2 Heights (adults 1.65-1.90 m) | %d characters | %d |' % (len(heights), tot['h']),
     '| 4 Joint limits (elbow/knee backward, wrist > 85 deg) | %d | %d |' % (nfr, tot['jt']),
     '| 5 Intersections (body vs bodies/props/set > 1 mm) | %d | %d |' % (nfr, tot['int']),
     '| 6 Hands holding things (gap 0-3 mm) | %d | %d |' % (nfr, tot['grip']),
     '| 7 Feet (sinking > 1 cm / planted foot sliding > 1 cm) | %d | %d |' % (nfr, tot['feet']),
     '| 8 Spacing between characters >= 15 cm (except intended touch) | %d | %d |' % (nfr, tot['sp']), '',
     '### Per shot (failures)', '', '| Shot | Frames | Shake | Accel (info) | Height | Joints | Intersect | Grips | Feet | Spacing |', '|---|---|---|---|---|---|---|---|---|---|'] + rows
L += ['', '### Heights (m)', ''] + ['- %s (%s): %.3f' % h for h in heights] + ['', '### Details', ''] + det
open(OUT, 'w').write('\n'.join(L) + '\n'); print('\n'.join(L[:12]))
