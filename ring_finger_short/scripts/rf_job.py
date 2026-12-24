"""ring_finger_short: shared render queue for helper sessions (and the main one).
  /root/bvenv/bin/python ring_finger_short/scripts/rf_job.py
1. builds the scene once on this machine (about 10 min; the crowd placement comes from ring_finger_short/crowd_cache.json)
   and saves it to /tmp/rf_scene.blend (too big for the project folder)
2. loops: claims the next free chunk in /mnt/project-files/ring_finger_short/claims (mkdir = claim), renders it into
   /mnt/project-files/ring_finger_short/frames/ (frames already there are skipped), marks it done.
A chunk that died can be claimed again (delete its claim folder)."""
import json, os, subprocess, sys
F = '/mnt/project-files/ring_finger_short'; C = F + '/' + os.environ.get('CLAIMS', 'claims'); R = '/home/user/My-videos'; PY = '/root/bvenv/bin/python'
BL = '/tmp/rf_scene.blend'
FO = F + '/' + os.environ.get('FRAMES_DIR', 'frames')
os.makedirs(FO, exist_ok=True)
if not os.path.exists(BL):
    env = dict(os.environ, SAVE=BL, CAMCHECK='0')
    rc = subprocess.call([PY, R + '/ring_finger_short/scripts/rf_render.py', '--', '0', '0', '/tmp/rf_unused', '1080', '1920',
                          os.environ.get('SAMP', '36')], cwd=R, env=env, stdout=open('/tmp/rf_build.log', 'w'), stderr=subprocess.STDOUT)
    print('BUILD rc', rc, 'saved', os.path.exists(BL), flush=True)
    if not os.path.exists(BL): sys.exit('build failed: see /tmp/rf_build.log')
while True:
    jobs = json.load(open(C + '/jobs.json'))
    job = None
    for j in jobs:
        try: os.mkdir(C + '/' + j[0]); job = j; break
        except FileExistsError: continue
    if not job: print('no jobs left', flush=True); break
    jid, a, b = job
    print('JOB', jid, a, b, flush=True)
    log = open('/tmp/rfjob_%s.log' % jid, 'w')
    rs = R + ('/ring_finger_short/scripts/rf_render_jpg.py' if os.environ.get('JPG') else '/six_million_short/scripts/render_blend.py')
    rc = subprocess.call([PY, rs, '--', BL, str(a), str(b), FO],
                         cwd=R, stdout=log, stderr=log)
    open(C + '/%s.done' % jid, 'w').write(str(rc)); print('DONE', jid, rc, flush=True)
os._exit(0)
