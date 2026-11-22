"""Rig the Muscular Man OBJ: Mixamo-named skeleton fitted to the mesh, automatic weights + fixes.
Saves assets/characters/muscular_man/muscular_man_rigged.blend"""
import bpy, sys, json, math, numpy as np
from mathutils import Vector, Matrix
REPO="/home/user/My-videos/"
SCR="/tmp/claude-0/-home-user-My-videos/1d02a1a8-13ce-5945-9ce4-caefcf29b7e9/scratchpad/"
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.obj_import(filepath=REPO+"assets/characters/muscular_man/source/Surprised_Stretch_0418080342_texture_obj/Surprised_Stretch_0418080342_texture.obj")
o=[x for x in bpy.data.objects if x.type=='MESH'][0]; o.name="ManBody"
bpy.context.view_layer.objects.active=o; o.select_set(True)
bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
me=o.data
co=np.empty(len(me.vertices)*3); me.vertices.foreach_get('co',co); co=co.reshape(-1,3)
s=1.8/(co[:,2].max()-co[:,2].min()); co=(co-[0,0,co[:,2].min()])*s
me.vertices.foreach_set('co',co.ravel()); me.update()
for p in me.polygons: p.use_smooth=True
# texture: point at the copy in textures/, relative
img=bpy.data.images[0]; img.filepath=REPO+"assets/characters/muscular_man/textures/Surprised_Stretch_0418080342_texture.png"; img.reload()
mat=me.materials[0]; mat.name="ManSkin"
b=mat.node_tree.nodes['Principled BSDF']; b.inputs['Roughness'].default_value=0.55
for n in ('Specular IOR Level',):
    if n in b.inputs: b.inputs[n].default_value=0.3

# ---- joints (meters, left = +X, faces -Y) ----
J={ 'Hips':(0,0.03,0.95),'Spine':(0,0.035,1.04),'Spine1':(0,0.045,1.15),'Spine2':(0,0.05,1.27),
    'Neck':(0,0.055,1.47),'Head':(0,0.035,1.57),'HeadTop_End':(0,0.02,1.80),
    'LeftShoulder':(0.045,0.05,1.42),'LeftArm':(0.205,0.065,1.375),'LeftForeArm':(0.43,0.050,1.265),'LeftHand':(0.645,0.005,1.172),
    'LeftUpLeg':(0.095,0.03,0.90),'LeftLeg':(0.125,0.030,0.50),'LeftFoot':(0.155,0.07,0.09),'LeftToeBase':(0.175,-0.075,0.022),'LeftToe_End':(0.185,-0.165,0.022)}
hand=json.load(open(SCR+"hand.json"))['L']
hand=sorted(hand,key=lambda r:-r['tip'][2])   # thumb, index, middle, ring, pinky (top to bottom in this pose)
names=['Thumb','Index','Middle','Ring','Pinky']
wrist=np.array(J['LeftHand'])
for nm,r in zip(names,hand):
    tip=np.array(r['tip']); base=np.array(r['base'])
    d=(tip-base); L=np.linalg.norm(d); d/=L
    if nm=='Thumb':
        k=wrist+0.42*(base-wrist)+np.array([0,-0.008,0.0])      # thumb root low in the palm
        pts=[k, base-d*0.004, base+ (tip-base)*0.52, tip]
    else:
        k=base-d*0.022                                       # knuckle sits inside the palm
        tot=tip-k
        pts=[k, k+tot*0.46, k+tot*0.74, tip]
    for i,p in enumerate(pts): J[f'LeftHand{nm}{i+1}']=tuple(p)
# ---- pronate the forearms: the model is sculpted palms-forward; mocap rest (T-pose) is palms-down.
EL=np.array(J['LeftForeArm']); WR=np.array(J['LeftHand']); AX=(WR-EL); FL=np.linalg.norm(AX); AX/=FL
def twist(p, sign):
    q=p.copy(); q[...,0]*=sign
    t=np.clip(((q-EL)@AX)/FL,0,1)/0.92; t=np.clip(t,0,1); t=t*t*(3-2*t)
    ang=t*math.radians(90)
    r=q-EL; par=(r@AX)[...,None]*AX; perp=r-par
    c=np.cos(ang)[...,None]; s_=np.sin(ang)[...,None]
    rot=perp*c+np.cross(np.broadcast_to(AX,perp.shape),perp)*s_
    out=EL+par+rot; out[...,0]*=sign; return out
co=np.empty(len(me.vertices)*3); me.vertices.foreach_get('co',co); co=co.reshape(-1,3)
for sign in (1,-1):
    m=(co[:,0]*sign>EL[0])&(co[:,2]>0.95)
    co[m]=twist(co[m],sign)
me.vertices.foreach_set('co',co.ravel()); me.update()
for k in list(J):
    if k.startswith('LeftHand') and k!='LeftHand':
        J[k]=tuple(twist(np.array([J[k]]),1)[0])
for k in list(J):
    if k.startswith('Left'):
        x,y,z=J[k]; J['Right'+k[4:]]=(-x,y,z)
chains=[['Hips','Spine','Spine1','Spine2','Neck','Head','HeadTop_End']]
for S in ('Left','Right'):
    chains.append(['Spine2',S+'Shoulder',S+'Arm',S+'ForeArm',S+'Hand'])
    chains.append(['Hips',S+'UpLeg',S+'Leg',S+'Foot',S+'ToeBase',S+'Toe_End'])
    for nm in names: chains.append([S+'Hand']+[f'{S}Hand{nm}{i}' for i in (1,2,3,4)])
ad=bpy.data.armatures.new("ManRig"); arm=bpy.data.objects.new("ManRig",ad); bpy.context.scene.collection.objects.link(arm)
bpy.context.view_layer.objects.active=arm; bpy.ops.object.mode_set(mode='EDIT')
eb=ad.edit_bones; made={}
def mk(name,head,tail,parent):
    b=eb.new('mixamorig:'+name); b.head=head; b.tail=tail
    if parent: b.parent=made[parent]
    made[name]=b; return b
for ch in chains:
    for i in range(1,len(ch)):
        par,name=ch[i-1],ch[i]
        if name in made: continue
        if i==1 and par not in made:   # Hips root
            mk(par,J[par],J[name],None)
        h=Vector(J[name])
        if i+1<len(ch): t=Vector(J[ch[i+1]])
        else: t=h+(h-Vector(J[par])).normalized()*(0.06 if 'Hand' in name and len(name)>10 else 0.05)
        if name.endswith('Hand'):      # hand bone points to the middle knuckle
            t=Vector(J[name+'Middle1'])
        if name=='Hips': continue
        mk(name,h,t,par)
# hips bone: head at hips, tail up to spine
made['Hips'].head=J['Hips']; made['Hips'].tail=J['Spine']
# rolls: hinge axis = local X for arms/legs (world-consistent)
bpy.ops.armature.select_all(action='SELECT'); bpy.ops.armature.calculate_roll(type='GLOBAL_NEG_Y')
bpy.ops.object.mode_set(mode='OBJECT')
ad.display_type='STICK'
# ---- bind ----
bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); arm.select_set(True); bpy.context.view_layer.objects.active=arm
bpy.ops.object.parent_set(type='ARMATURE_AUTO')
ng=sum(1 for v in me.vertices if not v.groups)
print("unweighted verts:",ng,"groups:",len(o.vertex_groups))
# ---- weight fixes: smooth the joint areas (shoulders, elbows, hips, knees), max 4 bones per vertex
bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active=o
bpy.ops.object.mode_set(mode='WEIGHT_PAINT')
bpy.ops.object.vertex_group_smooth(group_select_mode='ALL',factor=0.5,repeat=3,expand=0.0)
bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL',limit=4)
bpy.ops.object.vertex_group_normalize_all(lock_active=False)
bpy.ops.object.mode_set(mode='OBJECT')
# head verts (above the jaw line) follow the head bone only, so the face never shears
hg=o.vertex_groups['mixamorig:Head']
ids=[v.index for v in me.vertices if v.co.z>1.60]
for g in o.vertex_groups:
    if g!=hg: g.remove(ids)
hg.add(ids,1.0,'REPLACE')
o.modifiers[0].use_deform_preserve_volume=True
arm["credit"]='"Muscular mMan" (https://skfb.ly/pwpvH) by ART_LOLL, CC BY 4.0. Modified: rigged (Mixamo-named skeleton, automatic weights), forearms pronated to a palms-down rest pose, scaled to 1.8 m.'
out=REPO+"assets/characters/muscular_man/muscular_man_rigged.blend"
bpy.ops.wm.save_as_mainfile(filepath=out)
bpy.ops.file.make_paths_relative()
bpy.ops.wm.save_mainfile()
print("saved",out,[i.filepath for i in bpy.data.images])
