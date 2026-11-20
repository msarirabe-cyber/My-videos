import numpy as np, colorsys, sys, shutil, os
from PIL import Image
W=sys.argv[1]
def load(p): return np.asarray(Image.open(p).convert('RGB')).astype(float)/255
def save(a,p): Image.fromarray((np.clip(a,0,1)*255).astype('uint8')).save(p)
def lum(a): return a@np.array([0.299,0.587,0.114])
def hsv(a):
    mx=a.max(-1); mn=a.min(-1); s=np.where(mx>0,(mx-mn)/np.maximum(mx,1e-6),0); return s,mx
def tint(a,color,lo=0.55,hi=1.15,gamma=1.0):
    l=lum(a); n=(l-l.min())/max(1e-6,np.percentile(l,99)-l.min()); n=np.clip(n,0,1)**gamma
    return np.array(color)[None,None,:]*(lo+(hi-lo)*n)[...,None]
# ---- rich dude: white linen suit (coat areas), dark shirt kept; white trousers; slick black hair
os.makedirs(f'{W}/rich',exist_ok=True); shutil.copytree(f'{W}/cool',f'{W}/rich',dirs_exist_ok=True)
t=load(f'{W}/cool/textures/Wolf3D_Outfit_Top.003_baseColor.jpeg'); s,v=hsv(t)
coat=(s>0.12)&(v>0.25); white=tint(t,(0.95,0.93,0.88),0.72,1.05,0.7)
from PIL import ImageFilter
l0=lum(t); g=np.asarray(Image.fromarray((l0*255).astype('uint8')).filter(ImageFilter.GaussianBlur(6))).astype(float)/255
white=np.array((0.95,0.93,0.88))[None,None,:]*(0.80+0.25*np.clip((l0-g)*2+0.5,0,1))[...,None]
save(white,f'{W}/rich/textures/Wolf3D_Outfit_Top.003_baseColor.jpeg')
b=load(f'{W}/cool/textures/Wolf3D_Outfit_Bottom.003_baseColor.jpeg')
save(tint(b,(0.94,0.92,0.87),0.75,1.05),f'{W}/rich/textures/Wolf3D_Outfit_Bottom.003_baseColor.jpeg')
fw=load(f'{W}/cool/textures/Wolf3D_Outfit_Footwear.003_baseColor.jpeg')
save(tint(fw,(0.55,0.36,0.2),0.6,1.2),f'{W}/rich/textures/Wolf3D_Outfit_Footwear.003_baseColor.jpeg')
h=load(f'{W}/cool/textures/Wolf3D_Hair.003_baseColor.png'); save(h*0.45,f'{W}/rich/textures/Wolf3D_Hair.003_baseColor.png')
# ---- Mr Man variants
for name,top,bot in [('clerk',(0.9,0.88,0.8),(0.62,0.52,0.36)),('agent',(0.42,0.43,0.46),(0.40,0.41,0.44)),('customer',(0.55,0.12,0.14),(0.22,0.32,0.5))]:
    d=f'{W}/{name}'; shutil.copytree(f'{W}/mr',d,dirs_exist_ok=True)
    t=load(f'{W}/mr/textures/Topmat_diffuse.png'); mask=lum(t)>0.04
    if name=='customer':  # plain hoodie: flatten the stripes
        out=np.array(top)[None,None,:]*np.ones_like(t)*0.95
    else: out=tint(t,top,0.8,1.05)
    save(np.where(mask[...,None],out,t),f'{d}/textures/Topmat_diffuse.png')
    bb=load(f'{W}/mr/textures/Bottommat_diffuse.png'); save(tint(bb,bot,0.7,1.1),f'{d}/textures/Bottommat_diffuse.png')
# ---- pigeon: shift the blue-ish feathers to natural slate gray (keep wings/feet)
p=load(f'{W}/pigeon/pigeon.png'); l=lum(p); s,v=hsv(p)
bluish=(p[...,2]>p[...,0]+0.04)
gray=np.stack([l*0.98,l*1.0,l*1.04],-1)
out=np.where(bluish[...,None],0.75*gray+0.25*p,p)
os.makedirs(f'{W}/pigeon_rc',exist_ok=True); shutil.copytree(f'{W}/pigeon',f'{W}/pigeon_rc',dirs_exist_ok=True)
save(out,f'{W}/pigeon_rc/pigeon.png')
print('ok')
