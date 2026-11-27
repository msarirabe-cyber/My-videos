"""encode frames + voice + sfx: python assemble.py <framesdir> <out.mp4> <first> <last> [scale WxH]"""
import sys, os, subprocess
d, out, a, b = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
scale = sys.argv[5] if len(sys.argv) > 5 else None
V = os.path.dirname(os.path.abspath(__file__)) + '/../'
dur = (b - a + 1) / 30
vf = ['format=yuv420p']
if scale:
    vf.insert(0, f'scale={scale}:flags=lanczos')
cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-framerate', '30', '-start_number', str(a), '-i', f'{d}/f%04d.png',
       '-ss', str((a - 1) / 30), '-t', str(dur), '-i', V + 'selfie_thieves_voice.mp3',
       '-ss', str((a - 1) / 30), '-t', str(dur), '-i', V + 'work/sfx.wav',
       '-filter_complex', '[1:a]volume=1.0,apad[v];[2:a]volume=0.55[s];[v][s]amix=inputs=2:duration=longest:normalize=0,alimiter=limit=0.95[a]',
       '-map', '0:v', '-map', '[a]', '-vf', ','.join(vf), '-c:v', 'libx264', '-crf', '17', '-preset', 'medium',
       '-c:a', 'aac', '-b:a', '192k', '-t', str(dur), '-r', '30', out]
subprocess.run(cmd, check=True)
print('wrote', out)
