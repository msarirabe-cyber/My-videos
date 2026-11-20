"""I (FBI study the tape, VCR) and K (corkboard, shrug, photo push-in). usage like shot_roomB"""
import bpy,sys,math,json
sys.path.insert(0,'/home/user/My-videos/hijack_work/scripts')
from sets import *; from couch import *
a_=sys.argv[sys.argv.index('--')+1:]
LIST=None
if a_[0]=='list':
    LIST=[int(x) for x in a_[1].split(',')]; a_=[str(min(LIST)),str(max(LIST))]+a_[2:]
f0,f1,pct,spp=int(a_[0]),int(a_[1]),int(a_[2]),int(a_[3])
out=a_[4] if len(a_)>4 else ROOT+'/work/render/O/'
F=lambda t:int(round(t*30))+1
cam=new_scene(res=(720,1280),samples=spp,pct=pct)
sc=bpy.context.scene
sc.world.node_tree.nodes['Background'].inputs[0].default_value=(0.5,0.55,0.6,1); sc.world.node_tree.nodes['Background'].inputs[1].default_value=0.4
R=fbi_office()
top=R['desk_top']
slot=R['vcr_slot']; slo,shi=bounds([slot]); SL=Vector(((slo[0]+shi[0])/2,slo[1],(slo[2]+shi[2])/2))
# ---------------- I: 31.3-32.95 agent 1 studies the tape, slides it into the VCR; agent 2 watches
SI=F(31.2)
s1=mocap.Sequence(); s1.add('look_at_device',start=1.0,end=3.0)
r1,a1,m1,res1,_=actor('fbi1',(SL.x-0.05,SL.y-0.62),180,s1,start_frame=SI)
s2=mocap.Sequence(); s2.add('idle_standing',start=6.0,end=8.0)
r2,a2,m2,res2,_=actor('fbi2',(SL.x-0.8,SL.y-0.5),150,s2,start_frame=SI)
N=len(res1.M); i_=lambda t:F(t)-SI
P=mocap.target_fk(res1.T,res1.M,res1.hips)
hold=P[:,res1.T.map['RightHand']].copy()
ins=np.tile(np.array([SL.x+0.02,SL.y-0.20,SL.z+0.02]),(N,1))       # wrist when the tape is half in
ins2=np.tile(np.array([SL.x+0.02,SL.y-0.13,SL.z+0.02]),(N,1))      # pushed home
tr=blend_track(N,[(i_(31.95),i_(32.45),8,ins),(i_(32.40),N,4,ins2)],hold)
set_wrists(a1,res1,{'Right':tr})
tape=vhs_tape('VHS')
# in the hand (keyed to the hand bone), then pushed into the slot
for f in range(SI,F(32.40)+1):
    sc.frame_set(f); wr=a1.matrix_world@bone(a1,'RightHand').head
    tape.location=wr+Vector((-0.02,0.09,0.03)); tape.rotation_euler=(0,0,0)
    tape.keyframe_insert('location',frame=f); tape.keyframe_insert('rotation_euler',frame=f)
sc.frame_set(F(32.40)); m0=tape.matrix_world.copy()
for k,f in enumerate(range(F(32.41),F(32.70))):
    w=min(1,(k+1)/8); w=w*w*(3-2*w)
    tgt=Matrix.Translation((SL.x,SL.y+0.03,SL.z))
    tape.location=m0.translation.lerp(Vector((SL.x,SL.y+0.04,SL.z)),w); tape.rotation_euler=(0,0,0)
    tape.keyframe_insert('location',frame=f); tape.keyframe_insert('rotation_euler',frame=f)
for o in (a1,a2):
    pass
rep=mocap.check(a1,res1,obstacles=ph_meshes(R['desk']),every=6,verbose=False); print('CHECK fbi1',{k:str(v)[:150] for k,v in rep.items()})
# ---------------- K: 34.6-38.4 corkboard: agent 1 pins the photo, agent 2 shrugs
SK=F(34.5)
cork=R['cork']
s3=mocap.Sequence(); s3.add('write_whiteboard',start=0.3,end=4.3)
r3,a3,m3,res3,_=actor('fbi1',(cork['centre'].x-0.15,cork['y']-0.58),180,s3,start_frame=SK,name='fbi1K')
s4=mocap.Sequence(); s4.add('idle_standing',start=8.0,end=9.4); s4.add('shrug',start=0.0,end=2.2,blend=0.4); s4.add('idle_standing',start=9.0,end=10.5,blend=0.5)
r4,a4,m4,res4,_=actor('fbi2',(cork['centre'].x+0.95,cork['y']-1.05),15,s4,start_frame=SK,name='fbi2K')
N3=len(res3.M); k_=lambda t:F(t)-SK
P3=mocap.target_fk(res3.T,res3.M,res3.hips)
press=np.tile(np.array([cork['centre'].x+0.02,cork['y']-0.06,cork['centre'].z-0.05]),(N3,1))
tr3=blend_track(N3,[(0,k_(35.6),0,press)],P3[:,res3.T.map['RightHand']])
set_wrists(a3,res3,{'Right':tr3})
# the printed still of the masked man (a frame from his broadcast), pinned at the centre
img=bpy.data.images.load(ROOT+'/work/feeds/mask_C_feed/0205.png')
pm=bpy.data.materials.new('photo'); pm.use_nodes=True; ntp=pm.node_tree; ti=ntp.nodes.new('ShaderNodeTexImage'); ti.image=img
ntp.links.new(ti.outputs[0],ntp.nodes['Principled BSDF'].inputs['Base Color']); ntp.nodes['Principled BSDF'].inputs['Roughness'].default_value=0.35
photo=plane('photo',(cork['centre'].x,cork['y']-0.004,cork['centre'].z),(0.30,0.225),pm,rot=(math.pi/2,0,0))
border=plane('photo_border',(cork['centre'].x,cork['y']-0.003,cork['centre'].z),(0.33,0.255),mat('pborder',(0.95,0.95,0.92),0.5),rot=(math.pi/2,0,0))
pin=cyl('photo_pin',(cork['centre'].x,cork['y']-0.012,cork['centre'].z+0.1),0.009,0.012,mat('pinr',(0.8,0.05,0.05),0.3),rot=(math.pi/2,0,0),verts=10)
for o in (photo,border,pin):
    o.hide_render=True; o.keyframe_insert('hide_render',frame=1)
    o.hide_render=False; o.keyframe_insert('hide_render',frame=SK)
for a,rr in ((a3,res3),(a4,res4),(a2,res2)):
    rep=mocap.check(a,rr,obstacles=[cork['board']],every=8,verbose=False); print('CHECK',a.name,{k:str(v)[:150] for k,v in rep.items()})
# characters only visible in their own scene
def vis(objs,fa,fb):
    for o in objs:
        o.hide_render=True; o.keyframe_insert('hide_render',frame=1)
        o.hide_render=False; o.keyframe_insert('hide_render',frame=fa)
        o.hide_render=True; o.keyframe_insert('hide_render',frame=fb)
vis(m1+m2+[tape],SI,F(33.2)); vis(m3+m4,SK,F(39))
for o in bpy.data.objects:
    if o.name.startswith('desk_lamp') or (o.parent and o.parent.name.startswith('desk_lamp')):
        o.hide_render=False; o.keyframe_insert('hide_render',frame=1); o.hide_render=True; o.keyframe_insert('hide_render',frame=SK)
# ---------------- camera
C=cork['centre']
KI=[(31.40,(SL.x+1.05,SL.y-1.15,1.55),(SL.x-0.15,SL.y-0.45,1.2),26,'lin'),            # agents + the tape in his hand
    (32.20,(SL.x+0.8,SL.y-0.8,1.32),(SL.x-0.02,SL.y-0.2,SL.z+0.05),30,'inout'),          # tracking along the desk to the VCR
    (32.95,(SL.x+0.6,SL.y-0.6,1.18),(SL.x,SL.y,SL.z),34,'inout')]
KK=[(34.60,(C.x-1.05,C.y-1.9,1.75),(C.x,C.y,C.z-0.1),28,'lin'),                        # over the shoulder: pinning
    (35.85,(C.x-0.55,C.y-1.45,1.65),(C.x+0.2,C.y,C.z-0.2),30,'inout'),
    (36.15,(C.x+0.1,C.y-2.4,1.5),(C.x+0.95,C.y-1.05,1.35),30,'out'),                    # whip to agent 2: shrug
    (36.85,(C.x+0.3,C.y-2.2,1.45),(C.x+0.95,C.y-1.05,1.3),32,'lin'),
    (37.20,(C.x+0.05,C.y-0.75,C.z+0.02),(C.x,C.y,C.z),40,'out'),                        # to the photo
    (38.55,(C.x+0.0,C.y-0.41,C.z+0.0),(C.x,C.y,C.z),45,'lin')]                         # slow push into the masked face
segs=[]
for KS in (KI,KK):
    lo,hi=max(f0,F(KS[0][0])),min(f1,F(KS[-1][0]))
    if lo<=hi: cam_path(cam,KS,lo,hi); segs+=list(range(lo,hi+1))
optimize()

import os as _os
if _os.environ.get('DBGCAM'):
    _v=[float(x) for x in _os.environ['DBGCAM'].split(',')]
    if cam.animation_data: cam.animation_data_clear()
    if cam.data.animation_data: cam.data.animation_data_clear()
    cam.location=_v[:3]; aim_at(cam,_v[3:6]); cam.data.lens=_v[6]
for f in (LIST or segs):
    sc.frame_set(f); sc.render.filepath=out+f'{f:04d}.png'; bpy.ops.render.render(write_still=True)
