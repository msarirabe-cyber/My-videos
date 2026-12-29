import json, numpy as np, os, shutil, sys
d=json.load(open('/home/user/audio/tight.json')); cuts=d['cuts']
FPS=24; OLD_END=29.6
# old->new knots, with a 0.5 s ease window each side of every cut
ko=[0.0]; kn=[0.0]; shift=0.0
for a,b in cuts:
    w=0.5; o1=a-w; o2=b+w
    n1=o1-shift; shift+=b-a; n2=o2-shift
    ko+= [o1,o2]; kn+=[n1,n2]
ko.append(OLD_END); kn.append(OLD_END-shift)
src,dst=sys.argv[1],sys.argv[2]; os.makedirs(dst,exist_ok=True)
nN=int(round(kn[-1]*FPS))
for i in range(nN):
    tn=i/FPS; to=np.interp(tn,kn,ko); fo=min(int(round(to*FPS))+1,711)
    shutil.copy(f'{src}/f_{fo:04d}.jpg', f'{dst}/f_{i+1:04d}.jpg')
print(nN, kn[-1])
