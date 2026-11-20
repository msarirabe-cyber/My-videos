"""the masked man's broadcast. mode feed = 4:3 TV picture, frames in global timeline numbering.
usage: mask_scene.py -- part mode f0 f1 [res%]"""
import bpy,sys,math,json
sys.path.insert(0,'/home/user/My-videos/hijack_work/scripts')
from sets import *
args=sys.argv[sys.argv.index('--')+1:]
part,mode,f0,f1=args[0],args[1],int(args[2]),int(args[3])
F=lambda t: int(round(t*30))+1
res=(480,360) if mode=='feed' else (720,1280)
cam=new_scene(res=res,samples=10 if mode=='feed' else 8)
piv,sheet,floor=corrugated_set()
seq=mocap.Sequence()
if part=='C':
    start=F(4.0)
    seq.add('idle_standing',start=3.0,end=14.0)
elif part=='FG':
    start=F(19.4)
    seq.add('idle_still',start=2.0,end=4.4)                 # 19.4-21.8 standing, creeping push-in
    seq.add('laugh',start=0.6,end=2.2,blend=0.3)            # 21.8 laughing, head back
    seq.add('walk_casual',start=0.6,end=1.3,blend=0.3)      # 22.7 leans/steps close to the camera
    seq.add('argue',start=2.0,end=3.4,blend=0.3)            # mumbling gestures
    seq.add('point',start=4.0,end=6.6,blend=0.4)            # 23.8 humming, conducting
    seq.add('place_object',start=1.6,end=5.4,blend=0.4)     # 26.5 turns around, bends forward
r,arm,ms,resm,lenses=actor('masked',(0,0),0,seq,start_frame=start)
from couch import ground_feet
print('GROUNDED',ground_feet(arm,resm))
rep=mocap.check(arm,resm,obstacles=[floor],every=5,verbose=False)
print('CHECK',json.dumps({k:(v if not isinstance(v,dict) else {kk:str(vv)[:80] for kk,vv in v.items()}) for k,v in rep.items()})[:600])
head=lambda: arm.matrix_world@bone(arm,'Head').head+Vector((0,0,0.09))
if part=='FG':
    # --- the flyswatter: an arm and hand from off-screen (a Mr Man copy; only the right arm is kept)
    from couch import blend_track, set_wrists
    i0=F(27.80)-start
    Pm=mocap.target_fk(resm.T,resm.M,resm.hips)
    hp=resm.hips[i0].copy()
    i1=F(28.1)-start
    fwd=Pm[i1,resm.T.map['Head']]-Pm[i1,resm.T.map['Hips']]; fwd[2]=0; fwd/=np.linalg.norm(fwd)   # bent over: the head is in front
    back=-fwd; side=np.cross([0,0,1.0],back)
    hp=resm.hips[i1].copy()
    B=hp+back*0.13+np.array([0,0,-0.06])                      # backside (trousers)
    root_at=B+back*0.82
    hd_=math.degrees(math.atan2(-(B-root_at)[0],(B-root_at)[1]))+180   # face the masked man (0 = -Y)
    hd_=math.degrees(math.atan2((B-root_at)[0],-(B-root_at)[1]))
    sq=mocap.Sequence(); sq.add('idle_standing',start=6.0,end=9.5)
    rs_,as_,ms_,ress,_=actor('swatter',(root_at[0],root_at[1]),hd_,sq,start_frame=F(26.4),name='swatter_guy')
    Ns=len(ress.M); j_=lambda t:F(t)-F(26.4)
    Ps=mocap.target_fk(ress.T,ress.M,ress.hips)
    sh=Ps[:,ress.T.map['RightArm']]
    u=(B-sh); u/=np.linalg.norm(u,axis=1)[:,None]
    contact=B-u*0.40                                          # wrist when the swatter head touches
    up=np.array([0,0,1.0])
    pulled=contact-u*0.12+up*0.30                             # wound up
    rest=Ps[:,ress.T.map['RightHand']]
    track=rest.copy()
    w=np.zeros(Ns)
    def seg(a,b,val):
        for k in range(max(0,a),min(Ns,b)): track[k]=val[k]
    # raise the arm 27.30-27.65, then three smacks
    base_up=pulled
    tt=np.arange(Ns)/30+26.4-1/30
    for k in range(Ns):
        t=tt[k]
        if t<27.25: wgt=0
        elif t<27.65: x=(t-27.25)/0.4; wgt=x*x*(3-2*x)
        elif t<28.75: wgt=1
        elif t<29.2: x=(t-28.75)/0.45; wgt=1-x*x*(3-2*x)
        else: wgt=0
        hit=0.0
        for tc in (27.78,28.06,28.36):
            d=t-tc
            if -0.13<d<0.0: x=(d+0.13)/0.13; hit=max(hit,x*x)          # accelerate into the hit
            elif 0.0<=d<0.07: hit=max(hit,1.0)                          # contact (2 frames)
            elif 0.07<=d<0.2: x=(d-0.07)/0.13; hit=max(hit,1-x*(2-x))   # bounce back out
        aim=base_up[k]*(1-hit)+contact[k]*hit
        track[k]=rest[k]*(1-wgt)+aim*wgt
    set_wrists(as_,ress,{'Right':track})
    sw=flyswatter()
    # handle in the fist, along the hand bone, head pointing out past the fingers
    for f in range(F(27.1),F(29.4)):
        sc0.frame_set(f) if False else bpy.context.scene.frame_set(f)
        wr=as_.matrix_world@bone(as_,'RightHand').head; el=as_.matrix_world@bone(as_,'RightForeArm').head
        dv=(Vector(B)-wr).normalized()             # swatter points at his backside
        sw.matrix_world=Matrix.Translation(wr+dv*0.07)@dv.to_track_quat('Z','Y').to_matrix().to_4x4()
        sw.keyframe_insert('location',frame=f); sw.keyframe_insert('rotation_euler',frame=f)
    # keep only the right arm of the swatter person (the rest is off-screen anyway)
    keep=('RightArm','RightForeArm','RightHand')
    for o in ms_:
        vg={g.index:g.name for g in o.vertex_groups}
        import bmesh
        bm=bmesh.new(); bm.from_mesh(o.data); dl=bm.verts.layers.deform.verify()
        kill=[]
        for v in bm.verts:
            ws=v[dl]
            if not ws: kill.append(v); continue
            gi=max(ws.items(),key=lambda x:x[1])[0]
            nm=mocap.canonical(vg.get(gi,''))
            if not (nm in keep or 'RightHand' in vg.get(gi,'')): kill.append(v)
        bmesh.ops.delete(bm,geom=kill,context='VERTS'); bm.to_mesh(o.data); bm.free()
    for o in list(ms_)+[sw]+list(sw.children):
        o.hide_render=True; o.keyframe_insert('hide_render',frame=1)
        o.hide_render=False; o.keyframe_insert('hide_render',frame=F(27.2))
        o.hide_render=True; o.keyframe_insert('hide_render',frame=F(29.3))
hb=bone(arm,'Head')
_rest=(arm.matrix_world@hb.bone.matrix_local).to_3x3()
_ax=max(range(3),key=lambda i: abs(_rest.col[i].normalized().dot(Vector((0,-1,0)))))
_sg=1 if _rest.col[_ax].dot(Vector((0,-1,0)))>0 else -1
def face_dir():
    m=(arm.matrix_world@hb.matrix).to_3x3(); v=m.col[_ax].normalized()*_sg; v.z=0
    v=v.normalized()*0.6+Vector((0,-1,0))*0.4
    return v.normalized()
sc=bpy.context.scene
# metal sheet: slow turn, faster from "spinning"
piv.animation_data_create()
for f in range(f0,f1+1):
    t=(f-1)/30
    ang=0.25*t if t<8.78 else 0.25*8.78+0.9*(t-8.78)
    piv.rotation_euler.z=math.sin(ang)*0.6; piv.keyframe_insert('rotation_euler',frame=f)
def camkey(f,loc,tgt,lens,roll=0):
    cam.location=loc; aim_at(cam,tgt); cam.rotation_euler.rotate_axis('Z',math.radians(roll)) if False else None
    cam.data.lens=lens
    cam.keyframe_insert('location',frame=f); cam.keyframe_insert('rotation_euler',frame=f); cam.data.keyframe_insert('lens',frame=f)
import numpy as np
def sm(x): return x*x*(3-2*x)
if mode=='feed':
  for f in range(f0,f1+1):
    t=(f-1)/30
    sc.frame_set(f); hd=head()
    if part=='C':
        if t<7.5:
            k=sm(min(1,(t-4.0)/3.5)); d=1.25-0.2*k
            fd=face_dir(); camkey(f,tuple(hd+fd*d),(hd.x,hd.y,hd.z-0.05),70)
        else:
            k=sm(min(1,(t-7.5)/1.0)); d=2.6+0.4*(1-k)-0.15*min(1,(t-8.5)/6)
            camkey(f,(hd.x*0.3,-d,1.45),(hd.x*0.5,0,1.25),40)
    else:
        if t<21.9:
            d=2.4-0.5*sm(min(1,(t-19.4)/2.5)); camkey(f,(0.05,-d,1.5),(hd.x*0.5,0,1.35),45)
        elif t<23.7:
            camkey(f,(0.0,-1.9,1.5),(hd.x*0.6,hd.y*0.6,1.35),45)
        else:
            camkey(f,(0.1,-2.6,1.4),(hd.x*0.4,0,1.2),40)
  for fc in cam.animation_data.action.fcurves:
    for k in fc.keyframe_points: k.interpolation='LINEAR'
else:
    # inside-the-TV shots (vertical). Positions follow the head at key times.
    def H(t):
        sc.frame_set(F(t)); return head()
    if part=='C':
        # reflection of a glowing TV in the sunglasses
        refl=plane('tv_reflection',(0.0,-1.6,1.75),(0.5,0.38),emit_mat('refl',(0.6,0.75,1.0),6.0),rot=(math.pi/2,0,0))
        refl.visible_camera=False
        def lensc(h,fd):
            gl=[o for o in ms if 'glasses' in o.data.materials[0].name.lower()]
            pts=mocap._eval_points(gl,bpy.context.evaluated_depsgraph_get(),step=1)
            c=Vector(pts.mean(0)); return c
        h1=H(6.45); fd1=face_dir(); L1=lensc(0,0).copy(); h2=H(7.55); fd2=face_dir(); L2=lensc(0,0).copy(); h3=H(8.3); h4=H(9.0); h5=H(9.85)
        K=[(6.40,tuple(L1+fd1*0.85+Vector((0.04,0,0.02))),tuple(L1),85,'lin'),
           (7.55,tuple(L2+fd2*0.66+Vector((0.03,0,0.0))),tuple(L2),85,'out'),     # macro creep on the lenses
           (8.30,(h3.x*0.4+0.2,-2.2,1.45),(h3.x*0.6,0,1.15),35,'out'),                           # fast pull-back: swaying
           (9.05,(1.6,-1.6,1.7),(h4.x*0.5,0.4,1.3),26,'inout'),                                 # wrap round: the spinning wall
           (9.90,(2.1,-0.4,2.1),(0.0,0.8,1.3),24,'inout')]
    else:
        g=[H(t) for t in (19.5,21.9,22.7,23.7,25.1,26.1,26.6,27.5,28.7)]
        GB=Vector(B); bk=Vector(back); sd=Vector(side)
        GC1=GB+sd*2.2+bk*0.1+Vector((0,0,0.35)); GC2=GB+sd*2.0+bk*0.1+Vector((0,0,0.3))
        K=[(19.50,(0.1,-3.1,1.55),(g[0].x,0,1.3),40,'lin'),
           (21.90,(0.05,-2.0,1.5),(g[1].x,g[1].y,g[1].z-0.25),40,'inout'),                    # slow creeping push-in (90 s)
           (22.70,(0.3,-2.7,0.9),(g[2].x,g[2].y,g[2].z-0.1),32,'out'),                         # laughing: pull back + drop low
           (23.70,(-0.6,-1.9,1.45),(g[3].x,g[3].y,g[3].z-0.15),30,'inout'),                   # mumbling close to the lens: slide
           (25.10,(-1.9,-0.6,1.5),(g[4].x,g[4].y,1.2),30,'inout'),                            # humming/conducting: orbit
           (26.10,(-1.45,-0.45,1.55),(g[5].x,g[5].y,1.25),34,'lin'),                          # distorted voice: slow push
           (26.60,(-1.6,-2.2,1.35),(g[6].x,g[6].y,1.15),30,'out'),                             # turns round (wall behind him)
           (27.50,tuple(GC1),tuple(GB),34,'inout'),
           (28.70,tuple(GC2),tuple(GB),36,'inout'),
           (29.30,tuple(GC2+Vector((0,0,0.03))),tuple(GB),36,'lin')]
    cam_path(cam,K,f0,f1)
optimize()

import os as _os
if _os.environ.get('DBGCAM'):
    _v=[float(x) for x in _os.environ['DBGCAM'].split(',')]
    if cam.animation_data: cam.animation_data_clear()
    if cam.data.animation_data: cam.data.animation_data_clear()
    cam.location=_v[:3]; aim_at(cam,_v[3:6]); cam.data.lens=_v[6]
sc.frame_start=f0; sc.frame_end=f1
sc.render.filepath=ROOT+(f'/work/feeds/mask_{part}_{mode}/' if mode=='feed' else f'/work/render/M{part}/')
LIST=[int(x) for x in args[4].split(',')] if len(args)>4 else None
if LIST:
    for f in LIST:
        sc.frame_set(f); sc.render.filepath=ROOT+f'/work/test/M{part}_{f:04d}.png'; bpy.ops.render.render(write_still=True)
else:
    bpy.ops.render.render(animation=True)
