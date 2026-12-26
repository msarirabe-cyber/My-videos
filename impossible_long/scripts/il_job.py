"""impossible_long: shared render queue for helper sessions (and the main one).
  /root/bvenv/bin/python impossible_long/scripts/il_job.py
1. builds the scene once on this machine (a few minutes) and saves it to /tmp/il_scene.blend
2. loops: claims the next free chunk in /mnt/project-files/impossible_long/claims (mkdir = claim), renders its frames
   into /tmp/il_frames, packs them into one near-lossless H.264 file
   /mnt/project-files/impossible_long/chunks/c_FIRST.mp4 (project storage is almost full, so no loose frames there),
   marks the chunk done and deletes its /tmp frames.
A chunk that died can be claimed again (delete its claim folder)."""
import json, os, subprocess, sys, glob, shutil
F = '/mnt/project-files/impossible_long'; C = F + '/' + os.environ.get('CLAIMS', 'claims'); R = '/home/user/My-videos'
PY = '/root/bvenv/bin/python'; BL = '/tmp/il_scene.blend'; TMP = '/tmp/il_frames'
OUT = F + '/' + os.environ.get('CHUNKS', 'chunks')
os.makedirs(OUT, exist_ok=True); os.makedirs(TMP, exist_ok=True)
# ffmpeg: the system one, or the one bundled with the imageio-ffmpeg wheel (apt can fail quietly on a helper)
FF = shutil.which('ffmpeg')
if not FF:
    subprocess.call([PY, '-m', 'pip', 'install', '-q', 'imageio-ffmpeg'])
    FF = subprocess.run([PY, '-c', 'import imageio_ffmpeg;print(imageio_ffmpeg.get_ffmpeg_exe())'], capture_output=True, text=True).stdout.strip()
print('FFMPEG', FF, flush=True)
if not FF or not os.path.exists(FF): sys.exit('no ffmpeg: install it (apt-get install -y ffmpeg) and run again')
# the Mixamo clips (converted to BVH) stay out of the public repo (Adobe's terms): they are read from the project files
for f_ in glob.glob(F + '/mx_clips/mx_*.bvh'):
    d_ = R + '/mocap/clips/' + os.path.basename(f_)
    if not os.path.exists(d_): shutil.copy(f_, d_)
if not os.path.exists(BL):
    env = dict(os.environ, SAVE=BL, CAMCHECK='0')
    rc = subprocess.call([PY, R + '/impossible_long/scripts/il_render.py', '--', '0', '0', '/tmp/il_unused', '1280', '720',
                          os.environ.get('SAMP', '32')], cwd=R, env=env, stdout=open('/tmp/il_build.log', 'w'), stderr=subprocess.STDOUT)
    print('BUILD rc', rc, 'saved', os.path.exists(BL), flush=True)
    if not os.path.exists(BL): sys.exit('build failed: see /tmp/il_build.log')
while True:
    jobs = json.load(open(C + '/jobs.json'))
    job = None
    for j in jobs:
        try: os.mkdir(C + '/' + j[0]); job = j; break
        except FileExistsError: continue
    if not job: print('no jobs left', flush=True); break
    jid, a, b = job
    print('JOB', jid, a, b, flush=True)
    log = open('/tmp/iljob_%s.log' % jid, 'w')
    rc = subprocess.call([PY, R + '/impossible_long/scripts/il_render_blend.py', '--', BL, str(a), str(b), TMP], cwd=R, stdout=log, stderr=log)
    have = all(os.path.exists(f'{TMP}/{f:04d}.jpg') for f in range(a, b + 1))
    if rc == 0 and have:
        mp = f'{OUT}/c_{a:04d}.mp4'
        rc = subprocess.call([FF, '-y', '-loglevel', 'error', '-framerate', '24', '-start_number', str(a), '-i', TMP + '/%04d.jpg',
                              '-frames:v', str(b - a + 1), '-c:v', 'libx264', '-preset', 'slow', '-crf', os.environ.get('CRF', '15'),
                              '-pix_fmt', 'yuv420p', '-tune', 'film', '/tmp/il_chunk.mp4'])
        if rc == 0: shutil.move('/tmp/il_chunk.mp4', mp)
        for f in range(a, b + 1):
            try: os.remove(f'{TMP}/{f:04d}.jpg')
            except FileNotFoundError: pass
    else:
        rc = rc or 99
    open(C + '/%s.done' % jid, 'w').write(str(rc)); print('DONE', jid, rc, flush=True)
os._exit(0)
