"""join parts A/B/C -> frames, IDIOT overlay, voice+sfx, 720p master + 1080x1920 upscale"""
import os, subprocess, sys
V = os.path.dirname(os.path.abspath(__file__)) + '/../'
J = V + 'work/join'
os.makedirs(J, exist_ok=True)
start = 1
for p, n in (('A', 231), ('B', 222), ('C', 153)):
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', V + f'parts/part{p}.mp4', '-start_number', str(start), J + '/f%04d.png'], check=True)
    start += n
assert start - 1 == 606, start
subprocess.run([sys.executable, V + 'scripts/overlay.py', J], check=True)
subprocess.run([sys.executable, V + 'scripts/assemble.py', J, V + 'work/final_720.mp4', '1', '606'], check=True)
subprocess.run([sys.executable, V + 'scripts/assemble.py', J, V + '../outputs/selfie_thieves_final_1080x1920.mp4', '1', '606', '1080:1920'], check=True)
print('FINAL OK')
