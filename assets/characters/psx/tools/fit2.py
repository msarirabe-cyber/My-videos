import sys,os; sys.path.insert(0,'/tmp/claude-0/x/s')
import cv2,numpy as np, mediapipe as mp
from scipy.spatial import Delaunay
from reg import fg, BG
k=sys.argv[1]; view=sys.argv[2]; THR=float(os.environ.get('THR',45))
TEX={'walk':'psx_walk_cycle_man/textures/Vitalik_edit_2.png','man':'psx_man/textures/Misha.png',
     'hs':'psx_high_school/textures/HS_CHARA_TEXTURE.jpg','girl':'psx_soviet_schoolgirl/textures/color_pionerka.png','male02':'psx_male_02/textures/Male_Jacket.png'}
P='/home/user/My-videos/assets/characters/psx/'; X='/tmp/claude-0/x/'
out=X+f'fit/{k}/'; os.makedirs(out,exist_ok=True)
fm=mp.solutions.face_mesh.FaceMesh(static_image_mode=True,refine_landmarks=False,min_detection_confidence=0.2)
def lms(im,pad=60):
    big=cv2.copyMakeBorder(im,pad,pad,pad,pad,cv2.BORDER_REPLICATE)
    r=fm.process(cv2.cvtColor(big,cv2.COLOR_BGR2RGB)).multi_face_landmarks[0].landmark
    return np.array([[p.x*big.shape[1]-pad,p.y*big.shape[0]-pad] for p in r])
R=cv2.imread(X+f'work/{k}/col_{view}.png'); h,w=R.shape[:2]
U=cv2.imread(X+f'work/{k}/uv_{view}.png',cv2.IMREAD_UNCHANGED).astype(np.float64)/65535
u,v,flag,alpha=U[...,2],U[...,1],U[...,0],U[...,3]
facem=((alpha>0.99)&(flag>0.5)).astype(np.uint8)
Lr=lms(R)
T0=cv2.imread(X+f'tiles/{k}_neutral.png'); L0=lms(T0)
# debug landmarks
dbg=R.copy()
for p in Lr: cv2.circle(dbg,tuple(map(int,p)),2,(0,255,0),-1)
d0=T0.copy()
for p in L0: cv2.circle(d0,tuple(map(int,p)),1,(0,255,0),-1)
cv2.imwrite(out+'lm.png',np.hstack([dbg,cv2.resize(d0,(int(d0.shape[1]*h/d0.shape[0]),h))]))
# piecewise affine render px -> neutral tile coords
tri=Delaunay(Lr)
gx,gy=np.meshgrid(np.arange(w),np.arange(h)); pts=np.stack([gx.ravel(),gy.ravel()],1).astype(float)
s=tri.find_simplex(pts); inside=(s>=0)
Tm=tri.transform[s[inside]]; b=np.einsum('nij,nj->ni',Tm[:,:2],pts[inside]-Tm[:,2]); bc=np.c_[b,1-b.sum(1)]
verts=tri.simplices[s[inside]]
mx=np.full(h*w,-1.0); my=np.full(h*w,-1.0)
mx[inside]=(bc*L0[verts,0]).sum(1); my[inside]=(bc*L0[verts,1]).sum(1)
mx=mx.reshape(h,w); my=my.reshape(h,w); hull=inside.reshape(h,w).astype(np.uint8)
N=cv2.remap(T0,mx.astype(np.float32),my.astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
cv2.imwrite(out+'align_neutral.png',np.hstack([R,N*hull[...,None],cv2.addWeighted(R,0.5,N,0.5,0)]))
inner=(cv2.erode(hull,np.ones((7,7),np.uint8))*facem)
fmc=mp.solutions.face_mesh
def ids(c): return sorted(set([a for a,b in c]+[b for a,b in c]))
zones=np.zeros((h,w),np.uint8); zl=[]
for grp,gx_,gy_,down,up in ((ids(fmc.FACEMESH_LEFT_EYE)+ids(fmc.FACEMESH_LEFT_EYEBROW),0.12,0.45,0.0,0.3),(ids(fmc.FACEMESH_RIGHT_EYE)+ids(fmc.FACEMESH_RIGHT_EYEBROW),0.12,0.45,0.0,0.3),(([164,167,393,206,426,207,427,214,434,135,364,150,379,176,400,152,148,377],0.0,0.0,0.0,0.0) if os.environ.get('ZONE')!='lips' else (ids(fmc.FACEMESH_LIPS),0.7,0.5,0.55,0.0))):
    pts=Lr[grp]; c=pts.mean(0); sz=np.ptp(pts[:,0])
    q=c+(pts-c)*[1+gx_,1+gy_]
    q=np.vstack([q,q+[0,sz*down],q-[0,sz*up]])
    z1=np.zeros((h,w),np.uint8); cv2.fillConvexPoly(z1,cv2.convexHull(q.astype(np.int32)),1); zl.append(z1); zones|=z1
inner0=inner.copy(); inner=inner*zones
ZE=((zl[0]|zl[1])*inner0); ZM=zl[2]*inner0
cv2.imwrite(out+'zones.png',(R*0.5+np.dstack([zones*255]*3)*0.5).astype(np.uint8))
G=(cv2.GaussianBlur((R*hull[...,None]).astype(np.float32),(0,0),12)+1)/(cv2.GaussianBlur((N*hull[...,None]).astype(np.float32),(0,0),12)+1)
G=np.clip(G,0.5,2.0)
STABLE=[1,4,5,6,168,197,195,10,151,9,8,234,454,127,356,93,323,133,362,33,263]
tex=cv2.imread(P+TEX[k]); tex=cv2.resize(tex,None,fx=int(os.environ.get('UP',1)),fy=int(os.environ.get('UP',1)),interpolation=cv2.INTER_NEAREST); TH,TW=tex.shape[:2]
os.makedirs(out+'tex',exist_ok=True); os.makedirs(out+'prev',exist_ok=True)
def make(name,zone=None):
    Te=cv2.imread(X+f'tiles/{k}_{name}.png'); Le=lms(Te)
    A,_=cv2.estimateAffinePartial2D(L0[STABLE],Le[STABLE])
    ex=A[0,0]*mx+A[0,1]*my+A[0,2]; ey=A[1,0]*mx+A[1,1]*my+A[1,2]
    E=cv2.remap(Te,ex.astype(np.float32),ey.astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    tfg=cv2.erode(fg(Te,bg=BG),np.ones((7,7),np.uint8)).astype(np.float32)
    F=cv2.remap(tfg,ex.astype(np.float32),ey.astype(np.float32),cv2.INTER_LINEAR,borderValue=0)
    D=np.abs(cv2.GaussianBlur(E.astype(np.float32),(0,0),2)-cv2.GaussianBlur(N.astype(np.float32),(0,0),2)).sum(2)
    inn=inner if zone is None else zone
    M=((D>THR)&(inn>0)).astype(np.uint8)
    M=cv2.morphologyEx(M,cv2.MORPH_OPEN,np.ones((5,5),np.uint8))
    M=cv2.dilate(cv2.morphologyEx(M,cv2.MORPH_CLOSE,np.ones((31,31),np.uint8)),np.ones((13,13),np.uint8))
    n,l,st,_=cv2.connectedComponentsWithStats(M)
    for i in range(1,n):
        if st[i,4]<800: M[l==i]=0
    M=cv2.GaussianBlur(M.astype(np.float32),(0,0),5)*cv2.GaussianBlur(inn.astype(np.float32),(0,0),3)*cv2.GaussianBlur((F>0.99).astype(np.float32),(0,0),3)
    Ec=np.clip(E.astype(np.float32)*G,0,255)
    return Te,Ec,M
RECIPES={'walk':{'big grin':('smile','big grin'),'scared':('big grin','sad')}}.get(k,{})
names=sorted(set([f[len(k)+1:-4] for f in os.listdir(X+'tiles') if f.startswith(k+'_')])|set(RECIPES))
for name in names:
    if name in RECIPES and RECIPES[name] is None:
        # closed-mouth smile: lift the neutral mouth corners
        c1,c2=Lr[61],Lr[291]; mw=np.linalg.norm(c2-c1)
        dy=np.zeros((h,w),np.float32); dx=np.zeros((h,w),np.float32)
        for c,sg in ((c1,-1),(c2,1)):
            g=np.exp(-((gx-c[0])**2+(gy-c[1])**2)/(2*(mw*0.14)**2)).astype(np.float32)
            dy+=g*mw*0.13; dx-=g*mw*0.06*sg
        Ec=cv2.remap(R,(gx+dx).astype(np.float32),(gy+dy).astype(np.float32),cv2.INTER_LINEAR).astype(np.float32)
        M=cv2.GaussianBlur(ZM.astype(np.float32),(0,0),4); Te=T0
    elif name in RECIPES:
        es,ms=RECIPES[name]
        Te,E1,M1=make(es,ZE); _,E2,M2=make(ms,ZM)
        Ec=E1*M1[...,None]+E2*M2[...,None]; M=np.clip(M1+M2,0,1); Ec=Ec/np.maximum(M1+M2,1e-6)[...,None]
    else:
        Te,Ec,M=make(name)
    if name=='neutral': M[:]=0
    prev=(R*(1-M[...,None])+Ec*M[...,None]).astype(np.uint8)
    sel=M>0.01
    tx=np.clip(np.floor(u[sel]*TW),0,TW-1).astype(int); ty=np.clip(np.floor((1-v[sel])*TH),0,TH-1).astype(int)
    acc=np.zeros((TH,TW,3)); am=np.zeros((TH,TW)); wt=np.zeros((TH,TW))
    np.add.at(acc,(ty,tx),Ec[sel]); np.add.at(am,(ty,tx),M[sel]); np.add.at(wt,(ty,tx),1)
    sg=max(0.8,TW/1024*1.2)
    wb=cv2.GaussianBlur(wt,(0,0),sg)+1e-9
    accb=np.stack([cv2.GaussianBlur(acc[...,c],(0,0),sg) for c in range(3)],2)/wb[...,None]
    amb=cv2.GaussianBlur(am,(0,0),sg)/wb
    have=wt>0
    col=np.where(have[...,None],acc/np.maximum(wt,1)[...,None],accb)
    a=np.clip(np.where(have,am/np.maximum(wt,1),amb),0,1)
    res=(tex*(1-a[...,None])+col*a[...,None]).astype(np.uint8)
    nm=name.replace(' ','_')
    cv2.imwrite(out+f'tex/face_{nm}.png',res)
    cv2.imwrite(out+f'prev/{nm}.png',np.hstack([cv2.resize(Te,(int(Te.shape[1]*h/Te.shape[0]),h)),prev]))
    print(name,int(have.sum()))
