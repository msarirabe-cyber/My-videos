import subprocess,re,json,sys
exec(open(__file__.rsplit('/',1)[0]+'/beats.py').read())
X=0.167  # 5-frame dissolve at 30 fps
TARGET=-8.5
out=sys.argv[1]
pieces=[]
for i,(n,f,s,e,vs,ve) in enumerate(BEATS):
    o=subprocess.run(['ffmpeg','-v','info','-ss',str(vs),'-to',str(ve),'-i',P+f,'-vn','-af','ebur128','-f','null','-'],capture_output=True,text=True).stderr
    I=float(re.findall(r'I:\s+(-?[\d.]+) LUFS',o)[-1]); g=TARGET-I
    p=f'/tmp/comp/beats/b{i}.mp4'
    v0=VSTART.get(i,s); hold=v0-s
    vf='fps=30,scale=1080:1920:flags=lanczos,setsar=1,format=yuv420p'+(f',tpad=start_duration={hold:.3f}:start_mode=clone' if hold>0 else '')
    af=f'aresample=48000,volume={g:.2f}dB'+(',afade=t=in:d=0.012' if i>0 else '')
    subprocess.run(['ffmpeg','-v','error','-y','-ss',str(v0),'-to',str(e),'-i',P+f,'-ss',str(s),'-to',str(e),'-i',P+f,
      '-map','0:v','-map','1:a','-vf',vf,'-af',af,'-ac','2',
      '-c:v','libx264','-crf','15','-preset','medium','-c:a','pcm_s16le',p.replace('.mp4','.mov')],check=True)
    d=float(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',p.replace('.mp4','.mov')],capture_output=True,text=True).stdout)
    pieces.append((p.replace('.mp4','.mov'),d,g)); print(i,n,'dur %.2f gain %.1f'%(d,g),flush=True)
# video: xfade chain; audio: mixed sample-exact in numpy
import numpy as np
SR=48000
inp=[]; [inp.extend(['-i',p]) for p,_,_ in pieces]
fc=[]; v='[1:v]'; t=pieces[0][1]; starts=[0.0]
for k in range(1,len(pieces)):
    off=t-X; starts.append(off)
    fc.append(f'{v}[{k+1}:v]xfade=transition=fade:duration={X}:offset={off:.3f}[v{k}]')
    v=f'[v{k}]'; t=off+pieces[k][1]
N=int(round(t*SR)); mix=np.zeros((N,2),np.float32)
for k,(p,d,g) in enumerate(pieces):
    a=subprocess.run(['ffmpeg','-v','error','-i',p,'-ac','2','-ar',str(SR),'-f','f32le','-'],capture_output=True).stdout
    x=np.frombuffer(a,np.float32).reshape(-1,2).copy()
    if k<len(pieces)-1:   # fade the outgoing beat over the dissolve
        n=int(X*SR); x[-n:]*=np.cos(np.linspace(0,np.pi/2,n))[:,None]**2
    if k>0:
        n=int(0.012*SR); x[:n]*=np.linspace(0,1,n)[:,None]
    i=int(round(starts[k]*SR)); j=min(N,i+len(x)); mix[i:j]+=x[:j-i]
n=int(0.6*SR); mix[-n:]*=np.linspace(1,0,n)[:,None]
mix*=10**(-1.5/20)
mix.astype(np.float32).tofile('/tmp/comp/mix.f32')
subprocess.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(SR),'-ac','2','-i','/tmp/comp/mix.f32',*inp,'-filter_complex',
  ';'.join(fc)+';[0:a]alimiter=limit=0.70:level=false:attack=2:release=40,aresample=192000,alimiter=limit=0.79:level=false,aresample=48000[aout]',
  '-map',v.replace('[v','[v') if False else v,'-map','[aout]',
  '-c:v','libx264','-crf','18','-preset','slow','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-movflags','+faststart',out],check=True)
json.dump({'starts':starts,'durs':[d for _,d,_ in pieces],'gains':[g for _,_,g in pieces]},open('/tmp/comp/layout.json','w'))
print('starts',[round(x,2) for x in starts],'total %.2f'%t)
