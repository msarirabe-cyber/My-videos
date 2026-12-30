import subprocess,numpy as np,json
from scipy.signal import find_peaks
a=subprocess.run(['ffmpeg','-v','error','-i','/tmp/comp2/voice.mp3','-ac','1','-ar','16000','-f','s16le','-'],capture_output=True).stdout
x=np.frombuffer(a,np.int16).astype(np.float32)/32768
from scipy.signal import butter,lfilter
b,aa=butter(2,[300/8000,3000/8000],'band'); xb=lfilter(b,aa,x)
hop=80; n=len(xb)//hop; e=np.sqrt((xb[:n*hop].reshape(n,hop)**2).mean(1))   # 5 ms
k=np.hanning(9); k/=k.sum(); es=np.convolve(e,k,'same'); db=20*np.log10(es+1e-6)
lines={'blue':(0,2.45),'tongue':(2.79,5.57),'hazel':(5.96,8.25),'nipples':(8.62,11.27),'sixfeet':(11.69,14.40),'redhair':(14.82,17.50),'sub':(17.92,21.23),'palm':(21.66,25.60),'ring':(26.02,29.64),'hum':(30.00,33.57)}
out={}
for nm,(a0,b0) in lines.items():
    i0,i1=int(a0*200),int(b0*200); s=db[i0:i1]
    pk,pr=find_peaks(s,prominence=3,distance=18,height=s.max()-30)
    out[nm]=[round(a0+p/200,3) for p in pk]
    print(nm,len(pk),out[nm])
json.dump(out,open('/tmp/comp2/nuclei.json','w'))
