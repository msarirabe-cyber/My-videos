import sys; sys.argv=['x']
sys.path.insert(0,"/home/user/My-videos/shower_short/scripts")
import film2, sets, bpy, numpy as np, math
import shot2 as s2
ctx=s2.build((100,100),4); film2.shift_scene(-film2.PORCH_DZ); bpy.context.view_layer.update()
h=ctx['house']; d=bpy.data.objects[h['door']]; rc=h['door_closed_rz']
for name,rz in (('closed',rc),('in70',rc+math.radians(70)),('out70',rc-math.radians(70))):
    d.rotation_euler.z=rz; bpy.context.view_layer.update(); mn,mx=sets.bounds([d]+list(d.children_recursive and [c for c in d.children_recursive if c.type=='MESH'] or []) ) if d.type=='MESH' else sets.bounds([c for c in d.children_recursive if c.type=='MESH'])
    print("DOOR",name,np.round(mn,2),np.round(mx,2), d.type, d.matrix_world.translation[:])
