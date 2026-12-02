import sys; sys.path.insert(0,'/home/user/My-videos/iq30_video/scripts68')
import bpy, math
from common import *
reset()
a,m=load_char('m02','m02',height=1.80)
bpy.context.view_layer.update()
me=m.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
vs=[m.matrix_world@v.co for v in me.vertices]
head=[v for v in vs if v.z>1.50]
print('HEAD x',min(v.x for v in head),max(v.x for v in head),'y',min(v.y for v in head),max(v.y for v in head),'z',min(v.z for v in head),max(v.z for v in head))
daylight(1.0,sky_str=0.6)
c=camera((0,-3,1.65),(0,0,1.65)); c.data.type='ORTHO'; c.data.ortho_scale=0.4
sc=bpy.context.scene; sc.render.resolution_x=400; sc.render.resolution_y=400
sc.cycles.samples=8
sc.render.filepath=OUT+'/t_headfront.png'; bpy.ops.render.render(write_still=True)
