"""frames (global numbering, possibly from several folders) -> mp4 with captions + mix
usage: assemble.py out.mp4 W H last_frame dir1 [dir2 ...]  (later dirs override earlier ones)"""
import sys, os, subprocess, shutil
ROOT='/home/user/My-videos/hijack_work'
out,W,H,last=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]); dirs=sys.argv[5:]
tmp=ROOT+'/work/assemble_tmp'; shutil.rmtree(tmp,ignore_errors=True); os.makedirs(tmp)
missing=[]
for f in range(1,last+1):
    src=None
    for d in dirs:
        p=f'{d}/{f:04d}.png'
        if os.path.exists(p): src=p
    if src is None: missing.append(f); continue
    os.symlink(os.path.abspath(src),f'{tmp}/{f:04d}.png')
if missing: print('MISSING',missing[:20],len(missing)); sys.exit(1)
dur=last/30
subprocess.run(['ffmpeg','-v','error','-y','-framerate','30','-i',f'{tmp}/%04d.png','-i',ROOT+'/work/audio/mix.wav',
  '-filter_complex',f"[0]scale={W}:{H}:flags=lanczos,ass={ROOT}/work/captions.ass[v]",
  '-map','[v]','-map','1:a','-t',f'{dur:.3f}','-c:v','libx264','-crf','18','-preset','medium','-pix_fmt','yuv420p',
  '-c:a','aac','-b:a','192k',out],check=True)
print('OK',out)
