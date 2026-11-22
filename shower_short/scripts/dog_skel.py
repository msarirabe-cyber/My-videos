import bpy, numpy as np
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.usd_import(filepath="/home/user/My-videos/assets/animals/german_shepherd/German_Shepherd.usdz")
a=bpy.data.objects['skeleton']; W=a.matrix_world
for b in a.data.bones:
    h=W@b.head_local
    print(b.name, 'par',b.parent.name if b.parent else None, 'head',[round(x,1) for x in h], 'len',round(b.length*24.74,1))
print(a.animation_data, [x.name for x in bpy.data.actions])
o=bpy.data.objects['Object_0']
# weight totals per group
tot={}
for v in o.data.vertices:
    for g in v.groups: tot[o.vertex_groups[g.group].name]=tot.get(o.vertex_groups[g.group].name,0)+g.weight
print({k:round(v) for k,v in sorted(tot.items())})
