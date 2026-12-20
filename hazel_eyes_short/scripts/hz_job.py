"""hazel_eyes_short: shared render queue (v2: claims_v2, frames_v2, scene_v2.blend; HZV= for v1) for helper sessions (and the main one).
  /root/bvenv/bin/python hazel_eyes_short/scripts/hz_job.py      loops: claims the next free chunk of frames in
  /mnt/project-files/hazel_eyes_short/claims (mkdir = claim), renders it from the saved scene
  /mnt/project-files/hazel_eyes_short/scene.blend straight into /mnt/project-files/hazel_eyes_short/frames/, marks it done.
Frames already on disk are skipped, so a chunk that died can simply be claimed again (delete its claim folder)."""
import json, os, subprocess
F = '/mnt/project-files/hazel_eyes_short'; V = os.environ.get('HZV', '_v2'); C = F + '/claims' + V; R = '/home/user/My-videos'; PY = '/root/bvenv/bin/python'
os.makedirs(F + '/frames' + V, exist_ok=True)
while True:
    jobs = json.load(open(C + '/jobs.json'))          # [[id, first, last], ...] re-read each time
    job = None
    for j in jobs:
        try: os.mkdir(C + '/' + j[0]); job = j; break
        except FileExistsError: continue
    if not job: print('no jobs left', flush=True); break
    jid, a, b = job
    print('JOB', jid, a, b, flush=True)
    log = open('/tmp/hzjob_%s.log' % jid, 'w')
    rc = subprocess.call([PY, R + '/six_million_short/scripts/render_blend.py', '--', F + '/scene' + V + '.blend', str(a), str(b), F + '/frames' + V],
                         cwd=R, stdout=log, stderr=log)
    open(C + '/%s.done' % jid, 'w').write(str(rc)); print('DONE', jid, rc, flush=True)
os._exit(0)
