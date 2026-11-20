"""Scenes E, F/G reactions, H in the second living room (older couple). usage: -- f0 f1 pct spp [out] | list a,b,c pct spp out"""
import bpy,sys,math,json
sys.path.insert(0,'/home/user/My-videos/hijack_work/scripts')
from sets import *; from couch import *
a_=sys.argv[sys.argv.index('--')+1:]
LIST=None
if a_[0]=='list':
    LIST=[int(x) for x in a_[1].split(',')]; a_=[str(min(LIST)),str(max(LIST))]+a_[2:]
f0,f1,pct,spp=int(a_[0]),int(a_[1]),int(a_[2]),int(a_[3])
out=a_[4] if len(a_)>4 else ROOT+'/work/render/B/'
F=lambda t:int(round(t*30))+1
cam=new_scene(res=(720,1280),samples=spp,pct=pct)
world_hdri(PH+'/qwantani_night_puresky.hdr',0.35,tint=(0.6,0.7,1.0))
sc=bpy.context.scene
R=living_room('B')
bpy.data.objects.remove(bpy.data.objects['win_fr_m'])
g=R['glass']; g.visible_camera=True; g.keyframe_insert('visible_camera',frame=1)
g.visible_camera=False; g.keyframe_insert('visible_camera',frame=F(16.85))
street(seed=7,own_tint=(0.55,0.5,0.45)); neighborhood(seed=9,avoid=()); city_far(seed=5,yr=(60,420))
MO=moon((0,0,0))
# moon time-lapse: arcs across the sky 15.0-16.2 ("two hours later"), then stays
for f in range(f0,f1+1):
    t=(f-1)/30; k=min(1,max(0,(t-15.0)/1.2)); k=k*k*(3-2*k)
    a=math.radians(-35+70*k)
    MO.location=(300*math.sin(a),-250+0*k,120+60*math.cos(a)); MO.keyframe_insert('location',frame=f)
# ---- TV feed
nt=R['screen_mat'].node_tree
t=nt.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(ROOT+'/work/feeds/tvB/0001.png')
t.image.source='SEQUENCE'; t.image_user.frame_duration=1000; t.image_user.frame_start=1; t.image_user.use_auto_refresh=True
nt.links.new(t.outputs[0],nt.nodes['SCREEN'].inputs[0]); nt.nodes['SCREEN'].inputs[1].default_value=1.6
lum=json.load(open(ROOT+'/work/feeds/tvB/lum.json'))
glow=R['glow']; glow.data.size=0.7
for f in range(max(1,f0-2),f1+3):
    glow.data.energy=45+380*lum[min(f,len(lum))-1]; glow.data.keyframe_insert('energy',frame=f)
R['lamp_light'].data.energy=220
lf=light('AREA',(1.4,-0.6,1.3),60,(1.0,0.65,0.35),0.8,name='lamp_fill'); aim_at(lf,(-0.2,-1.0,1.0))
R['rim'].data.energy=70
# ---- the couple (seated mocap) ; motion runs over the whole 15-31.5 s window
S0=F(15.0)
seats=[]
for v,x,off in (('husband',-0.40,0.1),('wife',0.40,0.35)):
    seq=mocap.Sequence(); seq.add('get_up_from_chair',start=off,end=off+1.3,speed=0.08)
    r,a,ms,res,_=actor(v,(x,-1.0),180,seq,start_frame=S0)
    seats.append((a,res))
sofa_m,seat_top=seat_chars(R['sofa'],seats)
(hus,rh),(wif,rw)=seats
N=len(rh.M); i_=lambda t: F(t)-S0
Ph=mocap.target_fk(rh.T,rh.M,rh.hips)
for s in ('Left','Right'):
    base=thigh_point(Ph,rh.T,s,up=0.115,out=0.035)
    set_wrists(hus,rh,{s:base})
Ph=mocap.target_fk(rh.T,rh.M,rh.hips)
Pw=mocap.target_fk(rw.T,rw.M,rw.hips)
# wife: left hand grabs the husband's right forearm at "man again" (18.42) and keeps holding;
# right hand to her mouth when the jaws drop (28.7)
fa=Ph[:,rh.T.map['RightForeArm']]*0.45+Ph[:,rh.T.map['RightHand']]*0.55+np.array([0,0,0.075])
baseL=thigh_point(Pw,rw.T,'Left',up=0.115,out=0.035); baseR=thigh_point(Pw,rw.T,'Right',up=0.115,out=0.035)
trL=blend_track(N,[(i_(18.30),N,10,fa)],baseL)
mouth=Pw[:,rw.T.map['Head']]+np.array([0,0.13,-0.08])+np.array([0.03,0,0])
trR=blend_track(N,[(i_(28.62),N,8,mouth)],baseR)
set_wrists(wif,rw,{'Left':trL,'Right':trR})
for a,res in seats:
    rep=mocap.check(a,res,obstacles=sofa_m,every=20,verbose=False)
    print('CHECK',a['variant'],{k:(str(v)[:160]) for k,v in rep.items()})
# ---- camera
scr=bpy.data.objects[R['tv']['screen']]; slo,shi_=bounds([scr]); SC=Vector(((slo[0]+shi_[0])/2,slo[1],(slo[2]+shi_[2])/2))
faces=Vector((0.0,-0.95,1.12))
K=[(15.00,(-30,-60,6),(-60,-300,140),20,'lin'),                 # looking up: the moon races across the sky
   (15.70,(-20,-48,14),(-10,-60,40),22,'inout'),
   (16.20,(-4,-22,9),(0,-2.3,1.6),24,'out'),                     # swoop down to the other house
   (16.75,(0,-4.0,1.6),(0,0,1.35),24,'inout'),
   (16.95,(0,-2.2,1.5),(0,1.6,1.05),22,'lin'),                   # through the open window
   (17.55,(-0.65,-1.75,1.55),tuple(SC),24,'out'),                # over the husband's shoulder to the TV
   (18.35,(-0.35,-0.2,1.35),tuple(SC),30,'inout'),               # push toward the TV: he appears
   (18.60,(0.6,0.75,1.0),tuple(faces),28,'out'),                 # whip round to the couple
   (19.45,(0.15,1.05,1.05),tuple(faces),32,'lin')]               # pull back: she grabs his arm
K2=[(26.00,(1.6,-0.3,1.15),tuple(faces),30,'lin'),               # cut back: couple frozen (side tracking)
    (26.55,(1.3,0.25,1.15),tuple(faces),30,'lin')]
K3=[(28.60,(0.2,1.2,1.0),tuple(faces),30,'lin'),                 # jaws drop: push in on the faces
    (29.70,(0.1,0.55,1.1),tuple(faces),38,'out'),
    (30.00,(-0.9,-2.0,1.45),tuple(SC),30,'out'),                 # whip to the TV behind them: the white dot
    (31.40,(-0.55,-1.4,1.35),tuple(SC),34,'lin')]
for KK in (K,K2,K3):
    a0,a1=F(KK[0][0]),F(KK[-1][0])
    lo,hi=max(f0,a0),min(f1,a1)
    if lo<=hi: cam_path(cam,KK,lo,hi)
optimize()
sc.frame_start=f0; sc.frame_end=f1
sc.render.filepath=out
def segs():
    for KK in (K,K2,K3):
        for f in range(max(f0,F(KK[0][0])),min(f1,F(KK[-1][0]))+1): yield f
frames=LIST or list(segs())
for f in frames:
    sc.frame_set(f); sc.render.filepath=out+f'{f:04d}.png'; bpy.ops.render.render(write_still=True)
