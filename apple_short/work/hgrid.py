import numpy as np
from PIL import Image, ImageDraw
d=np.load('work/city.npz');V,F=d['V'],d['F']
R=0.02; x0,y0=-18,-19; W,H=int(53/R),int(39/R)
hm=np.zeros((H,W),np.float32)
tri=V[F]
# top-ish triangles: rasterize max z via centroid-subdivided points
n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]); up=np.abs(n[:,2])/ (np.linalg.norm(n,axis=1)+1e-12)>0.9
T=tri[up]
for a,b,c in T:
    mn=np.minimum(np.minimum(a,b),c); mx=np.maximum(np.maximum(a,b),c)
    i0,i1=int((mn[0]-x0)/R),int((mx[0]-x0)/R)+1; j0,j1=int((mn[1]-y0)/R),int((mx[1]-y0)/R)+1
    xs=x0+(np.arange(i0,i1)+.5)*R; ys=y0+(np.arange(j0,j1)+.5)*R
    X,Y=np.meshgrid(xs,ys)
    v0=c-a;v1=b-a;v2x=X-a[0];v2y=Y-a[1]
    d00=v0[0]*v0[0]+v0[1]*v0[1];d01=v0[0]*v1[0]+v0[1]*v1[1];d11=v1[0]*v1[0]+v1[1]*v1[1]
    d02=v0[0]*v2x+v0[1]*v2y;d12=v1[0]*v2x+v1[1]*v2y;den=d00*d11-d01*d01
    if abs(den)<1e-14: continue
    u=(d11*d02-d01*d12)/den;v=(d00*d12-d01*d02)/den
    m=(u>=0)&(v>=0)&(u+v<=1)
    sub=hm[j0:j1,i0:i1]; 
    if sub.shape!=m.shape: continue
    sub[m]=np.maximum(sub[m],max(a[2],b[2],c[2]))
np.save('work/hm.npy',hm)
print('max',hm.max(), np.unravel_index(hm.argmax(),hm.shape))
