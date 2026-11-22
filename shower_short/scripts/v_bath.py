import sys; sys.path.insert(0,"/home/user/My-videos/shower_short/scripts")
from set_view import *
fresh()
root=sets.load_bathroom()
new=sets.meshes(root); print("NOBJ",len(new))
mn,mx=sets.bounds(new); print("BOUNDS",mn.round(2),mx.round(2))
for k in root.keys():
    if k!='meshes' and isinstance(root[k],str):
        o=bpy.data.objects[root[k]]
        if o.type=='MESH':
            a,b=sets.bounds([o]); print("H",k,o.name,a.round(2),b.round(2))
        else: print("H",k,o.name,[round(x,2) for x in o.matrix_world.translation])
for o in new:
    if o.name.startswith('bath_misc'):
        a,b=sets.bounds([o]); print("M",o.name,a.round(2),b.round(2))
bpy.context.scene.render.resolution_x=640;bpy.context.scene.render.resolution_y=480
bpy.context.scene.world.node_tree.nodes['Background'].inputs[1].default_value=0.3
bpy.context.scene.cycles.samples=32; bpy.context.scene.cycles.transparent_max_bounces=24
L=[light((0,y,2.2),25) for y in (-0.8,0.9)]
c=rutil.cam((0,0,10),(0,0,0),24)
c.data.type='ORTHO'; c.data.ortho_scale=4.5; c.location=(0,0,2.3); c.rotation_euler=(0,0,0); c.data.clip_start=0.01
rutil.render(S+"bath_top.png")
shot("bath_0",(0.0,-1.2,1.5),(0,1.5,1.0),12)
shot("bath_1",(0.0,1.2,1.5),(0,-1.5,1.0),12)
shot("bath_2",(-0.8,0,1.5),(1.0,-0.1,1.0),12)
shot("bath_3",(0.8,0,1.5),(-1.0,0,1.0),12)
bpy.data.objects[root['door']].rotation_euler.z=math.radians(-70)
bpy.data.objects[root['shower_door']].rotation_euler.z=math.radians(-80)
shot("bath_4",(-0.8,-0.9,1.5),(1.0,0.6,1.0),12)
