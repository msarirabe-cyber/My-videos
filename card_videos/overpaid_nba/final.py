import subprocess,sys,os
L='../lemon2/'; T=32.37; END=T+3.0
red,grey=T+0.2,T+1.6
f=(f"[0:v]tpad=stop_mode=clone:stop_duration=3,drawbox=x=0:y=0:w=iw:h=ih:color=black@0.55:t=fill:enable='gte(t,{T})'[v0];"
   f"[1:v]scale=600:-1[r];[2:v]scale=600:-1[g];[3:v]scale=110:-1[tp];"
   f"[v0][r]overlay=(W-w)/2:(H-h)/2:enable='between(t,{red},{grey})'[v1];[v1][g]overlay=(W-w)/2:(H-h)/2:enable='gte(t,{grey})'[v2];"
   f"[v2][tp]overlay=W/2+120:H/2-10:enable='between(t,{grey-0.3},{grey+0.3})'[vout]")
cmd=['ffmpeg','-y','-loglevel','error','-i','overpaid_nba.mp4','-loop','1','-i',L+'sub_red.png','-loop','1','-i',L+'sub_grey.png','-loop','1','-i',L+'tap.png']
m=sys.argv[1] if len(sys.argv)>1 else None
if m:
    cmd+=['-i',m]; f+=f";[4:a]atrim=0:{END},asetpts=PTS-STARTPTS,loudnorm=I=-16:TP=-1.5,afade=t=in:d=0.5,afade=t=out:st={END-1.8}:d=1.8[aout]"
cmd+=['-filter_complex',f,'-map','[vout]']+(['-map','[aout]','-c:a','aac','-b:a','192k'] if m else [])+['-t',f'{END:.2f}','-c:v','libx264','-crf','18','-pix_fmt','yuv420p','overpaid_nba_final.mp4']
subprocess.run(cmd,check=True)
