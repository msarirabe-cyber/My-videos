import bpy, sys, os, re
sys.path[:0]=['/home/user/My-videos/assets/characters/cc_cast']
import load_cc
A='/home/user/My-videos/assets/characters/'
bpy.ops.wm.read_factory_settings(use_empty=True)
_, arm, ms = load_cc.load(A+'cc_cast/jake/source/Jake.fbx', 1.78, (0,0,0), name='Jake')
print('JAKE meshes', [o.name for o in ms])
for o in ms:
    if o.data.shape_keys:
        ks=[k.name for k in o.data.shape_keys.key_blocks]
        print(' ', o.name, len(ks), [k for k in ks if re.search('ongue|Mouth_Open|Jaw|Pucker|Funnel|Sneeze|Nose', k)])
print('JAKE finger bones', [b.name for b in arm.data.bones if re.search('Thumb|Index|Mid|Ring|Pinky|Tongue', b.name)])
def imp(p):
    before=set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=p); return [o for o in bpy.data.objects if o not in before]
for nm,p in [('RB',A+'rocketbox_woman/source/Female_Adult_01_facial.fbx'),('GOR',A+'gorilla/source/gorilla_with_rig.fbx')]:
    objs=imp(p)
    for o in objs:
        if o.type=='ARMATURE': print(nm,'bones',len(o.data.bones),[b.name for b in o.data.bones if re.search('(?i)finger|thumb|index|hand|tongue|jaw',b.name)])
        if o.type=='MESH' and o.data.shape_keys:
            ks=[k.name for k in o.data.shape_keys.key_blocks]; print(nm,o.name,len(ks),[k for k in ks if re.search('(?i)tongue|pucker|funnel|jaw',k)])
for d in ('teen_boy','dancer_girl'):
    for r,_,fs in os.walk(A+d+'/source'):
        for f in fs: print(d, os.path.join(r,f))
os._exit(0)
