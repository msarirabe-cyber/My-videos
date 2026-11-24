"""part 2 of the split render: pack the final frames of scenes C (375-480) and D (476-801) into posted_short/part2.mp4
(C frames first, then D frames; unpack_part2 splits them back)."""
import os, subprocess, shutil, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); F = R + '/work/frames/final'; T = R + '/work/part2_tmp'
shutil.rmtree(T, ignore_errors=True); os.makedirs(T)
k = 0
for n, a, b in (('C', 375, 480), ('D', 476, 801)):
    for f in range(a, b + 1):
        os.link(f'{F}/{n}_{f:04d}.png', f'{T}/{k:05d}.png'); k += 1
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', '30', '-i', f'{T}/%05d.png', '-c:v', 'libx264', '-preset', 'slow', '-crf', '12', '-pix_fmt', 'yuv444p', R + '/part2.mp4'], check=True)
print('packed', k, 'frames ->', R + '/part2.mp4')
