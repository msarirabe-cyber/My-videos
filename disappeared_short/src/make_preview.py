"""assemble the first 6 s: card frames + rendered 3D frames + timer + lines -> mp4 with the reference soundtrack + neon buzz SFX"""
import os, sys, subprocess, numpy as np, wave
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import overlay
from PIL import Image
RAW, OUT, W, H, DUR = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), float(sys.argv[5])
REF = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'reference_1080p.mp4')
tmp = OUT + '_frames'; os.makedirs(tmp, exist_ok=True)
N = int(round(DUR * 30))
last = None
for i in range(N):
    t = i / 30.0; g = i + 1
    if t < 4.0:
        im = overlay.card(W, H, t)
    else:
        p = os.path.join(RAW, f'f_{g:05d}.png')
        im = Image.open(p).convert('RGB') if os.path.exists(p) else last
    last = im
    im = overlay.timer(im, t); im = overlay.lines(im, t)
    im.save(os.path.join(tmp, f'c_{g:05d}.png'))
# audio: the reference's own soundtrack + a soft flickering neon buzz from 4.0 s
sr = 48000
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', REF, '-t', str(DUR), '-vn', '-ac', '2', '-ar', str(sr), OUT + '_music.wav'], check=True)
n = int(DUR * sr); tt = np.arange(n) / sr
buzz = 0.5 * np.sin(2 * np.pi * 120 * tt) + 0.25 * np.sin(2 * np.pi * 240 * tt) + 0.1 * np.sign(np.sin(2 * np.pi * 120 * tt))
rng = np.random.default_rng(3); env = np.ones(n)
for k in range(12):                       # flicker dips
    c = rng.uniform(4.2, DUR); w = int(0.06 * sr); i0 = int(c * sr); env[i0:i0 + w] *= 0.2
gain = np.clip((tt - 4.0) / 0.3, 0, 1) * 0.035
sfx = (buzz * env * gain).astype(np.float32)
with wave.open(OUT + '_sfx.wav', 'wb') as wf:
    wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(sr)
    st = np.stack([sfx, sfx], 1); wf.writeframes((np.clip(st, -1, 1) * 32767).astype(np.int16).tobytes())
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', '30', '-i', os.path.join(tmp, 'c_%05d.png'),
                '-i', OUT + '_music.wav', '-i', OUT + '_sfx.wav',
                '-filter_complex', '[1:a][2:a]amix=inputs=2:duration=first:normalize=0[a]',
                '-map', '0:v', '-map', '[a]', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18', '-c:a', 'aac', '-b:a', '192k', '-shortest', OUT + '.mp4'], check=True)
print('wrote', OUT + '.mp4')
