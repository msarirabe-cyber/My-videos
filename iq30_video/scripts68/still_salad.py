import sys; sys.path.insert(0,'/home/user/My-videos/iq30_video/scripts68')
import bpy, math, random
from mathutils import Vector
from common import *
import toeprops as T
reset()
sc=bpy.context.scene
which=sys.argv[-1]
bpy.ops.mesh.primitive_plane_add(size=3); table=bpy.context.object
table.data.materials.append(mat('Table',(0.28,0.16,0.08),rough=0.4))
if which=='salad':
    bw=T.bowl(r=0.095,h=0.065)
    # pile: fungus chunks + loose frills dropped into the bowl with rigid-body physics
    bpy.ops.rigidbody.world_add()
    sc.rigidbody_world.substeps_per_frame=20
    sc.rigidbody_world.solver_iterations=20
    bpy.context.view_layer.objects.active=bw; bw.select_set(True)
    bpy.ops.rigidbody.object_add(); bw.rigid_body.type='PASSIVE'; bw.rigid_body.collision_shape='MESH'; bw.rigid_body.collision_margin=0.0005
    rnd=random.Random(1); objs=[]
    N=int(sys.argv[-2])
    for k in range(N):
        if k%3!=2:
            c,parts=T.fungus_chunk('Ch%d'%k,seed=k,size=rnd.uniform(0.022,0.03))
            for p in parts[1:]:
                p.parent=None; p.matrix_world=c.matrix_world@p.matrix_parent_inverse@p.matrix_basis if False else p.matrix_world
            # join chunk + its frills into one rigid piece
            bpy.ops.object.select_all(action='DESELECT')
            for p in parts:
                bpy.context.view_layer.objects.active=p; 
            for p in parts:
                for m in list(p.modifiers): 
                    bpy.context.view_layer.objects.active=p; bpy.ops.object.modifier_apply(modifier=m.name)
            for p in parts: p.select_set(True)
            bpy.context.view_layer.objects.active=c; bpy.ops.object.join(); o=c
        else:
            o=T.frill('L%d'%k,radius=rnd.uniform(0.03,0.045),spread=2.2,ruffles=6,amp=0.25,seed=100+k,thick=0.0008)
            bpy.context.view_layer.objects.active=o; bpy.ops.object.modifier_apply(modifier='so')
        a=rnd.uniform(0,6.28); r=rnd.uniform(0,0.045)
        o.location=(math.cos(a)*r,math.sin(a)*r,0.05+k*0.012)
        o.rotation_euler=(rnd.uniform(0,6.28),rnd.uniform(0,6.28),rnd.uniform(0,6.28))
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active=o
        bpy.ops.rigidbody.object_add(); o.rigid_body.collision_shape='CONVEX_HULL'; o.rigid_body.mass=0.01; o.rigid_body.friction=0.9
        o.rigid_body.collision_margin=0.0003; o.rigid_body.linear_damping=0.4; o.rigid_body.angular_damping=0.6
        objs.append(o)
    sc.frame_start=1; sc.frame_end=200; sc.rigidbody_world.point_cache.frame_end=200
    for f in range(1,201): sc.frame_set(f)
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active=objs[0]
    bpy.ops.object.visual_transform_apply()
    for o in objs: bpy.context.view_layer.objects.active=o; bpy.ops.rigidbody.object_remove()
    print('top of pile',max((o.matrix_world@v.co).z for o in objs for v in o.data.vertices))
    daylight(1.0, sky_str=0.35)
    area('key',(0.3,-0.35,0.45),(0,0,0.06),energy=8,size=0.6)
    camera((0.0,-0.24,0.24),(0,0,0.045),lens=50)
    render(OUT+'/s7_toe_fungus_salad.png',samples=int(sys.argv[-3]))
else:
    # fork with a fungus chunk resting on the tines
    fk,hd=T.fork(); fk.rotation_euler=(0,0,math.radians(-35)); fk.location=(-0.09,-0.10,0.0)
    bpy.context.view_layer.update()
    c,parts=T.fungus_chunk('Bite',seed=4,size=0.026)
    # chunk rests ON the tines (lowest chunk point on the tine top surface)
    head=fk.matrix_world@Vector((0,0.165,0)); 
    zt=max((fk.matrix_world@v.co).z for v in fk.data.vertices if 0.15<v.co.y<0.19)
    c.rotation_euler=(0,0,math.radians(-35+90)); c.location=(0,0,0); bpy.context.view_layer.update()
    pts=[c.matrix_world@v.co for v in c.data.vertices]
    cx=sum(p.x for p in pts)/len(pts); cy=sum(p.y for p in pts)/len(pts)
    zmin=min(p.z for p in pts)
    c.location=(head.x-cx,head.y-cy,zt-zmin)
    daylight(1.0, sky_str=0.35)
    area('key',(0.2,-0.25,0.3),(0,0,0.02),energy=4,size=0.5)
    camera((0.07,-0.12,0.13),(0.0,0.025,0.01),lens=55)
    render(OUT+'/s7_fungus_on_fork.png',samples=int(sys.argv[-3]))
