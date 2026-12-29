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
    subprocess.run(['ffmpeg','-v','error','-y','-i',P+f,'-ss',str(s),'-to',str(e),
      '-vf','fps=30,scale=1080:1920:flags=lanczos,setsar=1,format=yuv420p',
      '-af',f'aresample=48000,volume={g:.2f}dB','-ac','2',
      '-c:v','libx264','-crf','15','-preset','medium','-c:a','pcm_s16le',p.replace('.mp4','.mov')],check=True)
    d=float(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',p.replace('.mp4','.mov')],capture_output=True,text=True).stdout)
    pieces.append((p.replace('.mp4','.mov'),d,g)); print(i,n,'dur %.2f gain %.1f'%(d,g),flush=True)
# xfade chain
inp=[]; [inp.extend(['-i',p]) for p,_,_ in pieces]
fc=[]; v='[0:v]'; a='[0:a]'; t=pieces[0][1]; starts=[0.0]
for k in range(1,len(pieces)):
    off=t-X; starts.append(off)
    fc.append(f'{v}[{k}:v]xfade=transition=fade:duration={X}:offset={off:.3f}[v{k}]')
    fc.append(f'{a}[{k}:a]acrossfade=d={X}:c1=tri:c2=nofade[a{k}]')
    v=f'[v{k}]'; a=f'[a{k}]'; t=off+pieces[k][1]
fc.append(f'{a}alimiter=limit=0.85:level=false[aout]')
subprocess.run(['ffmpeg','-v','error','-y',*inp,'-filter_complex',';'.join(fc),'-map',v,'-map','[aout]',
  '-c:v','libx264','-crf','18','-preset','slow','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-movflags','+faststart',out],check=True)
json.dump({'starts':starts,'durs':[d for _,d,_ in pieces],'gains':[g for _,_,g in pieces]},open('/tmp/comp/layout.json','w'))
print('starts',[round(x,2) for x in starts],'total %.2f'%t)
