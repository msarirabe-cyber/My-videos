# extra every-frame scans: camera clearance, jitter, height, elbow/wrist limits (evaluated pose), fingers vs bar, shards resting
import bpy,os,json,math,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath='/home/user/My-videos/door_short/door.blend')
sc=bpy.context.scene; F0,F1=sc.frame_start,sc.frame_end
t=dict(l.split() for l in open('/home/user/My-videos/door_short/timing.txt'))
C,R,H=int(t['contact']),int(t['release']),int(t['hit'])
arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]; MW=arm.matrix_world
cam=sc.camera
statics=[o for o in bpy.data.objects if o.type=='MESH' and not o.name.startswith('shard') and o.parent!=arm and not o.find_armature()]
body=[o for o in bpy.data.objects if o.type=='MESH' and o.find_armature()]
bar=bpy.data.objects['push_bar']
rep={}
def bp(n,tail=False):
    pb=arm.pose.bones['mixamorig:'+n]; return np.array(MW@(pb.tail if tail else pb.head))
camP=[];headP=[];rh=[];lh=[];cam_in=[];elb=[];wri=[];fing=[];heights=[]
for f in range(F0,F1+1):
    sc.frame_set(f); dg=bpy.context.evaluated_depsgraph_get()
    cp=cam.matrix_world.translation.copy(); camP.append(np.array(cp))
    # camera clearance to every static/door mesh and body
    md=9
    for o in statics+body:
        oe=o.evaluated_get(dg); 
        try: tr=BVHTree.FromObject(oe,dg)
        except Exception: continue
        lpt=o.matrix_world.inverted()@cp; r_=tr.find_nearest(lpt)
        if r_[0] is not None: md=min(md,(o.matrix_world@r_[0]-cp).length)
    if md<0.05: cam_in.append((f,round(md*100,1)))
    headP.append(bp('Head')); rh_s=None; rh.append(bp('RightHand')); lh.append(bp('LeftHand'))
    for s_ in ('Left','Right'):
        a=bp(s_+'Arm'); e=bp(s_+'ForeArm'); w=bp(s_+'Hand')
        ang=math.degrees(math.acos(np.clip(np.dot((a-e)/np.linalg.norm(a-e),(w-e)/np.linalg.norm(w-e)),-1,1)))
        bend=180-ang
        if bend>145: elb.append((f,s_,round(bend)))
    if f==F0:
        zs=np.array([ (MW@arm.pose.bones['mixamorig:HeadTop_End'].head).z ]); heights.append(float(zs[0]))
    if C<=f<=R:
        # finger/hand vertices inside the bar
        trb=BVHTree.FromObject(bar.evaluated_get(dg),dg); inv=bar.matrix_world.inverted(); worst=0
        for o in body:
            me=o.evaluated_get(dg).to_mesh()
            for v in me.vertices:
                p=o.matrix_world@v.co
                if (p-Vector(rh[-1])).length>0.15: continue
                lp=inv@p; loc,nr,_,d=trb.find_nearest(lp)
                if loc is not None and (lp-loc).dot(nr)<0: worst=max(worst,d)
            o.evaluated_get(dg).to_mesh_clear()
        if worst>0.003: fing.append((f,round(worst*1000,1)))
def jit(P,thr):
    # shake = acceleration that flips direction on consecutive frames, both above thr (wobble), not eased glides
    P=np.array(P); A=P[2:]-2*P[1:-1]+P[:-2]
    bad=[i+F0+1 for i in range(len(A)-1) if np.dot(A[i],A[i+1])<0 and np.linalg.norm(A[i])>thr and np.linalg.norm(A[i+1])>thr]
    return bad, round(float(np.linalg.norm(A,axis=1).max()*1000),2)
# shards resting at the end
sc.frame_set(F1); bad_sh=[]
for o in bpy.data.objects:
    if o.name.startswith('shard'):
        z=o.matrix_world.translation.z
        fz=0.024 if o.matrix_world.translation.y<bpy.data.objects['door_pivot'].location.y-0.2 else 0.004
        if abs(z-fz)>0.003: bad_sh.append((o.name,round(z,3)))
mv=[]
for o in bpy.data.objects:
    if o.name.startswith('shard'):
        sc.frame_set(F1-3); a=o.matrix_world.translation.copy(); sc.frame_set(F1); b=o.matrix_world.translation.copy()
        if (a-b).length>0.002: mv.append(o.name)
rep['camera_inside_or_within_5cm']=cam_in
rep['camera_shake_over_2mm']=jit(camP,0.002)
rep['head_shake_over_2mm']=jit(headP,0.002)
rep['elbow_over_145']=elb
rep['fingers_into_bar_over_3mm']=fing
rep['shards_not_on_floor_at_end']=bad_sh
rep['shards_still_moving_at_end']=mv
rep['height_m']=heights
rep['right_hand_shake_over_2mm']=jit(rh,0.002); rep['left_hand_shake_over_2mm']=jit(lh,0.002)
json.dump(rep,open('/home/user/My-videos/door_short/scan_extra.json','w'),indent=1)
print(json.dumps(rep)[:1500]); os._exit(0)
