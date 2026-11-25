"""Repaint dancer_girl's texture atlas into a plain shop uniform (no logos):
torso + upper-arm sleeves -> teal-green work shirt, hips/legs -> dark trousers, shoes -> black."""
import bpy, numpy as np
from PIL import Image, ImageDraw
REPO='/home/user/My-videos'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=REPO+'/assets/characters/dancer_girl/source/Wave Hip Hop Dance (1).fbx')
me=[o for o in bpy.data.objects if o.type=='MESH'][0]
arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
gn={g.index:g.name.split(':')[-1] for g in me.vertex_groups}
print(sorted(set(gn.values())))
rest={b.name.split(':')[-1]:(b.head_local, b.tail_local) for b in arm.data.bones}
def dom(v):
    if not v.groups: return None
    g=max(v.groups,key=lambda x:x.weight); return gn[g.group]
src=Image.open(REPO+'/assets/characters/dancer_girl/textures/Sasha3_Coat_BaseColor.tga.png').convert('RGB')
W,H=src.size
masks={k:Image.new('L',(W,H),0) for k in ('shirt','pants','shoe')}
dr={k:ImageDraw.Draw(m) for k,m in masks.items()}
uv=me.data.uv_layers.active.data
import mathutils
for p in me.data.polygons:
    names=[dom(me.data.vertices[i]) for i in p.vertices]
    n=max(set(names),key=names.count)
    co=np.mean([me.data.vertices[i].co for i in p.vertices],0)
    k=None
    if n in ('Spine','Spine1','Spine2','LeftShoulder','RightShoulder'): k='shirt'
    elif n in ('Hips','LeftUpLeg','RightUpLeg','LeftLeg','RightLeg'): k='pants'
    elif n in ('LeftArm','RightArm'):
        h,t=rest[n]; 
        # sleeve: upper 45% of the upper arm (mesh space ~ armature space for this fbx)
        k='sleeve'
    elif n in ('LeftFoot','RightFoot','LeftToeBase','RightToeBase'): k='shoe'
    if k is None: continue
    pts=[(uv[li].uv[0]*W,(1-uv[li].uv[1])*H) for li in p.loop_indices]
    if k=='sleeve':
        # decide per polygon by distance along the bone
        mw=me.matrix_world; aw=arm.matrix_world
        b=arm.data.bones['mixamorig:'+n] if 'mixamorig:'+n in arm.data.bones else None
        if b is None: continue
        hh=aw@b.head_local; tt=aw@b.tail_local; c=mw@mathutils.Vector(co)
        f=(c-hh).dot(tt-hh)/(tt-hh).length_squared
        if f>0.45: continue
        k='shirt'
    dr[k].polygon(pts,fill=255)
a=np.asarray(src).astype(float)/255
lum=a.mean(2,keepdims=True)
out=a.copy()
def paint(mask,col,shade=0.35):
    m=(np.asarray(mask.filter(__import__('PIL.ImageFilter',fromlist=['x']).MaxFilter(5)))/255.0)[...,None]
    c=np.array(col)[None,None,:]*( (1-shade)+shade*np.clip(lum/0.6,0,1.3))
    return out*(1-m)+c*m
out=paint(masks['pants'],(0.10,0.11,0.14))
out=paint(masks['shirt'],(0.12,0.42,0.40))
out=paint(masks['shoe'],(0.07,0.07,0.08))
Image.fromarray((np.clip(out,0,1)*255).astype(np.uint8)).save(REPO+'/bag_short/tex/uniform_basecolor.png')
Image.fromarray((np.clip(out,0,1)*255).astype(np.uint8)).resize((512,512)).save('/tmp/claude-0/-home-user-My-videos/570dd2cb-1749-5c5a-b0c1-92ee1b2e9e9a/scratchpad/uniform.png')
