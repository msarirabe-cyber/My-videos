"""Make a MakeHuman target ('foolhead') that reshapes the MH head into The Fool's head (smoothed), and save the
Fool-derived cartoon parts (eye spheres, pink grin region, hair shell) in the New Fool's head frame.
Usage: python fool_morph.py -- <mh_build.blend> <fool_head.npz> <out_dir>"""
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import strand_hair
a=sys.argv[sys.argv.index('--')+1:]; blend,npz,outd=a
SCALE=1.78/3.47          # The Fool normalized to 1.78 m (same as in every video)
HAIR_H=0.024              # skull sits this far under the Fool's hair shell (room for the strands)
bpy.ops.wm.open_mainfile(filepath=blend)
body=bpy.data.objects['NewFool.body']; arm=bpy.data.objects['NewFool']
F=np.load(npz)
co=strand_hair.rest_coords(body)           # object space == world here (identity)
me=body.data; nv=len(co)
def grp(n): return strand_hair.vgroup_weights(body,n)
helper=(grp('HelperGeometry')>0.5)|(grp('JointCubes')>0.5)
wH=grp('mixamorig:Head'); scalp=grp('scalp')
def frame(eR,eL,hh,ht):
    x=(eL-eR); x/=np.linalg.norm(x); up=(ht-hh); up/=np.linalg.norm(up)
    z=up-x*up.dot(x); z/=np.linalg.norm(z); y=np.cross(z,x)
    return np.stack([x,y,z],1)
eR_nf=co[grp('helper-r-eye')>0.5].mean(0); eL_nf=co[grp('helper-l-eye')>0.5].mean(0)
hb=arm.data.bones['mixamorig:Head']; hh_nf=np.array(arm.matrix_world@hb.head_local); ht_nf=np.array(arm.matrix_world@hb.tail_local)
R_nf=frame(eR_nf,eL_nf,hh_nf,ht_nf); R_f=frame(F['eyeR'],F['eyeL'],F['head_h'],F['head_t'])
H_f=(F['eyeR']+F['eyeL'])/2; H_nf=(eR_nf+eL_nf)/2      # anchor: midpoint between the eyes
def f2n(p): return H_nf+((np.asarray(p)-H_f)@R_f)*SCALE@R_nf.T
V=f2n(F['V']); T=F['T']; UV=F['UV']; c=UV.mean(1); zc=F['V'][T].mean(1)[:,2]
hair=(c[:,0]>0.555)&(c[:,0]<0.67)&(c[:,1]>0.44)&(c[:,1]<0.84)
cl=np.floor(c*10).astype(int)
clothes=np.array([(a_,b_) in {(0,1),(0,2),(0,8),(3,3),(3,4),(3,5),(4,4),(7,4)} for a_,b_ in cl])
skin=(~hair)&(~clothes)&(zc>2.8)
bv_hair=BVHTree.FromPolygons([Vector(p) for p in V],[tuple(t) for t in T[hair]])
TV=f2n(F['teethV']); TF=F['teethF']
allV=[Vector(p) for p in V]+[Vector(p) for p in TV]; off=len(V)
bv_skin=BVHTree.FromPolygons(allV,[tuple(t) for t in T[skin]]+[tuple(int(i)+off for i in f) for f in TF])
fool_skin_only=BVHTree.FromPolygons([Vector(p) for p in V],[tuple(t) for t in T[skin]])
# visible part of the teeth ball = the pink grin (ball points outside the Fool's skin)
samp=[]
for f in TF:
    a0,b0,c0=TV[f[0]],TV[f[1]],TV[f[2]]
    for i_ in range(9):
        for j_ in range(9-i_):
            u_,v_=i_/8,j_/8; samp.append(a0+(b0-a0)*u_+(c0-a0)*v_)
vis=[]
for p in samp:
    loc,nn,_,d=fool_skin_only.find_nearest(Vector(p))
    if loc is not None and (Vector(p)-loc).dot(nn)>0.0005: vis.append(p)
vis=np.array(vis); print('visible grin pts',len(vis))
# MH self BVH for "inner" detection (mouth inside, nostrils, ear canal, eye sockets)
me.calc_loop_triangles()
faces=[tuple(p.vertices) for p in me.polygons if not any(helper[i] for i in p.vertices)]
mh_bvh=BVHTree.FromPolygons([Vector(p) for p in co],faces)
# vertex normals of the shape-keyed rest mesh
nrm=np.zeros_like(co)
for f in faces:
    p0,p1,p2=co[f[0]],co[f[1]],co[f[2]]; n=np.cross(p1-p0,p2-p0)
    for i in f: nrm[i]+=n
nrm/=np.maximum(np.linalg.norm(nrm,axis=1),1e-9)[:,None]
w=np.clip((wH-0.15)/0.7,0,1); w=w*w*(3-2*w)                    # blend head -> neck
region=(w>0)&(~helper)
D=np.zeros_like(co); known=np.zeros(nv,bool); TG=np.zeros_like(co)
for i in np.nonzero(region)[0]:
    p=Vector(co[i]); n=Vector(nrm[i])
    hit=mh_bvh.ray_cast(p+n*0.0005,n,0.02)
    if hit[0] is not None: continue            # inner vertex: filled by diffusion
    ts=bv_skin.find_nearest(p); th=bv_hair.find_nearest(p)
    tgt_s=np.array(ts[0]) if ts[0] else co[i]
    ro=bv_skin.ray_cast(p,n,0.08); ri=bv_skin.ray_cast(p,-n,0.04)
    cands=[np.array(h[0]) for h in (ro,ri) if h[0] is not None]
    if cands:
        best=min(cands,key=lambda q:np.linalg.norm(q-co[i]))
        if np.linalg.norm(best-co[i])<np.linalg.norm(tgt_s-co[i])*2.5+0.01: tgt_s=best
    rh=bv_hair.ray_cast(p,n,0.10)
    if rh[0] is not None:                       # under the Fool's hair: skull HAIR_H below the hair surface
        q=bv_hair.find_nearest(Vector(rh[0])); tgt_h=np.array(q[0])-np.array(n)*HAIR_H
    elif th[0] is not None and th[3]<0.02: tgt_h=np.array(th[0])-np.array(n)*HAIR_H
    else: tgt_h=tgt_s-np.array(n)*0.004        # bare Fool skin there (nape/sides): very short hair
    sc=min(1,max(0,scalp[i]))
    tgt=sc*tgt_h+(1-sc)*tgt_s
    D[i]=(tgt-co[i])*w[i]; known[i]=True; TG[i]=tgt
# adjacency
adj=[[] for _ in range(nv)]
for e in me.edges:
    a_,b_=e.vertices
    if helper[a_] or helper[b_]: continue
    adj[a_].append(b_); adj[b_].append(a_)
inner=region&~known
for it in range(200):
    Dn=D.copy()
    for i in np.nonzero(inner)[0]:
        if adj[i]: Dn[i]=D[adj[i]].mean(0)
    D=Dn
lipw=np.clip(grp('lips')*1.5,0,1)
lm=(lipw>0.05)&region
Dl=(D[lm]*lipw[lm,None]).sum(0)/lipw[lm].sum()
_samp=[]
for f in TF:
    a0,b0,c0=TV[f[0]],TV[f[1]],TV[f[2]]
    for i_ in range(6):
        for j_ in range(6-i_): _samp.append(a0+(b0-a0)*i_/5+(c0-a0)*j_/5)
_vis=np.array([p for p in _samp if (lambda h:(Vector(p)-h[0]).dot(h[1])>0.0005)(fool_skin_only.find_nearest(Vector(p)))])
band_c=_vis.mean(0); lip_c=(co[lm]*lipw[lm,None]).sum(0)/lipw[lm].sum()+Dl
xa_,za_,ya_=R_nf[:,0],R_nf[:,2],R_nf[:,1]
shift=xa_*((band_c-lip_c)@xa_)+za_*((band_c-lip_c)@za_)
print('lip shift mm',(shift*1000).round(1)); Dl=Dl+shift
D[lm]=D[lm]*(1-lipw[lm,None])+Dl*lipw[lm,None]
sm=(scalp>0.05)&region
for it in range(15):
    Dn=D.copy()
    for i in np.nonzero(sm)[0]:
        if adj[i]: Dn[i]=D[i]*(1-0.5*scalp[i])+D[adj[i]].mean(0)*0.5*scalp[i]
    D=Dn
# gentle smoothing of the displacement field (removes facets / kinks at hairline)
for it in range(int(os.environ.get('NF_SMOOTH','3'))):
    Dn=D.copy()
    for i in np.nonzero(region)[0]:
        if adj[i]: Dn[i]=0.7*D[i]+0.3*D[adj[i]].mean(0)
    D=Dn
D[~region&~helper]=0
full=known&(w>0.99)
res=np.linalg.norm(co[full]+D[full]-TG[full],axis=1)
print('RESIDUAL mm mean',round(res.mean()*1000,2),'p95',round(np.percentile(res,95)*1000,2),'max',round(res.max()*1000,2))
# helpers follow the nearest real vertex
real=np.nonzero(~helper)[0]
rb=BVHTree.FromPolygons([Vector(p) for p in co],faces)
from mathutils.kdtree import KDTree
kd=KDTree(len(real))
for j,i in enumerate(real): kd.insert(Vector(co[i]),j)
kd.balance()
for i in np.nonzero(helper)[0]:
    _,j,_=kd.find(Vector(co[i])); D[i]=D[real[j]]
# teeth and tongue move rigidly with the mouth (the rigid lips displacement)
mouthh=(grp('helper-upper-teeth')>0.3)|(grp('helper-lower-teeth')>0.3)|(grp('helper-tongue')>0.3)
D[mouthh]=Dl; print('mouth helpers',int(mouthh.sum()))
# grin: project the visible pink crescent of the Fool along the face's forward axis onto the MH muzzle
fwdv=-R_nf[:,1]; xa=R_nf[:,0]; za=R_nf[:,2]
cell=0.0015
P2=np.stack([(vis-H_nf)@xa,(vis-H_nf)@za],1)
mn=P2.min(0)-0.006; gw=((P2.max(0)+0.006-mn)/cell).astype(int)+1
grid=np.zeros((gw[0],gw[1]),np.float32)
ij=((P2-mn)/cell).astype(int); grid[ij[:,0],ij[:,1]]=1
for it in range(2):   # close small holes
    g=grid.copy(); g[1:]=np.maximum(g[1:],grid[:-1]); g[:-1]=np.maximum(g[:-1],grid[1:]); g[:,1:]=np.maximum(g[:,1:],grid[:,:-1]); g[:,:-1]=np.maximum(g[:,:-1],grid[:,1:]); grid=g
for it in range(2):   # erode back
    g=grid.copy(); g[1:]=np.minimum(g[1:],grid[:-1]); g[:-1]=np.minimum(g[:-1],grid[1:]); g[:,1:]=np.minimum(g[:,1:],grid[:,:-1]); g[:,:-1]=np.minimum(g[:,:-1],grid[:,1:]); grid=g
# (no extra blur: keep the band crisp)
for it in range(0):
    g=grid.copy(); g[1:-1,1:-1]=(grid[1:-1,1:-1]*4+grid[:-2,1:-1]+grid[2:,1:-1]+grid[1:-1,:-2]+grid[1:-1,2:])/8; grid=g
grin=np.zeros(nv,np.float32)
M2=co+D
front=((M2-H_nf)@fwdv)
for i in np.nonzero(region)[0]:
    if front[i]<-0.02: continue
    q=((M2[i]-H_nf)@xa,(M2[i]-H_nf)@za); ii=int((q[0]-mn[0])/cell); jj=int((q[1]-mn[1])/cell)
    if 0<=ii<gw[0] and 0<=jj<gw[1]: grin[i]=grid[ii,jj]
print('grin verts',int((grin>0.5).sum()))
# crisp grin mask image in the head frame (x across, z up), 0.4 mm pixels
from PIL import Image, ImageFilter
cellm=0.0004; mn2=P2.min(0)-0.004; sz=((P2.max(0)+0.004-mn2)/cellm).astype(int)+1
img=np.zeros((sz[1],sz[0]),np.uint8)
ij2=((P2-mn2)/cellm).astype(int); img[sz[1]-1-ij2[:,1],ij2[:,0]]=255
im=Image.fromarray(img).filter(ImageFilter.MaxFilter(13)).filter(ImageFilter.MinFilter(9)).filter(ImageFilter.GaussianBlur(1.2))
im.save(os.path.join(outd,'grin_mask.png'))
json.dump({'min':mn2.tolist(),'size_m':(sz*cellm).tolist(),'H':H_nf.tolist(),'x':R_nf[:,0].tolist(),'z':R_nf[:,2].tolist(),'fwd':(-R_nf[:,1]).tolist(),
           'front_min':float(((vis-H_nf)@(-R_nf[:,1])).min()-0.01)},open(os.path.join(outd,'grin_mask.json'),'w'))
np.save(os.path.join(outd,'grin_weights.npy'),grin); print('grin verts',int((grin>0.5).sum()))
# crisp grin mask image in the head frame (x across, z up), 0.4 mm pixels
from PIL import Image, ImageFilter
cellm=0.0004; mn2=P2.min(0)-0.004; sz=((P2.max(0)+0.004-mn2)/cellm).astype(int)+1
img=np.zeros((sz[1],sz[0]),np.uint8)
ij2=((P2-mn2)/cellm).astype(int); img[sz[1]-1-ij2[:,1],ij2[:,0]]=255
im=Image.fromarray(img).filter(ImageFilter.MaxFilter(13)).filter(ImageFilter.MinFilter(9)).filter(ImageFilter.GaussianBlur(1.2))
im.save(os.path.join(outd,'grin_mask.png'))
json.dump({'min':mn2.tolist(),'size_m':(sz*cellm).tolist(),'H':H_nf.tolist(),'x':R_nf[:,0].tolist(),'z':R_nf[:,2].tolist(),'fwd':(-R_nf[:,1]).tolist(),
           'front_min':float(((vis-H_nf)@(-R_nf[:,1])).min()-0.01)},open(os.path.join(outd,'grin_mask.json'),'w'))
idx=np.nonzero(np.linalg.norm(D,axis=1)>1e-6)[0]
C=os.path.expanduser('~/.config/blender/4.2/extensions/.user/user_default/mpfb/data/custom')
os.makedirs(C,exist_ok=True)
with open(os.path.join(C,'foolhead.target'),'w') as fh:
    fh.write('# The Fool head shape (derived from "The Fool Character Model" by GrocLet, CC BY 4.0)\n')
    for i in idx:
        d=D[i]*10; fh.write(f'{i} {d[0]:.5f} {d[2]:.5f} {-d[1]:.5f}\n')
import shutil; shutil.copy(os.path.join(C,'foolhead.target'),os.path.join(outd,'foolhead.target'))
# cartoon parts in NF frame (rest, before lift): eyes, pink grin ellipsoid, hair shell
eye={}
for s in ('R','L'):
    cen=f2n(F['eye'+s]); r=float(F['eyerad'])*SCALE
    r=float(np.ptp(F['V'][:0].reshape(-1,3),axis=0).max()) if False else float(F['eyerad'])*SCALE*0.70/0.79
    eye[s]={'center':cen.tolist(),'radius':r,'iris_ang':float(F[s+'_Iris_ang']),'pupil_ang':float(F[s+'_Pupil_ang'])}
fwd=-R_nf[:,1]     # the face looks towards -y of the frame? (y = z x x points backward/forward) - checked below
info={'f2n':{'H_f':H_f.tolist(),'R_f':R_f.tolist(),'H_nf':H_nf.tolist(),'R_nf':R_nf.tolist(),'s':SCALE},'eyes':eye,'frame':R_nf.tolist(),'head':H_nf.tolist(),'scale':SCALE,'fwd':R_nf[:,1].tolist()}
json.dump(info,open(os.path.join(outd,'fool_parts.json'),'w'),indent=1)
np.savez(os.path.join(outd,'fool_shell.npz'),V=V,T=T[hair],teethV=f2n(F['teethV']),teethF=F['teethF'])
print('TARGET verts',len(idx),'max disp cm',round(float(np.linalg.norm(D,axis=1).max()*100),1),'inner',inner.sum(),'frame y',R_nf[:,1])
