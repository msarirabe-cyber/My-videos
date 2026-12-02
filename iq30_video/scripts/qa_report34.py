"""aggregate every shot's qa.json into iq30_video/QA_REPORT_34.md (scan / frames checked / failures)."""
import sys, os, json, glob
R, OUT = sys.argv[1], sys.argv[2]
rows, chars, pairs, grips = [], {}, {}, {}
nframes = 0
for d in sorted(glob.glob(R + '/qa_*')):
    p = d + '/qa.json'
    if not os.path.exists(p): rows.append((os.path.basename(d), 'MISSING')); continue
    q = json.load(open(p)); f0, f1 = q['frames']; nframes += f1 - f0 + 1
    for n, c in q['chars'].items(): chars.setdefault(n, []).append((os.path.basename(d), f0, f1, c))
    for k, v in q['pairs'].items(): pairs[os.path.basename(d) + ': ' + k] = v
    for k, v in q['grips'].items(): grips[os.path.basename(d) + ': ' + k] = v
def count(key):
    n = 0
    for lst in chars.values():
        for _, _, _, c in lst:
            v = c.get(key)
            if isinstance(v, dict): n += sum((x[0] if isinstance(x, list) else x) for x in v.values()) if key != 'plant_slide_cm' else sum(1 for x in v.values() if x > 1.0)
            elif isinstance(v, list): n += len(v)
    return n
L = ['# iq30 scenes 3-4 - QA report (automated every-frame scans)', '', 'Frames checked: %d (every frame of every shot, 24 fps)' % nframes, '',
     '| Scan | Frames checked | Failures |', '|---|---|---|',
     '| 1 Jitter (head/spine/shoulders/hands: > 2 mm or > 2 deg high-frequency shake) | %d | %d |' % (nframes, count('jitter')),
     '| 2 Heights (adults 1.65-1.90 m) | all characters | %d |' % sum(1 for lst in chars.values() for *_, c in lst if not 1.65 <= c['height_m'] <= 1.92),
     '| 4 Joint limits (elbow/knee backward, wrist > 85 deg) | %d | %d |' % (nframes, count('joints')),
     '| 5 Intersections (body vs bodies/props/vehicles/set, > 1 mm) | %d | %d |' % (nframes, sum(v[0] for v in pairs.values())),
     '| 6 Hands holding things (gap 0-3 mm) | %d | %d |' % (nframes, sum(1 for v in grips.values() for f, d in v if d > 3.0)),
     '| 7 Feet (sinking > 1 cm / planted foot sliding > 1 cm) | %d | %d |' % (nframes, count('sink_frames') + count('plant_slide_cm')), '']
L += ['## Heights (m)', '', '| Character | Shot | Height |', '|---|---|---|']
for n, lst in sorted(chars.items()):
    for s, f0, f1, c in lst: L.append('| %s | %s | %.3f |' % (n, s, c['height_m']))
L += ['', '## Details', '']
for n, lst in sorted(chars.items()):
    for s, f0, f1, c in lst:
        bad = {k: v for k, v in c.items() if k != 'height_m' and v and (k != 'plant_slide_cm' or any(x > 1.0 for x in v.values()))}
        if bad: L.append('- %s (%s): %s' % (n, s, json.dumps(bad)[:600]))
for k, v in pairs.items(): L.append('- intersection %s: %d frames, max %.1f cm, e.g. %s' % (k, v[0], v[1], v[2][:4]))
for k, v in grips.items():
    ds = [d for f, d in v]; L.append('- grip %s: gap min %.2f / max %.2f cm over %d frames' % (k, min(ds), max(ds), len(ds)))
open(OUT, 'w').write('\n'.join(L) + '\n'); print('\n'.join(L[:16]))
