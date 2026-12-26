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
import socket, time, uuid
# this machine's own id (every helper's hostname is the same, so a random id kept in this machine's /tmp)
_IDF = '/tmp/il_helper_id'
if not os.path.exists(_IDF): open(_IDF, 'w').write('h-' + uuid.uuid4().hex[:10])
ME = open(_IDF).read().strip()


def take(j):
    """claim chunk j: a new claim, or this machine's own unfinished one (a run cut off by a time limit picks its chunk
    up again; frames already in /tmp/il_frames are kept), or a claim left 45 min with no chunk (its helper stopped)"""
    d = C + '/' + j[0]
    if os.path.exists(d + '.done') or os.path.exists(f'{OUT}/c_{j[1]:04d}.mp4'): return False
    try:
        os.mkdir(d); open(d + '/owner', 'w').write(ME); return True
    except FileExistsError: pass
    try: owner = open(d + '/owner').read().strip()
    except OSError: owner = ''
    if owner == ME: return True
    if time.time() - os.path.getmtime(d) > 45 * 60:
        try:
            os.rename(d, d + '.stale.' + uuid.uuid4().hex[:6]); os.mkdir(d); open(d + '/owner', 'w').write(ME)
            print('RECLAIMED', j[0], 'from', owner or 'unknown', flush=True); return True
        except OSError: return False
    return False


while True:
    jobs = json.load(open(C + '/jobs.json'))
    job = next((j for j in jobs if take(j)), None)
    if not job: print('no jobs left', flush=True); break
    jid, a, b = job
    print('JOB', jid, a, b, flush=True); os.utime(C + '/' + jid)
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
