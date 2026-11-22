import sys; sys.path.insert(0,"/home/user/My-videos/shower_short/scripts")
from set_view import *
import numpy as np
fresh()
new,mats=sets._import(sets.ASSETS+"/buildings/suburban_house/Suburban_House.usdz","house")
root=sets._root(new,"house",0.01)
bpy.context.scene.render.resolution_x=640;bpy.context.scene.render.resolution_y=480
light((0,0,2),400); light((2,2,2),300); light((-3,-2,2),300); light((0,0,4.8),300)
shot("h_front",(11,1.5,1.8),(5,1.5,1.8),28)
shot("h_door",(8.5,2.5,2.4),(4,1.2,2.0),28)
shot("h_in1",(3.0,1.8,2.2),(-4,-1,1.5),16)
shot("h_in2",(-4.5,-3.5,2.3),(3,3,1.5),16)
shot("h_sideL",(-2,-12,1.8),(-2,-5,1.8),28)
shot("h_back",(-13,0,1.8),(-5,0,1.8),28)
c=bpy.context.scene.camera
def cut(name,z):
    c.data.type='ORTHO'; c.data.ortho_scale=14; c.location=(0,0,z); c.rotation_euler=(0,0,0); c.data.clip_start=0.01
    rutil.render(S+name+".png")
cut("h_cut1",2.6); cut("h_cut2",5.4)
# vertex z histogram of windows
for o in new:
    if o.type=='MESH' and 'Glass' in o.name:
        me=o.data; co=np.empty(len(me.vertices)*3); me.vertices.foreach_get('co',co); co=co.reshape(-1,3)@np.array(o.matrix_world)[:3,:3].T+np.array(o.matrix_world)[:3,3]
        for p in me.polygons:
            v=co[list(p.vertices)]; print("GLASS",v.min(0).round(2),v.max(0).round(2))
