"""Render frames A..B of the built scene at 720x1280 and encode them (no captions, no audio)
as a near-lossless mp4.   python render_part.py A B OUT.mp4    (run build_scene.py first)"""
import sys, os, subprocess
a, b, out = int(sys.argv[-3]), int(sys.argv[-2]), sys.argv[-1]
here = os.path.dirname(os.path.abspath(__file__))
frames = f'/root/final_{a}_{b}'
py = sys.executable
subprocess.run([py, os.path.join(here, 'render_frames.py'), frames, '720', '1280', f'{a}-{b}'], check=True)
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-framerate', '30', '-start_number', str(a), '-i', os.path.join(frames, '%04d.png'),
                '-c:v', 'libx264', '-preset', 'slow', '-crf', '10', '-pix_fmt', 'yuv420p', out], check=True)
print('wrote', out)
