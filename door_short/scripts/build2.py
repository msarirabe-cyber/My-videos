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
# ---- mocap: calm stand -> arm pushes straight forward (CMU 'point' reach) -> startle (CMU 'surprised')
seq=mocap.Sequence().add('idle_still',0,0.6).add('buy_handover',1.6,3.6,blend=0.3).add('surprised',3.3,3.9,blend=0.2,hold=2.2)
r=mocap.apply(arm,seq,at=(0,0),heading=0)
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
win=(np.arange(len(G))<62)&(np.arange(len(G))>20)
f_peak=int(np.argmax(np.where(win,fwd,-9)))
f_c=int(np.where(win&(fwd>=fwd[f_peak]-0.22)&(np.arange(len(G))<=f_peak))[0][0])
print('contact',f_c+1,'peak',f_peak+1,'fwd',round(fwd[f_c],3),round(fwd[f_peak],3),'n',np.round(N[f_c],2),'ax',np.round(AX[f_c],2))
RB=0.017
sc.frame_set(f_c+1)
gc=G[f_c]; nc=N[f_c]
barc=gc+nc*(0.013+RB)
ax=AX[f_c].copy(); ax[1]=0; ax/=np.linalg.norm(ax)
horiz=abs(ax[2])<0.6
STAND=0.065; TH=0.03
door_front=barc[1]-STAND
DW=0.95; DH=2.15
hinge=np.array([barc[0]-0.75, door_front-TH])
Rb=barc[0]-hinge[0]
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
print('hit',HIT,'release',REL)
open('/home/user/My-videos/door_short/timing.txt','w').write(f'contact {f_c+1}\nrelease {REL}\nhit {HIT}\nend {F1}\n')
exec(open('/home/user/My-videos/door_short/scripts/mats_part.py').read())
bronze=mat('bronze_alu',(0.12,0.1,0.08),0.3,1.0)
glass=mat('glass',(0.32,0.58,0.52),0.02,0.0,1.0,1.52)
gl2=mat('glass_shard',(0.32,0.58,0.52),0.02,0.0,1.0,1.52)
# ---------------- set: storefront in front of him (door plane y = hinge_y)
bpy.ops.mesh.primitive_plane_add(size=40,location=(0,0,0)); fl_=bpy.context.object; fl_.data.materials.append(conc)
WY=hinge[1]; x0=hinge[0]-0.05; x1=hinge[0]+DW+0.05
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
wallb('pillar_l',x0-0.7,x0,0,3.2); wallb('pillar_r',x1,x1+0.7,0,3.2); wallb('header',x0-0.7,x1+0.7,DH+0.1,3.2)
for nm,xa,xb in (('win_l',x0-3.2,x0-0.7),('win_r',x1+0.7,x1+3.2)):
    wallb(nm+'_low',xa,xb,0,0.55); wallb(nm+'_top',xa,xb,2.5,3.2)
    box(nm+'_glass',(xb-xa,0.012,1.95),((xa+xb)/2,WY-0.1,1.525),glass,bw=0.001)
    box(nm+'_mull',(0.06,0.1,1.95),(xa+0.03,WY-0.1,1.525),bronze)
box('frame_l',(0.06,0.14,DH+0.1),(x0+0.03,WY-0.05,(DH+0.1)/2),bronze)
box('frame_r',(0.06,0.14,DH+0.1),(x1-0.03,WY-0.05,(DH+0.1)/2),bronze)
box('frame_t',(x1-x0,0.14,0.08),((x0+x1)/2,WY-0.05,DH+0.06),bronze)
box('inside_floor',(x1-x0+6,6,0.02),((x0+x1)/2,WY-3.2,0.01),conc)
box('inside_back',(x1-x0+6,0.2,3.2),((x0+x1)/2,WY-5,1.6),mat('shopwall',(0.75,0.72,0.66),0.7))
# door on a pivot at the hinge
pv=bpy.data.objects.new('door_pivot',None); sc.collection.objects.link(pv); pv.location=(hinge[0],hinge[1],0)
def dpart(name,size,cx,cz,m,cy=0.0,bw_=0.005):
    return box(name,size,(hinge[0]+cx,hinge[1]+cy,cz),m,pv,bw_)
st=0.09
dpart('stile_h',(st,2*TH,DH),st/2+0.01,DH/2+0.01,bronze); dpart('stile_f',(st,2*TH,DH),DW-st/2,DH/2+0.01,bronze)
dpart('rail_b',(DW-0.01,2*TH,0.24),DW/2+0.005,0.13,bronze); dpart('rail_t',(DW-0.01,2*TH,0.1),DW/2+0.005,DH-0.04,bronze)
GX0,GX1=st+0.01,DW-st; GZ0,GZ1=0.25,DH-0.09
pane=dpart('glass_pane',(GX1-GX0,0.01,GZ1-GZ0),(GX0+GX1)/2,(GZ0+GZ1)/2,glass,bw_=0.001)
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
# spike: steel post inside, spike pointing at the glass where the door arrives
u=np.array([math.cos(A_HIT),-math.sin(A_HIT)]); nrm=np.array([-math.sin(A_HIT),math.cos(A_HIT)])   # door width dir, door front normal at hit
hit_pt=hinge+u*0.55
sp_len=0.24; SPZ=1.05
base=hit_pt-nrm*(TH+0.004+sp_len)      # spike sits behind the door (inside), tip touching glass back at hit
pc=base-nrm*0.07
bpy.ops.mesh.primitive_cylinder_add(radius=0.07,depth=1.3,location=(pc[0],pc[1],0.65),vertices=32)
post=bpy.context.object; post.name='spike_post'; post.data.materials.append(steel); bevel(post,0.01); [setattr(p,'use_smooth',True) for p in post.data.polygons]
bpy.ops.mesh.primitive_cylinder_add(radius=0.09,depth=0.05,location=(pc[0],pc[1],0.025),vertices=32); bpy.context.object.data.materials.append(steel)
bpy.ops.mesh.primitive_cone_add(radius1=0.035,radius2=0.0,depth=sp_len,vertices=32)
sp=bpy.context.object; sp.name='spike'; sp.data.materials.append(steel); [setattr(p,'use_smooth',True) for p in sp.data.polygons]
d=Vector((nrm[0],nrm[1],0)); sp.rotation_mode='QUATERNION'; sp.rotation_quaternion=d.to_track_quat('Z','Y')
tc_=base+nrm*(sp_len/2); sp.location=(tc_[0],tc_[1],SPZ)
bpy.ops.mesh.primitive_cylinder_add(radius=0.05,depth=0.07,location=(base[0]-nrm[0]*0.035,base[1]-nrm[1]*0.035,SPZ),vertices=32)
col=bpy.context.object; col.rotation_mode='QUATERNION'; col.rotation_quaternion=d.to_track_quat('Z','Y'); col.data.materials.append(steel); bevel(col,0.006)
pv.rotation_mode='XYZ'
for f in range(len(angs)):
    pv.rotation_euler=(0,0,-angs[f]); pv.keyframe_insert('rotation_euler',frame=f+1)
for fc in pv.animation_data.action.fcurves:
    for k in fc.keyframe_points: k.interpolation='LINEAR'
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
    for f,v in ((1,0),(FC0-7,0),(FC0,1),(REL,1),(REL+6,0)):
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
FR=0.0085  # finger half-thickness
grip={}
sc.frame_set(f_c+1)
c,axv=bar_line(f_c+1)
for fn in FING:
    for k in (1,2,3):
        pb=arm.pose.bones[f'mixamorig:RightHand{fn}{k}']
        base_q=pb.rotation_quaternion.copy()
        # find curl axis sign: the one that moves the tip toward the bar
        best=None
        for sgn in (1,-1):
            pb.rotation_quaternion=base_q@Quaternion((1,0,0),math.radians(20*sgn)); bpy.context.view_layer.update()
            dd=seg_line_dist(MW@pb.head,MW@pb.tail,c,axv)
            if best is None or dd<best[0]: best=(dd,sgn)
        sgn=best[1]; lim=95 if fn!='Thumb' else 55; ang=0
        for a in range(0,lim+1,3):
            pb.rotation_quaternion=base_q@Quaternion((1,0,0),math.radians(a*sgn)); bpy.context.view_layer.update()
            dd=seg_line_dist(MW@pb.head,MW@pb.tail,c,axv)
            if dd<=RB+FR+0.002: ang=a; break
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
# hand-on-bar check every hold frame (grip centre to bar axis)
gaps=[]
for f in range(FC0,REL+1):
    sc.frame_set(f); c,axv=bar_line(f)
    gaps.append((bw('RightHand')-gt.matrix_world.translation).length)
print('grip gap mm max',round(max(gaps)*1000,1),'mean',round(np.mean(gaps)*1000,1))
open('/home/user/My-videos/door_short/grip_check.txt','w').write(f'frames {FC0}-{REL}: grip centre to bar axis max {max(gaps)*1000:.1f} mm, mean {np.mean(gaps)*1000:.1f} mm\n')
# ---------------- shards (pre-cut triangle grid of the pane, swapped in at the hit)
pane.hide_render=False; pane.keyframe_insert('hide_render',frame=HIT-1); pane.hide_render=True; pane.keyframe_insert('hide_render',frame=HIT)
nx,nz=9,18
gx=np.linspace(GX0,GX1,nx); gz=np.linspace(GZ0,GZ1,nz)
pts=np.array([[x,z] for z in gz for x in gx])
for i,(x,z) in enumerate(pts):
    if GX0<x<GX1 and GZ0<z<GZ1: pts[i]+=np.random.uniform(-0.3,0.3,2)*[(GX1-GX0)/nx,(GZ1-GZ0)/nz]
tris=[]
for j in range(nz-1):
    for i in range(nx-1):
        a=j*nx+i; b=a+1; c_=a+nx; e=c_+1
        tris+= [(a,b,e),(a,e,c_)] if random.random()<0.5 else [(a,b,c_),(b,e,c_)]
Rh=Matrix.Rotation(-A_HIT,3,'Z'); piv=Vector((hinge[0],hinge[1],0))
imp=np.array([0.55,SPZ]); g=9.81/900.0
inward=Rh@Vector((0,-1,0))   # away from him (into the shop)
for k,(a,b,c_) in enumerate(tris):
    P3=[pts[a],pts[b],pts[c_]]; cen=sum(P3)/3
    vs=[(p[0]-cen[0],yo,p[1]-cen[1]) for yo in (-0.004,0.004) for p in P3]
    me=bpy.data.meshes.new(f'sh{k}'); me.from_pydata(vs,[],[(0,1,2),(5,4,3),(0,3,4,1),(1,4,5,2),(2,5,3,0)]); me.update()
    o=bpy.data.objects.new(f'shard{k}',me); sc.collection.objects.link(o); o.data.materials.append(gl2)
    pos=piv+Rh@Vector((cen[0],0,cen[1]))
    dist=np.hypot(cen[0]-imp[0],cen[1]-imp[1])
    rad=Rh@Vector((cen[0]-imp[0],0,cen[1]-imp[1])); rad=rad.normalized() if rad.length>1e-6 else Vector((0,0,1))
    spd=0.05+0.25*math.exp(-dist/0.35)
    vel=(-inward*random.uniform(-0.3,0.6)+rad*0.6+Vector((0,0,0.3)))*spd/10+Vector(np.random.uniform(-0.002,0.002,3))
    delay=int(min(6,dist*6)); w=Vector(np.random.uniform(-0.25,0.25,3))*(1+2*math.exp(-dist/0.3))
    o.hide_render=True; o.keyframe_insert('hide_render',frame=HIT-1); o.hide_render=False; o.keyframe_insert('hide_render',frame=HIT)
    o.rotation_mode='XYZ'; ang=Vector((0,0,0)); landed=False
    for f in range(HIT,F1+1):
        if f>=HIT+delay and not landed:
            vel.z-=g; pos+=vel; ang+=w
            if pos.z<=0.005: pos.z=0.005; landed=True
        o.location=pos
        m=(Rh@Euler(ang).to_matrix()) if not landed else (Euler((0,0,ang.z)).to_matrix()@Euler((math.pi/2,0,0)).to_matrix())
        o.rotation_euler=m.to_euler(); o.keyframe_insert('location',frame=f); o.keyframe_insert('rotation_euler',frame=f)
# ---------------- face (ARKit blendshapes)
faces=[o for o in bpy.data.objects if o.type=='MESH' and o.data.shape_keys]
REACT=HIT+5
def setk(name,f,v):
    for o in faces:
        kb=o.data.shape_keys.key_blocks.get(name)
        if kb: kb.value=v; kb.keyframe_insert('value',frame=f)
shock={'browInnerUp':0.65,'browOuterUpLeft':0.55,'browOuterUpRight':0.55,'eyeWideLeft':0.45,'eyeWideRight':0.45,'jawOpen':0.3,'mouthFunnel':0.15,'mouthStretchLeft':0.15,'mouthStretchRight':0.15}
for n,v in shock.items():
    setk(n,1,0); setk(n,REACT,0); setk(n,REACT+6,v); setk(n,REACT+30,v*0.9); setk(n,F1,v*0.75)
for n in ('eyeBlinkLeft','eyeBlinkRight'):
    setk(n,1,0)
    for bf in (18,HIT-2):
        setk(n,bf,0); setk(n,bf+2,1); setk(n,bf+4,0)
    setk(n,REACT,0)
# look-at: eyes toward hand/door handled by head mocap; fine
for o in faces:
    if o.data.shape_keys.animation_data:
        for fc in o.data.shape_keys.animation_data.action.fcurves:
            for k in fc.keyframe_points: k.interpolation='BEZIER'
# ---------------- light/world: bright daylight, sun front-left, rim behind
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True
bg=w.node_tree.nodes['Background']; sky=w.node_tree.nodes.new('ShaderNodeTexSky'); sky.sky_type='NISHITA'; sky.sun_elevation=math.radians(50); sky.sun_rotation=math.radians(150)
w.node_tree.links.new(sky.outputs['Color'],bg.inputs['Color']); bg.inputs['Strength'].default_value=0.15
sun=bpy.data.lights.new('sun','SUN'); sun.energy=3.0; sun.angle=math.radians(2); so=bpy.data.objects.new('sun',sun); sc.collection.objects.link(so)
so.rotation_mode='QUATERNION'; so.rotation_quaternion=Vector((-0.55,0.55,-0.75)).to_track_quat('-Z','Y')
rim=bpy.data.lights.new('rim','AREA'); rim.energy=300; rim.size=1.5; ro=bpy.data.objects.new('rim',rim); sc.collection.objects.link(ro)
ro.location=(-0.4,2.0,2.4); ro.rotation_mode='QUATERNION'; ro.rotation_quaternion=(Vector((0,0,1.5))-ro.location).to_track_quat('-Z','Y')
# ---------------- camera (one continuous move)
cam=bpy.data.cameras.new('cam'); co=bpy.data.objects.new('cam',cam); sc.collection.objects.link(co); sc.camera=co
tg=bpy.data.objects.new('tgt',None); sc.collection.objects.link(tg)
tcn=co.constraints.new('TRACK_TO'); tcn.target=tg; tcn.track_axis='TRACK_NEGATIVE_Z'; tcn.up_axis='UP_Y'
def face(f):
    sc.frame_set(f); return tuple(bw('Head')+Vector((0,0,0.07)))
FC=FC0
bc=tuple(barc)
keys=[
 (1,(-0.4,1.25,1.55),(barc[0],barc[1],barc[2]),30),
 (FC,(0.45,0.85,1.45),(barc[0],barc[1],barc[2]),32),
 (HIT-10,(0.7,0.6,1.95),(-0.5,-0.9,1.0),24),
 (HIT+4,(0.6,0.5,1.9),(hit_pt[0],hit_pt[1],1.0),26),
 (REACT+25,(1.0,-0.05,1.6),face(REACT+25),30),
 (F1,(0.85,-0.12,1.62),face(F1),35)]
for f,p,t,lens in keys:
    co.location=p; co.keyframe_insert('location',frame=f); tg.location=t; tg.keyframe_insert('location',frame=f)
    cam.lens=lens; cam.keyframe_insert('lens',frame=f)
sc.render.engine='CYCLES'; sc.cycles.samples=12; sc.cycles.use_denoising=True; sc.cycles.device='CPU'
sc.render.resolution_x=540; sc.render.resolution_y=960; sc.render.use_motion_blur=False
sc.cycles.max_bounces=8; sc.cycles.transmission_bounces=8; sc.cycles.caustics_reflective=False; sc.cycles.caustics_refractive=False
sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'
bpy.ops.wm.save_as_mainfile(filepath='/home/user/My-videos/door_short/door.blend')
print('frames',F1); os._exit(0)
