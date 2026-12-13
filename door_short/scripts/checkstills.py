import bpy,sys,os
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath='/home/user/My-videos/door_short/door.blend')
sc=bpy.context.scene; sc.render.resolution_percentage=50; sc.cycles.samples=8
out='/tmp/claude-0/s/363767133603/scratchpad/c2'; os.makedirs(out,exist_ok=True)
t=dict(l.split() for l in open('/home/user/My-videos/door_short/timing.txt'))
C,R,H=int(t['contact']),int(t['release']),int(t['hit'])
for f in (1,20,C,R,H-6,H,H+3,H+9,H+18,H+30,int(t['end'])-8,int(t['end'])):
    sc.frame_set(f); sc.render.filepath=f'{out}/main_{f:03d}.png'; bpy.ops.render.render(write_still=True)
# grip close-ups from 3 angles
arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
cam=sc.camera; cam.constraints.clear(); cam.animation_data_clear(); cam.data.animation_data_clear(); cam.data.lens=50
for f in (C+3,R-2):
    sc.frame_set(f)
    hp=arm.matrix_world@arm.pose.bones['mixamorig:RightHand'].tail
    for i,off in enumerate((Vector((0.25,0.3,0.1)),Vector((-0.3,0.25,0.15)),Vector((0.35,-0.05,0.3)))):
        cam.location=hp+off; cam.rotation_euler=(hp-cam.location).to_track_quat('-Z','Y').to_euler()
        sc.render.filepath=f'{out}/grip_{f:03d}_{i}.png'; bpy.ops.render.render(write_still=True)
os._exit(0)
