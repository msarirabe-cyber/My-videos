import bpy, sys, os
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.usd_import(filepath=os.path.join(os.environ['KEITH_ASSETS'], 'Man_Player.usdz'))
for o in bpy.data.objects:
    if o.type=='MESH':
        sk=o.data.shape_keys
        print('SK', o.name, len(sk.key_blocks) if sk else 0, [k.name for k in sk.key_blocks][:60] if sk else '')
    if o.type=='ARMATURE': print('ARM', o.name, len(o.data.bones), [b.name for b in o.data.bones if 'jaw' in b.name.lower() or 'eye' in b.name.lower()])
a=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
print('BONES', [b.name for b in a.data.bones if any(k in b.name for k in ('Head','Jaw','Eye','Tongue','Teeth','Lip','Mouth','JAW','head','jaw'))])
print('ALL', [b.name for b in a.data.bones][:80])
