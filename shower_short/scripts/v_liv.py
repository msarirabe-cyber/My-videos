import sys; sys.path.insert(0,"/home/user/My-videos/shower_short/scripts")
from set_view import *
which=sys.argv[-1]
fresh()
if which=="living":
    root=sets.load_living_room(); new=sets.meshes(root)
elif 0:
    new,mats=sets._import(sets.ASSETS+"/buildings/living_room/Living_Room.usdz","living_room")
else:
    root=sets.load_apartment(); new=sets.meshes(root)
if 0:
    new,mats=sets._import(sets.ASSETS+"/buildings/modern_apartment_interior/Modern_apartment_interior.usdz","apartment")

mn,mx=sets.bounds(new); print("BOUNDS",mn.round(2),mx.round(2))
bpy.context.scene.render.resolution_x=640;bpy.context.scene.render.resolution_y=480
for o in new:
    if o.type=='MESH':
        a,b=sets.bounds([o]); print(o.name,a.round(2),b.round(2),o.data.materials[0].name)
c=rutil.cam((0,0,10),(0,0,0),24)
L=[light((x,y,2.2),250) for x in (-3,0,3) for y in (-2.5,0,2.5)]
def cut(name,z,sc):
    c.data.type='ORTHO'; c.data.ortho_scale=sc; c.location=(0,0,z); c.rotation_euler=(0,0,0); c.data.clip_start=0.01
    rutil.render(S+name+".png")
cut(which+"_top",2.3,max(mx[0]-mn[0],(mx[1]-mn[1])*1.34)+0.5)
cx,cy=0,0
for i,(dx,dy) in enumerate([(1,1),(-1,1),(-1,-1),(1,-1)]):
    p=(dx*(mx[0]-0.4) if which=='living' else dx*2.5, dy*(mx[1]-0.4) if which=='living' else dy*2.2,1.7)
    shot(which+"_c%d"%i,p,(-p[0]*0.6,-p[1]*0.6,1.0),14)
