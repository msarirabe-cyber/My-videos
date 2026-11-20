"""J: government man in the TV-station control room, leaning over the mixing desk; every monitor shows the masked man, frozen"""
import bpy,sys,math
sys.path.insert(0,'/home/user/My-videos/hijack_work/scripts')
from sets import *; from couch import *
a_=sys.argv[sys.argv.index('--')+1:]
LIST=None
if a_[0]=='list':
    LIST=[int(x) for x in a_[1].split(',')]; a_=[str(min(LIST)),str(max(LIST))]+a_[2:]
f0,f1,pct,spp=int(a_[0]),int(a_[1]),int(a_[2]),int(a_[3])
out=a_[4] if len(a_)>4 else ROOT+'/work/render/J/'
F=lambda t:int(round(t*30))+1
cam=new_scene(res=(720,1280),samples=spp,pct=pct)
sc=bpy.context.scene
fm=tv_screen_mat('frozen',ROOT+'/work/feeds/mask_C_feed/0300.png',strength=1.6)
R=control_room(fm)
top=R['console_top']; lo,hi=bounds([top])
SJ=F(32.9)
s=mocap.Sequence(); s.add('two_hand_work',start=2.0,end=4.0)
r,a,m,res,_=actor('gov',(0.1,lo[1]-0.42),180,s,start_frame=SJ)
N=len(res.M)
P=mocap.target_fk(res.T,res.M,res.hips)
# both hands flat on the console's front edge (leaning on it)
for side,dx in (('Left',-0.24),('Right',0.24)):
    tgt=np.tile(np.array([0.1+dx,lo[1]+0.14,hi[2]+0.045]),(N,1))
    set_wrists(a,res,{side:blend_track(N,[(0,N,0,tgt)],P[:,res.T.map[side+'Hand']])})
rep=mocap.check(a,res,obstacles=[top,bpy.data.objects['console_base']],every=6,verbose=False); print('CHECK gov',{k:str(v)[:150] for k,v in rep.items()})
K=[(33.00,(0.3,1.45,1.55),(0.3,2.1,1.5),26,'lin'),             # start on the monitor wall, all showing him
   (33.60,(0.9,0.2,1.7),(0.2,1.9,1.3),24,'out'),                 # pull back over the console
   (34.60,(1.65,-1.45,1.75),(0.1,0.6,1.15),22,'inout')]            # reveal the man leaning over the desk
cam_path(cam,K,max(f0,F(33.0)),min(f1,F(34.6)))
optimize()
for f in (LIST or range(max(f0,F(33.0)),min(f1,F(34.6))+1)):
    sc.frame_set(f); sc.render.filepath=out+f'{f:04d}.png'; bpy.ops.render.render(write_still=True)
