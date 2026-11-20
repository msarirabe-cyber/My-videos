"""Scenes A-D in the first living room (dad + son), global frames. usage: -- f0 f1 pct samples"""
import bpy,sys,math,json
sys.path.insert(0,'/home/user/My-videos/hijack_work/scripts')
from sets import *; from couch import *
a_=sys.argv[sys.argv.index('--')+1:]
LIST=None
if a_[0]=='list':
    LIST=[int(x) for x in a_[1].split(',')]; a_=[str(min(LIST)),str(max(LIST))]+a_[2:]
f0,f1,pct,spp=int(a_[0]),int(a_[1]),int(a_[2]),int(a_[3])
out=a_[4] if len(a_)>4 else ROOT+'/work/render/A/'
F=lambda t:int(round(t*30))+1
cam=new_scene(res=(720,1280),samples=spp,pct=pct)
world_hdri(PH+'/qwantani_night_puresky.hdr',0.35,tint=(0.6,0.7,1.0))
sc=bpy.context.scene
R=living_room('A')
bpy.data.objects.remove(bpy.data.objects['win_fr_m'])      # camera flies through the window: no middle bar
g=R['glass']; g.visible_camera=True; g.keyframe_insert('visible_camera',frame=1)
g.visible_camera=False; g.keyframe_insert('visible_camera',frame=F(0.70))
street(); neighborhood(avoid=()); beacons=tower((16,95,0),88); city_far(yr=(60,420))
# ---- TV feed (pre-composited per global frame)
nt=R['screen_mat'].node_tree
t=nt.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(ROOT+'/work/feeds/tvA/0001.png')
t.image.source='SEQUENCE'; t.image_user.frame_duration=600; t.image_user.frame_start=1; t.image_user.frame_offset=0; t.image_user.use_auto_refresh=True
nt.links.new(t.outputs[0],nt.nodes['SCREEN'].inputs[0]); nt.nodes['SCREEN'].inputs[1].default_value=1.6
lum=json.load(open(ROOT+'/work/feeds/tvA/lum.json'))
glow=R['glow']
for f in range(max(1,f0-2),f1+3):
    l=lum[min(f,len(lum))-1]
    glow.data.energy=6+90*l; glow.data.keyframe_insert('energy',frame=f)
# beacons blink (red, 1 s period)
for i,m in enumerate(beacons):
    e=[n for n in m.node_tree.nodes if n.type=='EMISSION'][0]
    for f in range(f0,f1+1):
        e.inputs[1].default_value=60 if ((f+i*7)//15)%2==0 else 4; e.inputs[1].keyframe_insert('default_value',frame=f)
# ---- dad & son on the couch (mocap: seated start of get_up_from_chair, slowed)
seats=[]
for v,x,off in (('dad',-0.42,0.0),('son',0.45,0.25)):
    seq=mocap.Sequence(); seq.add('get_up_from_chair',start=off,end=off+1.3,speed=0.09)
    r,a,ms,res,_=actor(v,(x,-1.0),180,seq)
    seats.append((a,res))
sofa_m,seat_top=seat_chars(R['sofa'],seats)
(dad,rd),(son,rs)=seats
N=len(rd.M)
# dad: hands on thighs; at "horrible" (10.38) hands up to the chest in shock; lowered slowly 12.3-14.2
P=mocap.target_fk(rd.T,rd.M,rd.hips)
chest=lambda s: P[:,rd.T.map['Spine2']]+np.array([0,0.24,-0.02])+ (P[:,rd.T.map['LeftUpLeg']]-P[:,rd.T.map['RightUpLeg']])*(0.6 if s=='Left' else -0.6)
for s in ('Left','Right'):
    base=thigh_point(P,rd.T,s,up=0.115,out=0.035)
    tr=blend_track(N,[(F(10.3)-1,F(14.95)-1,18,chest(s))],base)   # hands up in shock; lowered slowly 14.35-14.95
    # slower release: re-blend the end over 1.2 s
    set_wrists(dad,rd,{s:tr})
# son: popcorn bowl on the lap, both hands on its rim; covers his ears at "horrible"
P=mocap.target_fk(rs.T,rs.M,rs.hips)
lat=(P[:,rs.T.map['LeftUpLeg']]-P[:,rs.T.map['RightUpLeg']]); lat/=np.linalg.norm(lat,axis=1)[:,None]
lap=(thigh_point(P,rs.T,'Left',0.5,0.0,0)+thigh_point(P,rs.T,'Right',0.5,0.0,0))/2+np.array([0,0,0.075])
bowl=popcorn_bowl('bowl'); blo,bhi=bounds(ph_meshes(bowl))
for f in range(N):
    bowl.location=lap[f]-np.array([0,0,0.0]); bowl.keyframe_insert('location',frame=f+1)
rim=bhi[2]-blo[2]
hd=P[:,rs.T.map['Head']]+np.array([0,0,0.06])
fwd=np.array([0,1.0,0])
for s,sg in (('Left',1),('Right',-1)):
    grip=lap+lat*sg*0.165+np.array([0,0,rim+0.03])-fwd*0.02
    ear=hd+lat*sg*0.115-np.array([0,0,0.085])+fwd*0.01
    tr=blend_track(N,[(F(10.36)-1,F(13.3)-1,9,ear)],grip)
    set_wrists(son,rs,{s:tr})
for a,res in seats:
    rep=mocap.check(a,res,obstacles=sofa_m,every=15,verbose=False)
    print('CHECK',a['variant'],{k:(str(v)[:200]) for k,v in rep.items()})
# ---- wall clock: second hand ticks fast in D (and normally before)
clk=R['clock']; sh=clock_hand(clk,'second'); mh=clock_hand(clk,'minute')
sh.rotation_mode='XYZ'
for f in range(f0,f1+1):
    t=(f-1)/30
    ticks=int(t) if t<12.26 else int(12.26)+int((t-12.26)*12)
    sh.rotation_euler=(0,math.radians(ticks*6),0); sh.keyframe_insert('rotation_euler',frame=f)
    for fc in (sh.animation_data.action.fcurves if sh.animation_data else []): pass
# ---- camera (CLAUDE.md 13): one flying camera
scr=bpy.data.objects[R['tv']['screen']]; slo,shi_=bounds([scr]); SC=Vector(((slo[0]+shi_[0])/2,slo[1],(slo[2]+shi_[2])/2))
dh=rd.hips[0]; sh_=rs.hips[0]
faces=Vector(((dh[0]+sh_[0])/2,dh[1]+0.05,1.12))
K=[(0.00,(2.4,-10.5,2.3),(0,-2.3,1.7),24,'lin'),                # right outside their house, already moving fast
   (0.55,(0.1,-4.0,1.62),(0,0,1.35),24,'inout'),
   (0.80,(0,-2.2,1.55),(0,1.6,1.1),22,'lin'),                    # through the open window
   (1.40,(0.15,-0.85,1.65),tuple(SC),22,'inout'),                # over their heads, TV ahead
   (1.75,(0.75,0.75,1.45),tuple(SC),24,'inout'),               # sliding round toward the TV side
   (2.05,(1.25,0.45,1.3),tuple(faces),26,'out'),               # whip round: their faces in the TV glow
   (2.50,(1.45,0.35,1.25),tuple(faces),26,'lin'),
   (3.30,(0.05,SC.y-0.55,SC.z+0.02),tuple(SC),30,'out'),     # fast push-in to the screen
   (3.45,(0.3,SC.y-0.75,SC.z),(0.2,-0.5,1.1),28,'out'),       # whip round to the faces
   (4.30,(0.0,0.45,1.15),tuple(faces),35,'out'),              # pull back from the frozen faces
   (5.05,(-0.75,0.35,1.2),(-0.2,-1.0,1.0),30,'inout'),        # slide across the faces
   (5.40,(-0.25,SC.y-1.0,SC.z+0.05),tuple(SC),40,'out'),     # whip to the TV as he fades in
   (6.40,(0.0,SC.y-0.36,SC.z),tuple(SC),42,'out'),           # push in on the grin
   (6.60,(0.0,SC.y-0.28,SC.z),tuple(SC),42,'lin'),
   (9.85,(0.0,SC.y-0.30,SC.z),tuple(SC),42,'lin'),              # out of the TV ...
   (10.60,(0.95,0.75,1.2),tuple(faces),26,'out'),               # fast pull-back: son covers his ears, dad recoils
   (11.95,(0.6,0.45,1.18),tuple(faces),30,'inout'),
   (12.30,(2.0,0.62,1.85),(2.6,0.6,1.85),50,'out'),             # whip to the wall clock: macro
   (12.60,(2.04,0.62,1.85),(2.6,0.6,1.85),51,'lin'),
   (13.25,(2.10,0.61,1.85),(2.6,0.6,1.85),54,'lin'),
   (13.55,(2.13,0.61,1.85),(2.6,0.6,1.85),55,'lin'),
   (14.05,(-1.75,-1.95,1.5),(0.2,0.7,0.85),26,'out'),           # tracking: TV back to sports
   (14.45,(1.25,0.15,1.3),(-0.42,-1.0,1.0),30,'out'),           # whip to the dad: he slowly lowers his hands
   (15.00,(1.05,0.0,1.27),(-0.42,-1.0,1.0),34,'lin')]
cam_path(cam,K,f0,f1)
optimize()
for f in (LIST or []):
    sc.frame_set(f); print("CAMDBG",f,[round(v,2) for v in cam.location],(cam.matrix_world.to_3x3()@Vector((0,0,-1))).to_tuple(2), faces, SC)
sc.frame_start=f0; sc.frame_end=f1
sc.render.filepath=out
sc.render.image_settings.file_format='PNG'
if LIST:
    for f in LIST:
        sc.frame_set(f); sc.render.filepath=out+f"{f:04d}.png"; (bpy.ops.render.render(write_still=True) if spp>0 else None)
else:
    bpy.ops.render.render(animation=True)
