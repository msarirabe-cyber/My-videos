import bpy,sys,math,random,numpy as np
from mathutils import Vector,Matrix,Euler
sys.path.insert(0,'/home/user/My-videos/mocap'); import mocap
random.seed(3); np.random.seed(3)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene; sc.render.fps=30
bpy.ops.import_scene.fbx(filepath='/home/user/My-videos/assets/characters/teen_boy/source/protagonist.fbx')
import os
TX='/home/user/My-videos/assets/characters/teen_boy/textures'
fl={f.lower():f for f in os.listdir(TX)}
for im in bpy.data.images:
    n=os.path.basename(im.filepath.replace('\\','/')).lower()
    if n in fl: im.filepath=os.path.join(TX,fl[n]); im.reload()
    else:
        for m in bpy.data.materials:
            if m.use_nodes:
                for nd in list(m.node_tree.nodes):
                    if nd.type=='TEX_IMAGE' and nd.image==im: m.node_tree.nodes.remove(nd)
for m in bpy.data.materials:
    if m.use_nodes and any(nd.type=='TEX_IMAGE' and nd.image and 't-shirt' in nd.image.name.lower() for nd in m.node_tree.nodes):
        b_=[nd for nd in m.node_tree.nodes if nd.type=='BSDF_PRINCIPLED'][0]
        for l in list(b_.inputs['Base Color'].links): m.node_tree.links.remove(l)
        b_.inputs['Base Color'].default_value=(0.06,0.12,0.22,1)
        print('SHIRT recolored',m.name)
    if m.use_nodes and 'teeth' in m.name.lower():
        b_=[nd for nd in m.node_tree.nodes if nd.type=='BSDF_PRINCIPLED'][0]
        for l in list(b_.inputs['Base Color'].links): m.node_tree.links.remove(l)
        b_.inputs['Base Color'].default_value=(0.85,0.82,0.76,1); print('TEETH',m.name)
arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
seq=mocap.Sequence().add('idle_still',0,0.6).add('pass_object',1.3,3.3,blend=0.3).add('surprised',4.25,5.3,blend=0.2,hold=1.6)
r=mocap.apply(arm,seq,at=(0,0),heading=0)
# upright: kill sideways lean on spine/neck/head (owner rule)
act=r.action
F0,F1=r.frames; sc.frame_start=1; sc.frame_end=F1
P=mocap.target_fk(r.T,r.M,r.hips); L=r.T.map['LeftHand']
lh=P[:,L]
# contact window: hand moving +X while high
_m=lh[:,0]*(lh[:,2]>1.05); f_peak=int(np.where(_m>=0.99*_m.max())[0][0])
for ff in range(0,80,4): print("LH",ff,np.round(lh[ff],2))
xs=lh[:f_peak+1,0]
x0=lh[f_peak,0]-0.18
f_c=int(np.where((lh[:,0]>=x0-0.03)&(lh[:,2]>1.0)&(np.arange(len(lh))<=f_peak))[0][0])
hy=lh[f_c,1]; hz=lh[f_c,2]
hinge=np.array([x0+0.025, hy-0.78])   # door face 2.5cm behind palm center... panel center at x0+0.025
print('peak',f_peak,'contact',f_c,'x0',x0,'hy',hy,'hz',hz)
TH=0.045 # door half thickness
def ang_for(p):
    v=p[:2]-hinge
    # panel line direction u=(sin a, cos a); hand at distance >= palm offset from panel on -x side
    d=np.hypot(*v); a=math.atan2(v[0],v[1])
    return a+math.asin(min(0.9,(TH+0.065)/d))
angs=np.zeros(len(lh))
for f in range(len(lh)):
    if f>=f_c and f<=f_peak: angs[f]=max(angs[f-1],ang_for(lh[f]))
    elif f>f_peak: angs[f]=angs[f-1]
v_rel=(angs[f_peak]-angs[f_peak-3])/3
A_HIT=math.radians(72)
f=f_peak+1; a=angs[f_peak]; v=max(v_rel,(A_HIT-a)/22*1.1)
while a<A_HIT and f<len(lh):
    v*=0.993; a=min(A_HIT,a+v); angs[f]=a; f+=1
f_hit=f-1
for g in range(f,len(lh)):
    t=g-f_hit; angs[g]=A_HIT-math.radians(3)*math.sin(min(t,10)/10*math.pi)*math.exp(-t/8)
print('hit frame',f_hit)
open('/home/user/My-videos/door_short/timing.txt','w').write(f'contact {f_c+1}\nrelease {f_peak+1}\nhit {f_hit+1}\nend {F1}\n')
# ---------------- materials
def mat(name,col,rough=0.5,metal=0.0,trans=0.0,ior=1.45):
    m=bpy.data.materials.new(name); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*col,1); b.inputs['Roughness'].default_value=rough
    b.inputs['Metallic'].default_value=metal; b.inputs['Transmission Weight'].default_value=trans; b.inputs['IOR'].default_value=ior
    return m
def noise_mat(name,c1,c2,scale=8,rough=0.8,bump=0.3):
    m=mat(name,c1,rough); nt=m.node_tree; b=nt.nodes['Principled BSDF']
    n=nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=scale; n.inputs['Detail'].default_value=10
    cr=nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color=(*c1,1); cr.color_ramp.elements[1].color=(*c2,1)
    nt.links.new(n.outputs['Fac'],cr.inputs['Fac']); nt.links.new(cr.outputs['Color'],b.inputs['Base Color'])
    bp=nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=bump
    nt.links.new(n.outputs['Fac'],bp.inputs['Height']); nt.links.new(bp.outputs['Normal'],b.inputs['Normal'])
    return m
def brick_mat():
    m=mat('brick',(0.5,0.2,0.12),0.85); nt=m.node_tree; b=nt.nodes['Principled BSDF']
    t=nt.nodes.new('ShaderNodeTexBrick'); t.inputs['Scale'].default_value=3.4
    t.inputs['Color1'].default_value=(0.42,0.16,0.1,1); t.inputs['Color2'].default_value=(0.55,0.24,0.14,1); t.inputs['Mortar'].default_value=(0.6,0.58,0.55,1)
    t.inputs['Mortar Size'].default_value=0.012; t.inputs['Brick Width'].default_value=0.22; t.inputs['Row Height'].default_value=0.075
    tc=nt.nodes.new('ShaderNodeTexCoord'); sp_=nt.nodes.new('ShaderNodeSeparateXYZ'); cb=nt.nodes.new('ShaderNodeCombineXYZ'); nt.links.new(tc.outputs['Generated'],sp_.inputs[0]); nt.links.new(sp_.outputs['Y'],cb.inputs['X']); nt.links.new(sp_.outputs['Z'],cb.inputs['Y']); nt.links.new(cb.outputs[0],t.inputs['Vector'])
    nt.links.new(t.outputs['Color'],b.inputs['Base Color'])
    bp=nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=0.4
    nt.links.new(t.outputs['Fac'],bp.inputs['Height']); nt.links.new(bp.outputs['Normal'],b.inputs['Normal'])
    return m
alu=mat('aluminium',(0.75,0.76,0.78),0.28,1.0)
steel=mat('steel',(0.6,0.6,0.62),0.18,1.0)
glass=mat('glass',(0.55,0.78,0.74),0.03,0.0,1.0,1.52)
blk=mat('rubber',(0.03,0.03,0.03),0.6)
conc=noise_mat('concrete',(0.36,0.35,0.33),(0.5,0.49,0.46),14,0.85,0.15)
def bevel(o,w=0.006,s=3):
    m=o.modifiers.new('bev','BEVEL'); m.width=w; m.segments=s; m.limit_method='ANGLE'
def box(name,size,loc,m,par=None,bw=0.006):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.object; o.name=name
    o.scale=size; bpy.ops.object.transform_apply(scale=True); o.data.materials.append(m); bevel(o,bw)
    for p in o.data.polygons: p.use_smooth=True
    if par: o.parent=par
    return o
# ---------------- set
bpy.ops.mesh.primitive_plane_add(size=40,location=(0,0,0)); fl=bpy.context.object; fl.data.materials.append(conc)
W_X=x0+0.025  # door plane x
DW=0.9; DH=2.15
# wall with opening for door (hinge y .. hinge y+DW), door plane at x=W_X; wall at hinge side & other side
y0=hinge[1]-0.05; y1=hinge[1]+DW+0.05
br=brick_mat()
box('wall_a',(0.25,0.6,3.2),(W_X+0.1,y0-0.3,1.6),br,bw=0.01)
box('wall_b',(0.25,0.6,3.2),(W_X+0.1,y1+0.3,1.6),br,bw=0.01)
box('wall_top',(0.25,y1-y0+1.2,0.95),(W_X+0.1,(y0+y1)/2,DH+0.1+0.475),br,bw=0.01)
# door frame (aluminium)
box('frame_l',(0.12,0.06,DH+0.1),(W_X+0.06,y0+0.03,(DH+0.1)/2),alu)
box('frame_r',(0.12,0.06,DH+0.1),(W_X+0.06,y1-0.03,(DH+0.1)/2),alu)
box('frame_t',(0.12,y1-y0,0.08),(W_X+0.06,(y0+y1)/2,DH+0.06),alu)
# interior (dark shop) behind
box('inside_floor',(6,y1-y0+4,0.02),(W_X+3.2,(y0+y1)/2,0.01),conc)
box('inside_back',(0.2,6,3.2),(W_X+5,(y0+y1)/2,1.6),mat('shopwall',(0.75,0.72,0.66),0.7))
# door pivot
pv=bpy.data.objects.new('door_pivot',None); sc.collection.objects.link(pv); pv.location=(W_X,hinge[1],0)
def dpart(name,size,cy,cz,m,cx=0.0,bw=0.005):
    return box(name,size,(W_X+cx,hinge[1]+cy,cz),m,pv,bw)
st=0.06
dpart('stile_h',(2*TH,st,DH),st/2+0.01,DH/2+0.01,alu); dpart('stile_f',(2*TH,st,DH),DW-st/2,DH/2+0.01,alu)
dpart('rail_b',(2*TH,DW-0.01,0.18),DW/2+0.005,0.1,alu); dpart('rail_t',(2*TH,DW-0.01,0.07),DW/2+0.005,DH-0.025,alu)
GZ0,GZ1=0.19,DH-0.06; GY0,GY1=st+0.01,DW-st
pane=dpart('glass_pane',(0.008,GY1-GY0,GZ1-GZ0),(GY0+GY1)/2,(GZ0+GZ1)/2,glass,bw=0.001)
# push plate where the palm lands (steel plate on glass, both faces)
hp_y=hy-hinge[1]
bpy.ops.mesh.primitive_cylinder_add(radius=0.016,depth=DW-0.2,vertices=24,location=(W_X-TH-0.03,hinge[1]+DW/2,hz),rotation=(math.pi/2,0,0))
bar=bpy.context.object; bar.name='push_bar'; bar.data.materials.append(steel); bar.parent=pv; [setattr(p,'use_smooth',True) for p in bar.data.polygons]
for yy in (0.15,DW-0.15):
    bpy.ops.mesh.primitive_cylinder_add(radius=0.011,depth=0.035,vertices=16,location=(W_X-TH-0.016,hinge[1]+yy,hz),rotation=(0,math.pi/2,0))
    o_=bpy.context.object; o_.data.materials.append(steel); o_.parent=pv
# spike: steel bollard with sharp spike pointing at the door's swing path
ah=A_HIT; u=np.array([math.sin(ah),math.cos(ah)]); nrm=np.array([math.cos(ah),-math.sin(ah)])
hit_pt=hinge+u*0.55   # mid-glass contact
sp_len=0.22
base=hit_pt+nrm*(TH+0.003+sp_len)
bpy.ops.mesh.primitive_cylinder_add(radius=0.07,depth=1.25,location=(base[0]+nrm[0]*0.07,base[1]+nrm[1]*0.07,0.625),vertices=32)
post=bpy.context.object; post.name='spike_post'; post.data.materials.append(steel); bevel(post,0.01); [setattr(p,'use_smooth',True) for p in post.data.polygons]
bpy.ops.mesh.primitive_cylinder_add(radius=0.085,depth=0.06,location=(base[0]+nrm[0]*0.07,base[1]+nrm[1]*0.07,0.03),vertices=32)
pb=bpy.context.object; pb.data.materials.append(steel); bevel(pb,0.01)
SPZ=1.0
bpy.ops.mesh.primitive_cone_add(radius1=0.035,radius2=0.0,depth=sp_len,vertices=32,location=(0,0,0))
sp=bpy.context.object; sp.name='spike'; sp.data.materials.append(steel); [setattr(p,'use_smooth',True) for p in sp.data.polygons]
d=Vector((-nrm[0],-nrm[1],0)); sp.rotation_mode='QUATERNION'; sp.rotation_quaternion=d.to_track_quat('Z','Y')
tipc=base-nrm*(sp_len/2); sp.location=(tipc[0],tipc[1],SPZ)
bpy.ops.mesh.primitive_cylinder_add(radius=0.045,depth=0.05,location=(base[0]+nrm[0]*0.0,base[1]+nrm[1]*0.0,SPZ),vertices=32)
col=bpy.context.object; col.rotation_mode='QUATERNION'; col.rotation_quaternion=d.to_track_quat('Z','Y'); col.data.materials.append(steel); bevel(col,0.006)
# door anim
pv.rotation_mode='XYZ'
for f in range(len(angs)):
    pv.rotation_euler=(0,0,-angs[f]); pv.keyframe_insert('rotation_euler',frame=f+1)
for fc in pv.animation_data.action.fcurves:
    for k in fc.keyframe_points: k.interpolation='LINEAR'
# ---------------- shards
HIT=f_hit+1
pane.hide_render=False; pane.keyframe_insert('hide_render',frame=HIT-1); pane.hide_render=True; pane.keyframe_insert('hide_render',frame=HIT)
# jittered triangle grid in pane local (y,z)
ny,nz=9,18
gy=np.linspace(GY0,GY1,ny); gz=np.linspace(GZ0,GZ1,nz)
pts=np.array([[y,z] for z in gz for y in gy])
for i,(y,z) in enumerate(pts):
    if GY0<y<GY1 and GZ0<z<GZ1: pts[i]+=np.random.uniform(-0.3,0.3,2)*[(GY1-GY0)/ny,(GZ1-GZ0)/nz]
tris=[]
for j in range(nz-1):
    for i in range(ny-1):
        a=j*ny+i; b=a+1; c=a+ny; e=c+1
        if random.random()<0.5: tris+= [(a,b,e),(a,e,c)]
        else: tris+=[(a,b,c),(b,e,c)]
# rotation at hit
Rz=Matrix.Rotation(-A_HIT,4,'Z'); piv=Vector((W_X,hinge[1],0))
imp=np.array([0.55, SPZ])
g=9.81/900.0
shards=[]
gl2=mat('glass_shard',(0.55,0.78,0.74),0.03,0.0,1.0,1.5)
for k,(a,b,c) in enumerate(tris):
    P3=[pts[a],pts[b],pts[c]]; cen=sum(P3)/3
    vs=[]
    for xo in (-0.004,0.004):
        for p in P3: vs.append(((xo),p[0]-cen[0],p[1]-cen[1]))
    me=bpy.data.meshes.new(f'sh{k}'); me.from_pydata(vs,[],[(0,1,2),(5,4,3),(0,3,4,1),(1,4,5,2),(2,5,3,0)]); me.update()
    o=bpy.data.objects.new(f'shard{k}',me); sc.collection.objects.link(o); o.data.materials.append(gl2)
    wloc=piv+Rz@Vector((0,cen[0],cen[1]))
    o.rotation_mode='XYZ'
    # motion
    dist=np.hypot(cen[0]-imp[0],cen[1]-imp[1])
    away=Rz@Vector((1,0,0))  # door normal toward inside (+x rotated)
    rad=Vector((0,cen[0]-imp[0],cen[1]-imp[1])); rad=(Rz@rad).normalized() if rad.length>0 else Vector((0,0,1))
    spd=(0.05+0.25*math.exp(-dist/0.35))
    vel=(away*random.uniform(0.2,1.0)+rad*0.6+ Vector((0,0,0.3)))*spd/30*3 + Vector(np.random.uniform(-0.002,0.002,3))
    delay=int(min(6,dist*6))
    rot=Vector((0,-A_HIT*0,0)); w=Vector(np.random.uniform(-0.25,0.25,3))*(1+2*math.exp(-dist/0.3))
    pos=wloc.copy(); r0=Euler((0,0,-A_HIT)).to_matrix().to_4x4()
    landed=False
    o.hide_render=True; o.keyframe_insert('hide_render',frame=HIT-1); o.hide_render=False; o.keyframe_insert('hide_render',frame=HIT)
    rv=Vector((0,0,0)); ang=Vector((0,0,0))
    for f in range(HIT,F1+1):
        if f>=HIT+delay and not landed:
            vel.z-=g; pos+=vel; ang+=w
            if pos.z<=0.005:
                pos.z=0.005; landed=True
        if landed: ang=Vector((round(ang.x/math.pi)*math.pi*0+math.pi/2*np.sign(ang.x or 1),ang.y*0,ang.z))  # lie flat
        o.location=pos
        m=(Euler((0,0,-A_HIT)).to_matrix()@Euler(ang).to_matrix()) if not landed else (Euler((0,0,ang.z)).to_matrix()@Euler((0,math.pi/2,0)).to_matrix())
        o.rotation_euler=m.to_euler(); o.keyframe_insert('location',frame=f); o.keyframe_insert('rotation_euler',frame=f)
    shards.append(o)
# shards lying flat: local x is thickness; Euler((0,pi/2,0)) maps x->-z so they lie flat. ok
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
# ---------------- light/world
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True
bg=w.node_tree.nodes['Background']; sky=w.node_tree.nodes.new('ShaderNodeTexSky'); sky.sky_type='NISHITA'; sky.sun_elevation=math.radians(40); sky.sun_rotation=math.radians(200)
w.node_tree.links.new(sky.outputs['Color'],bg.inputs['Color']); bg.inputs['Strength'].default_value=0.12
sun=bpy.data.lights.new('sun','SUN'); sun.energy=2.2; sun.angle=math.radians(2); so=bpy.data.objects.new('sun',sun); sc.collection.objects.link(so)
so.rotation_euler=(math.radians(50),0,math.radians(-140))
rim=bpy.data.lights.new('rim','AREA'); rim.energy=250; rim.size=2; ro=bpy.data.objects.new('rim',rim); sc.collection.objects.link(ro)
ro.location=(1.5,1.8,2.6); ro.rotation_euler=Euler((math.radians(-55),0,math.radians(145)))
# ---------------- camera
cam=bpy.data.cameras.new('cam'); co=bpy.data.objects.new('cam',cam); sc.collection.objects.link(co); sc.camera=co
tg=bpy.data.objects.new('tgt',None); sc.collection.objects.link(tg)
tc=co.constraints.new('TRACK_TO'); tc.target=tg; tc.track_axis='TRACK_NEGATIVE_Z'; tc.up_axis='UP_Y'
H=r.hips; hd=np.array(H[0])
door_mid=np.array([W_X,hinge[1]+0.45,1.2])
spk=np.array([hit_pt[0],hit_pt[1],1.0])
face=lambda f: P[min(f,len(P)-1),r.T.map['Head']]+np.array([0,0,0.08])
keys0=[ # frame, cam pos, target, lens
 (1,   (-0.55,1.15,1.6), (lh[f_c,0],lh[f_c,1],1.2), 32),
 (f_c+1,(-0.45,0.85,1.55),(lh[f_c,0]+0.1,lh[f_c,1]-0.1,1.2),32),
 (HIT-6,(-1.4,-0.6,1.5), tuple((door_mid+spk)/2*[1,1,0]+[0,0,1.15]),26),
 (HIT+4,(-1.45,-0.75,1.45), tuple(spk*[1,1,0]+[0,0,1.05]),26),
 (REACT+22,(-1.2,-1.35,1.6), tuple(face(REACT+22)),40),
 (F1,(-0.95,-1.3,1.6), tuple(face(F1)),46),
]
keys=[
 (1,(-0.7,1.4,1.65),(0.3,-0.5,1.15),30),
 (f_c+1,(-1.0,0.8,1.55),(0.3,-0.5,1.15),30),
 (HIT-12,(-1.9,-0.4,1.45),(0.6,-0.7,1.1),30),
 (HIT+4,(-1.75,-0.62,1.35),(hit_pt[0],hit_pt[1],1.0),33),
 (REACT+25,(-1.1,-1.5,1.6),tuple(face(REACT+25)),40),
 (F1,(-0.85,-1.3,1.6),tuple(face(F1)),48)]
for f,p,t,lens in keys:
    co.location=p; co.keyframe_insert('location',frame=f); tg.location=t; tg.keyframe_insert('location',frame=f)
    cam.lens=lens; cam.keyframe_insert('lens',frame=f)
sc.render.engine='CYCLES'; sc.cycles.samples=12; sc.cycles.use_denoising=True; sc.cycles.device='CPU'
sc.render.resolution_x=540; sc.render.resolution_y=960; sc.render.use_motion_blur=False
sc.cycles.max_bounces=8; sc.cycles.transmission_bounces=8; sc.cycles.caustics_reflective=False; sc.cycles.caustics_refractive=False
sc.view_settings.view_transform='AgX'
bpy.ops.wm.save_as_mainfile(filepath='/home/user/My-videos/door_short/door.blend')
print('frames',F1)
