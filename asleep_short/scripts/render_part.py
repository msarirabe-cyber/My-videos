"""Final render of a frame range (720x1280, 12 samples, no motion blur), PNGs + an mp4 (no audio, no captions):
python render_part.py <first_frame> <last_frame> <out_dir> <out.mp4>
Builds the exact committed scene first (build.py), so every session renders the same look."""
import bpy, sys, os, subprocess, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
a, b, out_dir, mp4 = int(sys.argv[-4]), int(sys.argv[-3]), sys.argv[-2], sys.argv[-1]
import build
d = build.build(res=(720, 1280), samples=12)
scn = d['scn']
os.makedirs(out_dir, exist_ok=True)
t0 = time.time()
for f in range(a, b + 1):
    p = os.path.join(out_dir, f'{f:04d}.png')
    if os.path.exists(p):
        continue
    scn.frame_set(f)
    scn.render.filepath = p
    bpy.ops.render.render(write_still=True)
    print('FRAME', f, 'elapsed', round(time.time() - t0))
subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-framerate', '30', '-start_number', str(a), '-i', os.path.join(out_dir, '%04d.png'),
                '-frames:v', str(b - a + 1), '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '12', '-preset', 'slow', mp4], check=True)
print('PART DONE', mp4, 'render seconds', round(time.time() - t0))
