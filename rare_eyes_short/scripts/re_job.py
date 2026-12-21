"""rare_eyes_short: shared render queue for helper sessions (and the main one).
  /root/bvenv/bin/python rare_eyes_short/scripts/re_job.py
1. builds the scene once on this machine (about 8-10 min; the crowd placement comes from rare_eyes_short/crowd_cache.json)
   and saves it to /tmp/re_scene.blend (too big for the project folder)
2. loops: claims the next free chunk in /mnt/project-files/rare_eyes_short/claims (mkdir = claim), renders it into
   /mnt/project-files/rare_eyes_short/frames/ (frames already there are skipped), marks it done.
A chunk that died can be claimed again (delete its claim folder).
CLAIMS=claims_v2 FRAMES_DIR=frames_v2: the v2 re-render (Solo Dec 21: grey eyes, six-finger man, palm framing). CLAIMS=claims_six / claims_palm: second and third queues (Six's wave after the grounding fix; her palm going on and off)."""
import json, os, subprocess, sys
F = '/mnt/project-files/rare_eyes_short'; C = F + '/' + os.environ.get('CLAIMS', 'claims'); R = '/home/user/My-videos'; PY = '/root/bvenv/bin/python'
BL = '/tmp/re_scene.blend'
FO = F + '/' + os.environ.get('FRAMES_DIR', 'frames')
os.makedirs(FO, exist_ok=True)
if not os.path.exists(BL):
    env = dict(os.environ, SAVE=BL, CAMCHECK='0')
    rc = subprocess.call([PY, R + '/rare_eyes_short/scripts/re_render.py', '--', '0', '0', '/tmp/re_unused', '1080', '1920', '40'],
                         cwd=R, env=env, stdout=open('/tmp/re_build.log', 'w'), stderr=subprocess.STDOUT)
    print('BUILD rc', rc, 'saved', os.path.exists(BL), flush=True)
    if not os.path.exists(BL): sys.exit('build failed: see /tmp/re_build.log')
while True:
    jobs = json.load(open(C + '/jobs.json'))
    job = None
    for j in jobs:
        try: os.mkdir(C + '/' + j[0]); job = j; break
        except FileExistsError: continue
    if not job: print('no jobs left', flush=True); break
    jid, a, b = job
    print('JOB', jid, a, b, flush=True)
    log = open('/tmp/rejob_%s.log' % jid, 'w')
    rc = subprocess.call([PY, R + '/six_million_short/scripts/render_blend.py', '--', BL, str(a), str(b), FO],
                         cwd=R, stdout=log, stderr=log)
    open(C + '/%s.done' % jid, 'w').write(str(rc)); print('DONE', jid, rc, flush=True)
os._exit(0)
