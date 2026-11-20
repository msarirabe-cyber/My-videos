"""M: a young guy on his couch scrolling his phone; behind him the TV flickers - the masked man - gone"""
import bpy,sys,math,json
sys.path.insert(0,'/home/user/My-videos/hijack_work/scripts')
from sets import *; from couch import *
a_=sys.argv[sys.argv.index('--')+1:]
LIST=None
if a_[0]=='list':
    LIST=[int(x) for x in a_[1].split(',')]; a_=[str(min(LIST)),str(max(LIST))]+a_[2:]
f0,f1,pct,spp=int(a_[0]),int(a_[1]),int(a_[2]),int(a_[3])
out=a_[4] if len(a_)>4 else ROOT+'/work/render/M/'
F=lambda t:int(round(t*30))+1
cam=new_scene(res=(720,1280),samples=spp,pct=pct)
sc=bpy.context.scene
sc.world.node_tree.nodes['Background'].inputs[0].default_value=(0.01,0.012,0.02,1)
wall=pbr('wallC','plastered_wall_02',0.8,tint=(0.55,0.6,0.7))
floor=pbr('floorC','dirty_carpet',1.2,tint=(0.3,0.3,0.33))
box('f',(0,0,-0.05),(6,6,0.1),floor); box('c',(0,0,2.55),(6,6,0.1),wall)
box('wb',(0,2.4,1.25),(6,0.12,2.5),wall); box('wl',(-2.6,0,1.25),(0.12,6,2.5),wall); box('wr',(2.6,0,1.25),(0.12,6,2.5),wall); box('wf',(0,-3.0,1.25),(6,0.12,2.5),wall)
sofa=ph('sofa_02',loc=(0,0.35,0),rot_z=math.pi,size=(0,2.0))    # faces -Y
# modern flat TV on a low cabinet behind the couch
cab=box('cabinet',(0,2.05,0.25),(1.6,0.4,0.5),mat('cab',(0.06,0.05,0.05),0.4))
box('tv_body',(0,2.2,1.05),(1.25,0.05,0.72),mat('tvb',(0.01,0.01,0.012),0.3,0.4))
box('tv_stand',(0,2.2,0.55),(0.3,0.15,0.1),mat('tvs',(0.02,0.02,0.02),0.3))
scr_m=tv_screen_mat('screenC'); nt=scr_m.node_tree
t=nt.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(ROOT+'/work/feeds/tvM/0001.png')
t.image.source='SEQUENCE'; t.image_user.frame_duration=1600; t.image_user.frame_start=1; t.image_user.use_auto_refresh=True
nt.links.new(t.outputs[0],nt.nodes['SCREEN'].inputs[0]); nt.nodes['SCREEN'].inputs[1].default_value=1.5
scr=plane('tv_screen',(0,2.17,1.05),(1.19,0.66),scr_m,rot=(math.pi/2,0,0))
lum=json.load(open(ROOT+'/work/feeds/tvM/lum.json'))
glow=light('AREA',(0,1.9,1.1),20,(0.6,0.75,1.0),1.0,name='tvglow'); aim_at(glow,(0,0,1.0))
for f in range(max(1,f0-2),f1+3):
    glow.data.energy=10+300*lum[min(f,len(lum))-1]; glow.data.keyframe_insert('energy',frame=f)
lamp,L=table_lamp((1.55,0.35,0.0)); L.data.energy=90
moon=light('AREA',(-2.3,-1.0,2.0),60,(0.5,0.6,1.0),1.5,name='moonfill'); aim_at(moon,(0,0.2,1.0))
key=light('AREA',(0.6,-1.4,1.6),25,(0.6,0.7,1.0),0.5,name='phoneglow'); aim_at(key,(0,0.2,1.1))
SM=F(41.8)
seq=mocap.Sequence(); seq.add('get_up_from_chair',start=0.2,end=1.5,speed=0.15)
r,a,ms,res,_=actor('young',(0.0,0.0),0,seq,start_frame=SM)
sofa_m,top=seat_chars(sofa,[(a,res)],fwd=(0,-1,0))
N=len(res.M); i_=lambda t:F(t)-SM
P=mocap.target_fk(res.T,res.M,res.hips)
lat=P[:,res.T.map['LeftUpLeg']]-P[:,res.T.map['RightUpLeg']]; lat/=np.linalg.norm(lat,axis=1)[:,None]
chest=P[:,res.T.map['Spine2']]
ph_c=chest+np.array([0,-0.30,0.0])                          # phone in front of the chest, below the face
phone,pm=smartphone()
# screen content scrolls while he scrolls / types
sm=pm.node_tree.nodes['SCROLL']
for f in range(SM,SM+N,3):
    t=(f-1)/30; sm.inputs['Location'].default_value[2]=(t*0.35 if t<43.8 else 43.8*0.35); sm.inputs['Location'].keyframe_insert('default_value',index=2,frame=f)
L_=ph_c+lat*0.05+np.array([0,0.03,-0.085])
tap=np.array([np.sin(i*0.9)*0.008 if 43.8<=(SM+i-1)/30<45.2 else 0 for i in range(N)])
R_=ph_c-lat*0.045+np.array([0,0.035,-0.08])+np.stack([np.zeros(N),np.zeros(N),tap],1)
set_wrists(a,res,{'Left':L_,'Right':R_})
# the phone lies in the left palm (keyed to the hand bone); the right thumb taps on it
for f in range(SM,SM+N):
    sc.frame_set(f)
    wl=a.matrix_world@bone(a,'LeftHand').head; wr=a.matrix_world@bone(a,'RightHand').head
    phone.location=(wl+wr)/2+Vector((0,-0.035,0.075)); phone.rotation_euler=(math.radians(-38),0,math.pi)
    phone.keyframe_insert('location',frame=f); phone.keyframe_insert('rotation_euler',frame=f)
rep=mocap.check(a,res,obstacles=sofa_m,every=10,verbose=False); print('CHECK young',{k:str(v)[:160] for k,v in rep.items()})
head=lambda f: (sc.frame_set(f), a.matrix_world@bone(a,'Head').head+Vector((0,0,0.09)))[1]
hd=head(F(43.0)); sc.frame_set(F(44.2)); PH_=phone.matrix_world.translation.copy(); print('PHONE',PH_, hd)
K=[(41.95,(0.4,-0.4,3.0),(0,0.2,0.6),18,'lin'),                   # top-down on him, rotating down
   (42.90,(0.9,-1.6,1.6),(hd.x,hd.y,hd.z-0.2),24,'out'),
   (43.80,(0.25,-0.75,1.15),tuple(PH_),45,'out'),                   # macro: thumb on the phone
   (45.00,(0.18,-0.62,1.12),tuple(PH_),50,'lin'),
   (45.55,(-0.6,-2.2,1.25),(0,1.2,1.1),26,'out'),                  # pull back: the TV behind him
   (46.70,(-0.45,-1.9,1.22),(0,1.0,1.1),28,'inout'),
   (50.10,(-0.1,-0.95,hd.z+0.02),(hd.x,hd.y,hd.z-0.03),40,'inout')] # slow push in to the end
cam_path(cam,K,max(f0,F(41.95)),min(f1,F(50.1)))
optimize()

import os as _os
if _os.environ.get('DBGCAM'):
    _v=[float(x) for x in _os.environ['DBGCAM'].split(',')]
    if cam.animation_data: cam.animation_data_clear()
    if cam.data.animation_data: cam.data.animation_data_clear()
    cam.location=_v[:3]; aim_at(cam,_v[3:6]); cam.data.lens=_v[6]
for f in (LIST or range(max(f0,F(41.95)),min(f1,F(50.1))+1)):
    sc.frame_set(f); sc.render.filepath=out+f'{f:04d}.png'; bpy.ops.render.render(write_still=True)
