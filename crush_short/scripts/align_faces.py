from PIL import Image
import numpy as np, itertools
S=Image.open('/root/.claude/uploads/144fc1c2-59a5-5d8d-bd50-f0e11a6e6543/b4149d06-image.jpg').convert('RGB')
R=Image.open('/home/user/my-videos/crush_short/faces/woman_face_neutral.png').convert('RGB')
def mask(img): a=np.array(img).astype(int); return (a.max(2)-a.min(2))>28
N=256; Rm=mask(R.resize((N,N),Image.BILINEAR)); 
Rm[int(N*0.62):]=False          # head only (above the chin/neck)
best={}
for i in range(9):
    r,c=divmod(i,3); cx=c*341+170; 
    # head window of this cell, generous
    y0=max(0,r*341-10); win=S.crop((c*341-20,y0,c*341+361,y0+400)).convert('RGB')
    wm=np.array(win).astype(int); wmask=(wm.max(2)-wm.min(2))>28
    # restrict to head: rows from the hair top down by 260 px (cut the neck)
    ys=np.where(wmask.sum(1)>60)[0]; top=ys.min(); wmask[top+250:]=False
    xs=np.where(wmask.any(0))[0]; hx0,hx1=xs.min(),xs.max()
    # candidate scale/offset in ref N-space
    hw=hx1-hx0+1
    bi=(-1,None)
    for s in np.linspace(0.45,1.0,23)*N/341:
        # s: ref N px per sheet px
        for dx in range(-60,61,4):
            for dy in range(-60,61,4):
                ox=N/2+dx-(hx0+hx1)/2*s; oy=Rm.shape[0]*0+ (105/1024*N)+dy-top*s
                ys_,xs_=np.nonzero(wmask)
                tx=(xs_*s+ox).astype(int); ty=(ys_*s+oy).astype(int)
                ok=(tx>=0)&(tx<N)&(ty>=0)&(ty<N)
                m2=np.zeros((N,N),bool); m2[ty[ok],tx[ok]]=True
                iou=(m2&Rm).sum()/max(1,(m2|Rm).sum())
                if iou>bi[0]: bi=(iou,(s,ox,oy))
    s,ox,oy=bi[1]; print(i,round(bi[0],3),round(s,3),round(ox,1),round(oy,1))
    # build aligned 1024 image: affine from ref-1024 coords to window coords
    k=1024/N; aff=(1/(s*k),0,-ox/(s),0,1/(s*k),-oy/s)  # (x_ref1024 -> x_win)
    a=1/(s*k); out=win.transform((1024,1024),Image.AFFINE,(a,0,-ox/s,0,a,-oy/s),Image.BICUBIC,fillcolor=(178,178,178))
    out.save(f'faces_w/cell{i}.png')
