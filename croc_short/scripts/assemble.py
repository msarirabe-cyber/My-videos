"""frames + captions + mix -> video.  python assemble.py preview|final"""
import os, sys, subprocess
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
mode = sys.argv[1] if len(sys.argv) > 1 else 'final'
fr = os.path.join(ROOT, 'frames', 'f%04d.jpg'); mix = os.path.join(ROOT, 'audio', 'croc_mix.wav')
ass = os.path.join(ROOT, 'audio', 'croc_subs.ass'); out = os.path.join(ROOT, 'outputs')
os.makedirs(out, exist_ok=True)
grade = 'eq=contrast=1.07:saturation=1.13'
subs = "ass='%s':fontsdir=/usr/share/fonts/opentype/inter" % ass
if mode == 'preview':
    dst = os.path.join(out, 'croc_preview_6s.mp4')
    cmd = ['ffmpeg', '-y', '-v', 'error', '-framerate', '30', '-start_number', '1', '-i', fr, '-i', mix,
           '-t', '6', '-vf', '%s,%s,format=yuv420p' % (grade, subs),
           '-af', 'loudnorm=I=-12:TP=-1.5', '-c:v', 'libx264', '-crf', '20', '-preset', 'fast', '-c:a', 'aac', '-b:a', '160k', dst]
else:
    dst = os.path.join(out, 'croc_final.mp4')
    vf = '%s,%s,setpts=PTS/1.1,fps=30,scale=1080:1920:flags=lanczos,format=yuv420p' % (grade, subs)
    af = ('atempo=1.1,acompressor=threshold=-18dB:ratio=3:attack=5:release=80,'
          'loudnorm=I=-8:TP=-1.0:LRA=7,alimiter=limit=0.95')
    cmd = ['ffmpeg', '-y', '-v', 'error', '-framerate', '30', '-start_number', '1', '-i', fr, '-i', mix,
           '-vf', vf, '-af', af, '-c:v', 'libx264', '-crf', '17', '-preset', 'medium', '-c:a', 'aac', '-b:a', '192k',
           '-shortest', '-movflags', '+faststart', dst]
subprocess.run(cmd, check=True); print('wrote', dst)
