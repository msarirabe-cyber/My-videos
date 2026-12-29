import numpy as np, subprocess, json, wave, sys
src=sys.argv[1]
subprocess.run(['ffmpeg','-y','-loglevel','error','-i',src,'-ac','1','-ar','44100','orig.wav'],check=True)
w=wave.open('orig.wav'); sr=w.getframerate(); x=np.frombuffer(w.readframes(w.getnframes()),dtype=np.int16).astype(np.float32)
sil=[(4.06902,4.41975),(7.37707,7.61905),(13.0185,13.2395),(19.5315,19.9004),(26.6127,26.7736)]
M=0.03  # keep 30 ms of quiet each side
cuts=[(a+M,b-M) for a,b in sil]
fade=int(0.008*sr); parts=[]; prev=0
for a,b in cuts:
    seg=x[int(prev*sr):int(a*sr)].copy(); parts.append(seg); prev=b
parts.append(x[int(prev*sr):int(28.2*sr)].copy())
for p in parts:
    r=np.linspace(0,1,fade); p[:fade]*=r; p[-fade:]*=r[::-1]
y=np.concatenate(parts)
o=wave.open('tight.wav','wb'); o.setnchannels(1); o.setsampwidth(2); o.setframerate(sr); o.writeframes(np.clip(y,-32768,32767).astype(np.int16).tobytes()); o.close()
removed=[b-a for a,b in cuts]
# phrase starts in new time
ph_old=[0,4.41975,7.61905,13.2395,19.9004,26.7736]
def o2n(t):
    s=0
    for (a,b) in cuts:
        if t>=b: s+=b-a
        elif t>a: s+=t-a
    return t-s
json.dump({'cuts':cuts,'removed':sum(removed),'new_len':len(y)/sr,'phrases_new':[round(o2n(t),2) for t in ph_old]},open('tight.json','w'),indent=1)
print(json.load(open('tight.json')))
