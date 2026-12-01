"""Assemble rendered frames into a video with the two dissolves (5 frames each) and the audio.
usage: python3 compose.py MAIN_DIR FLASH_DIR MAINX_DIR FIRST LAST OUT.mp4 AUDIO.wav [--upscale 1080x1920]
MAIN_DIR: frames rendered with the timeline cameras (markers). FLASH_DIR: CamFlash renders of the dissolve frames
outside the flashback (135,136,230,231,232). MAINX_DIR: CamMain renders inside it (137,138,139,228,229)."""
import sys, os, subprocess, tempfile
import numpy as np
from PIL import Image

main, flash, mainx, f0, f1, out, audio = sys.argv[1:8]
f0, f1 = int(f0), int(f1)
up = sys.argv[sys.argv.index('--upscale') + 1] if '--upscale' in sys.argv else None
D_IN, D_OUT = range(135, 140), range(228, 233)
tmp = tempfile.mkdtemp()

def img(d, f):
    p = os.path.join(d, f'{f:04d}.png')
    return np.asarray(Image.open(p).convert('RGB'), np.float32) if os.path.exists(p) else None

for i, f in enumerate(range(f0, f1 + 1)):
    a = img(main, f)
    if f in D_IN or f in D_OUT:
        rng = D_IN if f in D_IN else D_OUT
        w = (f - rng[0] + 1) / 6.0
        street_or_roof = img(main, f) if (f in D_IN and f < 137) or (f in D_OUT and f >= 230) else img(mainx, f)
        flashf = img(main, f) if (137 <= f < 230) else img(flash, f)
        if street_or_roof is not None and flashf is not None:
            a = street_or_roof * (1 - w) + flashf * w if f in D_IN else flashf * (1 - w) + street_or_roof * w
    if a is None:
        raise SystemExit(f'missing frame {f}')
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(os.path.join(tmp, f'{i:04d}.png'))

vf = []
if up:
    w_, h_ = up.split('x'); vf = ['-vf', f'scale={w_}:{h_}:flags=lanczos']
start = (f0 - 1) / 30.0
cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-framerate', '30', '-i', os.path.join(tmp, '%04d.png'),
       '-ss', f'{start:.3f}', '-i', audio, '-map', '0:v', '-map', '1:a', *vf,
       '-c:v', 'libx264', '-preset', 'slow', '-crf', '16', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest', out]
subprocess.run(cmd, check=True)
print('WROTE', out)
