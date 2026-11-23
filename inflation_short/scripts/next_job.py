"""Run the next unfinished render job (one at a time). usage: python3 next_job.py check|final"""
import os, sys, subprocess
VID = '/home/user/My-videos/inflation_short'; PY = sys.executable if 'bvenv' in sys.executable else '/tmp/claude-0/-home-user-My-videos/cf9017be-6957-5400-823d-7adfc509ba94/scratchpad/bvenv/bin/python'
import time
res = sys.argv[1]
T0 = time.time(); TOTAL = float(sys.argv[2]) if len(sys.argv) > 2 else 560
JOBS = [('shot01.py', [], 's01', 1, 90), ('shot02.py', [], 's02', 85, 160),
        ('throne.py', ['s03'], 's03', 154, 240), ('throne.py', ['s04'], 's04', 234, 336), ('throne.py', ['s05'], 's05', 330, 387),
        ('court.py', ['s06'], 's06', 381, 438), ('court.py', ['s07'], 's07', 432, 489), ('court.py', ['s08'], 's08', 483, 549),
        ('court.py', ['s09'], 's09', 543, 597), ('court.py', ['s10'], 's10', 591, 642), ('court.py', ['s11'], 's11', 636, 693),
        ('court.py', ['s12'], 's12', 687, 822), ('throne.py', ['s13'], 's13', 816, 891), ('modern.py', ['s14'], 's14', 885, 918),
        ('modern.py', ['s15'], 's15', 912, 972), ('modern.py', ['s16'], 's16', 966, 1014), ('modern.py', ['s17a'], 's17a', 1008, 1065),
        ('modern.py', ['s17b'], 's17b', 1059, 1137), ('court.py', ['s18'], 's18', 1131, 1275)]
for script, pre, tag, a, b in JOBS * 3:
    left = TOTAL - (time.time() - T0)
    if left < 150: print('TIME UP'); break
    d = f'{VID}/work/{res}_{tag}'
    missing = [f for f in range(a, b + 1) if not os.path.exists(f'{d}/f{f:04d}.png')]
    if not missing: continue
    args = [PY, f'{VID}/scenes/{script}', '--'] + pre + [res] + ([] if pre == [] else []) + [str(missing[0]), str(b)]
    if pre == []:
        args = [PY, f'{VID}/scenes/{script}', '--', res, str(missing[0]), str(b)]
    print('JOB', tag, len(missing), 'missing', flush=True)
    out = subprocess.run(args, capture_output=True, text=True, env=dict(os.environ, RBUDGET=str(int(left - 90))))
    lines = [l for l in out.stdout.splitlines() if l.startswith(('FRAME', 'LEFT', 'BUDGET'))]
    errs = [l for l in (out.stdout + out.stderr).splitlines() if 'Error' in l or 'Traceback' in l]
    print('\n'.join(lines[-2:] + errs[-5:]), flush=True)
    if errs: break
if all(all(os.path.exists(f'{VID}/work/{res}_{t}/f{f:04d}.png') for f in range(a, b + 1)) for _, _, t, a, b in JOBS):
    print('ALL DONE', res)
