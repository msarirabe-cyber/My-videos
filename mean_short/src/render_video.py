"""Render a time range to MP4 (H.264, 30 fps), optional audio mux.
usage: render_video.py START END WIDTH OUT.mp4 [AUDIO.wav]"""
import sys, os, subprocess
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(__file__))
from gfx import FPS
from PIL import Image

W_ = None


def frame(i):
    from render import render
    a = render(i / FPS)
    if W_ != 1080:
        a = Image.fromarray(a).resize((W_, W_ * 16 // 9), Image.LANCZOS).tobytes()
    else:
        a = a.tobytes()
    return a


def init(w):
    global W_
    W_ = w


if __name__ == '__main__':
    s, e, w, out = float(sys.argv[1]), float(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    aud = sys.argv[5] if len(sys.argv) > 5 else None
    f0, f1 = round(s * FPS), round(e * FPS)
    h = w * 16 // 9
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{w}x{h}', '-r', str(FPS), '-i', '-']
    if aud:
        cmd += ['-ss', f'{s}', '-t', f'{e - s}', '-i', aud, '-c:a', 'aac', '-b:a', '192k']
    cmd += ['-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    with Pool(4, initializer=init, initargs=(w,)) as pool:
        for b in pool.imap(frame, range(f0, f1), chunksize=4):
            p.stdin.write(b)
    p.stdin.close(); p.wait()
