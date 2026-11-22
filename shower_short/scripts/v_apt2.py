import sys; sys.path.insert(0,"/home/user/My-videos/shower_short/scripts")
from set_view import *
fresh()
root=sets.load_apartment(); new=sets.meshes(root)
mn,mx=sets.bounds(new); print("BOUNDS",mn.round(2),mx.round(2))
for o in new:
    a,b=sets.bounds([o]); print(o.name,a.round(2),b.round(2),o.data.materials[0].name)
bpy.context.scene.render.resolution_x=640;bpy.context.scene.render.resolution_y=480
L=[light((x,y,1.9),40) for x in (-2,0,2,4) for y in (-1.5,0.5,1.5,3.5)]
shot("apt_d0",(0.7,2.0,1.5),(0.7,4.5,1.2),14)
shot("apt_d1",(0.7,4.2,1.5),(0.7,0,1.2),14)
shot("apt_d2",(1.0,-1.8,1.5),(-1.5,2.2,1.1),14)
shot("apt_d3",(-1.5,-1.0,1.5),(3.5,1.5,1.0),14)
shot("apt_d4",(-2.2,1.6,1.6),(3,-1.5,1.0),16)
shot("apt_d5",(1.2,-2.0,1.6),(-2.5,1,1.0),16)
