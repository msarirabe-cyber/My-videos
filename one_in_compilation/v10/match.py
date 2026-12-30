# match final-video frames (t0..t1) to clean render frames by picture above the caption band
import sys, glob, json, subprocess, numpy as np
from PIL import Image
final, t0, t1, out = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
cands = sys.argv[5:]  # glob patterns
def thumb(im): 
    a = np.asarray(im.convert('L').resize((54, 96), Image.BILINEAR), np.float32)
    return np.concatenate([a[:62].ravel(), a[84:].ravel()])   # skip band rows 62-84 (of 96) ~ y 1240-1680
files = sorted(sum([glob.glob(c) for c in cands], []))
C = np.stack([thumb(Image.open(f)) for f in files])
raw = subprocess.run(['ffmpeg','-v','error','-ss',str(t0),'-to',str(t1),'-i',final,'-vf','scale=54:96','-f','rawvideo','-pix_fmt','gray','-'],capture_output=True).stdout
F = np.frombuffer(raw,np.uint8).reshape(-1,96,54).astype(np.float32)
res=[]
for k,fr in enumerate(F):
    v=np.concatenate([fr[:62].ravel(),fr[84:].ravel()])
    e=np.abs(C-v).mean(1); i=int(e.argmin())
    res.append((k, files[i], float(e[i])))
json.dump(res,open(out,'w'))
for k,f,e in res[::6]: print(k, f.split('/')[-2]+'/'+f.split('/')[-1], round(e,2))
