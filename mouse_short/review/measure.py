import bpy, math, json, numpy as np
from mathutils import Vector, Matrix
bpy.ops.wm.open_mainfile(filepath='/tmp/claude-0/s/444522402171/scratchpad/m.blend')
sc=bpy.context.scene
A={'MJ':bpy.data.objects['Armature.001'],'Jake':bpy.data.objects['Armature']}
def W(a,b): return a.matrix_world@a.pose.bones[b].matrix
def P(a,b,t=False): pb=a.pose.bones[b]; return a.matrix_world@(pb.tail if t else pb.head)
def relrest(a,child,parent):
    pc,pp=a.pose.bones[child],a.pose.bones[parent]
    rel=(pp.matrix.inverted()@pc.matrix).to_3x3()
    rr=(pp.bone.matrix_local.inverted()@pc.bone.matrix_local).to_3x3()
    return rr.inverted()@rel   # delta in child's rest-local frame
def swing_twist(D):
    y=Vector((0,1,0)); y2=D@y
    sw=math.degrees(y.angle(y2)) if (y2-y).length>1e-6 else 0.0
    q=D.to_quaternion(); tw=2*math.degrees(math.atan2(q.y,q.w)); tw=(tw+180)%360-180
    return y2,sw,tw
out={}
# rest-frame palm normal/lateral for each hand (in hand rest local)
def handframe(a,s):
    hb=a.pose.bones[f'CC_Base_{s}_Hand'].bone
    Mi=hb.matrix_local.inverted().to_3x3()
    h=hb.head_local; i1=a.pose.bones[f'CC_Base_{s}_Index1'].bone.head_local; p1=a.pose.bones[f'CC_Base_{s}_Pinky1'].bone.head_local
    m1=a.pose.bones[f'CC_Base_{s}_Mid1'].bone.head_local
    lat=(Mi@(i1-p1)).normalized()
    n=(Mi@(i1-h)).cross(Mi@(p1-h)).normalized()
    # palm side = the side fingers curl to: use thumb position (thumb sits on palm side of the index-pinky line)
    t1=a.pose.bones[f'CC_Base_{s}_Thumb1'].bone.tail_local
    if (Mi@(t1-h)).dot(n)<0: n=-n
    return n,lat
for nm,a in A.items():
    try: names=[b.name for b in a.pose.bones]
    except: continue
    fr={}
    hf={s:handframe(a,s) for s in 'LR'}
    for f in range(1,319):
        sc.frame_set(f); r={}
        for s in 'LR':
            sh,el,wr=P(a,f'CC_Base_{s}_Upperarm'),P(a,f'CC_Base_{s}_Forearm'),P(a,f'CC_Base_{s}_Hand')
            u,v=el-sh,wr-el
            flex=math.degrees(u.angle(v))
            # bend direction sign via forearm rest-local delta
            D=relrest(a,f'CC_Base_{s}_Forearm',f'CC_Base_{s}_Upperarm'); y2,sw,tw=swing_twist(D)
            r[s+'_elbow_flex']=round(flex,1); r[s+'_elbow_dir']=[round(x,2) for x in y2]
            Dh=relrest(a,f'CC_Base_{s}_Hand',f'CC_Base_{s}_Forearm'); yh,swh,twh=swing_twist(Dh)
            n,lat=hf[s]
            r[s+'_wrist_flex']=round(math.degrees(math.atan2(yh.dot(n),yh.y)),1)   # + = toward palm
            r[s+'_wrist_dev']=round(math.degrees(math.atan2(yh.dot(lat),yh.y)),1)  # + = thumb side
            r[s+'_hand_twist']=round(twh,1)
            # whole forearm twist: hand vs upperarm about forearm axis
            Dt=relrest(a,f'CC_Base_{s}_Hand',f'CC_Base_{s}_Upperarm'); _,_,twt=swing_twist(Dt)
            r[s+'_pronation']=round(twt,1)
            # shoulder: upper arm vs torso frame
            sp=P(a,'CC_Base_Spine02'); nk=P(a,'CC_Base_NeckTwist01'); up=(nk-P(a,'CC_Base_Hip')).normalized()
            lr=(P(a,'CC_Base_L_Upperarm')-P(a,'CC_Base_R_Upperarm')).normalized(); fw=lr.cross(up).normalized()
            ud=u.normalized()
            r[s+'_sh_elev']=round(math.degrees(ud.angle(-up)),1)
            r[s+'_sh_fwd']=round(math.degrees(math.atan2(ud.dot(fw),-ud.dot(up))),1)
            # hand position in torso frame (crossing midline?)
            hp=P(a,f'CC_Base_{s}_Mid1')
            mid=(P(a,'CC_Base_L_Upperarm')+P(a,'CC_Base_R_Upperarm'))/2
            r[s+'_hand_side']=round((hp-mid).dot(lr)*(1 if s=='L' else -1),3)  # + = own side, - = crossed to other side
            # torso capsule distance for forearm points
            hip=P(a,'CC_Base_Hip')
            def segd(p,a0,b0):
                ab=b0-a0; t=max(0,min(1,(p-a0).dot(ab)/ab.length_squared)); return (p-(a0+ab*t)).length
            r[s+'_arm_torso_d']=round(min(segd(el.lerp(wr,k/4),hip,nk) for k in range(5)),3)
            # fingers: per-joint curl (swing) and hyperextension sign
            fing={}
            for fn in ('Thumb','Index','Mid','Ring','Pinky'):
                for k,(c,p) in enumerate(((f'{fn}1',f'Hand'),(f'{fn}2',f'{fn}1'))):
                    cb,pbn=f'CC_Base_{s}_{c}',f'CC_Base_{s}_{p}'
                    Df=relrest(a,cb,pbn); yf,swf,_=swing_twist(Df)
                    # signed: palm-ward positive (palm normal in parent rest local approximated with hand's)
                    sg=math.degrees(math.atan2(yf.dot(n),yf.y)) if fn!='Thumb' else swf
                    fing[c]=round(sg,1)
            r[s+'_fingers']=fing
        # neck / head
        D=relrest(a,'CC_Base_Head','CC_Base_NeckTwist02') if 'CC_Base_NeckTwist02' in names else None
        if D: _,sw,tw=swing_twist(D); r['head_swing']=round(sw,1); r['head_twist']=round(tw,1)
        for e in ('CC_Base_L_Eye','CC_Base_R_Eye'):
            De=relrest(a,e,a.pose.bones[e].parent.name); _,swe,_=swing_twist(De); r[e[-5]+'_eye_rot']=round(swe,1)
        fr[f]=r
    out[nm]=fr
json.dump(out,open('/tmp/claude-0/s/444522402171/scratchpad/angles.json','w'))
print('done')
