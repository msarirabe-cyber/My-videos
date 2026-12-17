"""rare_traits_long: shared render queue for helper sessions (and the main one).
  /root/bvenv/bin/python rt_job.py        loops: claims the next free job in /mnt/project-files/rare_traits_long/claims,
                                           renders its frames straight into the shared frames folder, marks it done.
Frames already on disk are skipped, so a job that died can simply be claimed again (delete its claim folder)."""
import json, os, subprocess, sys
F = '/mnt/project-files/rare_traits_long'; C = F + '/claims'; R = '/home/user/My-videos'; PY = '/root/bvenv/bin/python'
ORDER = ['be_', 'om_', 'golden', 'twins', 'abneg', 'pitch', 'colours', 'redhair', 'both', 'tall', 'oneg']


def rng(a, b):
    if b is None:                     # "268-279,381-425"
        out = []
        for part in str(a).split(','):
            x, y = part.split('-'); out += list(range(int(x), int(y) + 1))
        return out
    return list(range(int(a), int(b) + 1))


while True:
    jobs = json.load(open(C + '/jobs.json'))          # re-read each time: jobs can be added while helpers run
    jobs.sort(key=lambda j: next(i for i, p in enumerate(ORDER) if j[0].startswith(p)))
    job = None
    for j in jobs:
        try: os.mkdir(C + '/' + j[0]); job = j; break
        except FileExistsError: continue
    if not job: print('no jobs left', flush=True); break
    jid, kind, key, a, b, scan = job
    L = ','.join(map(str, rng(a, b))); env = dict(os.environ, LIST=L)
    log = open('/tmp/job_%s.log' % jid, 'w'); print('JOB', jid, flush=True)
    if kind == 'shot':
        sj = F + '/scans/scan_%s.json' % key
        if scan and not os.path.exists(sj):
            e2 = dict(os.environ, SCAN=sj)
            subprocess.call([PY, R + '/rare_traits_long/scripts/rt_shot.py', '--', key, '/tmp/scan_' + key, '640', '360', '4'], env=e2, stdout=log, stderr=log)
        os.makedirs(F + '/frames/' + key, exist_ok=True)
        cmd = [PY, R + '/rare_traits_long/scripts/rt_shot.py', '--', key, F + '/frames/' + key, '960', '540', '8']
    elif kind == 'be':
        env.update(RT_WIDE='be', RT_NUMS=open(C + '/be_nums.txt').read().strip())
        cmd = [PY, R + '/blue_eyes_short/scripts/be_render.py', '--', '1', '362', F + '/frames/star_be', '960', '540', '12']
    else:
        env.update(RT_WIDE='om', RT_NUMS=open(C + '/om_nums.txt').read().strip())
        cmd = [PY, R + '/one_in_a_million_short/scripts/om_render.py', '--', '1', '495', F + '/frames/star_om', '960', '540', '12']
    rc = subprocess.call(cmd, env=env, cwd=R, stdout=log, stderr=log)
    open(C + '/%s.done' % jid, 'w').write(str(rc)); print('DONE', jid, rc, flush=True)
os._exit(0)
