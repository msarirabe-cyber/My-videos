import sys,os,math,bpy
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector
import chars, poses
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene; s.render.fps=24
P,pm,pacts=chars.load_parker()
rigs=[('parker',P,pacts)]
for k in ['dad','mom','son','cop1','cop2']:
    r,m,a=chars.load_mrman(k,k); rigs.append((k,r,a))
for i,(k,r,acts) in enumerate(rigs):
    x=(i-2.5)*0.8
    if k=='parker':
        p=poses.stand(r.rest_pose())
    else:
        p=poses.stand(r.rest_pose())
    r.store(1,p,(x,0,0),0.0)
    r.bake()
cam=bpy.data.objects.new('cam',bpy.data.cameras.new('c'));s.collection.objects.link(cam);s.camera=cam
cam.location=(0,-7.2,1.25);cam.rotation_euler=(math.radians(88),0,0);cam.data.lens=50
for rr,e in [((0.9,0,0.5),3.5),((1.2,0,-2.4),1)]:
    l=bpy.data.objects.new('sun',bpy.data.lights.new('s','SUN'));s.collection.objects.link(l);l.rotation_euler=rr;l.data.energy=e
s.world=bpy.data.worlds.new('w');s.world.color=(0.45,0.45,0.5)
bpy.ops.mesh.primitive_plane_add(size=30)
s.render.engine='CYCLES';s.cycles.samples=12
s.render.resolution_x=1200;s.render.resolution_y=700
s.frame_set(1)
s.render.filepath=sys.argv[-1]
bpy.ops.render.render(write_still=True)
