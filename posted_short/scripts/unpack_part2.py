import os, subprocess
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); F = R + '/work/frames/final'; T = R + '/work/part2_un'
os.makedirs(T, exist_ok=True); os.makedirs(F, exist_ok=True)
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', R + '/part2.mp4', f'{T}/%05d.png'], check=True)
k = 1
for n, a, b in (('C', 375, 480), ('D', 476, 801)):
    for f in range(a, b + 1):
        os.replace(f'{T}/{k:05d}.png', f'{F}/{n}_{f:04d}.png'); k += 1
print('unpacked', k - 1)
