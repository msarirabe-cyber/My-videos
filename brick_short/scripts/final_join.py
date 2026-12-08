"""Owner 12-08: final = 1.3x main video (cut right after the voice ends, no dead gap) + CCTV ending,
with the PS1 SUBSCRIBE button also at the beginning (over the sky, during 'So you want to rob a bank').
usage: python3 final_join.py -> outputs/brick_final_with_ending.mp4"""
import os, sys, subprocess, wave, numpy as np
from PIL import Image
H = os.path.dirname(os.path.abspath(__file__)); V = os.path.join(H, '..'); os.chdir(V)
sys.path.insert(0, os.path.join(V, 'ending')); import ps1ui
MAIN_END = 17.32 / 1.3 + 0.15          # voice ends 17.32 s at 1x -> 13.32 s at 1.3x
B_IN, C_IN, CLICK, B_OUT = 0.15, 0.45, 1.15, 2.2
END_SP = 1.3                            # owner 12-08: the CCTV ending plays at 1.3x too (pitch kept)
os.makedirs('work/open_ov', exist_ok=True)
for fi in range(int(2.5 * 30)):
    L = Image.new('RGBA', (270, 480), (0, 0, 0, 0)); ps1ui.draw(L, fi / 30, B_IN, C_IN, CLICK, 135, 70, B_OUT, cstart=(230, 200))
    L.resize((1080, 1920), Image.NEAREST).save(f'work/open_ov/o_{fi:04d}.png')
SR = 48000; a = np.zeros(int(2.5 * SR))
for k, sig in ps1ui.sfx(SR, B_IN, CLICK): a[k:k + len(sig)] += sig
with wave.open('work/open_sfx.wav', 'w') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((a * 32767).astype('<i2').tobytes())
fc = (f"[0:v]trim=0:{MAIN_END},setpts=PTS-STARTPTS,fps=30[m];[3:v]setpts=PTS-STARTPTS[ov];[m][ov]overlay=0:0:eof_action=pass,format=yuv420p[v0];"
      f"[0:a]atrim=0:{MAIN_END},asetpts=PTS-STARTPTS,afade=t=out:st={MAIN_END-0.08}:d=0.08[ma];[2:a]apad[sx];[ma][sx]amix=inputs=2:normalize=0:duration=first,aresample=48000[a0];"
      f"[1:v]setpts=PTS/{END_SP},fps=30,format=yuv420p[v1];[1:a]atempo={END_SP},aresample=48000[a1];[v0][a0][v1][a1]concat=n=2:v=1:a=1[v][a]")
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', 'outputs/brick_final_fast_subs.mp4', '-i', 'ending/ending.mp4', '-i', 'work/open_sfx.wav',
                '-framerate', '30', '-i', 'work/open_ov/o_%04d.png', '-filter_complex', fc, '-map', '[v]', '-map', '[a]',
                '-c:v', 'libx264', '-preset', 'slow', '-crf', '16', '-c:a', 'aac', '-b:a', '192k', 'outputs/brick_final_with_ending.mp4'], check=True)
print('main cut at', round(MAIN_END, 2), 's')
