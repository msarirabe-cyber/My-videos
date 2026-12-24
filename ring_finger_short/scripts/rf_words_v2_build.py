import json, re, sys, numpy as np
sys.argv=['x']
exec(open('/tmp/dtw2.py').read().split("N=[")[0])
sys.path.insert(0,'/home/user/My-videos/ring_finger_short/scripts')
import importlib.util
spec=importlib.util.spec_from_file_location('rw','/home/user/My-videos/ring_finger_short/scripts/rf_words.py'); rw=importlib.util.module_from_spec(spec); spec.loader.exec_module(rw)
OLDW=rw.W   # planned word list (old recording times; correct for lines 1-3 and the last segment)
syl=rw.syl
def prop(chunks):
    out=[]
    for a,b,txt in chunks:
        ws=txt.split(); s=[syl(w) for w in ws]; t=a
        for w,k in zip(ws,s):
            e=t+(b-a)*k/sum(s); out.append([round(t,3),round(e,3),w]); t=e
    return out
def via_dtw(nseg, oseg, words):
    c,path=dtw(*nseg,*oseg); P=np.array(path)   # (new, old)
    o=P[:,1]; n=P[:,0]
    f=lambda t: float(np.interp(t, o, n))
    return [[round(f(a),3),round(f(b),3),w] for a,b,w in words]
sel=lambda a,b:[w for w in OLDW if w[0]>=a-0.01 and w[1]<=b+0.01]
W=[]
W+=via_dtw((0.05,2.97),(0.06,3.03),sel(0.06,3.03))
W+=via_dtw((3.42,5.54),(3.42,5.66),sel(3.42,5.66))
W+=via_dtw((5.96,8.15),(6.08,8.31),sel(6.08,8.31))
W+=prop([(8.62,9.52,"If you have two"),(9.57,10.75,"different colored eyes,"),(10.75,11.15,"you're one in"),(11.15,11.73,"two hundred.")])
W+=prop([(12.07,12.45,"If you have"),(12.56,13.25,"three nipples,"),(13.25,14.01,"you're one in a"),(14.13,14.67,"thousand.")])
W+=prop([(15.12,16.13,"If you're subscribed to this"),(16.18,16.63,"channel,")])
W+=prop([(16.76,17.41,"you're one in"),(17.52,18.44,"three million.")])
W+=prop([(18.87,19.70,"And if you can"),(19.76,20.23,"lift your"),(20.32,20.80,"ring finger"),(20.80,21.25,"while your"),(21.31,21.71,"middle"),(21.78,22.41,"finger is"),(22.47,22.87,"folded")])
W+=via_dtw((23.27,24.74),(19.79,21.27),sel(19.79,21.27))
assert [w[2] for w in W]==[w[2] for w in OLDW], ([w[2] for w in W][:80],)
json.dump(W,open('/tmp/rf5/rf_words_v2.json','w'))
print(' '.join(f'{w}[{a}-{b}]' for a,b,w in W))
