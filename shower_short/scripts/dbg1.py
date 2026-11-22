import sys; sys.argv=['x','none']
sys.path.insert(0,"/home/user/My-videos/shower_short/scripts")
import shot1, sets, bpy, numpy as np, rutil, math
ctx=shot1.build(150); s=ctx['scene']; s.frame_set(100)
for nm in ('tim','home'):
    a=ctx[nm]; hb=[b.name for b in a.data.bones if b.name.endswith('Head') or 'Head_0' in b.name][0]
    print("POS",nm,[round(x,2) for x in (a.matrix_world@a.pose.bones[hb].head)])
c=bpy.data.cameras.new('top'); c.type='ORTHO'; c.ortho_scale=7; c.clip_start=1.0
o=bpy.data.objects.new('top',c); s.collection.objects.link(o); o.location=(1.0,-0.5,3.2); s.camera=o
s.render.resolution_x=700; s.render.resolution_y=700; s.render.resolution_percentage=100
rutil.render("/tmp/claude-0/-home-user-My-videos/1d02a1a8-13ce-5945-9ce4-caefcf29b7e9/scratchpad/top.png",100)
