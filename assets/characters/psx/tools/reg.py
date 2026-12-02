import cv2,numpy as np
BG=np.array([130,122,118])  # sheet gray, BGR approx
def fg(im,thr=36,bg=None):
    if bg is None: bg=np.median(np.concatenate([im[:3].reshape(-1,3),im[:,:3].reshape(-1,3),im[:,-3:].reshape(-1,3)]),0)
    m=(np.abs(im.astype(int)-bg).sum(2)>thr).astype(np.uint8)
    m=cv2.morphologyEx(m,cv2.MORPH_OPEN,np.ones((3,3),np.uint8))
    n,l,st,_=cv2.connectedComponentsWithStats(m)
    if n>1:
        i=1+np.argmax(st[1:,4]); m=(l==i).astype(np.uint8)
    cs,_=cv2.findContours(m,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
    m=np.zeros_like(m); cv2.drawContours(m,cs,-1,1,-1)
    return m
def bbox(m):
    ys,xs=np.nonzero(m); return xs.min(),ys.min(),xs.max(),ys.max()
def gray(im):
    g=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY).astype(np.float32)/255
    g=cv2.GaussianBlur(g,(0,0),1.2)
    return g
def register(src,dst,init,dst_mask,mode=cv2.MOTION_HOMOGRAPHY,iters=400):
    """H maps src coords -> dst coords. init: initial H."""
    H=init.astype(np.float64); cc=-1
    for lvl,blur in ((0.5,3),(1.0,1.2)):
        h,w=dst.shape[:2]
        S=np.diag([lvl,lvl,1.0])
        Hs=S@H
        sw=cv2.warpPerspective(src,Hs,(int(w*lvl),int(h*lvl)),flags=cv2.INTER_LINEAR)
        d2=cv2.resize(dst,(int(w*lvl),int(h*lvl)),interpolation=cv2.INTER_AREA)
        m2=cv2.resize(dst_mask,(int(w*lvl),int(h*lvl)),interpolation=cv2.INTER_NEAREST)
        W=np.eye(3,dtype=np.float32) if mode==cv2.MOTION_HOMOGRAPHY else np.eye(2,3,dtype=np.float32)
        try:
            cc,W=cv2.findTransformECC(gray(d2),gray(sw),W,mode,(cv2.TERM_CRITERIA_EPS|cv2.TERM_CRITERIA_COUNT,iters,1e-7),m2,5)
        except cv2.error as e:
            return H,-1
        if W.shape[0]==2: W=np.vstack([W,[0,0,1]])
        # W maps d2 coords -> sw coords ; total src->dst = S^-1 W^-1 S H
        H=np.linalg.inv(S)@np.linalg.inv(W.astype(np.float64))@Hs
    return H,cc
def bbox_init(src_m,dst_m):
    a=bbox(src_m); b=bbox(dst_m)
    s=(b[2]-b[0])/(a[2]-a[0])
    return np.array([[s,0,b[0]-a[0]*s],[0,s,b[1]-a[1]*s],[0,0,1]],np.float64)
