ffmpeg -y -loglevel error \
 -i music.wav \
 -f lavfi -i "anoisesrc=color=brown:amplitude=0.5:duration=104:seed=1" \
 -f lavfi -i "anoisesrc=color=brown:amplitude=0.4:duration=104:seed=2" \
 -f lavfi -i "anoisesrc=color=pink:amplitude=0.25:duration=104:seed=3" \
 -f lavfi -i "aevalsrc='0.035*sin(2*PI*110*t)*between(t,24.5,36)+0.9*sin(2*PI*42*t)*exp(-2.5*(t-57.4))*gte(t,57.4)*lt(t,62)':s=44100:d=104" \
 -filter_complex "\
[0]volume=0.9[m];\
[1]lowpass=f=110,volume='(0.4+0.6*pow(max(0,cos(t*2*PI*2)),8))*if(lt(t,6),0.7,0.3*max(0,1-max(0,t-12)/5))':eval=frame[a];\
[2]lowpass=f=420,volume='(0.4+0.6*pow(max(0,cos(t*2*PI*2)),8))*between(t,6,20)*max(0,1-max(0,t-12)/3)*0.55':eval=frame[b];\
[3]highpass=f=500,lowpass=f=3200,volume='0.3*between(t,19.6,24.8)+0.32*between(t,64,69)':eval=frame[c];\
[m][a][b][c][4]amix=inputs=5:normalize=0,afade=t=out:st=102:d=2,alimiter=limit=0.9" -c:a aac -b:a 160k mix.m4a
