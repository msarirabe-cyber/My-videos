# door_short v2: he faces the door, grips the push bar, pushes; door swings into a spike, glass shatters; shock face
import bpy,sys,os,math,random,numpy as np
from mathutils import Vector,Matrix,Euler,Quaternion
sys.path.insert(0,'/home/user/My-videos/mocap'); import mocap
random.seed(3); np.random.seed(3)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene; sc.render.fps=30
bpy.ops.import_scene.fbx(filepath='/home/user/My-videos/assets/characters/teen_boy/source/protagonist.fbx')
TX='/home/user/My-videos/assets/characters/teen_boy/textures'
fl={f.lower():f for f in os.listdir(TX)}
for im in list(bpy.data.images):
    n=os.path.basename(im.filepath.replace('\\','/')).lower()
    if n in fl: im.filepath=os.path.join(TX,fl[n]); im.reload()
    else:
        for m in bpy.data.materials:
            if m.use_nodes:
                for nd in list(m.node_tree.nodes):
                    if nd.type=='TEX_IMAGE' and nd.image==im: m.node_tree.nodes.remove(nd)
for m in bpy.data.materials:
    if not m.use_nodes: continue
    bs=[nd for nd in m.node_tree.nodes if nd.type=='BSDF_PRINCIPLED']
    if not bs: continue
    if m.name=='outfit_top' or any(nd.type=='TEX_IMAGE' and nd.image and 't-shirt' in nd.image.name.lower() for nd in m.node_tree.nodes):
        for l in list(bs[0].inputs['Base Color'].links): m.node_tree.links.remove(l)
        bs[0].inputs['Base Color'].default_value=(0.06,0.12,0.22,1)   # plain shirt: original print had a franchise logo
    if 'teeth' in m.name.lower():
        for l in list(bs[0].inputs['Base Color'].links): m.node_tree.links.remove(l)
        bs[0].inputs['Base Color'].default_value=(0.85,0.82,0.76,1)
arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
top=arm
while top.parent: top=top.parent
bpy.context.view_layer.update()
h0=(arm.matrix_world@arm.data.bones['mixamorig:HeadTop_End'].head_local).z
top.scale=top.scale*(1.72/h0); bpy.context.view_layer.update()
print('height',round((arm.matrix_world@arm.data.bones['mixamorig:HeadTop_End'].head_local).z,3))
# ---- mocap: calm stand -> arm pushes straight forward (CMU 'point' reach) -> startle (CMU 'surprised')
# legs/hips: stand still after the push; upper body: startle from 'surprised' (masked, UPDATES 2026-11-29)
seqB=mocap.Sequence().add('idle_still',0,0.8).add('buy_handover',2.15,3.6,blend=0.3).add('surprised',3.3,3.9,blend=0.2,hold=1.2)
rB=mocap.apply(arm,seqB,at=(0,0),heading=0); actB=arm.animation_data.action
nB=rB.frames[1]
seq=mocap.Sequence().add('idle_still',0,0.8).add('buy_handover',2.15,3.6,blend=0.3).add('idle_still',2.0,2.0+(nB/30.0),blend=0.2)
r=mocap.apply(arm,seq,at=(0,0),heading=0)
mocap.fix_floor(arm,r)
actA=arm.animation_data.action
UPPER=('Spine','Neck','Head','Shoulder','Arm','ForeArm','Hand')
startB=int(round((0.8+1.45-0.3)*30))-6   # where the third clip starts blending
for fc in actB.fcurves:
    dp=fc.data_path
    if 'pose.bones' not in dp: continue
    bn=dp.split('"')[1].split(':')[-1]
    if not bn.startswith(('Spine','Neck','Head','LeftShoulder','RightShoulder','RightArm','RightForeArm','RightHand')) or 'location' in dp: continue
    fa=actA.fcurves.find(dp,index=fc.array_index)
    if fa is None: continue
    n=min(len(fa.keyframe_points),len(fc.keyframe_points))
    for i in range(startB,n):
        w=min(1.0,(i-startB)/6.0); fa.keyframe_points[i].co[1]=fa.keyframe_points[i].co[1]*(1-w)+fc.keyframe_points[i].co[1]*w
    fa.update()
# keep quaternion signs consistent after blending
groups={}
for fc in actA.fcurves:
    if fc.data_path.endswith('rotation_quaternion'): groups.setdefault(fc.data_path,[]).append(fc)
for dp,fcs in groups.items():
    if len(fcs)!=4: continue
    fcs=sorted(fcs,key=lambda f:f.array_index); n=len(fcs[0].keyframe_points)
    for i in range(n):
        q=np.array([f.keyframe_points[i].co[1] for f in fcs]); q/=np.linalg.norm(q)+1e-9
        for f,v in zip(fcs,q): f.keyframe_points[i].co[1]=v
    for f in fcs: f.update()
bpy.data.actions.remove(actB)
# smooth mocap curves (no jitter, no pop into the hold): Gaussian sigma 2 frames, normalise quaternions
def smooth_action(act,sig=2.0):
    k=np.exp(-0.5*(np.arange(-6,7)/sig)**2); k/=k.sum()
    groups={}
    for fc in act.fcurves: groups.setdefault(fc.data_path,[]).append(fc)
    for dp,fcs in groups.items():
        fcs=sorted(fcs,key=lambda f:f.array_index)
        V=np.array([[kp.co[1] for kp in fc.keyframe_points] for fc in fcs])
        if V.shape[1]<14: continue
        Vp=np.pad(V,((0,0),(6,6)),mode='edge'); S=np.array([np.convolve(row,k,'valid') for row in Vp])
        if dp.endswith('rotation_quaternion') and len(fcs)==4: S/=np.linalg.norm(S,axis=0,keepdims=True)
        for fc,row in zip(fcs,S):
            for kp,v in zip(fc.keyframe_points,row): kp.co[1]=v
        for fc in fcs: fc.update()
print('actions',r.action.name,arm.animation_data.action.name,len(arm.animation_data.action.fcurves),len(arm.animation_data.action.fcurves[0].keyframe_points))
smooth_action(arm.animation_data.action)
r.action=arm.animation_data.action
F1=r.frames[1]; sc.frame_start=1; sc.frame_end=F1
# upright: remove sideways lean (owner rule) - zero local Z rotation of spine/neck/head
for pb in arm.pose.bones:
    if any(k in pb.name for k in ('Spine','Neck','Head')) and 'Top' not in pb.name:
        fcs=[fc for fc in r.action.fcurves if fc.data_path==f'pose.bones["{pb.name}"].rotation_quaternion']
        if len(fcs)==4:
            for kp in range(len(fcs[0].keyframe_points)):
                q=Quaternion([fcs[c].keyframe_points[kp].co[1] for c in range(4)])
                e=q.to_euler('XYZ'); e.z=0; q2=e.to_quaternion()
                for c in range(4): fcs[c].keyframe_points[kp].co[1]=q2[c]
MW=arm.matrix_world
def bw(name,tail=False):
    pb=arm.pose.bones['mixamorig:'+name]; return MW@(pb.tail if tail else pb.head)
# hand trajectory from the evaluated pose
G=[];N=[];AX=[]
for f in range(1,F1+1):
    sc.frame_set(f)
    w=bw('RightHand'); m1=bw('RightHandMiddle1'); i1=bw('RightHandIndex1'); p1=bw('RightHandPinky1')
    n=(i1-w).cross(p1-w); n.normalize()
    c=w.lerp(m1,0.75)
    G.append(np.array(c)); N.append(np.array(n)); AX.append(np.array((p1-i1).normalized()))
G=np.array(G); N=np.array(N)
fwd=-G[:,1]
win=(np.arange(len(G))<60)&(np.arange(len(G))>18)
f_peak=int(np.argmax(np.where(win,fwd,-9)))
f_c=int(np.where(win&(fwd>=fwd[f_peak]-0.22)&(np.arange(len(G))<=f_peak))[0][0])
print('contact',f_c+1,'peak',f_peak+1,'fwd',round(fwd[f_c],3),round(fwd[f_peak],3),'n',np.round(N[f_c],2),'ax',np.round(AX[f_c],2))
RB=0.017
sc.frame_set(f_c+1)
gc=G[f_c]; nc=N[f_c]
barc=gc+nc*(0.022+RB)
ax=AX[f_c].copy(); ax[1]=0; ax/=np.linalg.norm(ax)
horiz=abs(ax[2])<0.6
STAND=0.065; TH=0.03
door_front=barc[1]-STAND
DW=0.95; DH=2.15
S=-1
hinge=np.array([barc[0]+0.75, door_front-TH])
Rb=abs(barc[0]-hinge[0])
angs=np.zeros(len(G))
for f in range(len(G)):
    if f>=f_c and f<=f_peak:
        push=max(0.0,G[f_c,1]-G[f,1])
        angs[f]=max(angs[f-1],math.asin(min(0.9,push/Rb)))
    elif f>f_peak: angs[f]=angs[f-1]
A_HIT=math.radians(70)
f=f_peak+1; a=angs[f_peak]; v=(A_HIT-a)/13
while a<A_HIT and f<len(G): a=min(A_HIT,a+v); angs[f]=a; f+=1
f_hit=f-1
for g in range(f,len(G)):
    t=g-f_hit; angs[g]=A_HIT-math.radians(3)*math.sin(min(t,10)/10*math.pi)*math.exp(-t/8)
HIT=f_hit+1; REL=f_peak+1
F1=min(F1,HIT+34); sc.frame_end=F1
print('hit',HIT,'release',REL)
open('/home/user/My-videos/door_short/timing.txt','w').write(f'contact {f_c+1}\nrelease {REL}\nhit {HIT}\nend {F1}\n')
exec(open('/home/user/My-videos/door_short/scripts/mats_part.py').read())
bronze=mat('bronze_alu',(0.12,0.1,0.08),0.3,1.0)
def glass_mat(name):
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear()
    o=nt.nodes.new('ShaderNodeOutputMaterial'); mx=nt.nodes.new('ShaderNodeMixShader')
    tr=nt.nodes.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value=(0.45,0.72,0.66,1)
    gl=nt.nodes.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value=0.04; gl.inputs['Color'].default_value=(0.9,1,0.97,1)
    lw=nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value=0.45
    mp=nt.nodes.new('ShaderNodeMapRange'); mp.inputs['To Min'].default_value=0.3; mp.inputs['To Max'].default_value=0.85
    nt.links.new(lw.outputs['Facing'],mp.inputs['Value']); nt.links.new(mp.outputs['Result'],mx.inputs['Fac'])
    nt.links.new(tr.outputs[0],mx.inputs[1]); nt.links.new(gl.outputs[0],mx.inputs[2]); nt.links.new(mx.outputs[0],o.inputs['Surface'])
    m.blend_method='BLEND'
    return m
glass=glass_mat('glass'); gl2=glass_mat('glass_shard')
# ---------------- set: storefront in front of him (door plane y = hinge_y)
bpy.ops.mesh.primitive_plane_add(size=40,location=(0,0,0)); fl_=bpy.context.object; fl_.data.materials.append(conc)
WY=hinge[1]; x0=hinge[0]-DW-0.05; x1=hinge[0]+0.05
br=brick_mat()
def wall(name,xa,xb,za,zb):
    o=box(name,(xb-xa,0.25,zb-za),((xa+xb)/2,WY-0.1,(za+zb)/2),br,bw=0.01)
    # brick mapping uses generated Y/Z; walls here run along X -> rotate mapping
    return o
br2=brick_mat(); nt=br2.node_tree
sp_=[n for n in nt.nodes if n.type=='SEPXYZ'][0]; cb=[n for n in nt.nodes if n.type=='COMBXYZ'][0]
for l in list(cb.inputs['X'].links): nt.links.remove(l)
nt.links.new(sp_.outputs['X'],cb.inputs['X'])
def wallb(name,xa,xb,za,zb):
    return box(name,(xb-xa,0.25,zb-za),((xa+xb)/2,WY-0.1,(za+zb)/2),br2,bw=0.01)
wallb('header',x0-4.2,x1+4.2,DH+0.1,3.2)
for nm,xa,xb in (('side_l',x0-1.0,x0),('side_r',x1,x1+1.0)):
    box(nm+'_glass',(xb-xa,0.012,DH),((xa+xb)/2,WY-0.05,DH/2+0.05),glass,bw=0.001)
    box(nm+'_kick',(xb-xa,0.1,0.12),((xa+xb)/2,WY-0.05,0.06),bronze)
    box(nm+'_mull',(0.06,0.14,DH+0.1),((xa if xa<x0 else xb)+(0.03 if xa<x0 else -0.03),WY-0.05,(DH+0.1)/2),bronze)
for nm,xa,xb in (('win_l',x0-4.2,x0-1.0),('win_r',x1+1.0,x1+4.2)):
    wallb(nm+'_low',xa,xb,0,0.55); wallb(nm+'_top',xa,xb,2.25,3.2)
    box(nm+'_glass',(xb-xa,0.012,1.7),((xa+xb)/2,WY-0.1,1.4),glass,bw=0.001)
    box(nm+'_mull',(0.06,0.1,1.7),(xa+0.03,WY-0.1,1.4),bronze)
box('frame_l',(0.06,0.14,DH+0.1),(x0+0.03,WY-0.05,(DH+0.1)/2),bronze)
box('frame_r',(0.06,0.14,DH+0.1),(x1-0.03,WY-0.05,(DH+0.1)/2),bronze)
box('frame_t',(x1-x0,0.14,0.08),((x0+x1)/2,WY-0.05,DH+0.06),bronze)
box('inside_floor',(x1-x0+6,6,0.02),((x0+x1)/2,WY-3.2,0.01),conc)
box('inside_back',(x1-x0+6,0.2,3.2),((x0+x1)/2,WY-5,1.6),mat('shopwall',(0.75,0.72,0.66),0.7))
# door on a pivot at the hinge
pv=bpy.data.objects.new('door_pivot',None); sc.collection.objects.link(pv); pv.location=(hinge[0],hinge[1],0)
def dpart(name,size,cx,cz,m,cy=0.0,bw_=0.005):
    return box(name,size,(hinge[0]+S*cx,hinge[1]+cy,cz),m,pv,bw_)
st=0.09
dpart('stile_h',(st,2*TH,DH),st/2+0.01,DH/2+0.01,bronze); dpart('stile_f',(st,2*TH,DH),DW-st/2,DH/2+0.01,bronze)
dpart('rail_b',(DW-0.01,2*TH,0.24),DW/2+0.005,0.13,bronze); dpart('rail_t',(DW-0.01,2*TH,0.1),DW/2+0.005,DH-0.04,bronze)
GX0,GX1=st+0.01,DW-st; GZ0,GZ1=0.25,DH-0.09
pane=dpart('glass_pane',(GX1-GX0,0.01,GZ1-GZ0),(GX0+GX1)/2,(GZ0+GZ1)/2,glass,bw_=0.001)
frost=mat('frosted_band',(0.88,0.92,0.92),0.6)
bands=[dpart('frost_band_'+str(i),(GX1-GX0-0.02,0.012,0.11),(GX0+GX1)/2,zz,frost,bw_=0.001) for i,zz in enumerate((1.0,1.62))]
# push bar (horizontal or vertical to suit the hand), on two standoffs
bl=0.62
if horiz:
    bpy.ops.mesh.primitive_cylinder_add(radius=RB,depth=bl,vertices=32,location=(barc[0],barc[1],barc[2]),rotation=(0,math.pi/2,0))
    ends=[Vector((barc[0]-bl/2+0.05,barc[1],barc[2])),Vector((barc[0]+bl/2-0.05,barc[1],barc[2]))]
else:
    bpy.ops.mesh.primitive_cylinder_add(radius=RB,depth=bl,vertices=32,location=(barc[0],barc[1],barc[2]))
    ends=[Vector((barc[0],barc[1],barc[2]-bl/2+0.05)),Vector((barc[0],barc[1],barc[2]+bl/2-0.05))]
bar=bpy.context.object; bar.name='push_bar'; bar.data.materials.append(steel); bevel(bar,0.004)
for p in bar.data.polygons: p.use_smooth=True
bar.parent=pv; bar.matrix_parent_inverse=pv.matrix_world.inverted()
for e in ends:
    bpy.ops.mesh.primitive_cylinder_add(radius=0.011,depth=STAND,vertices=16,location=(e.x,e.y-STAND/2,e.z),rotation=(math.pi/2,0,0))
    o_=bpy.context.object; o_.data.materials.append(steel); o_.parent=pv; o_.matrix_parent_inverse=pv.matrix_world.inverted()
print('bar horiz',horiz,'barc',np.round(barc,3))
pv.rotation_mode='XYZ'
for f in range(len(angs)):
    pv.rotation_euler=(0,0,-S*angs[f]); pv.keyframe_insert('rotation_euler',frame=f+1)
for fc in pv.animation_data.action.fcurves:
    for k in fc.keyframe_points: k.interpolation='LINEAR'
# spike: steel post inside, spike pointing at the glass where the door arrives
# measured from the real door: pane centre line at the hit, travel direction of the glass
def pane_pt(f,lx):
    sc.frame_set(f); return pane.matrix_world@Vector((lx,0,0))
pw=GX1-GX0
cand=[]
for lx in np.linspace(-pw/2,pw/2,21):
    p=pane_pt(HIT,lx); cand.append((abs((Vector((p.x,p.y))-Vector((hinge[0],hinge[1]))).length-0.55),lx))
lx=min(cand)[1]
p1=pane_pt(HIT,lx); p0=pane_pt(HIT-1,lx)
mv=(p1-p0); mv.z=0; mv.normalize()
ax_n=(pane.matrix_world.to_3x3()@Vector((0,1,0))); ax_n.z=0; ax_n.normalize()
if ax_n.dot(mv)<0: ax_n=-ax_n       # ax_n: the way the glass is travelling
nrm=np.array([-ax_n.x,-ax_n.y])     # spike points back against the travel
hit_pt=np.array([p1.x,p1.y])
print('hit_pt',np.round(hit_pt,3),'spike dir',np.round(nrm,2))
sp_len=0.34; SPZ=1.08
base=hit_pt-nrm*(0.005+0.004+sp_len)      # spike sits behind the door (inside), tip touching glass back at hit
pc=base-nrm*0.07
blackm=mat('black_paint',(0.02,0.02,0.02),0.35)
bpy.ops.mesh.primitive_cylinder_add(radius=0.06,depth=1.1,location=(pc[0],pc[1],0.55),vertices=32)
post=bpy.context.object; post.name='spike_post'; post.data.materials.append(blackm); bevel(post,0.01); [setattr(p,'use_smooth',True) for p in post.data.polygons]
bpy.ops.mesh.primitive_cylinder_add(radius=0.09,depth=0.05,location=(pc[0],pc[1],0.025),vertices=32); bpy.context.object.data.materials.append(steel)
bpy.ops.mesh.primitive_cone_add(radius1=0.05,radius2=0.0,depth=sp_len,vertices=48)
sp=bpy.context.object; sp.name='spike'; sp.data.materials.append(steel); [setattr(p,'use_smooth',True) for p in sp.data.polygons]
d=Vector((nrm[0],nrm[1],0)); sp.rotation_mode='QUATERNION'; sp.rotation_quaternion=d.to_track_quat('Z','Y')
tc_=base+nrm*(sp_len/2); sp.location=(tc_[0],tc_[1],SPZ)
bpy.ops.mesh.primitive_cylinder_add(radius=0.065,depth=0.14,location=(base[0]-nrm[0]*0.07,base[1]-nrm[1]*0.07,SPZ),vertices=32)
col=bpy.context.object; col.rotation_mode='QUATERNION'; col.rotation_quaternion=d.to_track_quat('Z','Y'); col.data.materials.append(blackm); bevel(col,0.006)
bpy.ops.mesh.primitive_cylinder_add(radius=0.065,depth=0.04,location=(pc[0],pc[1],1.12),vertices=32); bpy.context.object.data.materials.append(blackm)
# ---------------- IK: lock the wrist to the bar while pushing (body stays mocap)
sc.frame_set(f_c+1)
hb=arm.pose.bones['mixamorig:RightHand']
Mh=MW@hb.matrix
gt=bpy.data.objects.new('grip_target',None); sc.collection.objects.link(gt)
gt.matrix_world=Mh; gt.parent=pv; gt.matrix_parent_inverse=pv.matrix_world.inverted()
ik=arm.pose.bones['mixamorig:RightForeArm'].constraints.new('IK'); ik.target=gt; ik.chain_count=2; ik.use_tail=True
cr=hb.constraints.new('COPY_ROTATION'); cr.target=gt
FC0=f_c+1; REL=f_peak+1
for con in (ik,cr):
    for f in range(1,F1+1):
        if f<FC0-10: v=0
        elif f<FC0: x=(f-(FC0-10))/10; v=x*x*(3-2*x)
        elif f<=REL: v=1
        elif f<REL+10: x=(f-REL)/10; v=1-x*x*(3-2*x)
        else: v=0
        con.influence=v; con.keyframe_insert('influence',frame=f)
# ---------------- finger grip: curl each joint until it touches the bar (<=2 mm), thumb from the other side
FING=['Index','Middle','Ring','Pinky','Thumb']
def seg_line_dist(p,q,c,axv):
    # min distance from segment pq to infinite line (c,axv)
    best=9
    for t in np.linspace(0,1,6):
        x=p.lerp(q,t); v=x-c; best=min(best,(v-axv*v.dot(axv)).length)
    return best
def bar_line(f):
    sc.frame_set(f); M=bar.matrix_world
    c=M.translation.copy(); axv=(M.to_3x3()@Vector((0,0,1))).normalized(); return c,axv
FR=0.0125  # finger half-thickness incl. skin mesh
grip={}
sc.frame_set(f_c+1)
c,axv=bar_line(f_c+1)
def chain_min(fn,k):
    m=9
    for kk in range(k,4):
        pb=arm.pose.bones[f'mixamorig:RightHand{fn}{kk}']
        m=min(m,seg_line_dist(MW@pb.head,MW@pb.tail,c,axv))
    return m
for fn in FING:
    for k in (1,2,3):
        pb=arm.pose.bones[f'mixamorig:RightHand{fn}{k}']
        base_q=pb.rotation_quaternion.copy()
        best=None
        for sgn in (1,-1):
            pb.rotation_quaternion=base_q@Quaternion((1,0,0),math.radians(20*sgn)); bpy.context.view_layer.update()
            dd=seg_line_dist(MW@pb.tail,MW@pb.tail,c,axv)
            if best is None or dd<best[0]: best=(dd,sgn)
        sgn=best[1]; lim=95 if fn!='Thumb' else 55; ang=0
        need=RB+FR
        # if already inside at 0, open the joint (small negative) until clear
        pb.rotation_quaternion=base_q; bpy.context.view_layer.update()
        if chain_min(fn,k)<need:
            for a in range(0,-31,-3):
                pb.rotation_quaternion=base_q@Quaternion((1,0,0),math.radians(a*sgn)); bpy.context.view_layer.update()
                ang=a
                if chain_min(fn,k)>=need: break
        else:
            for a in range(0,lim+1,2):
                pb.rotation_quaternion=base_q@Quaternion((1,0,0),math.radians(a*sgn)); bpy.context.view_layer.update()
                if chain_min(fn,k)<need: break
                ang=a
        pb.rotation_quaternion=base_q@Quaternion((1,0,0),math.radians(ang*sgn)); bpy.context.view_layer.update()
        grip[pb.name]=(sgn,ang)
print('grip',{k.split(':')[1]:v for k,v in grip.items()})
# key the grip as a delta on top of mocap from contact-6 .. release+4, easing in/out
def key_grip(w,f):
    sc.frame_set(f)
    for bn,(sgn,ang) in grip.items():
        pb=arm.pose.bones[bn]
        fcs=[fc for fc in r.action.fcurves if fc.data_path==f'pose.bones["{bn}"].rotation_quaternion']
        q0=Quaternion([fc.evaluate(f) for fc in fcs]) if len(fcs)==4 else Quaternion()
        pb.rotation_quaternion=q0@Quaternion((1,0,0),math.radians(ang*sgn*w))
        pb.keyframe_insert('rotation_quaternion',frame=f)
for f in range(FC0-8,REL+7):
    if f<FC0: w=0.5-0.5*math.cos(math.pi*(f-(FC0-8))/8)
    elif f<=REL: w=1
    else: w=0.5+0.5*math.cos(math.pi*(f-REL)/6)
    key_grip(w,f)
# relaxed free (left) hand all clip: gentle curl, pinky most (CLAUDE 10.3), replacing the mocap claw
sc.frame_set(1)
w_=bw('LeftHand'); i1_=bw('LeftHandIndex1'); p1_=bw('LeftHandPinky1'); nL=-(i1_-w_).cross(p1_-w_); nL.normalize()
relax={'Index':(12,18,8),'Middle':(16,22,10),'Ring':(20,26,12),'Pinky':(26,30,14),'Thumb':(6,8,4)}
lsg={}
for fn,angs3 in relax.items():
    for k_ in (1,2,3):
        pb=arm.pose.bones[f'mixamorig:LeftHand{fn}{k_}']; q0=pb.rotation_quaternion.copy()
        t0=(MW@pb.tail)
        pb.rotation_quaternion=Quaternion()@Quaternion((1,0,0),math.radians(10)); bpy.context.view_layer.update()
        t1=(MW@pb.tail); pb.rotation_quaternion=q0; bpy.context.view_layer.update()
        lsg[pb.name]=(1 if (t1-t0).dot(nL)>=0 else -1, angs3[k_-1])
for f in range(1,F1+1):
    for bn,(sg,ang) in lsg.items():
        pb=arm.pose.bones[bn]; pb.rotation_quaternion=Quaternion((1,0,0),math.radians(sg*ang)); pb.keyframe_insert('rotation_quaternion',frame=f)
# hand-on-bar check every hold frame (grip centre to bar axis)
gaps=[]
for f in range(FC0,REL+1):
    sc.frame_set(f); c,axv=bar_line(f)
    gaps.append((bw('RightHand')-gt.matrix_world.translation).length)
print('grip gap mm max',round(max(gaps)*1000,1),'mean',round(np.mean(gaps)*1000,1))
open('/home/user/My-videos/door_short/grip_check.txt','w').write(f'frames {FC0}-{REL}: grip centre to bar axis max {max(gaps)*1000:.1f} mm, mean {np.mean(gaps)*1000:.1f} mm\n')
# ---------------- shards: Voronoi cells around random seeds (denser at the impact), learned from
# "The CORRECT Way to Fracture Objects in Blender" (5 Minutes Blender): random seeds, not a grid.
for ob_ in [pane]+bands:
    ob_.hide_render=False; ob_.keyframe_insert('hide_render',frame=HIT-1); ob_.hide_render=True; ob_.keyframe_insert('hide_render',frame=HIT)
sc.frame_set(HIT); bpy.context.view_layer.update()
PM=pane.matrix_world.copy(); PR=PM.to_3x3().normalized()
PW,PH=GX1-GX0,GZ1-GZ0
impw=Vector((hit_pt[0],hit_pt[1],SPZ)); impl=PM.inverted()@impw
ix,iz=impl.x,impl.z
seeds=np.concatenate([np.column_stack([np.random.uniform(-PW/2,PW/2,70),np.random.uniform(-PH/2,PH/2,70)]),
    np.column_stack([np.random.normal(ix,0.12,60),np.random.normal(iz,0.16,60)])])
seeds=seeds[(abs(seeds[:,0])<PW/2)&(abs(seeds[:,1])<PH/2)]
def clip(poly,p,nv,c):   # keep where (x-p).nv <= c
    out=[]
    for i in range(len(poly)):
        A=poly[i]; B=poly[(i+1)%len(poly)]
        da=np.dot(A,nv)-c; db=np.dot(B,nv)-c
        if da<=0: out.append(A)
        if da*db<0: out.append(A+(B-A)*(da/(da-db)))
    return out
cells=[]
for i,sd in enumerate(seeds):
    poly=[np.array(v) for v in ((-PW/2,-PH/2),(PW/2,-PH/2),(PW/2,PH/2),(-PW/2,PH/2))]
    for j,o in enumerate(seeds):
        if i==j: continue
        nv=o-sd; mid=(o+sd)/2
        poly=clip(poly,None,nv,np.dot(mid,nv))
        if len(poly)<3: break
    if len(poly)>=3: cells.append(poly)
g=9.81/900.0
WALLY=WY-0.2
def floor_z(p): return 0.024 if p.y<WALLY else 0.004
nrmv=Vector((nrm[0],nrm[1],0))
for k,poly in enumerate(cells):
    P=np.array(poly); cen=P.mean(0); P=cen+(P-cen)*0.965     # thin gaps = visible cracks
    n=len(P)
    vs=[(x-cen[0],yo,z-cen[1]) for yo in (-0.0045,0.0045) for x,z in P]
    faces=[tuple(range(n))[::-1],tuple(range(n,2*n))]+[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]
    me=bpy.data.meshes.new(f'sh{k}'); me.from_pydata(vs,[],faces); me.update()
    o=bpy.data.objects.new(f'shard{k}',me); sc.collection.objects.link(o)
    zc=cen[1]+(GZ0+GZ1)/2
    o.data.materials.append(frost if any(abs(zc-zz)<0.055 for zz in (1.0,1.62)) else gl2)
    pos=PM@Vector((cen[0],0,cen[1]))
    d=math.hypot(cen[0]-ix,cen[1]-iz)
    rad=PR@Vector((cen[0]-ix,0,cen[1]-iz)); rad=rad.normalized() if rad.length>1e-6 else Vector((0,0,1))
    near=math.exp(-d/0.25)
    vel=(-nrmv*random.uniform(0.5,1.2)+nrmv*2.0*near+rad*(0.6+1.8*near)+Vector((0,0,random.uniform(-0.6,0.2))))/30
    delay=int(min(1,d*2))
    w=Vector(np.random.uniform(-1,1,3))*(0.08+0.25*near)
    o.hide_render=True; o.keyframe_insert('hide_render',frame=HIT-1); o.hide_render=False; o.keyframe_insert('hide_render',frame=HIT)
    o.rotation_mode='XYZ'; ang=Vector((0,0,0)); state=0; yaw=random.uniform(0,6.28)
    for f in range(HIT,F1+1):
        if f>=HIT+delay and state<2:
            vel.z-=g; pos=pos+vel; ang=ang+w
            fz=floor_z(pos)
            if pos.z<=fz:
                pos.z=fz
                if state==0: vel=Vector((vel.x*0.4,vel.y*0.4,-vel.z*0.22)); w=w*0.3; state=1
                else: state=2
        o.location=pos
        if state==0: m=PR@Euler(ang).to_matrix()
        else: m=Euler((0,0,yaw)).to_matrix()@Euler((math.pi/2,0,0)).to_matrix()
        o.rotation_euler=m.to_euler(); o.keyframe_insert('location',frame=f); o.keyframe_insert('rotation_euler',frame=f)
print('shards',len(cells))
# ---------------- face (ARKit blendshapes)
faces=[o for o in bpy.data.objects if o.type=='MESH' and o.data.shape_keys]
REACT=HIT+4
def setk(name,f,v):
    for o in faces:
        kb=o.data.shape_keys.key_blocks.get(name)
        if kb: kb.value=v; kb.keyframe_insert('value',frame=f)
shock={'browInnerUp':0.9,'browOuterUpLeft':0.85,'browOuterUpRight':0.85,'eyeWideLeft':0.7,'eyeWideRight':0.7,'jawOpen':0.5,'mouthFunnel':0.3,'mouthFrownLeft':0.2,'mouthFrownRight':0.2,'eyeLookOutLeft':0.3,'eyeLookInRight':0.3}
for n,v in shock.items():
    setk(n,1,0); setk(n,REACT,0); setk(n,REACT+5,v); setk(n,F1,v*0.92)
for n in ('eyeBlinkLeft','eyeBlinkRight'):
    setk(n,1,0)
    for bf in (18,HIT-2):
        setk(n,bf,0); setk(n,bf+2,1); setk(n,bf+4,0)
    setk(n,REACT,0)
# head looks at the broken door after the hit: damped track on the head bone, eased in, partial influence
look=bpy.data.objects.new('look_target',None); sc.collection.objects.link(look); look.location=(hit_pt[0],hit_pt[1],0.75)
hd=arm.pose.bones['mixamorig:Head']
sc.frame_set(1)
fw=None
for axn,vec in (('TRACK_Z',Vector((0,0,1))),('TRACK_NEGATIVE_Z',Vector((0,0,-1))),('TRACK_Y',Vector((0,1,0)))):
    d=(MW.to_3x3()@hd.matrix.to_3x3()@vec).normalized()
    if d.y<-0.5: fw=axn; break
print('head forward axis',fw)
dt=hd.constraints.new('DAMPED_TRACK'); dt.target=look; dt.track_axis=fw or 'TRACK_Z'
for f in range(1,F1+1):
    if f<REACT+2: v=0
    elif f<REACT+10: x=(f-(REACT+2))/8; v=0.65*x*x*(3-2*x)
    else: v=0.65
    dt.influence=v; dt.keyframe_insert('influence',frame=f)
# ---------------- light/world: bright daylight, sun front-left, rim behind
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True
bg=w.node_tree.nodes['Background']; sky=w.node_tree.nodes.new('ShaderNodeTexSky'); sky.sky_type='NISHITA'; sky.sun_elevation=math.radians(50); sky.sun_rotation=math.radians(150)
w.node_tree.links.new(sky.outputs['Color'],bg.inputs['Color']); bg.inputs['Strength'].default_value=0.15
sun=bpy.data.lights.new('sun','SUN'); sun.energy=3.0; sun.angle=math.radians(2); so=bpy.data.objects.new('sun',sun); sc.collection.objects.link(so)
so.rotation_mode='QUATERNION'; so.rotation_quaternion=Vector((-0.55,0.55,-0.75)).to_track_quat('-Z','Y')
rim=bpy.data.lights.new('rim','AREA'); rim.energy=300; rim.size=1.5; ro=bpy.data.objects.new('rim',rim); sc.collection.objects.link(ro)
ro.location=(0.3,1.8,2.3); ro.rotation_mode='QUATERNION'; ro.rotation_quaternion=(Vector((0,0,1.5))-ro.location).to_track_quat('-Z','Y')
# ---------------- camera (one continuous move)
cam=bpy.data.cameras.new('cam'); co=bpy.data.objects.new('cam',cam); sc.collection.objects.link(co); sc.camera=co
tg=bpy.data.objects.new('tgt',None); sc.collection.objects.link(tg)
tcn=co.constraints.new('TRACK_TO'); tcn.target=tg; tcn.track_axis='TRACK_NEGATIVE_Z'; tcn.up_axis='UP_Y'
def face(f):
    sc.frame_set(f); return tuple(bw('Head')+Vector((0,0,0.07)))
FC=FC0
bc=tuple(barc)
mid_ds=((hinge[0]+hit_pt[0])/2,(hinge[1]+hit_pt[1])/2,1.05)
# camera inside the shop, looking out through the glass door (door, hand, spike, shatter, face all face us)
keys=[
 (1,(0.75,-2.6,1.5),(0.05,0.0,1.4),30),
 (FC,(0.85,-2.05,1.42),(barc[0]-0.1,barc[1],1.38),34),
 (HIT-10,(hit_pt[0]+0.75,hit_pt[1]-1.55,2.45),(hit_pt[0]-0.2,hit_pt[1]+0.1,0.95),24),
 (HIT+8,(hit_pt[0]+0.9,hit_pt[1]-1.45,2.3),(hit_pt[0]-0.25,hit_pt[1]+0.15,0.8),24),
 (F1-10,(0.7,-2.0,2.3),(0.3,-0.5,1.05),26),
 (F1,(0.3,-1.95,2.15),(0.2,-0.4,1.2),28)]
for f,p,t,lens in keys:
    co.location=p; co.keyframe_insert('location',frame=f); tg.location=t; tg.keyframe_insert('location',frame=f)
    cam.lens=lens; cam.keyframe_insert('lens',frame=f)
sc.render.engine='CYCLES'; sc.cycles.samples=12; sc.cycles.use_denoising=True; sc.cycles.device='CPU'
sc.render.resolution_x=540; sc.render.resolution_y=960; sc.render.use_motion_blur=False
sc.cycles.max_bounces=8; sc.cycles.transmission_bounces=8; sc.cycles.caustics_reflective=False; sc.cycles.caustics_refractive=False
sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'
bpy.ops.wm.save_as_mainfile(filepath='/home/user/My-videos/door_short/door.blend')
if os.environ.get('SCAN'):
    obst=[o for o in bpy.data.objects if o.type=='MESH' and (o.name.startswith(('side_','win_','frame_','header','stile','rail','glass_pane','push_bar','spike','inside_back')) )]
    rep=mocap.check(arm,r,obstacles=obst,every=1)
    import json; json.dump({k:(v if isinstance(v,(int,float,str,list,dict)) else str(v)) for k,v in (rep.items() if isinstance(rep,dict) else [('rep',str(rep))])},open('/home/user/My-videos/door_short/scan_mocap.json','w'),indent=1,default=str)
print('frames',F1); os._exit(0)
