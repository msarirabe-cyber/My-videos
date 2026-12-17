"""Join the 16:9 lawn chair lane parts into one 1920x1080 video.
No IDIOT pop-up, no captions, normal speed. Same 4-frame dissolves (frames 1294, 1504) and the
same voice + SFX mix as lawnchair_short/scripts/post.py.
usage: python3 assemble_lawnchair.py <parts_dir> <voice.mp3> <sfx.wav> <out.mp4>
   or: python3 assemble_lawnchair.py <parts_dir> <original_final.mp4> - <out.mp4>  (copies its audio as is)
Parts are named l<lane>.mp4; each one starts at its range's first frame."""
import sys, subprocess, numpy as np
P, VOICE, SFX, OUT = sys.argv[1:5]
W, H, FPS = 1920, 1080, 30
LANES = [(13, 1, 87), (14, 88, 173), (2, 174, 312), (15, 313, 417), (16, 418, 520), (3, 521, 650),
         (17, 651, 745), (18, 746, 839), (19, 840, 905), (22, 906, 928), (23, 929, 950), (4, 951, 1080),
         (20, 1081, 1190), (26, 1191, 1216), (27, 1217, 1242), (28, 1243, 1268), (29, 1269, 1293)]
LANES += [(5 + i, 1294 + 54 * i, 1347 + 54 * i) for i in range(8)]
assert [a for _, a, _ in LANES] == [1] + [b + 1 for _, _, b in LANES[:-1]] and LANES[-1][2] == 1725
DISSOLVE = (1294, 1504)
N = 1725
enc = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}',
                        '-r', str(FPS), '-i', '-'] + (['-i', VOICE, '-map', '0:v', '-map', '1:a', '-c:a', 'copy'] if SFX == '-' else ['-i', VOICE, '-i', SFX, '-filter_complex',
                        '[1:a]volume=1.0[v];[2:a]volume=0.5[s];[v][s]amix=inputs=2:normalize=0:duration=longest[a]',
                        '-map', '0:v', '-map', '[a]', '-c:a', 'aac', '-b:a', '320k']) + [ '-c:v', 'libx264', '-preset', 'medium', '-crf', '14',
                        '-pix_fmt', 'yuv420p', '-profile:v', 'high', '-movflags', '+faststart', '-t', str(N / FPS), OUT], stdin=subprocess.PIPE)
def frames():
    for lane, a, b in LANES:
        dec = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-i', f'{P}/l{lane}.mp4', '-frames:v', str(b - a + 1),
                                '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
        for f in range(a, b + 1):
            buf = dec.stdout.read(W * H * 3)
            assert len(buf) == W * H * 3, f'lane {lane} is short at frame {f}'
            yield f, np.frombuffer(buf, np.uint8).reshape(H, W, 3)
        dec.stdout.close(); dec.wait()
held, nxt, n = {}, 1, 0                     # frames near a dissolve wait until the whole window is read
def win(g): return next((bnd for bnd in DISSOLVE if bnd - 2 <= g <= bnd + 1), None)
for f, im in frames():
    held[f] = im
    while nxt in held:
        bnd = win(nxt)
        if bnd and f < bnd + 1: break
        img = held[nxt]
        if bnd:                             # post.py: blend(src(min(g, b-1)), src(max(g, b)), (g-(b-2)+1)/5)
            t = (nxt - (bnd - 2) + 1) / 5
            img = (held[min(nxt, bnd - 1)] * (1 - t) + held[max(nxt, bnd)] * t).round().astype(np.uint8)
        enc.stdin.write(img.tobytes()); n += 1
        nxt += 1
        held = {k: v for k, v in held.items() if k >= nxt or (win(k) and k >= nxt - 4)}
assert n == N, n
enc.stdin.close(); enc.wait(); print('wrote', OUT, 'frames', n)
