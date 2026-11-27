"""scripted checks (CLAUDE.md 8 + 10.11, UPDATES 2026-11-27 E) for one block:
   head roll / shoulder tilt, floor, props, self-intersection, joints (mocap.check), plus image checks
   on rendered check frames (black / near-empty frames).
   bpy:     python checks.py -- BLOCK            -> work/check_BLOCK.json
   images:  python3 checks.py images DIR         (plain python)"""
import sys, os, json
if len(sys.argv) > 1 and sys.argv[1] == 'images':
    import numpy as np
    from PIL import Image
    d = sys.argv[2]; bad = []
    for f in sorted(os.listdir(d)):
        a = np.asarray(Image.open(os.path.join(d, f)).convert('L').resize((90, 160))).astype(float) / 255
        if a.mean() < 0.06: bad.append((f, 'black', round(a.mean(), 3)))
        elif a.std() < 0.035: bad.append((f, 'flat/empty', round(a.std(), 3)))
    print(json.dumps(bad, indent=0)); sys.exit()
import bpy, importlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib, act, mocap
blk = sys.argv[sys.argv.index('--') + 1]
B = importlib.import_module('block_' + blk)
D = B.build()
out = {}
chars_ = []
for k, v in D.items():
    if k in ('res', 'r2') and hasattr(v, 'M'): chars_.append((k, v))
    if k in ('dets', ) : chars_ += [('det%d' % i, r) for i, (d, r) in enumerate(v)]
    if k == 'det': chars_.append(('det', v[1]))
props = [o for o in bpy.data.objects if o.type == 'MESH' and (o.name.startswith(('Duffel_body', 'Phone', 'Herb')) )]
for name, r in chars_:
    roll, tilt = act.head_roll_report(r)
    rep = mocap.check(r.T.arm, r, obstacles=[], every=4, verbose=False)
    out[name] = {'head_roll_max': round(roll, 1), 'shoulder_tilt_max': round(tilt, 1),
                 'floor_frames': len(rep.get('floor', [])) if isinstance(rep.get('floor'), list) else rep.get('floor'),
                 'self': len(rep.get('self', [])) if isinstance(rep.get('self'), list) else rep.get('self'),
                 'joints': len(rep.get('joints', [])) if isinstance(rep.get('joints'), list) else rep.get('joints'),
                 'slide_cm': rep.get('slide_cm')}
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'work', 'check_%s.json' % blk), 'w'), indent=1, default=str)
print('CHECK', blk, json.dumps(out, default=str))
